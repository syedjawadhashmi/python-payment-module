import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from beanie.operators import In

from app.config.settings import settings
from app.models.transaction import Transaction, TransactionStatus
from app.models.card import CardStatus
from app.services.wallester_service import wallester_service
from app.services.card_service import card_service
from app.services.currency_service import currency_service
from app.services.alert_service import alert_service

logger = logging.getLogger(__name__)


class PaymentError(Exception):
    pass


class PaymentService:
    """Orchestrates the full payment flow: transfer, card, pay, verify."""

    async def execute_payment(
        self,
        product_price: float,
        price_currency: str,
        payout_account_id: str,
        payout_currency: str,
        main_account_id: str,
        service_description: str = "",
        idempotency_key: Optional[str] = None,
    ) -> Transaction:
        """
        Full payment flow:
        1. Check for duplicate (idempotency)
        2. Convert currency
        3. Transfer funds (main → payout) with +20% margin
        4. Generate one-time card
        5. Execute payment with retry logic
        6. Verify charge
        7. Close card
        """
        if not idempotency_key:
            idempotency_key = str(uuid.uuid4())

        # 1. Duplicate check
        existing = await Transaction.find_one(
            Transaction.idempotency_key == idempotency_key,
            In(Transaction.status, [TransactionStatus.SUCCESS, TransactionStatus.VERIFIED, TransactionStatus.PROCESSING]),
        )
        if existing:
            logger.warning("Duplicate payment detected: idempotency_key=%s", idempotency_key)
            return existing

        # 2. Convert currency
        converted_amount = await currency_service.convert(product_price, price_currency, payout_currency)
        limit_amount = round(converted_amount * (1 + settings.card_limit_margin), 2)

        # 3. Create transaction record
        txn = Transaction(
            idempotency_key=idempotency_key,
            product_id="",
            account_id=payout_account_id,
            amount=converted_amount,
            currency=payout_currency,
            card_limit_amount=limit_amount,
            status=TransactionStatus.PENDING,
            max_retries=settings.payment_max_retries,
        )
        await txn.insert()

        try:
            # 4. Transfer funds from main to payout account
            await wallester_service.transfer_funds(
                from_account_id=main_account_id,
                to_account_id=payout_account_id,
                amount=limit_amount,
                currency=payout_currency,
                description=f"Payment transfer: {service_description}",
            )

            # Capture balance AFTER transfer (before payment charge)
            balance_before = await wallester_service.get_account_balance(payout_account_id)

            # 5. Generate one-time virtual card
            card = await card_service.generate_card(
                account_id=payout_account_id,
                original_price=product_price,
                price_currency=price_currency,
                card_currency=payout_currency,
                converted_amount=converted_amount,
            )
            txn.card_db_id = str(card.id)
            txn.wallester_card_id = card.wallester_card_id
            txn.status = TransactionStatus.PROCESSING
            await txn.save()

            # 6. Execute payment with retries
            await self._execute_with_retry(txn, card)

            # 7. Verify charge
            await self._verify_charge(txn, payout_account_id, converted_amount, balance_before)

            # 8. Close card
            await card_service.close_card(card)

            # 9. Send success email
            await alert_service.send_payment_success_alert(
                transaction_id=str(txn.id),
                amount=txn.amount,
                currency=txn.currency,
                verified_amount=txn.verified_amount or txn.amount,
                card_last_4=card.card_last_4,
            )

            return txn

        except Exception as e:
            txn.status = TransactionStatus.FAILED
            txn.error_message = str(e)
            txn.updated_at = datetime.now(timezone.utc)
            await txn.save()

            # Close card on failure too
            if txn.wallester_card_id:
                try:
                    card_doc = await self._get_card_doc(txn.card_db_id)
                    if card_doc:
                        await card_service.close_card(card_doc)
                except Exception:
                    logger.exception("Failed to close card after payment failure")

            # Send alert if all retries exhausted
            if txn.retry_count >= txn.max_retries and not txn.alert_sent:
                await alert_service.send_payment_failure_alert(
                    transaction_id=str(txn.id),
                    amount=txn.amount,
                    currency=txn.currency,
                    retry_count=txn.retry_count,
                    error_message=str(e),
                )
                txn.alert_sent = True
                await txn.save()

            raise

    async def _execute_with_retry(self, txn: Transaction, card):
        """Execute payment with retry logic (3-5 attempts)."""
        last_error = None

        for attempt in range(1, txn.max_retries + 1):
            try:
                txn.retry_count = attempt
                txn.status = TransactionStatus.RETRYING if attempt > 1 else TransactionStatus.PROCESSING
                txn.updated_at = datetime.now(timezone.utc)
                await txn.save()

                card_details = await card_service.get_card_details_for_payment(card)

                # Execute the actual payment
                if wallester_service.use_mock:
                    result = await wallester_service._mock.execute_payment(
                        card_id=card.wallester_card_id,
                        amount=txn.amount,
                        currency=txn.currency,
                        account_id=card.account_id,
                    )
                else:
                    result = await wallester_service._request(
                        "POST",
                        "/payments",
                        json={
                            "card_id": card.wallester_card_id,
                            "amount": txn.amount,
                            "currency": txn.currency,
                            "card_number": card_details["card_number"],
                            "cvv": card_details["cvv"],
                            "expiry_month": card_details["expiry_month"],
                            "expiry_year": card_details["expiry_year"],
                        },
                    )

                txn.wallester_transaction_id = (
                    result.get("transaction_id")
                    or result.get("id")
                    or result.get("data", {}).get("id")
                )
                txn.status = TransactionStatus.SUCCESS
                txn.updated_at = datetime.now(timezone.utc)
                await txn.save()

                logger.info(
                    "Payment successful: txn=%s, attempt=%d, card_last4=****%s",
                    str(txn.id), attempt, card.card_last_4,
                )
                return

            except Exception as e:
                last_error = e
                logger.warning(
                    "Payment attempt %d/%d failed: %s (txn=%s)",
                    attempt, txn.max_retries, str(e), str(txn.id),
                )

        # All retries exhausted
        raise PaymentError(
            f"Payment failed after {txn.max_retries} attempts: {last_error}"
        )

    async def _verify_charge(
        self,
        txn: Transaction,
        account_id: str,
        expected_amount: float,
        balance_before: float,
    ):
        """Verify the charge was completed with tolerance for currency conversion."""
        try:
            is_verified, actual_decrease = await wallester_service.verify_charge(
                account_id=account_id,
                expected_amount=expected_amount,
                balance_before=balance_before,
            )

            txn.verified_amount = actual_decrease
            txn.verification_tolerance_met = is_verified

            if is_verified:
                txn.status = TransactionStatus.VERIFIED
                logger.info("Payment verified: txn=%s, decrease=%.2f", str(txn.id), actual_decrease)
            else:
                txn.status = TransactionStatus.VERIFICATION_FAILED
                logger.warning(
                    "Verification mismatch: txn=%s, expected=%.2f, actual=%.2f",
                    str(txn.id), expected_amount, actual_decrease,
                )
                await alert_service.send_verification_failure_alert(
                    transaction_id=str(txn.id),
                    expected_amount=expected_amount,
                    actual_amount=actual_decrease,
                    currency=txn.currency,
                )

            txn.updated_at = datetime.now(timezone.utc)
            await txn.save()

        except Exception:
            logger.exception("Charge verification failed for txn=%s", str(txn.id))

    @staticmethod
    async def _get_card_doc(card_db_id: Optional[str]):
        if not card_db_id:
            return None
        from app.models.card import PaymentCard
        return await PaymentCard.get(card_db_id)


payment_service = PaymentService()
