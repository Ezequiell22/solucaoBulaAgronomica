from sqlalchemy import Column, String, DateTime, Float, ForeignKey, Integer, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from app.core.database import Base

class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False)
    source_block_id = Column(UUID(as_uuid=True), ForeignKey("document_blocks.id"), nullable=True)
    
    cultura = Column(String, nullable=False)
    praga = Column(String, nullable=False)
    produto = Column(String, nullable=False)
    dose = Column(String, nullable=True)
    unidade = Column(String, nullable=True)
    observacoes = Column(String, nullable=True)
    
    confidence = Column(Float, default=0.0)
    version = Column(Integer, default=1)
    is_valid = Column(Boolean, default=True)
    validation_reason = Column(String, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="recommendations")
    source_block = relationship("DocumentBlock", back_populates="recommendations")
