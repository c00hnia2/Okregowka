import secrets
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal
from app.core.security import InvalidTokenError, decode_access_token
from app.jobs.tasks import MatchesLoader
from app.models import User
from ml.data_loader import load_matches

_bearer = HTTPBearer(auto_error=False)


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db


def get_matches_loader() -> MatchesLoader:
    return load_matches


DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]


def require_admin(
    settings: AppSettings,
    x_admin_token: Annotated[str | None, Header()] = None,
) -> None:
    if not settings.admin_token:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Endpointy administracyjne są wyłączone (ustaw OKREGOWKA_ADMIN_TOKEN)",
        )
    if x_admin_token is None or not secrets.compare_digest(x_admin_token, settings.admin_token):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Nieprawidłowy token administratora")


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"}
    )


def get_current_user(
    db: DbSession,
    settings: AppSettings,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    if credentials is None:
        raise _unauthorized("Wymagane logowanie")
    try:
        user_id = decode_access_token(credentials.credentials, settings)
    except InvalidTokenError:
        raise _unauthorized("Sesja wygasła lub jest nieprawidłowa") from None
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise _unauthorized("Sesja wygasła lub jest nieprawidłowa")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
