from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

from app.config.settings import settings
from app.models.product import WallesterProduct
from app.models.account import WallesterAccount
from app.models.card import PaymentCard
from app.models.transaction import Transaction

_client: Optional[AsyncIOMotorClient] = None


async def connect_db():
    global _client
    _client = AsyncIOMotorClient(settings.mongodb_url)
    await init_beanie(
        database=_client[settings.mongodb_db_name],
        document_models=[
            WallesterProduct,
            WallesterAccount,
            PaymentCard,
            Transaction,
        ],
    )


async def close_db():
    global _client
    if _client:
        _client.close()
        _client = None
