from datetime import datetime, timezone
from typing import Optional

from beanie import Document
from pydantic import Field


class WallesterProduct(Document):
    wallester_product_id: str = Field(..., description="ID returned by Wallester API")
    name: str
    currency: str = Field(..., description="HUF, EUR, CHF, etc.")
    country_code: Optional[str] = Field(default=None, description="ISO country code e.g. HU, BG")
    is_main: bool = Field(default=False, description="True = top-up product, False = payout product")
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "wallester_products"
        indexes = [
            "wallester_product_id",
            "country_code",
            "is_main",
        ]
