from sqlalchemy import Column, String, Float, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID
import uuid
from app.core.database import Base

class ProductUsage(Base):
    __tablename__ = "product_usage"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    produto = Column(String, nullable=False, index=True)
    cultura = Column(String, nullable=False, index=True)
    praga = Column(String, nullable=False, index=True)
    dose_min = Column(Float, nullable=True)
    dose_max = Column(Float, nullable=True)
    unidade = Column(String, nullable=True)
    permitido = Column(Boolean, default=True)
    
    # Metadata for better traceability
    source_reference = Column(String, nullable=True)
