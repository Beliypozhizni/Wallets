from fastapi import APIRouter

from .wallets import router as wallet_router

router = APIRouter(prefix="/v1")
router.include_router(wallet_router)
