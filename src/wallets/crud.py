import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import Wallet
from src.utils import logger
from src.wallets import WalletNotExist, InsufficientFunds


async def create_wallet(session: AsyncSession) -> Wallet:
    wallet = Wallet()
    session.add(wallet)
    await session.commit()
    await session.refresh(wallet)
    logger.info(f"Wallet created: {wallet.id} balance: {wallet.balance}")
    return wallet


async def read_wallet(session: AsyncSession, wallet_id: uuid.UUID) -> Wallet:
    stmt = select(Wallet).where(Wallet.id == wallet_id)
    result = await session.execute(stmt)
    wallet = result.scalar_one_or_none()

    if not wallet:
        raise WalletNotExist(wallet_id)
    logger.info(f"Wallet read: {wallet.id} balance: {wallet.balance}")
    return wallet


async def deposit_wallet(
    session: AsyncSession, wallet_id: uuid.UUID, amount: int
) -> Wallet:
    stmt = (
        update(Wallet)
        .where(Wallet.id == wallet_id)
        .values(balance=Wallet.balance + amount)
        .returning(Wallet)
    )
    result = await session.execute(stmt)
    wallet = result.scalar_one_or_none()
    if not wallet:
        await session.rollback()
        raise WalletNotExist(wallet_id)

    await session.commit()
    logger.info(f"Wallet deposited: {wallet.id} balance: {wallet.balance}")
    return wallet


async def withdraw_wallet(
    session: AsyncSession, wallet_id: uuid.UUID, amount: int
) -> Wallet:
    stmt = (
        update(Wallet)
        .where(
            Wallet.id == wallet_id,
            Wallet.balance >= amount,
        )
        .values(balance=Wallet.balance - amount)
        .returning(Wallet)
    )
    result = await session.execute(stmt)
    wallet = result.scalar_one_or_none()
    if wallet:
        await session.commit()
        logger.info(f"Wallet withdrawn: {wallet.id} balance: {wallet.balance}")
        return wallet

    exists_stmt = select(Wallet.id).where(Wallet.id == wallet_id)
    exists_result = await session.execute(exists_stmt)
    await session.rollback()
    if exists_result.scalar_one_or_none() is None:
        raise WalletNotExist(wallet_id)

    raise InsufficientFunds(wallet_id)
