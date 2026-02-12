import logging
from datetime import datetime, timedelta, timezone

from app.config.settings import settings
from app.models.card import PaymentCard, CardStatus
from app.services.encryption_service import encryption_service
from app.services.wallester_service import wallester_service

logger = logging.getLogger(__name__)


class CardService:
    """Generate, manage, and close one-time virtual payment cards."""

    async def generate_card(
        self,
        account_id: str,
        original_price: float,
        price_currency: str,
        card_currency: str,
        converted_amount: float,
    ) -> PaymentCard:
        """
        Generate a new one-time virtual card.
        Limit = converted_amount + 20% margin.
        """
        limit_amount = round(converted_amount * (1 + settings.card_limit_margin), 2)

        result = await wallester_service.create_virtual_card(
            account_id=account_id,
            limit_amount=limit_amount,
            currency=card_currency,
        )

        card_id = result.get("id") or result.get("card_id") or result.get("data", {}).get("id", "")
        card_number = result.get("card_number") or result.get("data", {}).get("card_number", "")
        cvv = result.get("cvv") or result.get("data", {}).get("cvv", "")
        expiry_month = result.get("expiry_month") or result.get("data", {}).get("expiry_month", 0)
        expiry_year = result.get("expiry_year") or result.get("data", {}).get("expiry_year", 0)
        request_id = result.get("request_id") or result.get("data", {}).get("request_id")

        last_4 = encryption_service.mask_card_number(card_number)
        encrypted = encryption_service.encrypt_card_data(card_number, cvv, expiry_month, expiry_year)

        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.card_validity_days)

        card = PaymentCard(
            wallester_card_id=card_id,
            card_last_4=last_4,
            request_id=request_id,
            encrypted_card_data=encrypted,
            account_id=account_id,
            limit_amount=limit_amount,
            limit_currency=card_currency,
            original_price=original_price,
            price_currency=price_currency,
            status=CardStatus.ACTIVE,
            expires_at=expires_at,
        )
        await card.insert()

        logger.info(
            "Card generated: card_id=%s, last4=****%s, limit=%.2f %s",
            card_id, last_4, limit_amount, card_currency,
        )
        return card

    async def close_card(self, card: PaymentCard) -> PaymentCard:
        """Close a card after payment (success or failure)."""
        try:
            await wallester_service.close_card(card.wallester_card_id)
            card.status = CardStatus.CLOSED
            card.closed_at = datetime.now(timezone.utc)
            logger.info("Card closed: card_id=%s, last4=****%s", card.wallester_card_id, card.card_last_4)
        except Exception:
            logger.exception("Failed to close card %s — marking as used", card.wallester_card_id)
            card.status = CardStatus.USED

        await card.save()
        return card

    async def get_card_details_for_payment(self, card: PaymentCard) -> dict:
        """Decrypt card data for payment execution. Use sparingly."""
        return encryption_service.decrypt_card_data(card.encrypted_card_data)


card_service = CardService()
