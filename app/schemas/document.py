from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import List, Optional
from app.models.document import DocumentStatus, BlockType

class DocumentBase(BaseModel):
    file_path: str
    file_hash: str

class DocumentCreate(DocumentBase):
    pass

class DocumentRead(DocumentBase):
    id: UUID
    status: DocumentStatus
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class DocumentBlockBase(BaseModel):
    type: BlockType
    content: str
    page: int

class DocumentBlockRead(DocumentBlockBase):
    id: UUID
    document_id: UUID
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
