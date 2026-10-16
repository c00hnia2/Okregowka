from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models import TransactionKind, User
from app.services.ai_player import AI_USERNAME_KEY
from app.services.wallet import SIGNUP_BONUS, post_transaction

# Nazwa gracza-AI jest zarezerwowana, zanim jego konto powstanie.
RESERVED_USERNAME_KEYS = {AI_USERNAME_KEY}


class UserAlreadyExistsError(Exception):
    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field


def username_key(username: str) -> str:
    return username.strip().casefold()


def normalize_email(email: str) -> str:
    return email.strip().lower()


def register_user(db: Session, username: str, email: str, password: str) -> User:
    """Zakłada konto i księguje bonus powitalny; zatwierdza transakcję."""
    key, email = username_key(username), normalize_email(email)
    if key in RESERVED_USERNAME_KEYS:
        raise UserAlreadyExistsError("username")
    existing = db.execute(
        select(User.username_key, User.email).where(
            or_(User.username_key == key, User.email == email)
        )
    ).first()
    if existing is not None:
        raise UserAlreadyExistsError("username" if existing.username_key == key else "email")

    user = User(
        username=username.strip(),
        username_key=key,
        email=email,
        password_hash=hash_password(password),
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as e:  # równoległa rejestracja z tym samym loginem/e-mailem
        db.rollback()
        raise UserAlreadyExistsError("username") from e
    post_transaction(db, user.id, SIGNUP_BONUS, TransactionKind.SIGNUP_BONUS, "signup")
    db.commit()
    return user


def authenticate(db: Session, login: str, password: str) -> User | None:
    """Logowanie nazwą użytkownika albo e-mailem."""
    login = login.strip()
    user = db.scalar(
        select(User).where(
            or_(User.username_key == username_key(login), User.email == normalize_email(login))
        )
    )
    if not verify_password(password, user.password_hash if user else None):
        return None
    if not user.is_active or user.is_bot:
        return None
    return user
