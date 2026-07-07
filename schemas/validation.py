from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class TespitVerisi(BaseModel):
    nesne_adi: str = Field(..., min_length=1, max_length=100, description="Tespit edilen nesne")
    tespit_zamani: datetime = Field(default_factory=datetime.now, description="Tespit anı")
    resim_base64: Optional[str] = None  # Yeni eklenen satır