from datetime import timedelta

import jwt
import pytest
from sqlalchemy.exc import IntegrityError

from app.core.security import JWT_ALGORITHM
from app.core.types import utcnow
from app.models import TransactionKind
from app.services.users import register_user
from app.services.wallet import (
    SIGNUP_BONUS,
    InsufficientFundsError,
    get_balance,
    list_transactions,
    post_transaction,
)

USER = {"username": "Kowal", "email": "Kowal@Example.com", "password": "tajne-haslo"}


def _register(client, **overrides):
    return client.post("/api/auth/register", json={**USER, **overrides})


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_register_logs_in_and_grants_bonus(client):
    response = _register(client)
    assert response.status_code == 201
    token = response.json()["access_token"]

    me = client.get("/api/me", headers=_auth(token)).json()
    assert me["username"] == "Kowal"
    assert me["email"] == "kowal@example.com"
    assert me["balance"] == SIGNUP_BONUS


@pytest.mark.parametrize(
    "overrides",
    [{"username": "kowal", "email": "inny@example.com"}, {"username": "Inny"}],
    ids=["username-case-insensitive", "email"],
)
def test_register_duplicate(client, overrides):
    assert _register(client).status_code == 201
    response = _register(client, **overrides)
    assert response.status_code == 409


@pytest.mark.parametrize(
    "overrides",
    [{"password": "krotkie"}, {"username": "ab"}, {"username": "spacja w nazwie"}, {"email": "x"}],
)
def test_register_validation(client, overrides):
    assert _register(client, **overrides).status_code == 422


@pytest.mark.parametrize("login", ["kowal", "KOWAL@example.com"])
def test_login_with_username_or_email(client, login):
    _register(client)
    response = client.post("/api/auth/login", json={"login": login, "password": USER["password"]})
    assert response.status_code == 200
    assert client.get("/api/me", headers=_auth(response.json()["access_token"])).status_code == 200


@pytest.mark.parametrize("login", ["Kowal", "nieznany"])
def test_login_rejected(client, login):
    _register(client)
    response = client.post("/api/auth/login", json={"login": login, "password": "zle-haslo"})
    assert response.status_code == 401


def test_me_requires_valid_token(client, settings):
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/me", headers=_auth("smieci")).status_code == 401

    _register(client)
    now = utcnow()
    expired = jwt.encode(
        {"sub": "1", "iat": now - timedelta(hours=2), "exp": now - timedelta(hours=1)},
        settings.jwt_secret,
        algorithm=JWT_ALGORITHM,
    )
    assert client.get("/api/me", headers=_auth(expired)).status_code == 401
    forged = jwt.encode(
        {"sub": "1", "exp": now + timedelta(hours=1)},
        "inny-sekret-inny-sekret-inny-sekret",
        algorithm=JWT_ALGORITHM,
    )
    assert client.get("/api/me", headers=_auth(forged)).status_code == 401


def test_wallet_history(client):
    token = _register(client).json()["access_token"]
    wallet = client.get("/api/me/wallet", headers=_auth(token)).json()
    assert wallet["balance"] == SIGNUP_BONUS
    [entry] = wallet["transactions"]
    assert entry["kind"] == "signup_bonus"
    assert entry["amount"] == SIGNUP_BONUS
    assert entry["balance_after"] == SIGNUP_BONUS


def test_ledger_balance_and_history(db):
    user = register_user(db, "gracz", "gracz@example.com", "tajne-haslo")
    post_transaction(db, user.id, -300, TransactionKind.BET_STAKE, "bet:1")
    post_transaction(db, user.id, 450, TransactionKind.BET_PAYOUT, "bet:1")
    post_transaction(db, user.id, -100, TransactionKind.BET_STAKE, "bet:2")
    db.commit()

    assert get_balance(db, user.id) == 1050
    history = list_transactions(db, user.id)
    assert [r.transaction.amount for r in history] == [-100, 450, -300, SIGNUP_BONUS]
    assert [r.balance_after for r in history] == [1050, 1150, 700, 1000]
    page = list_transactions(db, user.id, limit=2, offset=1)
    assert [r.balance_after for r in page] == [1150, 700]


def test_ledger_rejects_overdraft(db):
    user = register_user(db, "gracz", "gracz@example.com", "tajne-haslo")
    with pytest.raises(InsufficientFundsError):
        post_transaction(db, user.id, -(SIGNUP_BONUS + 1), TransactionKind.BET_STAKE, "bet:1")
    post_transaction(db, user.id, -SIGNUP_BONUS, TransactionKind.BET_STAKE, "bet:1")
    assert get_balance(db, user.id) == 0


def test_ledger_reference_is_idempotent(db):
    user = register_user(db, "gracz", "gracz@example.com", "tajne-haslo")
    post_transaction(db, user.id, 100, TransactionKind.BET_PAYOUT, "bet:1")
    with pytest.raises(IntegrityError):
        post_transaction(db, user.id, 100, TransactionKind.BET_PAYOUT, "bet:1")
