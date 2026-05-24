from sqlalchemy import Column, String, DateTime, Enum as SQLEnum, JSON, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
import enum
from app.core.database import Base

class DocumentStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    file_path = Column(String, nullable=False)
    file_hash = Column(String, unique=True, nullable=False)
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.PENDING)
    metadata_info = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    blocks = relationship("DocumentBlock", back_populates="document", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="document", cascade="all, delete-orphan")

class BlockType(str, enum.Enum):
    TEXT = "text"
    TABLE = "table"

class DocumentBlock(Base):
    __tablename__ = "document_blocks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False)
    type = Column(SQLEnum(BlockType), nullable=False)
    content = Column(String, nullable=False)
    page = Column(Integer, nullable=False)
    metadata_info = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="blocks")
    recommendations = relationship("Recommendation", back_populates="source_block")
