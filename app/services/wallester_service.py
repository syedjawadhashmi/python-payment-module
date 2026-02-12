import logging
from datetime import datetime, timedelta, timezone

import httpx

from app.config.settings import settings, COUNTRY_CURRENCY_MAP
from app.models.product import WallesterProduct
from app.models.account import WallesterAccount

logger = logging.getLogger(__name__)


class WallesterService:
    """Handles all Wallester admin-api interactions: products, accounts, cards, transfers."""

    def __init__(self):
        self.base_url = settings.wallester_api_base_url.rstrip("/")
        self.api_key = settings.wallester_api_key
        self.api_secret = settings.wallester_api_secret
        self.use_mock = settings.use_mock_wallester

        if self.use_mock:
            from app.services.mock_wallester import mock_wallester
            self._mock = mock_wallester
            logger.info("WallesterService running in MOCK mode")
        else:
            self._mock = None
            logger.info("WallesterService running in LIVE mode → %s", self.base_url)

    def _headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "X-Api-Key": self.api_key,
            "X-Api-Secret": self.api_secret,
        }

    async def _request(self, method: str, path: str, **kwargs) -> dict:
        url = f"{self.base_url}{path}"
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.request(method, url, headers=self._headers(), **kwargs)
            resp.raise_for_status()
            return resp.json() if resp.content else {}

    # ── Products ─────────────────────────────────────────────

    async def create_product(self, name: str, currency: str) -> dict:
        if self.use_mock:
            return await self._mock.create_product(name, currency)

        payload = {"name": name, "currency": currency, "type": "Debit"}
        data = await self._request("POST", "/products", json=payload)
        logger.info("Created Wallester product: %s (%s)", name, currency)
        return data

    async def get_product(self, product_id: str) -> dict:
        if self.use_mock:
            return await self._mock.get_product(product_id)
        return await self._request("GET", f"/products/{product_id}")

    async def list_products(self) -> dict:
        if self.use_mock:
            return await self._mock.list_products()
        return await self._request("GET", "/products")

    async def ensure_payout_product(self, service_provider: str, country_code: str) -> WallesterProduct:
        """Create payout product per service provider + country if it doesn't exist."""
        country_code = country_code.upper()
        currency = COUNTRY_CURRENCY_MAP.get(country_code, "EUR")

        existing = await WallesterProduct.find_one(
            WallesterProduct.country_code == country_code,
            WallesterProduct.name == service_provider,
            WallesterProduct.is_main == False,
        )
        if existing:
            logger.info("Payout product already exists for %s (%s)", service_provider, country_code)
            return existing

        result = await self.create_product(
            name=f"Payout-{service_provider}-{country_code}",
            currency=currency,
        )
        product_id = result.get("id") or result.get("product_id") or result.get("data", {}).get("id", "")

        product = WallesterProduct(
            wallester_product_id=product_id,
            name=f"Payout-{service_provider}-{country_code}",
            currency=currency,
            country_code=country_code,
            is_main=False,
        )
        await product.insert()
        await self.ensure_account(product)
        return product

    async def ensure_main_product(self, currency: str = "EUR") -> WallesterProduct:
        """Ensure the main top-up product exists."""
        existing = await WallesterProduct.find_one(WallesterProduct.is_main == True)
        if existing:
            return existing

        result = await self.create_product(name="Main-TopUp", currency=currency)
        product_id = result.get("id") or result.get("product_id") or result.get("data", {}).get("id", "")

        product = WallesterProduct(
            wallester_product_id=product_id,
            name="Main-TopUp",
            currency=currency,
            is_main=True,
        )
        await product.insert()
        await self.ensure_account(product)
        return product

    # ── Accounts ─────────────────────────────────────────────

    async def create_account(self, product_id: str, currency: str) -> dict:
        if self.use_mock:
            return await self._mock.create_account(product_id, currency)

        payload = {"product_id": product_id, "currency": currency}
        data = await self._request("POST", "/accounts", json=payload)
        logger.info("Created Wallester account for product %s (%s)", product_id, currency)
        return data

    async def get_account(self, account_id: str) -> dict:
        if self.use_mock:
            return await self._mock.get_account(account_id)
        return await self._request("GET", f"/accounts/{account_id}")

    async def ensure_account(self, product: WallesterProduct) -> WallesterAccount:
        """Ensure every product has an associated account."""
        existing = await WallesterAccount.find_one(
            WallesterAccount.wallester_product_id == product.wallester_product_id
        )
        if existing:
            return existing

        result = await self.create_account(product.wallester_product_id, product.currency)
        account_id = result.get("id") or result.get("account_id") or result.get("data", {}).get("id", "")

        account = WallesterAccount(
            wallester_account_id=account_id,
            wallester_product_id=product.wallester_product_id,
            product_db_id=str(product.id),
            currency=product.currency,
        )
        await account.insert()
        return account

    # ── Fund Transfers ───────────────────────────────────────

    async def transfer_funds(
        self,
        from_account_id: str,
        to_account_id: str,
        amount: float,
        currency: str,
        description: str = "Fund transfer for card payment",
    ) -> dict:
        """Transfer funds from main product account to payout product account."""
        if self.use_mock:
            return await self._mock.transfer_funds(
                from_account_id, to_account_id, amount, currency, description,
            )

        payload = {
            "from_account_id": from_account_id,
            "to_account_id": to_account_id,
            "amount": amount,
            "currency": currency,
            "description": description,
        }
        data = await self._request("POST", "/transfers", json=payload)
        logger.info(
            "Transferred %.2f %s from %s to %s",
            amount, currency, from_account_id, to_account_id,
        )
        return data

    # ── Cards ────────────────────────────────────────────────

    async def create_virtual_card(
        self,
        account_id: str,
        limit_amount: float,
        currency: str,
    ) -> dict:
        """Generate a one-time virtual card with spending limit and 1-day expiry."""
        if self.use_mock:
            return await self._mock.create_virtual_card(account_id, limit_amount, currency)

        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.card_validity_days)
        payload = {
            "account_id": account_id,
            "type": "Virtual",
            "spending_limit": {"amount": limit_amount, "currency": currency},
            "expires_at": expires_at.isoformat(),
            "is_disposable": True,
        }
        data = await self._request("POST", "/cards", json=payload)
        logger.info(
            "Created virtual card: last4=****%s, limit=%.2f %s",
            str(data.get("card_number", ""))[-4:], limit_amount, currency,
        )
        return data

    async def close_card(self, card_id: str) -> dict:
        """Close/deactivate a virtual card after use."""
        if self.use_mock:
            return await self._mock.close_card(card_id)

        data = await self._request("POST", f"/cards/{card_id}/close")
        logger.info("Closed card: %s", card_id)
        return data

    async def get_card(self, card_id: str) -> dict:
        if self.use_mock:
            return await self._mock.get_card(card_id)
        return await self._request("GET", f"/cards/{card_id}")

    # ── Transaction Verification ─────────────────────────────

    async def get_card_transactions(self, card_id: str) -> dict:
        """Query Wallester to check transactions on a card."""
        if self.use_mock:
            return await self._mock.get_card_transactions(card_id)
        return await self._request("GET", f"/cards/{card_id}/transactions")

    async def get_account_balance(self, account_id: str) -> float:
        """Get current balance of an account to verify charge."""
        if self.use_mock:
            return await self._mock.get_account_balance(account_id)

        data = await self.get_account(account_id)
        return float(data.get("balance", 0) or data.get("data", {}).get("balance", 0))

    async def verify_charge(
        self,
        account_id: str,
        expected_amount: float,
        balance_before: float,
    ) -> tuple[bool, float]:
        """
        Verify whether the charge was completed by checking balance decrease.
        Returns (is_verified, actual_decrease).
        """
        balance_after = await self.get_account_balance(account_id)
        actual_decrease = balance_before - balance_after
        tolerance = expected_amount * settings.balance_tolerance_percent

        is_verified = abs(actual_decrease - expected_amount) <= tolerance
        logger.info(
            "Charge verification: expected=%.2f, actual_decrease=%.2f, tolerance=%.2f, verified=%s",
            expected_amount, actual_decrease, tolerance, is_verified,
        )
        return is_verified, actual_decrease


wallester_service = WallesterService()
