"""Interfejs wiersza poleceń silnika.

    python -m ml evaluate [--source URL|PLIK] [--min-train N] [--step N] [--out-dir DIR]
    python -m ml train    [--source URL|PLIK] [--model-type NAZWA] [--model PLIK] [--plot PNG]
    python -m ml predict  --fixtures JSON [--model PLIK]
    python -m ml run      --fixtures JSON [--source URL|PLIK] [--model-type NAZWA] [--plot PNG]
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from ml.artifact import ModelArtifact
from ml.config import DATA_SOURCE, DEFAULT_MODEL_NAME, DEFAULT_MODEL_PATH, REPORTS_DIR
from ml.data_loader import load_matches
from ml.evaluation import DEFAULT_MIN_TRAIN, DEFAULT_STEP, compare_models
from ml.models import CANDIDATE_MODELS, MODEL_REGISTRY
from ml.plots import plot_calibration, plot_feature_importance, plot_model_comparison
from ml.predict import MatchPrediction, load_fixtures, predict_fixtures
from ml.train import train_model


def _fmt_odds(value: float | None) -> str:
    return f"{value:.2f}" if value is not None else "-"


def _print_prediction(p: MatchPrediction) -> None:
    odds = p.odds
    print(f"{p.fixture.home} vs {p.fixture.away}")
    print(
        f"Szanse procentowe : 1 ({p.p_home * 100:.0f}%) | "
        f"X ({p.p_draw * 100:.0f}%) | 2 ({p.p_away * 100:.0f}%)"
    )
    print(
        f"Sprawiedliwe kursy: 1 ({_fmt_odds(odds.home)}) | "
        f"X ({_fmt_odds(odds.draw)}) | 2 ({_fmt_odds(odds.away)})"
    )
    if p.goals is not None:
        g = p.goals
        print(
            f"Oczekiwane bramki : {g.home_xg:.2f} - {g.away_xg:.2f} (suma {g.total_xg:.2f})"
        )
        for ou in g.over_under:
            print(
                f"Over/Under {ou.line:<4}   : "
                f"Over {ou.p_over * 100:.0f}% ({_fmt_odds(ou.odds_over)}) | "
                f"Under {ou.p_under * 100:.0f}% ({_fmt_odds(ou.odds_under)})"
            )
    print("-" * 50)


def _load(source: str) -> pd.DataFrame:
    try:
        return load_matches(source)
    except Exception as e:
        sys.exit(f"Błąd połączenia z bazą: {e}")


def _train(source: str, model_name: str, plot: Path | None, show: bool = False) -> ModelArtifact:
    matches = _load(source)
    artifact = train_model(matches, model_name)
    m = artifact.metrics
    print(f"--- MODEL: {model_name} ---")
    print(f"Mecze: {artifact.n_matches} (test: {m['n_test']})")
    if "rps" in m:
        print(
            f"RPS: {m['rps']:.4f} | Log loss: {m['log_loss']:.4f} | "
            f"Skuteczność: {m['accuracy'] * 100:.2f}%"
        )
    print()

    if plot is not None:
        if plot_feature_importance(artifact, plot, show=show):
            print(f"Wykres ważności cech zapisano: {plot}\n")
        else:
            print(f"Model {model_name} nie udostępnia ważności cech, wykres pominięto.\n")
    return artifact


def _predict(artifact: ModelArtifact, fixtures_path: Path) -> None:
    predictions, unknown = predict_fixtures(artifact, load_fixtures(fixtures_path))
    print(f"--- TYPY AI ({artifact.model_name}) I SPRAWIEDLIWE KURSY ---")
    m = artifact.metrics
    if "accuracy" in m:
        print(
            f"Skuteczność modelu: {m['accuracy'] * 100:.2f}% trafionych typów 1X2 "
            f"(test na ostatnich {m['n_test']} meczach, "
            f"trening {artifact.trained_at:%Y-%m-%d %H:%M} UTC)\n"
        )
    for prediction in predictions:
        _print_prediction(prediction)
    if unknown:
        print(f"Drużyny bez historii (przyjęto średnią ligi): {', '.join(unknown)}")


def _evaluate(source: str, min_train: int, step: int, out_dir: Path) -> None:
    matches = _load(source)
    print(
        f"Walidacja krocząca: {len(matches)} meczów, start od meczu {min_train}, "
        f"krok {step} (modeli: {len(CANDIDATE_MODELS)})...\n"
    )
    table, results = compare_models(matches, CANDIDATE_MODELS, min_train=min_train, step=step)

    pd.set_option("display.width", 120)
    print(table.to_string(index=False, float_format=lambda v: f"{v:.4f}"))

    out_dir.mkdir(parents=True, exist_ok=True)
    table.to_csv(out_dir / "model_comparison.csv", index=False)
    (out_dir / "model_comparison.md").write_text(
        table.to_markdown(index=False, floatfmt=".4f"), encoding="utf-8"
    )
    for label, result in results.items():
        result.predictions.to_csv(out_dir / f"predictions_{label}.csv", index=False)

    plot_model_comparison(table, out_dir / "model_comparison.png")
    best = table.iloc[0]["model"]
    plot_calibration(
        results[best].proba, results[best].actual, best, out_dir / f"calibration_{best}.png"
    )
    print(f"\nNajlepszy model wg RPS: {best}")
    print(f"Raporty zapisano w: {out_dir}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m ml")
    sub = parser.add_subparsers(dest="command", required=True)

    eval_p = sub.add_parser("evaluate", help="porównuje modele w walidacji kroczącej")
    eval_p.add_argument("--source", default=DATA_SOURCE)
    eval_p.add_argument("--min-train", type=int, default=DEFAULT_MIN_TRAIN)
    eval_p.add_argument("--step", type=int, default=DEFAULT_STEP)
    eval_p.add_argument("--out-dir", type=Path, default=REPORTS_DIR)

    train_p = sub.add_parser("train", help="trenuje model i zapisuje artefakt")
    train_p.add_argument("--source", default=DATA_SOURCE)
    train_p.add_argument("--model-type", choices=MODEL_REGISTRY, default=DEFAULT_MODEL_NAME)
    train_p.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    train_p.add_argument("--plot", type=Path)

    predict_p = sub.add_parser("predict", help="predykcja z zapisanego artefaktu")
    predict_p.add_argument("--fixtures", type=Path, required=True)
    predict_p.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)

    run_p = sub.add_parser("run", help="trening + predykcja bez zapisu modelu")
    run_p.add_argument("--fixtures", type=Path, required=True)
    run_p.add_argument("--source", default=DATA_SOURCE)
    run_p.add_argument("--model-type", choices=MODEL_REGISTRY, default=DEFAULT_MODEL_NAME)
    run_p.add_argument("--plot", type=Path)
    run_p.add_argument("--show", action="store_true", help="wyświetl wykres na ekranie")

    args = parser.parse_args(argv)

    if args.command == "evaluate":
        _evaluate(args.source, args.min_train, args.step, args.out_dir)
    elif args.command == "train":
        artifact = _train(args.source, args.model_type, args.plot)
        print(f"Model zapisano: {artifact.save(args.model)}")
    elif args.command == "predict":
        _predict(ModelArtifact.load(args.model), args.fixtures)
    elif args.command == "run":
        _predict(_train(args.source, args.model_type, args.plot, args.show), args.fixtures)


if __name__ == "__main__":
    main()
