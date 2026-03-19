import asyncio
import uuid

import pytest
from httpx import AsyncClient


async def _create_wallet(client: AsyncClient) -> dict:
    response = await client.post("/api/v1/wallets/create")
    assert response.status_code == 201
    return response.json()


async def _operate_wallet(
    client: AsyncClient,
    wallet_id: str,
    operation_type: str,
    amount: int,
):
    return await client.post(
        f"/api/v1/wallets/{wallet_id}/operation",
        json={"operation_type": operation_type, "amount": amount},
    )


@pytest.mark.asyncio
async def test_create_wallet_returns_expected_schema(client: AsyncClient):
    wallet = await _create_wallet(client)

    assert {"id", "balance"} == set(wallet.keys())
    assert wallet["balance"] == 0
    uuid.UUID(wallet["id"])


@pytest.mark.asyncio
async def test_get_wallet_balance(client: AsyncClient):
    wallet = await _create_wallet(client)

    response = await client.get(f"/api/v1/wallets/{wallet['id']}")

    assert response.status_code == 200
    assert response.json() == wallet


@pytest.mark.asyncio
async def test_deposit_changes_balance(client: AsyncClient):
    wallet = await _create_wallet(client)

    response = await _operate_wallet(client, wallet["id"], "DEPOSIT", 125)

    assert response.status_code == 201
    assert response.json()["balance"] == 125


@pytest.mark.asyncio
async def test_withdraw_changes_balance(client: AsyncClient):
    wallet = await _create_wallet(client)
    await _operate_wallet(client, wallet["id"], "DEPOSIT", 200)

    response = await _operate_wallet(client, wallet["id"], "WITHDRAW", 70)

    assert response.status_code == 201
    assert response.json()["balance"] == 130


@pytest.mark.asyncio
async def test_withdraw_insufficient_funds_returns_conflict(client: AsyncClient):
    wallet = await _create_wallet(client)

    response = await _operate_wallet(client, wallet["id"], "WITHDRAW", 1)

    assert response.status_code == 409
    assert response.json()["detail"] == "Insufficient funds"


@pytest.mark.asyncio
async def test_wallet_not_found_returns_404(client: AsyncClient):
    missing_wallet = str(uuid.uuid4())

    get_response = await client.get(f"/api/v1/wallets/{missing_wallet}")
    operation_response = await _operate_wallet(client, missing_wallet, "DEPOSIT", 10)

    assert get_response.status_code == 404
    assert operation_response.status_code == 404


@pytest.mark.asyncio
async def test_concurrent_withdraw_is_atomic(client: AsyncClient):
    wallet = await _create_wallet(client)
    await _operate_wallet(client, wallet["id"], "DEPOSIT", 100)

    operation = lambda: _operate_wallet(client, wallet["id"], "WITHDRAW", 80)
    response_1, response_2 = await asyncio.gather(operation(), operation())

    assert sorted([response_1.status_code, response_2.status_code]) == [201, 409]

    balance_response = await client.get(f"/api/v1/wallets/{wallet['id']}")
    assert balance_response.status_code == 200
    assert balance_response.json()["balance"] == 20
