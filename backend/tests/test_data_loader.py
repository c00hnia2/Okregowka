import pandas as pd
import pytest

from ml.data_loader import (
    AWAY_TEAM,
    HOME_TEAM,
    RESULT,
    DataValidationError,
    prepare_matches,
)
from ml.outcomes import Outcome


def _raw(rows):
    return pd.DataFrame(rows, columns=["Sezon", "Gospodarz", "Gosc", "Gole_G", "Gole_W"])


def test_result_column():
    df = prepare_matches(_raw([("25/26", "A", "B", 2, 1), ("25/26", "B", "A", 1, 1),
                               ("25/26", "A", "C", 0, 3)]))
    assert df[RESULT].tolist() == [Outcome.HOME_WIN, Outcome.DRAW, Outcome.AWAY_WIN]


def test_unplayed_rows_are_dropped():
    df = prepare_matches(_raw([("25/26", "A", "B", 2, 1), ("25/26", "B", "A", None, None)]))
    assert len(df) == 1


def test_incomplete_row_reports_sheet_row():
    with pytest.raises(DataValidationError, match=r"\[3\]"):
        prepare_matches(_raw([("25/26", "A", "B", 2, 1), ("25/26", "B", "A", 1, None)]))


def test_missing_columns():
    with pytest.raises(DataValidationError, match="Gole_W"):
        prepare_matches(pd.DataFrame({"Sezon": ["25/26"], "Gospodarz": ["A"], "Gosc": ["B"],
                                      "Gole_G": [1]}))


def test_names_are_stripped_and_case_canonicalized():
    df = prepare_matches(_raw([
        ("25/26", " LKS Wisła Wielka ", "B", 1, 0),
        ("25/26", "B", "LKS Wisła Wielka", 1, 0),
        ("25/26", "LKS WIsła Wielka", "C", 1, 0),
    ]))
    teams = set(df[HOME_TEAM]) | set(df[AWAY_TEAM])
    assert teams == {"LKS Wisła Wielka", "B", "C"}
