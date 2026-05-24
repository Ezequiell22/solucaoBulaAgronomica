from pydantic import BaseModel, ConfigDict
from uuid import UUID
from typing import Optional

class ProductUsageBase(BaseModel):
    produto: str
    cultura: str
    praga: str
    dose_min: Optional[float] = None
    dose_max: Optional[float] = None
    unidade: Optional[str] = None
    permitido: bool = True

class ProductUsageRead(ProductUsageBase):
    id: UUID
    
    model_config = ConfigDict(from_attributes=True)
