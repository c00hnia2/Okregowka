from datetime import UTC, datetime
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

from sqlalchemy import DateTime, Numeric
from sqlalchemy.types import TypeDecorator

CENT = Decimal("0.01")


def utcnow() -> datetime:
    return datetime.now(UTC)


def to_points(value: Decimal | int | str, rounding: str = ROUND_DOWN) -> Decimal:
    """Kwota punktów z dokładnością do setnych (domyślnie obcięta w dół)."""
    return Decimal(value).quantize(CENT, rounding=rounding)


class Points(TypeDecorator[Decimal]):
    """Kwota punktów: NUMERIC(12, 2) w bazie, Decimal w Pythonie.

    SQLite nie ma typu dziesiętnego i zwraca liczby zmiennoprzecinkowe,
    więc odczyt jest zaokrąglany z powrotem do groszy.
    """

    impl = Numeric(12, 2)
    cache_ok = True

    def process_bind_param(self, value: Decimal | int | None, dialect) -> Decimal | str | None:
        if value is None:
            return None
        value = to_points(value)
        return str(value) if dialect.name == "sqlite" else value

    def process_result_value(self, value, dialect) -> Decimal | None:
        if value is None:
            return None
        return to_points(str(value), ROUND_HALF_UP)


class UTCDateTime(TypeDecorator[datetime]):
    """Data zawsze zapisywana w UTC i odczytywana jako datetime ze strefą czasową.

    SQLite nie przechowuje strefy, więc bez tego odczyt zwracałby „naiwne” daty.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Wymagana data ze strefą czasową")
        value = value.astimezone(UTC)
        return value.replace(tzinfo=None) if dialect.name == "sqlite" else value

    def process_result_value(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
