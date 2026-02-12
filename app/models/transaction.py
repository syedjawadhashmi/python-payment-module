from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from beanie import Document
from pydantic import Field


class TransactionStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"
    VERIFIED = "verified"
    VERIFICATION_FAILED = "verification_failed"


class Transaction(Document):
    idempotency_key: str = Field(..., description="Unique key to prevent duplicate payments")
    card_db_id: Optional[str] = Field(default=None, description="Reference to PaymentCard document")
    wallester_card_id: Optional[str] = Field(default=None)
    product_id: str = Field(..., description="Wallester payout product ID")
    account_id: str = Field(..., description="Wallester payout account ID")
    amount: float = Field(..., description="Payment amount")
    currency: str
    card_limit_amount: float = Field(default=0.0, description="Card limit (amount + 20%)")
    status: TransactionStatus = Field(default=TransactionStatus.PENDING)
    retry_count: int = Field(default=0)
    max_retries: int = Field(default=5)
    error_message: Optional[str] = Field(default=None)
    wallester_transaction_id: Optional[str] = Field(default=None)
    verified_amount: Optional[float] = Field(default=None, description="Actual charged amount from Wallester")
    verification_tolerance_met: Optional[bool] = Field(default=None)
    alert_sent: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "transactions"
        indexes = [
            "idempotency_key",
            "status",
            "wallester_card_id",
        ]
