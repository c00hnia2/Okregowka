import secrets
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal
from app.jobs.tasks import MatchesLoader
from ml.data_loader import load_matches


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
