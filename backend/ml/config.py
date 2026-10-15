import os
from pathlib import Path

SHEET_ID = "1I8BLuqMIadKr_BuyyQM4XV0z9DCcIHlFcWsVZhJZBJU"
SHEET_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=xlsx"

DATA_SOURCE = os.environ.get("OKREGOWKA_DATA_SOURCE", SHEET_URL)

BACKEND_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = BACKEND_DIR / "ml" / "artifacts"
DEFAULT_MODEL_PATH = ARTIFACTS_DIR / "model.joblib"
REPORTS_DIR = BACKEND_DIR / "reports"

# Model używany domyślnie w treningu produkcyjnym (wybrany na podstawie `python -m ml evaluate`).
DEFAULT_MODEL_NAME = "dixon_coles"
