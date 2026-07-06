from pydantic import BaseModel, Field
from datetime import datetime


class TespitVerisi(BaseModel):
    # nesne_adi kesinlikle string olmalı ve en fazla 100 karakter olmalı
    nesne_adi: str = Field(..., min_length=1, max_length=100, description="Tespit edilen nesne")

    # tespit_zamani kesinlikle bir datetime (tarih/saat) formatında olmalı
    tespit_zamani: datetime = Field(default_factory=datetime.now, description="Tespit anı")