import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.mongodb import connect_db, close_db
from app.api.products import router as products_router
from app.api.payments import router as payments_router
from app.api.cards import router as cards_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await close_db()


app = FastAPI(
    title="Wallester Card Payment System",
    description="One-time virtual card payment system with Wallester API integration",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(products_router)
app.include_router(payments_router)
app.include_router(cards_router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "wallester-payment-system"}
