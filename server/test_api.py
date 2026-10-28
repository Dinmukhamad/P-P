"""Тесты API на настоящем PostgreSQL.

Запуск: TEST_DATABASE_URL=postgresql://... pytest server
База должна быть пустой учебной: таблицы roadmap_* очищаются перед каждым тестом.
"""
import os

import psycopg
import pytest

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL не задан")

def state(active_week=1, days=None):
    return {"version": 1, "start": "2026-10-26", "activeWeek": active_week, "theme": "light", "pauses": [],
            "days": days or {}, "reviews": {}, "scores": {}, "gates": {}, "passed": {}}


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", URL)
    from fastapi.testclient import TestClient
    from server.main import app
    with TestClient(app) as c:
        with psycopg.connect(URL, autocommit=True) as conn:
            conn.execute("truncate roadmap_state, roadmap_history")
        yield c


def test_works_without_a_key(client):
    # the site connects by itself; earlier versions of the site still send their key, and it does not matter
    assert client.get("/api/state").status_code == 200
    assert client.get("/api/state", headers={"Authorization": "Bearer old-key"}).status_code == 200
    assert client.put("/api/state", json={"state": state(), "base_revision": 0}).status_code == 200
    assert client.get("/health").json() == {"ok": True}
    assert client.head("/health").status_code == 200
    assert client.head("/").status_code == 200


def test_empty_database_returns_revision_zero(client):
    body = client.get("/api/state").json()
    assert body == {"state": None, "revision": 0, "saved_at": None, "updated_at": None}


def test_save_and_read_back(client):
    saved = client.put("/api/state", json={"state": state(3), "base_revision": 0, "saved_at": "2026-10-27T10:00:00Z"})
    assert saved.status_code == 200 and saved.json()["revision"] == 1
    body = client.get("/api/state").json()
    assert body["revision"] == 1 and body["state"]["activeWeek"] == 3
    assert body["saved_at"].startswith("2026-10-27T10:00:00")


def test_stale_revision_is_a_conflict_with_the_current_version(client):
    client.put("/api/state", json={"state": state(2), "base_revision": 0})
    client.put("/api/state", json={"state": state(3), "base_revision": 1})
    stale = client.put("/api/state", json={"state": state(9), "base_revision": 1})
    assert stale.status_code == 409
    detail = stale.json()["detail"]
    assert detail["revision"] == 2 and detail["state"]["activeWeek"] == 3
    assert client.get("/api/state").json()["state"]["activeWeek"] == 3


def test_rejects_malformed_state(client):
    bad = state()
    del bad["days"]
    bad["version"] = 2
    res = client.put("/api/state", json={"state": bad, "base_revision": 0})
    assert res.status_code == 422
    assert "version" in res.json()["detail"] and "days" in res.json()["detail"]


def test_history_keeps_every_saved_version(client):
    for rev in range(3):
        client.put("/api/state", json={"state": state(rev + 1, {f"w1d{rev + 1}": {}}), "base_revision": rev})
    history = client.get("/api/history").json()
    assert [h["revision"] for h in history] == [3, 2, 1]
    assert [h["days"] for h in history] == [1, 1, 1]
    old = client.get("/api/history/1").json()
    assert old["state"]["activeWeek"] == 1
    assert client.get("/api/history/99").status_code == 404


def test_cors_allows_the_site_to_call_the_api(client):
    res = client.options("/api/state", headers={"Origin": "https://python-backend-quest-zycn.onrender.com",
                                                 "Access-Control-Request-Method": "PUT",
                                                 "Access-Control-Request-Headers": "authorization,content-type"})
    assert res.status_code == 200
    assert res.headers["access-control-allow-origin"] == "*"


def test_too_large_body_is_rejected(client):
    huge = state(days={"w1d1": {"outcome": "x" * (3 * 1024 * 1024)}})
    res = client.put("/api/state", json={"state": huge, "base_revision": 0})
    assert res.status_code == 413


def test_without_database_the_api_explains_what_is_missing(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    from fastapi.testclient import TestClient
    from server.main import app
    with TestClient(app) as c:
        res = c.get("/api/state")
        assert res.status_code == 503 and "DATABASE_URL" in res.json()["detail"]
        assert c.get("/health").status_code == 503


def test_notes_only_saves_update_the_newest_version(client):
    base = state(1, {"w1d1": {}})
    base["notes"] = {"recall": {}, "steps": {}, "code": {}, "journal": {}}
    client.put("/api/state", json={"state": base, "base_revision": 0})
    for rev in range(1, 4):
        base["notes"]["code"]["w1d1t01"] = "print(%d)" % rev
        saved = client.put("/api/state", json={"state": base, "base_revision": rev})
        assert saved.status_code == 200 and saved.json()["revision"] == rev + 1
    # one version, renumbered to the current revision and holding the latest notes
    assert [h["revision"] for h in client.get("/api/history").json()] == [4]
    newest = client.get("/api/history/4").json()
    assert newest["state"]["notes"]["code"]["w1d1t01"] == "print(3)"
    current = client.get("/api/state").json()
    assert current["revision"] == 4 and current["state"]["notes"]["code"]["w1d1t01"] == "print(3)"
    base["days"]["w1d2"] = {}
    base["notes"]["code"]["w1d1t01"] = "print(4)"
    client.put("/api/state", json={"state": base, "base_revision": 4})
    assert [h["revision"] for h in client.get("/api/history").json()] == [5, 4]
    # the earlier version keeps the notes it had when it was replaced
    assert client.get("/api/history/4").json()["state"]["notes"]["code"]["w1d1t01"] == "print(3)"


def test_a_save_without_notes_keeps_the_stored_notes(client):
    # an earlier version of the site does not know about notes and sends the records without them
    with_notes = state(1, {"w1d1": {}})
    with_notes["notes"] = {"recall": {"w1d1": "ответ"}, "steps": {}, "code": {"w1d1t01": "x = 1"}, "journal": {}}
    client.put("/api/state", json={"state": with_notes, "base_revision": 0})
    saved = client.put("/api/state", json={"state": state(1, {"w1d1": {}, "w1d2": {}}), "base_revision": 1})
    assert saved.status_code == 200
    current = client.get("/api/state").json()["state"]
    assert set(current["days"]) == {"w1d1", "w1d2"}
    assert current["notes"] == with_notes["notes"]
    assert client.get("/api/history/2").json()["state"]["notes"] == with_notes["notes"]


def test_history_keeps_the_last_versions_by_count(client, monkeypatch):
    import server.main
    monkeypatch.setattr(server.main, "HISTORY_KEEP", 3)
    for rev in range(5):
        client.put("/api/state", json={"state": state(rev + 1), "base_revision": rev})
    assert [h["revision"] for h in client.get("/api/history").json()] == [5, 4, 3]


def test_history_keeps_the_last_version_of_each_day(client, monkeypatch):
    import server.main
    for rev in range(3):
        client.put("/api/state", json={"state": state(rev + 1), "base_revision": rev})
    # versions 1-3 were saved three, two and one day ago
    with psycopg.connect(URL, autocommit=True) as conn:
        for rev, days_ago in ((1, 3), (2, 2), (3, 1)):
            conn.execute("update roadmap_history set saved_at = now() - make_interval(days => %s) where revision = %s",
                         (days_ago, rev))
    # a stream of saves today pushes out older versions by count, but not the last version of each day
    monkeypatch.setattr(server.main, "HISTORY_KEEP", 2)
    for rev in range(3, 8):
        client.put("/api/state", json={"state": state(rev + 1), "base_revision": rev})
    # the list shows the newest versions and, before them, the last version of each day
    assert [h["revision"] for h in client.get("/api/history?limit=2").json()] == [8, 7, 3, 2, 1]
    assert [h["revision"] for h in client.get("/api/history?limit=1&daily=2").json()] == [8, 3]


def test_rejects_notes_that_are_not_an_object(client):
    bad = state()
    bad["notes"] = ["x"]
    res = client.put("/api/state", json={"state": bad, "base_revision": 0})
    assert res.status_code == 422 and "notes" in res.json()["detail"]
