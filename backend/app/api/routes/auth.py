from fastapi import APIRouter, HTTPException, status

from app.api.deps import AppSettings, DbSession
from app.core.security import create_access_token
from app.schemas.auth import LoginIn, RegisterIn, TokenOut
from app.services.users import UserAlreadyExistsError, authenticate, register_user

router = APIRouter(prefix="/auth", tags=["auth"])

_TAKEN = {
    "username": "Ta nazwa użytkownika jest już zajęta",
    "email": "Konto z tym adresem e-mail już istnieje",
}


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, db: DbSession, settings: AppSettings) -> TokenOut:
    try:
        user = register_user(db, body.username, body.email, body.password)
    except UserAlreadyExistsError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, _TAKEN[e.field]) from None
    token, expires_in = create_access_token(user.id, settings)
    return TokenOut(access_token=token, expires_in=expires_in)


@router.post("/login")
def login(body: LoginIn, db: DbSession, settings: AppSettings) -> TokenOut:
    user = authenticate(db, body.login, body.password)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Nieprawidłowy login lub hasło")
    token, expires_in = create_access_token(user.id, settings)
    return TokenOut(access_token=token, expires_in=expires_in)
