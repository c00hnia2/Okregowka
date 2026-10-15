from pathlib import Path

import pandas as pd

from ml.config import DATA_SOURCE
from ml.outcomes import Outcome

SEASON = "Sezon"
HOME_TEAM = "Gospodarz"
AWAY_TEAM = "Gosc"
HOME_GOALS = "Gole_G"
AWAY_GOALS = "Gole_W"
RESULT = "Wynik_1X2"

REQUIRED_COLUMNS = [SEASON, HOME_TEAM, AWAY_TEAM, HOME_GOALS, AWAY_GOALS]

_HTTP_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


class DataValidationError(ValueError):
    pass


def load_matches(source: str | Path = DATA_SOURCE) -> pd.DataFrame:
    """Wczytuje mecze z URL Google Sheets lub lokalnego pliku .xlsx (kolejność chronologiczna)."""
    source = str(source)
    storage_options = _HTTP_HEADERS if source.startswith(("http://", "https://")) else None
    raw = pd.read_excel(source, storage_options=storage_options)
    return prepare_matches(raw)


def prepare_matches(raw: pd.DataFrame) -> pd.DataFrame:
    """Waliduje surowe dane i dodaje kolumnę z wynikiem 1X2.

    Wiersze bez obu wyników traktowane są jako mecze nierozegrane i pomijane.
    Kolejność wierszy musi odpowiadać chronologii meczów.
    """
    missing = [col for col in REQUIRED_COLUMNS if col not in raw.columns]
    if missing:
        raise DataValidationError(f"Brak wymaganych kolumn: {', '.join(missing)}")

    df = raw[REQUIRED_COLUMNS].copy()

    unplayed = df[HOME_GOALS].isna() & df[AWAY_GOALS].isna()
    df = df[~unplayed]

    incomplete = df.isna().any(axis=1)
    if incomplete.any():
        sheet_rows = (df.index[incomplete] + 2).tolist()
        raise DataValidationError(f"Niekompletne dane w wierszach arkusza: {sheet_rows}")

    for col in (SEASON, HOME_TEAM, AWAY_TEAM):
        df[col] = df[col].astype(str).str.strip()
    for col in (HOME_GOALS, AWAY_GOALS):
        df[col] = df[col].astype(int)

    df = canonicalize_team_names(df)

    df[RESULT] = [
        int(Outcome.from_score(h, a)) for h, a in zip(df[HOME_GOALS], df[AWAY_GOALS], strict=True)
    ]
    return df.reset_index(drop=True)


def team_name_corrections(df: pd.DataFrame) -> dict[str, str]:
    """Mapuje warianty nazwy różniące się wielkością liter na najczęstszą pisownię.

    Literówka w arkuszu (np. „LKS WIsła Wielka”) tworzyłaby inaczej fikcyjną drużynę.
    """
    names = pd.concat([df[HOME_TEAM], df[AWAY_TEAM]])
    counts = names.value_counts()
    canonical: dict[str, str] = {}
    for _key, group in counts.groupby(counts.index.str.casefold()):
        if len(group) > 1:
            best = group.idxmax()
            canonical.update({name: best for name in group.index if name != best})
    return canonical


def canonicalize_team_names(df: pd.DataFrame) -> pd.DataFrame:
    corrections = team_name_corrections(df)
    if corrections:
        df = df.copy()
        df[HOME_TEAM] = df[HOME_TEAM].replace(corrections)
        df[AWAY_TEAM] = df[AWAY_TEAM].replace(corrections)
    return df
