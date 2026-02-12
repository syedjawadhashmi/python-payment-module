from datetime import datetime, timezone

from beanie import Document
from pydantic import Field


class WallesterAccount(Document):
    wallester_account_id: str = Field(..., description="ID returned by Wallester API")
    wallester_product_id: str = Field(..., description="Parent product ID in Wallester")
    product_db_id: str = Field(..., description="Reference to WallesterProduct document _id")
    currency: str
    balance: float = Field(default=0.0)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "wallester_accounts"
        indexes = [
            "wallester_account_id",
            "wallester_product_id",
        ]
