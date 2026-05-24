from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID
from datetime import datetime
from typing import Optional, List

class ExtractionSchema(BaseModel):
    """Schema for LLM structured extraction"""
    cultura: Optional[str] = Field(None, description="The crop name mentioned in the text")
    praga: Optional[str] = Field(None, description="The pest or disease name")
    produto: Optional[str] = Field(None, description="The product name (commercial name)")
    dose: Optional[str] = Field(None, description="The recommended dose")
    unidade: Optional[str] = Field(None, description="The unit of the dose (e.g., L/ha, ml/100L)")
    observacoes: Optional[str] = Field(None, description="Any additional observations or technical notes")

class RecommendationBase(ExtractionSchema):
    confidence: float = 0.0

class RecommendationRead(RecommendationBase):
    id: UUID
    document_id: UUID
    source_block_id: Optional[UUID] = None
    version: int
    is_valid: bool
    validation_reason: Optional[str] = None
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class RecommendationGenerateRequest(BaseModel):
    cultura: str
    praga: str
    produto: Optional[str] = None
