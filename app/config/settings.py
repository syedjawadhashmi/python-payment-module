from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # MongoDB
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "wallester_payments"

    # Wallester API
    wallester_api_base_url: str = "https://api.sandbox.wallester.com/v1"
    wallester_api_key: str = ""
    wallester_api_secret: str = ""

    # Encryption
    encryption_key: str = ""

    # Mailgun
    mailgun_api_key: str = ""
    mailgun_domain: str = ""
    mailgun_from_email: str = ""
    mailgun_alert_to_email: str = ""

    # Card payment constants
    card_limit_margin: float = Field(default=0.20, description="20% safety margin on card limit")
    card_validity_days: int = Field(default=1, description="Card valid for 1 day minimum")
    payment_max_retries: int = Field(default=5, description="Max retry attempts for failed payments")
    balance_tolerance_percent: float = Field(default=0.03, description="3% tolerance for currency conversion checks")

    # Mock mode
    use_mock_wallester: bool = True

    # Bulgaria override
    bulgaria_currency_override: str = "EUR"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

# Country to currency mapping for payout products
COUNTRY_CURRENCY_MAP: dict[str, str] = {
    "HU": "HUF",
    "DE": "EUR",
    "AT": "EUR",
    "FR": "EUR",
    "CH": "CHF",
    "BG": settings.bulgaria_currency_override,  # Override to EUR
    "PL": "PLN",
    "CZ": "CZK",
    "RO": "RON",
    "HR": "EUR",
}
