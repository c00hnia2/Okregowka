from pathlib import Path

import numpy as np
import pandas as pd

from ml.artifact import ModelArtifact
from ml.metrics import calibration_table


def _save(plt, path: Path, show: bool) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(path, dpi=300)
    if show:
        plt.show()
    plt.close()
    return path


def plot_feature_importance(artifact: ModelArtifact, path: Path, show: bool = False) -> Path | None:
    """Wykres ważności cech; tylko dla modeli, które ją udostępniają (Random Forest)."""
    importances = getattr(artifact.predictor, "feature_importances", None)
    if importances is None:
        return None
    import matplotlib.pyplot as plt

    importances = importances.sort_values()
    plt.figure(figsize=(10, 6))
    plt.barh(importances.index, importances.values, color="#1f77b4", edgecolor="black")
    plt.xlabel("Wpływ na decyzje modelu (Skala 0.0 - 1.0)")
    plt.title("Hierarchia wartości modelu AI (Feature Importance)")
    plt.grid(axis="x", linestyle="--", alpha=0.7)
    return _save(plt, path, show)


def plot_model_comparison(table: pd.DataFrame, path: Path, show: bool = False) -> Path:
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, metric, title in zip(
        axes, ["rps", "log_loss"], ["RPS (niżej = lepiej)", "Log loss (niżej = lepiej)"],
        strict=True,
    ):
        data = table.sort_values(metric, ascending=False)
        colors = ["#2ca02c" if m == table.iloc[0]["model"] else "#1f77b4" for m in data["model"]]
        ax.barh(data["model"], data[metric], color=colors, edgecolor="black")
        ax.set_title(title)
        ax.grid(axis="x", linestyle="--", alpha=0.7)
        lo, hi = data[metric].min(), data[metric].max()
        ax.set_xlim(lo - (hi - lo) * 0.5, hi + (hi - lo) * 0.15)
    fig.suptitle("Porównanie modeli w walidacji kroczącej")
    return _save(plt, path, show)


def plot_calibration(
    proba: np.ndarray, actual: np.ndarray, model_name: str, path: Path, show: bool = False
) -> Path:
    """Diagram wiarygodności: przewidywane prawdopodobieństwo vs obserwowana częstość."""
    import matplotlib.pyplot as plt

    table = calibration_table(proba, actual)
    plt.figure(figsize=(6, 6))
    plt.plot([0, 1], [0, 1], "--", color="gray", label="Idealna kalibracja")
    plt.plot(table["predicted"], table["observed"], "o-", color="#1f77b4", label=model_name)
    for _, row in table.iterrows():
        plt.annotate(int(row["count"]), (row["predicted"], row["observed"]),
                     textcoords="offset points", xytext=(5, -10), fontsize=8)
    plt.xlabel("Przewidywane prawdopodobieństwo")
    plt.ylabel("Obserwowana częstość")
    plt.title("Kalibracja prawdopodobieństw (liczby = liczność koszyka)")
    plt.legend()
    plt.grid(linestyle="--", alpha=0.7)
    return _save(plt, path, show)
