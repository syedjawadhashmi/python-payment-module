import logging

import httpx

logger = logging.getLogger(__name__)

EXCHANGE_RATE_API = "https://api.exchangerate-api.com/v4/latest"


class CurrencyService:
    def __init__(self):
        self._cache: dict[str, dict[str, float]] = {}

    async def get_rate(self, from_currency: str, to_currency: str) -> float:
        from_currency = from_currency.upper()
        to_currency = to_currency.upper()

        if from_currency == to_currency:
            return 1.0

        if from_currency in self._cache and to_currency in self._cache[from_currency]:
            return self._cache[from_currency][to_currency]

        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(f"{EXCHANGE_RATE_API}/{from_currency}")
            resp.raise_for_status()
            data = resp.json()

        rates = data.get("rates", {})
        rate = rates.get(to_currency)
        if rate is None:
            raise ValueError(f"Cannot find exchange rate from {from_currency} to {to_currency}")

        self._cache.setdefault(from_currency, {})[to_currency] = rate
        logger.info("Exchange rate %s -> %s = %s", from_currency, to_currency, rate)
        return rate

    async def convert(self, amount: float, from_currency: str, to_currency: str) -> float:
        rate = await self.get_rate(from_currency, to_currency)
        converted = round(amount * rate, 2)
        logger.info("Converted %.2f %s -> %.2f %s", amount, from_currency, converted, to_currency)
        return converted

    def clear_cache(self):
        self._cache.clear()


currency_service = CurrencyService()
