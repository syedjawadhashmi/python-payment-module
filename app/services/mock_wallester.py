"""
Mock Wallester API — simulates all Wallester responses for development/testing.
Switch to real API by setting USE_MOCK_WALLESTER=false in .env
"""

import logging
import random
import string
import uuid
from datetime import datetime, timedelta, timezone

from app.config.settings import settings

logger = logging.getLogger(__name__)


def _uid() -> str:
    return str(uuid.uuid4())


def _card_number() -> str:
    """Generate a fake 16-digit card number (4532 prefix = Visa test)."""
    return "4532" + "".join(random.choices(string.digits, k=12))


def _cvv() -> str:
    return "".join(random.choices(string.digits, k=3))


class MockAccountStore:
    """In-memory account balance tracker for mock transfers/charges."""

    def __init__(self):
        self._balances: dict[str, float] = {}

    def set_balance(self, account_id: str, balance: float):
        self._balances[account_id] = balance

    def get_balance(self, account_id: str) -> float:
        return self._balances.get(account_id, 100_000.0)  # default 100k

    def debit(self, account_id: str, amount: float):
        current = self.get_balance(account_id)
        self._balances[account_id] = current - amount

    def credit(self, account_id: str, amount: float):
        current = self.get_balance(account_id)
        self._balances[account_id] = current + amount


_store = MockAccountStore()


class MockWallesterAPI:
    """
    Drop-in replacement for real Wallester HTTP calls.
    Same method signatures as WallesterService._request would call.
    """

    # ── Products ─────────────────────────────────────────

    async def create_product(self, name: str, currency: str) -> dict:
        product_id = _uid()
        logger.info("[MOCK] Created product: %s (%s) → %s", name, currency, product_id)
        return {
            "id": product_id,
            "name": name,
            "currency": currency,
            "type": "Debit",
            "status": "Active",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    async def get_product(self, product_id: str) -> dict:
        return {
            "id": product_id,
            "name": f"Product-{product_id[:8]}",
            "status": "Active",
        }

    async def list_products(self) -> dict:
        return {"products": []}

    # ── Accounts ─────────────────────────────────────────

    async def create_account(self, product_id: str, currency: str) -> dict:
        account_id = _uid()
        _store.set_balance(account_id, 100_000.0)
        logger.info("[MOCK] Created account: %s for product %s (%s)", account_id, product_id, currency)
        return {
            "id": account_id,
            "product_id": product_id,
            "currency": currency,
            "balance": 100_000.0,
            "status": "Active",
        }

    async def get_account(self, account_id: str) -> dict:
        balance = _store.get_balance(account_id)
        return {
            "id": account_id,
            "balance": balance,
            "status": "Active",
        }

    # ── Transfers ────────────────────────────────────────

    async def transfer_funds(
        self,
        from_account_id: str,
        to_account_id: str,
        amount: float,
        currency: str,
        description: str = "",
    ) -> dict:
        transfer_id = _uid()
        _store.debit(from_account_id, amount)
        _store.credit(to_account_id, amount)
        logger.info(
            "[MOCK] Transfer %.2f %s: %s → %s (id=%s)",
            amount, currency, from_account_id[:8], to_account_id[:8], transfer_id,
        )
        return {
            "id": transfer_id,
            "from_account_id": from_account_id,
            "to_account_id": to_account_id,
            "amount": amount,
            "currency": currency,
            "status": "Completed",
        }

    # ── Cards ────────────────────────────────────────────

    async def create_virtual_card(
        self,
        account_id: str,
        limit_amount: float,
        currency: str,
    ) -> dict:
        card_id = _uid()
        card_number = _card_number()
        cvv = _cvv()
        now = datetime.now(timezone.utc)
        expires = now + timedelta(days=settings.card_validity_days)

        logger.info(
            "[MOCK] Virtual card created: id=%s, last4=****%s, limit=%.2f %s",
            card_id, card_number[-4:], limit_amount, currency,
        )
        return {
            "id": card_id,
            "card_number": card_number,
            "cvv": cvv,
            "expiry_month": expires.month,
            "expiry_year": expires.year,
            "request_id": _uid(),
            "account_id": account_id,
            "spending_limit": limit_amount,
            "currency": currency,
            "type": "Virtual",
            "is_disposable": True,
            "status": "Active",
            "created_at": now.isoformat(),
            "expires_at": expires.isoformat(),
        }

    async def close_card(self, card_id: str) -> dict:
        logger.info("[MOCK] Card closed: %s", card_id)
        return {
            "id": card_id,
            "status": "Closed",
            "closed_at": datetime.now(timezone.utc).isoformat(),
        }

    async def get_card(self, card_id: str) -> dict:
        return {
            "id": card_id,
            "status": "Active",
        }

    # ── Payments (simulate charge) ───────────────────────

    async def execute_payment(
        self,
        card_id: str,
        amount: float,
        currency: str,
        account_id: str,
        **kwargs,
    ) -> dict:
        """
        Simulate a payment charge.
        ~90% success rate to test retry logic.
        """
        # Simulate occasional failures for retry testing
        if random.random() < 0.1:
            raise Exception(f"[MOCK] Payment temporarily declined (simulated network error)")

        # Debit from account (simulates the charge)
        # Add slight variance (0.5-1.5%) to simulate currency conversion difference
        variance = random.uniform(-0.015, 0.015)
        actual_charge = round(amount * (1 + variance), 2)
        _store.debit(account_id, actual_charge)

        transaction_id = _uid()
        logger.info(
            "[MOCK] Payment charged: %.2f %s (actual=%.2f) from card %s, txn=%s",
            amount, currency, actual_charge, card_id[:8], transaction_id,
        )
        return {
            "id": transaction_id,
            "transaction_id": transaction_id,
            "card_id": card_id,
            "amount": actual_charge,
            "currency": currency,
            "status": "Completed",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    # ── Transaction Verification ─────────────────────────

    async def get_card_transactions(self, card_id: str) -> dict:
        return {"transactions": []}

    async def get_account_balance(self, account_id: str) -> float:
        return _store.get_balance(account_id)


mock_wallester = MockWallesterAPI()
