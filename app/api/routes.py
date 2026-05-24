from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.document import Document, DocumentStatus
from app.schemas.document import DocumentRead
from app.schemas.recommendation import RecommendationRead, RecommendationGenerateRequest
from app.models.recommendation import Recommendation
from app.workers.tasks import process_document_task
from app.core.config import settings
from app.services.validation import ValidationService
from app.utils.llm import LLMService
import uuid
import hashlib
import os
import shutil
import structlog
from typing import List, Optional

logger = structlog.get_logger()
router = APIRouter()

@router.post("/documents/upload", response_model=DocumentRead)
async def upload_document(
    file: UploadFile = File(...), 
    db: AsyncSession = Depends(get_db)
):
    log = logger.bind(filename=file.filename)
    log.info("upload_started")
    
    # Save file
    file_id = uuid.uuid4()
    file_ext = os.path.splitext(file.filename)[1]
    file_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}{file_ext}")
    
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Calculate hash
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    file_hash = sha256_hash.hexdigest()
    
    # Check if exists
    result = await db.execute(select(Document).where(Document.file_hash == file_hash))
    existing_doc = result.scalar_one_or_none()
    if existing_doc:
        log.info("upload_file_already_exists", doc_id=str(existing_doc.id))
        return existing_doc

    # Create record
    doc = Document(
        id=file_id,
        file_path=file_path,
        file_hash=file_hash,
        status=DocumentStatus.PENDING
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    
    log.info("upload_completed", doc_id=str(doc.id))
    
    # Trigger task
    process_document_task.delay(str(doc.id))
    
    return doc

@router.get("/documents/{doc_id}", response_model=DocumentRead)
async def get_document(doc_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc

@router.post("/documents/{doc_id}/reprocess")
async def reprocess_document(
    doc_id: uuid.UUID, 
    stage: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    logger.info("reprocess_requested", doc_id=str(doc_id), stage=stage)
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        logger.warning("reprocess_failed_not_found", doc_id=str(doc_id))
        raise HTTPException(status_code=404, detail="Document not found")
    
    process_document_task.delay(str(doc.id), stage)
    return {"message": f"Reprocessing started from stage: {stage or 'start'}"}

@router.post("/recommendation/generate")
async def generate_recommendation(
    request: RecommendationGenerateRequest,
    db: AsyncSession = Depends(get_db)
):
    logger.info("recommendation_generation_requested", 
                cultura=request.cultura, 
                praga=request.praga, 
                produto=request.produto)
    
    validation_service = ValidationService(db)
    llm_service = LLMService()
    
    # 1. Query validated ProductUsage
    options = await validation_service.get_valid_options(
        cultura=request.cultura,
        praga=request.praga,
        produto=request.produto
    )
    
    if not options:
        raise HTTPException(status_code=404, detail="No valid product usage found for these criteria")
    
    # 2. Select candidates (for simplicity, take the first one or all)
    # 3. Pass structured data to LLM for formatting
    structured_data = {
        "cultura": request.cultura,
        "praga": request.praga,
        "opcoes": [
            {
                "produto": opt.produto,
                "dose_min": opt.dose_min,
                "dose_max": opt.dose_max,
                "unidade": opt.unidade
            } for opt in options
        ]
    }
    
    recommendation_text = await llm_service.generate_recommendation_text(structured_data)
    
    return {
        "structured_data": structured_data,
        "recommendation_text": recommendation_text
    }

@router.get("/documents/{doc_id}/recommendations", response_model=List[RecommendationRead])
async def get_recommendations(doc_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Recommendation).where(Recommendation.document_id == doc_id))
    return result.scalars().all()
