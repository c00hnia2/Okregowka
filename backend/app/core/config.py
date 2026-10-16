import secrets
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from ml.config import ARTIFACTS_DIR, BACKEND_DIR, DEFAULT_MODEL_NAME, SHEET_URL


class Settings(BaseSettings):
    """Konfiguracja aplikacji; każde pole można nadpisać zmienną OKREGOWKA_<NAZWA> lub w .env."""

    model_config = SettingsConfigDict(
        env_prefix="OKREGOWKA_",
        env_file=BACKEND_DIR / ".env",
        extra="ignore",
        protected_namespaces=(),
    )

    database_url: str = f"sqlite:///{(BACKEND_DIR / 'okregowka.db').as_posix()}"
    data_source: str = SHEET_URL
    artifacts_dir: Path = ARTIFACTS_DIR
    model_name: str = DEFAULT_MODEL_NAME

    # Brak tokenu wyłącza endpointy /api/admin/*.
    admin_token: str | None = None

    # 0 wyłącza automatyczną synchronizację z arkuszem.
    sync_interval_minutes: int = 0

    # Gracz-AI obstawia każdy mecz według modelu – punkt odniesienia w rankingu.
    ai_player_enabled: bool = True

    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:3001"]

    # Bez ustawionego sekretu każdy restart serwera unieważnia wszystkie sesje.
    jwt_secret: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    jwt_expire_minutes: int = 60 * 24 * 7


@lru_cache
def get_settings() -> Settings:
    return Settings()
