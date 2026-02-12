from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models.transaction import Transaction, TransactionStatus
from app.models.account import WallesterAccount
from app.models.product import WallesterProduct
from app.services.payment_service import payment_service

router = APIRouter(prefix="/api/payments", tags=["payments"])


class PaymentRequest(BaseModel):
    product_price: float
    price_currency: str
    country_code: str
    service_provider: str
    service_description: str = ""
    idempotency_key: Optional[str] = None


class PaymentResponse(BaseModel):
    transaction_id: str
    idempotency_key: str
    amount: float
    currency: str
    status: str
    retry_count: int
    verified_amount: Optional[float]
    verification_tolerance_met: Optional[bool]
    card_last_4: Optional[str] = None


class TransactionListResponse(BaseModel):
    id: str
    idempotency_key: str
    amount: float
    currency: str
    status: str
    retry_count: int
    created_at: str
    verified_amount: Optional[float]
    alert_sent: bool


@router.post("/", response_model=PaymentResponse)
async def create_payment(req: PaymentRequest):
    try:
        # Find the payout product for this country/provider
        payout_product = await WallesterProduct.find_one(
            WallesterProduct.country_code == req.country_code.upper(),
            WallesterProduct.name == f"Payout-{req.service_provider}-{req.country_code.upper()}",
            WallesterProduct.is_main == False,
        )
        if not payout_product:
            raise HTTPException(
                status_code=404,
                detail=f"No payout product found for {req.service_provider} in {req.country_code}. Create it first.",
            )

        # Find payout account
        payout_account = await WallesterAccount.find_one(
            WallesterAccount.wallester_product_id == payout_product.wallester_product_id
        )
        if not payout_account:
            raise HTTPException(status_code=404, detail="No account found for payout product.")

        # Find main product and account
        main_product = await WallesterProduct.find_one(WallesterProduct.is_main == True)
        if not main_product:
            raise HTTPException(status_code=404, detail="Main top-up product not found. Create it first.")

        main_account = await WallesterAccount.find_one(
            WallesterAccount.wallester_product_id == main_product.wallester_product_id
        )
        if not main_account:
            raise HTTPException(status_code=404, detail="No account found for main product.")

        txn = await payment_service.execute_payment(
            product_price=req.product_price,
            price_currency=req.price_currency,
            payout_account_id=payout_account.wallester_account_id,
            payout_currency=payout_product.currency,
            main_account_id=main_account.wallester_account_id,
            service_description=req.service_description,
            idempotency_key=req.idempotency_key,
        )

        # Get card last 4 for response
        card_last_4 = None
        if txn.card_db_id:
            from app.models.card import PaymentCard
            card_doc = await PaymentCard.get(txn.card_db_id)
            if card_doc:
                card_last_4 = card_doc.card_last_4

        return PaymentResponse(
            transaction_id=str(txn.id),
            idempotency_key=txn.idempotency_key,
            amount=txn.amount,
            currency=txn.currency,
            status=txn.status.value,
            retry_count=txn.retry_count,
            verified_amount=txn.verified_amount,
            verification_tolerance_met=txn.verification_tolerance_met,
            card_last_4=card_last_4,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[TransactionListResponse])
async def list_transactions():
    txns = await Transaction.find_all().sort("-created_at").to_list()
    return [
        TransactionListResponse(
            id=str(t.id),
            idempotency_key=t.idempotency_key,
            amount=t.amount,
            currency=t.currency,
            status=t.status.value,
            retry_count=t.retry_count,
            created_at=t.created_at.isoformat(),
            verified_amount=t.verified_amount,
            alert_sent=t.alert_sent,
        )
        for t in txns
    ]


@router.get("/{transaction_id}")
async def get_transaction(transaction_id: str):
    txn = await Transaction.get(transaction_id)
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    card_last_4 = None
    if txn.card_db_id:
        from app.models.card import PaymentCard
        card_doc = await PaymentCard.get(txn.card_db_id)
        if card_doc:
            card_last_4 = card_doc.card_last_4

    return {
        "id": str(txn.id),
        "idempotency_key": txn.idempotency_key,
        "amount": txn.amount,
        "currency": txn.currency,
        "card_limit_amount": txn.card_limit_amount,
        "status": txn.status.value,
        "retry_count": txn.retry_count,
        "max_retries": txn.max_retries,
        "error_message": txn.error_message,
        "wallester_transaction_id": txn.wallester_transaction_id,
        "verified_amount": txn.verified_amount,
        "verification_tolerance_met": txn.verification_tolerance_met,
        "alert_sent": txn.alert_sent,
        "card_last_4": card_last_4,
        "created_at": txn.created_at.isoformat(),
        "updated_at": txn.updated_at.isoformat(),
    }
