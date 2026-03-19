import uuid

from fastapi import APIRouter, HTTPException
from fastapi import status
from fastapi.params import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import db_helper
from src.wallets import Operation, WalletNotExist, OperationType, InsufficientFunds
from src.wallets import WalletRead
from src.wallets import create_wallet, read_wallet, deposit_wallet, withdraw_wallet

router = APIRouter(prefix="/wallets", tags=["Wallets"])


@router.get("/{wallet_uuid}", response_model=WalletRead, status_code=status.HTTP_200_OK)
async def get_wallet_balance(
    wallet_uuid: uuid.UUID,
    session: AsyncSession = Depends(db_helper.session_dependency),
):
    try:
        wallet = await read_wallet(session=session, wallet_id=wallet_uuid)
        return wallet
    except WalletNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Wallet not found"
        )


@router.post(
    "/{wallet_uuid}/operation",
    response_model=WalletRead,
    status_code=status.HTTP_201_CREATED,
)
async def execute_operation(
    wallet_uuid: uuid.UUID,
    operation: Operation,
    session: AsyncSession = Depends(db_helper.session_dependency),
):
    try:
        if operation.operation_type == OperationType.DEPOSIT:
            return await deposit_wallet(
                session=session, wallet_id=wallet_uuid, amount=operation.amount
            )
        elif operation.operation_type == OperationType.WITHDRAW:
            return await withdraw_wallet(
                session=session, wallet_id=wallet_uuid, amount=operation.amount
            )
    except WalletNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Wallet not found"
        )
    except InsufficientFunds:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Insufficient funds"
        )


@router.post("/create", response_model=WalletRead, status_code=status.HTTP_201_CREATED)
async def create_new_wallet(
    session: AsyncSession = Depends(db_helper.session_dependency),
):
    wallet = await create_wallet(session=session)
    return wallet
