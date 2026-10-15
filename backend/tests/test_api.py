from tests.conftest import ADMIN_HEADERS

FIXTURES = {
    "season": "26/27",
    "round": 1,
    "matches": [
        {"home": "A", "away": "B", "kickoff": "2026-10-18T15:00:00+02:00"},
        {"home": "C", "away": "D", "kickoff": "2026-10-17T15:00:00+02:00"},
    ],
}


def _setup(client) -> dict:
    response = client.post("/api/admin/fixtures", json=FIXTURES, headers=ADMIN_HEADERS)
    assert response.status_code == 200
    response = client.post("/api/admin/sync", headers=ADMIN_HEADERS)
    assert response.status_code == 200
    return response.json()


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_openapi(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert {"/api/matches", "/api/model", "/api/admin/sync"} <= set(paths)


def test_admin_requires_token(client):
    assert client.post("/api/admin/sync").status_code == 401
    assert client.post("/api/admin/sync", headers={"X-Admin-Token": "zly"}).status_code == 401


def test_admin_disabled_without_token(client, settings):
    settings.admin_token = None
    assert client.post("/api/admin/sync", headers=ADMIN_HEADERS).status_code == 503


def test_model_404_before_training(client):
    assert client.get("/api/model").status_code == 404


def test_sync_report(client):
    report = _setup(client)
    assert report["retrained"] is True
    assert report["predictions_created"] == 2
    assert report["matches_created"] == 36


def test_model_endpoint(client):
    report = _setup(client)
    model = client.get("/api/model").json()
    assert model["version"] == report["model_version"]
    assert model["model_name"] == "dixon_coles"
    assert 0 <= model["metrics"]["accuracy"] <= 1


def test_scheduled_matches_have_odds_and_goal_lines(client):
    _setup(client)
    matches = client.get("/api/matches", params={"status": "scheduled"}).json()
    assert [m["home_team"]["name"] for m in matches] == ["C", "A"]
    p = matches[0]["prediction"]
    assert abs(p["p_home"] + p["p_draw"] + p["p_away"] - 1) < 1e-9
    assert p["odds"]["home"] == 1 / p["p_home"]
    assert p["total_xg"] == p["home_xg"] + p["away_xg"]
    assert [gl["line"] for gl in p["goal_lines"]] == [3.5, 4.5, 5.5]
    gl = p["goal_lines"][0]
    assert abs(gl["p_over"] + gl["p_under"] - 1) < 1e-9


def test_kickoff_returned_in_utc(client):
    _setup(client)
    match = client.get("/api/matches", params={"status": "scheduled"}).json()[0]
    assert match["kickoff_at"] in ("2026-10-17T13:00:00Z", "2026-10-17T13:00:00+00:00")


def test_filters(client):
    _setup(client)
    assert len(client.get("/api/matches", params={"season": "25/26"}).json()) == 12
    assert len(client.get("/api/matches", params={"status": "finished", "limit": 5}).json()) == 5
    teams = {t["name"]: t["id"] for t in client.get("/api/teams").json()}
    by_team = client.get("/api/matches", params={"team_id": teams["A"]}).json()
    assert all("A" in (m["home_team"]["name"], m["away_team"]["name"]) for m in by_team)
    assert client.get("/api/matches", params={"round": 0}).status_code == 422


def test_match_detail_and_404(client):
    _setup(client)
    match = client.get("/api/matches").json()[0]
    assert client.get(f"/api/matches/{match['id']}").json()["id"] == match["id"]
    assert client.get("/api/matches/999999").status_code == 404


def test_seasons(client):
    _setup(client)
    assert client.get("/api/seasons").json() == ["26/27", "25/26", "24/25", "23/24"]


def test_standings(client, sheet_matches):
    _setup(client)
    table = client.get("/api/seasons/25/26/standings").json()
    assert [row["position"] for row in table] == [1, 2, 3, 4]
    assert all(row["played"] == 6 for row in table)
    assert sum(row["goal_difference"] for row in table) == 0
    keys = [(r["points"], r["goal_difference"], r["goals_for"]) for r in table]
    assert keys == sorted(keys, reverse=True)

    season = sheet_matches[sheet_matches["Sezon"] == "25/26"]
    a_home = season[season["Gospodarz"] == "A"]
    a = next(r for r in table if r["team"]["name"] == "A")
    assert a["goals_for"] >= int(a_home["Gole_G"].sum())


def test_standings_unknown_season(client):
    assert client.get("/api/seasons/99/00/standings").status_code == 404


def test_invalid_fixture_payload(client):
    payload = {"season": "26/27", "matches": [{"home": "A", "away": "a"}]}
    response = client.post("/api/admin/fixtures", json=payload, headers=ADMIN_HEADERS)
    assert response.status_code == 422
    naive = {"season": "26/27", "matches": [{"home": "A", "away": "B",
                                            "kickoff": "2026-10-17T15:00:00"}]}
    assert client.post("/api/admin/fixtures", json=naive, headers=ADMIN_HEADERS).status_code == 422
