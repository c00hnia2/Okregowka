from datetime import timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import Settings
from app.core.types import utcnow

JWT_ALGORITHM = "HS256"

_password_hash = PasswordHash.recommended()  # Argon2id
# Weryfikacja na atrapie, gdy użytkownik nie istnieje: odpowiedź trwa tyle samo,
# więc po czasie nie da się odgadnąć, które loginy są zajęte.
_DUMMY_HASH = _password_hash.hash("dummy-password")


class InvalidTokenError(Exception):
    pass


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    if password_hash is None:
        _password_hash.verify(password, _DUMMY_HASH)
        return False
    return _password_hash.verify(password, password_hash)


def create_access_token(user_id: int, settings: Settings) -> tuple[str, int]:
    """Zwraca token JWT i jego ważność w sekundach."""
    now = utcnow()
    expires = timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": str(user_id), "iat": now, "exp": now + expires}
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM), int(
        expires.total_seconds()
    )


def decode_access_token(token: str, settings: Settings) -> int:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
        return int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError) as e:
        raise InvalidTokenError(str(e)) from e
