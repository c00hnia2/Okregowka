from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, StringConstraints

from app.models import TransactionKind
from app.schemas.types import PointsOut
from app.services.wallet import TransactionRow

Username = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9_.-]{3,30}$")
]


class RegisterIn(BaseModel):
    username: Username
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    login: str = Field(min_length=1, max_length=254, description="Nazwa użytkownika lub e-mail")
    password: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    created_at: datetime
    balance: PointsOut


class TransactionOut(BaseModel):
    id: int
    amount: PointsOut
    kind: TransactionKind
    reference: str
    created_at: datetime
    balance_after: PointsOut

    @classmethod
    def from_row(cls, row: TransactionRow) -> "TransactionOut":
        t = row.transaction
        return cls(
            id=t.id,
            amount=t.amount,
            kind=t.kind,
            reference=t.reference,
            created_at=t.created_at,
            balance_after=row.balance_after,
        )


class WalletOut(BaseModel):
    balance: PointsOut
    transactions: list[TransactionOut]
