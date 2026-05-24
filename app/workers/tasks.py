import asyncio
import time
from typing import Optional, List, Dict, Any
from uuid import UUID
from celery import shared_task
from app.core.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.models.document import Document, DocumentStatus, DocumentBlock, BlockType
from app.models.recommendation import Recommendation
from app.services.extraction import ExtractionService
from app.services.validation import ValidationService
from app.services.normalization import NormalizationService
from app.schemas.recommendation import ExtractionSchema
from sqlalchemy import select, update, delete
import structlog

logger = structlog.get_logger()

async def _process_document(document_id: UUID, start_stage: Optional[str] = None):
    log = logger.bind(document_id=str(document_id))
    async with AsyncSessionLocal() as db:
        # Fetch document
        result = await db.execute(select(Document).where(Document.id == document_id))
        doc = result.scalar_one_or_none()
        if not doc:
            log.error("document_not_found")
            return

        doc.status = DocumentStatus.PROCESSING
        await db.commit()

        extraction_service = ExtractionService()
        validation_service = ValidationService(db)
        normalizer = NormalizationService()

        pipeline_start = time.time()

        try:
            # Stage 1: Extraction & Parsing
            if not start_stage or start_stage in ["extract_text", "extract_tables"]:
                stage_start = time.time()
                log.info("stage_parsing_started")
                blocks = extraction_service.parse_document(doc.file_path)
                
                # Persistence: Store blocks
                if start_stage:
                    await db.execute(delete(DocumentBlock).where(DocumentBlock.document_id == document_id))

                for b in blocks:
                    new_block = DocumentBlock(
                        document_id=doc.id,
                        type=b["type"],
                        content=b["content"],
                        page=b["page"]
                    )
                    db.add(new_block)
                await db.commit()
                log.info("stage_parsing_completed", count=len(blocks), duration=time.time() - stage_start)

            # Stage 2: LLM Extraction & Validation
            if not start_stage or start_stage in ["llm_structured_extraction", "validation"]:
                stage_start = time.time()
                log.info("stage_extraction_started")
                
                # Refresh blocks from DB
                result = await db.execute(select(DocumentBlock).where(DocumentBlock.document_id == document_id))
                blocks = result.scalars().all()
                
                if start_stage:
                    await db.execute(delete(Recommendation).where(Recommendation.document_id == document_id))

                processed_keys = set()
                recommendations_count = 0

                for block in blocks:
                    try:
                        # LLM Extraction
                        extraction = await extraction_service.extract_from_block(block.content)
                        
                        # Normalization
                        extraction.cultura = normalizer.normalize_cultura(extraction.cultura)
                        extraction.produto = normalizer.normalize_string(extraction.produto)
                        extraction.unidade = normalizer.normalize_unit(extraction.unidade)
                        
                        if not extraction.produto or not extraction.cultura:
                            continue

                        # Deduplication
                        semantic_key = validation_service.generate_semantic_key(extraction)
                        if semantic_key in processed_keys:
                            continue
                        processed_keys.add(semantic_key)

                        # Validation
                        is_valid, reason = await validation_service.validate_recommendation(extraction)
                        confidence = validation_service.calculate_confidence(extraction, block.type)

                        # Persistence
                        rec = Recommendation(
                            document_id=doc.id,
                            source_block_id=block.id,
                            cultura=extraction.cultura,
                            praga=extraction.praga,
                            produto=extraction.produto,
                            dose=extraction.dose,
                            unidade=extraction.unidade,
                            observacoes=extraction.observacoes,
                            confidence=confidence,
                            is_valid=is_valid,
                            validation_reason=reason
                        )
                        db.add(rec)
                        recommendations_count += 1
                        
                    except Exception as e:
                        log.error("block_processing_failed", block_id=str(block.id), error=str(e))
                        continue
                
                await db.commit()
                log.info("stage_extraction_completed", recommendations_found=recommendations_count, duration=time.time() - stage_start)

            doc.status = DocumentStatus.COMPLETED
            await db.commit()
            log.info("pipeline_completed", total_duration=time.time() - pipeline_start)

        except Exception as e:
            log.error("document_processing_failed", error=str(e))
            doc.status = DocumentStatus.FAILED
            await db.commit()

@celery_app.task(name="app.workers.tasks.process_document")
def process_document_task(document_id_str: str, start_stage: Optional[str] = None):
    document_id = UUID(document_id_str)
    asyncio.run(_process_document(document_id, start_stage))
