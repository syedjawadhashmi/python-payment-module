import json
import logging

from cryptography.fernet import Fernet

from app.config.settings import settings

logger = logging.getLogger(__name__)


class EncryptionService:
    def __init__(self):
        key = settings.encryption_key
        if not key:
            logger.warning("No encryption key set — generating a temporary one. Set ENCRYPTION_KEY in .env for production.")
            key = Fernet.generate_key().decode()
        self._fernet = Fernet(key.encode() if isinstance(key, str) else key)

    def encrypt_card_data(self, card_number: str, cvv: str, expiry_month: int, expiry_year: int) -> str:
        data = json.dumps({
            "card_number": card_number,
            "cvv": cvv,
            "expiry_month": expiry_month,
            "expiry_year": expiry_year,
        })
        return self._fernet.encrypt(data.encode()).decode()

    def decrypt_card_data(self, encrypted: str) -> dict:
        decrypted = self._fernet.decrypt(encrypted.encode()).decode()
        return json.loads(decrypted)

    @staticmethod
    def mask_card_number(card_number: str) -> str:
        return card_number[-4:] if len(card_number) >= 4 else card_number

    @staticmethod
    def generate_new_key() -> str:
        return Fernet.generate_key().decode()


encryption_service = EncryptionService()
