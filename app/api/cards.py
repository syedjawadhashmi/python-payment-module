from fastapi import APIRouter, HTTPException

from app.models.card import PaymentCard

router = APIRouter(prefix="/api/cards", tags=["cards"])


@router.get("/")
async def list_cards():
    """List all cards (only safe metadata, no full card data)."""
    cards = await PaymentCard.find_all().sort("-created_at").to_list()
    return [
        {
            "id": str(c.id),
            "wallester_card_id": c.wallester_card_id,
            "card_last_4": c.card_last_4,
            "limit_amount": c.limit_amount,
            "limit_currency": c.limit_currency,
            "original_price": c.original_price,
            "price_currency": c.price_currency,
            "status": c.status.value,
            "expires_at": c.expires_at.isoformat(),
            "created_at": c.created_at.isoformat(),
            "closed_at": c.closed_at.isoformat() if c.closed_at else None,
        }
        for c in cards
    ]


@router.get("/{card_id}")
async def get_card(card_id: str):
    """Get card info (safe metadata only, never full card number)."""
    card = await PaymentCard.get(card_id)
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    return {
        "id": str(card.id),
        "wallester_card_id": card.wallester_card_id,
        "card_last_4": card.card_last_4,
        "request_id": card.request_id,
        "limit_amount": card.limit_amount,
        "limit_currency": card.limit_currency,
        "original_price": card.original_price,
        "price_currency": card.price_currency,
        "status": card.status.value,
        "expires_at": card.expires_at.isoformat(),
        "created_at": card.created_at.isoformat(),
        "closed_at": card.closed_at.isoformat() if card.closed_at else None,
    }
