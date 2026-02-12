from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models.product import WallesterProduct
from app.models.account import WallesterAccount
from app.services.wallester_service import wallester_service

router = APIRouter(prefix="/api/products", tags=["products"])


class CreatePayoutProductRequest(BaseModel):
    service_provider: str
    country_code: str


class CreateMainProductRequest(BaseModel):
    currency: str = "EUR"


class ProductResponse(BaseModel):
    id: str
    wallester_product_id: str
    name: str
    currency: str
    country_code: Optional[str]
    is_main: bool
    is_active: bool


class AccountResponse(BaseModel):
    id: str
    wallester_account_id: str
    wallester_product_id: str
    currency: str
    balance: float


@router.get("/", response_model=List[ProductResponse])
async def list_products():
    products = await WallesterProduct.find_all().to_list()
    return [
        ProductResponse(
            id=str(p.id),
            wallester_product_id=p.wallester_product_id,
            name=p.name,
            currency=p.currency,
            country_code=p.country_code,
            is_main=p.is_main,
            is_active=p.is_active,
        )
        for p in products
    ]


@router.post("/payout", response_model=ProductResponse)
async def create_payout_product(req: CreatePayoutProductRequest):
    try:
        product = await wallester_service.ensure_payout_product(
            service_provider=req.service_provider,
            country_code=req.country_code,
        )
        return ProductResponse(
            id=str(product.id),
            wallester_product_id=product.wallester_product_id,
            name=product.name,
            currency=product.currency,
            country_code=product.country_code,
            is_main=product.is_main,
            is_active=product.is_active,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/main", response_model=ProductResponse)
async def create_main_product(req: CreateMainProductRequest):
    try:
        product = await wallester_service.ensure_main_product(currency=req.currency)
        return ProductResponse(
            id=str(product.id),
            wallester_product_id=product.wallester_product_id,
            name=product.name,
            currency=product.currency,
            country_code=product.country_code,
            is_main=product.is_main,
            is_active=product.is_active,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{product_id}/accounts", response_model=List[AccountResponse])
async def list_product_accounts(product_id: str):
    product = await WallesterProduct.get(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    accounts = await WallesterAccount.find(
        WallesterAccount.wallester_product_id == product.wallester_product_id
    ).to_list()

    return [
        AccountResponse(
            id=str(a.id),
            wallester_account_id=a.wallester_account_id,
            wallester_product_id=a.wallester_product_id,
            currency=a.currency,
            balance=a.balance,
        )
        for a in accounts
    ]
