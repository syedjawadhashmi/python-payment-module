from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from beanie import Document
from pydantic import Field


class CardStatus(str, Enum):
    ACTIVE = "active"
    USED = "used"
    CLOSED = "closed"
    EXPIRED = "expired"
    FAILED = "failed"


class PaymentCard(Document):
    wallester_card_id: str = Field(..., description="Card ID from Wallester (not encrypted, it's a reference)")
    card_last_4: str = Field(..., max_length=4, description="Last 4 digits for traceability")
    request_id: Optional[str] = Field(default=None, description="Request ID from Wallester for traceability")
    encrypted_card_data: str = Field(..., description="Fernet-encrypted full card details (temporary)")
    account_id: str = Field(..., description="Wallester account ID used for this card")
    limit_amount: float = Field(..., description="Card spending limit (price + 20%)")
    limit_currency: str
    original_price: float = Field(..., description="Original product price before margin")
    price_currency: str = Field(..., description="Original price currency")
    status: CardStatus = Field(default=CardStatus.ACTIVE)
    expires_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    closed_at: Optional[datetime] = Field(default=None)

    class Settings:
        name = "payment_cards"
        indexes = [
            "wallester_card_id",
            "status",
        ]
