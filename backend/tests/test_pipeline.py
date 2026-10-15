import json

import pytest

from ml.artifact import ModelArtifact
from ml.cli import main
from ml.models import MODEL_REGISTRY
from ml.predict import Fixture, load_fixtures, predict_fixtures
from ml.train import train_model


@pytest.mark.parametrize("model_name", list(MODEL_REGISTRY))
def test_train_save_load_predict(model_name, league_matches, tmp_path):
    artifact = train_model(league_matches, model_name)
    assert artifact.model_name == model_name
    assert artifact.n_matches == len(league_matches)
    assert 0 <= artifact.metrics["accuracy"] <= 1

    loaded = ModelArtifact.load(artifact.save(tmp_path / "model.joblib"))
    predictions, unknown = predict_fixtures(loaded, [Fixture("A", "B"), Fixture("A", "Nowa")])
    assert unknown == ["Nowa"]
    for p in predictions:
        assert p.p_home + p.p_draw + p.p_away == pytest.approx(1)
    assert (predictions[0].goals is not None) == (model_name == "dixon_coles")


def test_load_fixtures(tmp_path):
    path = tmp_path / "fixtures.json"
    path.write_text(json.dumps({"matches": [
        {"home": "A", "away": "B", "kickoff": "2026-10-17T15:00:00+02:00"},
        {"home": "C", "away": "D"},
    ]}), encoding="utf-8")
    fixtures = load_fixtures(path)
    assert fixtures[0].kickoff is not None and fixtures[0].kickoff.utcoffset() is not None
    assert fixtures[1].kickoff is None


def test_cli_train_and_predict(league_matches, tmp_path, capsys):
    source = tmp_path / "matches.xlsx"
    league_matches.drop(columns="Wynik_1X2").to_excel(source, index=False)
    fixtures = tmp_path / "fixtures.json"
    fixtures.write_text(json.dumps({"matches": [{"home": "A", "away": "B"}]}), encoding="utf-8")
    model = tmp_path / "model.joblib"

    main(["train", "--source", str(source), "--model", str(model)])
    main(["predict", "--fixtures", str(fixtures), "--model", str(model)])

    out = capsys.readouterr().out
    assert "Skuteczność modelu" in out
    assert "A vs B" in out
    assert "Over/Under 4.5" in out
