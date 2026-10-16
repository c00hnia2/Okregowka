"""Zadania administracyjne uruchamiane z terminala.

    python -m app.jobs sync [--force]
    python -m app.jobs import-fixtures data/fixtures/26-27_kolejka_11.json
"""

import argparse
import json
import sys
from pathlib import Path

from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.jobs.tasks import run_sync_job, to_report_out
from app.schemas.admin import FixtureImportOut
from app.schemas.fixtures import FixtureFileIn
from app.services.fixtures import import_fixtures
from ml.data_loader import load_matches


def _print(model: BaseModel) -> None:
    print(model.model_dump_json(indent=2))


def _import_fixtures(path: Path) -> None:
    if not path.is_file():
        available = (
            sorted(p.name for p in path.parent.glob("*.json")) if path.parent.is_dir() else []
        )
        sys.exit(
            f"Nie znaleziono pliku {path}. "
            f"Dostępne w {path.parent}: {', '.join(available) or 'brak'}"
        )
    try:
        data = FixtureFileIn.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (ValidationError, json.JSONDecodeError) as e:
        sys.exit(f"Niepoprawny plik terminarza {path}:\n{e}")

    with SessionLocal() as db:
        report = import_fixtures(db, data, ai_player_enabled=get_settings().ai_player_enabled)
        db.commit()
    _print(FixtureImportOut.model_validate(report))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.jobs")
    sub = parser.add_subparsers(dest="command", required=True)

    sync_p = sub.add_parser("sync", help="pobiera wyniki z arkusza i w razie zmian trenuje model")
    sync_p.add_argument("--force", action="store_true", help="trenuj nawet bez zmian w danych")

    fixtures_p = sub.add_parser("import-fixtures", help="importuje terminarz z pliku JSON")
    fixtures_p.add_argument("path", type=Path)

    args = parser.parse_args(argv)

    if args.command == "sync":
        with SessionLocal() as db:
            report = run_sync_job(db, get_settings(), load_matches, force=args.force)
        _print(to_report_out(report))
    elif args.command == "import-fixtures":
        _import_fixtures(args.path)


if __name__ == "__main__":
    main()
