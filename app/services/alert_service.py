import logging

import httpx

from app.config.settings import settings

logger = logging.getLogger(__name__)


class AlertService:
    def __init__(self):
        self.api_key = settings.mailgun_api_key
        self.domain = settings.mailgun_domain
        self.from_email = settings.mailgun_from_email
        self.to_email = settings.mailgun_alert_to_email

    async def send_payment_failure_alert(
        self,
        transaction_id: str,
        amount: float,
        currency: str,
        retry_count: int,
        error_message: str,
    ):
        subject = f"Payment Failed After {retry_count} Retries — Transaction {transaction_id}"
        body = (
            f"All retry attempts exhausted for transaction.\n\n"
            f"Transaction ID: {transaction_id}\n"
            f"Amount: {amount} {currency}\n"
            f"Retries: {retry_count}\n"
            f"Last Error: {error_message}\n\n"
            f"Please investigate immediately."
        )
        await self._send_email(subject, body)

    async def send_verification_failure_alert(
        self,
        transaction_id: str,
        expected_amount: float,
        actual_amount: float,
        currency: str,
    ):
        subject = f"Payment Verification Mismatch — Transaction {transaction_id}"
        body = (
            f"Charge verification failed for transaction.\n\n"
            f"Transaction ID: {transaction_id}\n"
            f"Expected: {expected_amount} {currency}\n"
            f"Actual: {actual_amount} {currency}\n"
            f"Difference exceeds tolerance threshold.\n\n"
            f"Please investigate."
        )
        await self._send_email(subject, body)

    async def send_payment_success_alert(
        self,
        transaction_id: str,
        amount: float,
        currency: str,
        verified_amount: float,
        card_last_4: str,
    ):
        subject = f"Payment Successful — Transaction {transaction_id}"
        body = (
            f"Payment completed successfully.\n\n"
            f"Transaction ID: {transaction_id}\n"
            f"Amount: {amount} {currency}\n"
            f"Verified Amount: {verified_amount} {currency}\n"
            f"Card Used: ****{card_last_4}\n\n"
            f"No action required."
        )
        await self._send_email(subject, body)

    async def _send_email(self, subject: str, body: str):
        if not all([self.api_key, self.domain, self.from_email, self.to_email]):
            logger.warning("Mailgun not configured — skipping alert email: %s", subject)
            return

        url = f"https://api.mailgun.net/v3/{self.domain}/messages"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    url,
                    auth=("api", self.api_key),
                    data={
                        "from": self.from_email,
                        "to": self.to_email,
                        "subject": subject,
                        "text": body,
                    },
                )
                resp.raise_for_status()
                logger.info("Alert email sent: %s", subject)
        except Exception:
            logger.exception("Failed to send alert email: %s", subject)


alert_service = AlertService()
