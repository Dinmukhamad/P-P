"""Тесты API на настоящем PostgreSQL.

Запуск: TEST_DATABASE_URL=postgresql://... pytest server
База должна быть пустой учебной: все таблицы API очищаются перед каждым тестом.
"""
import os

import psycopg
import pytest

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL не задан")
ADMIN_CODE = "admin-setup-code-for-tests"
PASSWORD = "correct horse battery"


def state(active_week=1, days=None):
    return {"version": 1, "start": "2026-10-26", "activeWeek": active_week, "theme": "light", "pauses": [],
            "days": days or {}, "reviews": {}, "scores": {}, "gates": {}, "passed": {}}


def auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", URL)
    monkeypatch.setenv("ADMIN_INVITE", ADMIN_CODE)
    from fastapi.testclient import TestClient
    import server.main
    server.main.by_ip.hits.clear()
    server.main.by_email.hits.clear()
    with TestClient(server.main.app) as c:
        with psycopg.connect(URL, autocommit=True) as conn:
            conn.execute("truncate users, sessions, invites, password_resets, user_state, user_history cascade")
            conn.execute("drop table if exists roadmap_state, roadmap_history")
        yield c


def register(client, code, email, name="Ученик", password=PASSWORD):
    return client.post("/api/auth/register", json={"code": code, "email": email, "name": name, "password": password})


@pytest.fixture()
def admin(client):
    res = register(client, ADMIN_CODE, "admin@example.com", "Админ")
    assert res.status_code == 200, res.text
    return res.json()["token"]


def invite(client, admin_token, note=""):
    res = client.post("/api/admin/invites", json={"note": note}, headers=auth(admin_token))
    assert res.status_code == 200, res.text
    return res.json()["code"]


@pytest.fixture()
def student(client, admin):
    res = register(client, invite(client, admin), "student@example.com", "Ученик")
    assert res.status_code == 200, res.text
    return res.json()["token"]


# ---------- аккаунты ----------

def test_records_need_an_account(client, student):
    assert client.get("/api/state").status_code == 401
    # прежние версии сайта присылают старый ключ синхронизации: записи им больше не отдаются
    assert client.get("/api/state", headers=auth("old-key")).status_code == 401
    assert client.put("/api/state", json={"state": state(), "base_revision": 0}).status_code == 401
    assert client.get("/api/history").status_code == 401
    assert client.get("/api/state", headers=auth(student)).status_code == 200
    assert client.get("/health").json() == {"ok": True}
    assert client.head("/health").status_code == 200
    assert client.head("/").status_code == 200


def test_first_admin_takes_the_records_kept_before_accounts(client):
    with psycopg.connect(URL, autocommit=True) as conn:
        conn.execute("create table roadmap_state (id smallint primary key, data jsonb not null, revision integer not null,"
                     " client_saved_at timestamptz, updated_at timestamptz not null default now())")
        conn.execute("create table roadmap_history (revision integer primary key, data jsonb not null,"
                     " client_saved_at timestamptz, saved_at timestamptz not null default now())")
        conn.execute("insert into roadmap_state (id, data, revision) values (1, %s, 7)",
                     (psycopg.types.json.Jsonb(state(4)),))
        for rev in (6, 7):
            conn.execute("insert into roadmap_history (revision, data) values (%s, %s)",
                         (rev, psycopg.types.json.Jsonb(state(rev - 3))))
    assert client.get(f"/api/invites/{ADMIN_CODE}").json() == {"ok": True, "admin": True, "note": ""}
    res = register(client, ADMIN_CODE, "  Admin@Example.com ", "Админ")
    assert res.status_code == 200
    user = res.json()["user"]
    assert user["is_admin"] and user["legacy"] and user["email"] == "admin@example.com"
    token = res.json()["token"]
    current = client.get("/api/state", headers=auth(token)).json()
    assert current["revision"] == 7 and current["state"]["activeWeek"] == 4
    assert [h["revision"] for h in client.get("/api/history", headers=auth(token)).json()] == [7, 6]
    # the setup code works only while there is no administrator
    assert client.get(f"/api/invites/{ADMIN_CODE}").status_code == 404
    again = register(client, ADMIN_CODE, "other@example.com")
    assert again.status_code == 400 and "Приглашение" in again.json()["detail"]


def test_without_admin_invite_setting_nobody_becomes_admin(client, monkeypatch):
    monkeypatch.delenv("ADMIN_INVITE")
    assert register(client, ADMIN_CODE, "admin@example.com").status_code == 400
    monkeypatch.setenv("ADMIN_INVITE", "")
    assert register(client, "", "admin@example.com").status_code == 400


def test_invite_registers_one_student(client, admin):
    code = invite(client, admin, "Для Айжан")
    assert client.get(f"/api/invites/{code}").json() == {"ok": True, "admin": False, "note": "Для Айжан"}
    res = register(client, code, "aizhan@example.com", "  Айжан   К. ")
    assert res.status_code == 200
    user = res.json()["user"]
    assert user["name"] == "Айжан К." and not user["is_admin"] and not user["legacy"]
    assert client.get("/api/me", headers=auth(res.json()["token"])).json()["email"] == "aizhan@example.com"
    # one invite — one account
    assert register(client, code, "second@example.com").status_code == 400
    assert client.get(f"/api/invites/{code}").status_code == 404
    listed = client.get("/api/admin/invites", headers=auth(admin)).json()
    assert listed[0]["status"] == "used" and listed[0]["used_by"]["email"] == "aizhan@example.com"
    assert "code" not in listed[0]


def test_expired_and_revoked_invites_do_not_work(client, admin):
    import server.main
    expired, revoked = invite(client, admin), invite(client, admin)
    with psycopg.connect(URL, autocommit=True) as conn:
        conn.execute("update invites set expires_at = now() - interval '1 minute' where code_hash = %s",
                     (server.main.code_hash(expired),))
    assert register(client, expired, "a@example.com").status_code == 400
    listed = {i["status"] for i in client.get("/api/admin/invites", headers=auth(admin)).json()}
    assert listed == {"expired", "active"}
    active_id = [i["id"] for i in client.get("/api/admin/invites", headers=auth(admin)).json() if i["status"] == "active"][0]
    assert client.delete(f"/api/admin/invites/{active_id}", headers=auth(admin)).status_code == 200
    assert register(client, revoked, "b@example.com").status_code == 400


def test_registration_checks_email_name_and_password(client, admin):
    code = invite(client, admin)
    assert register(client, code, "not-an-email").status_code == 400
    assert register(client, code, "x@example.com", name="   ").status_code == 400
    assert register(client, code, "x@example.com", password="short").status_code == 400
    # the invite is not spent by a failed attempt
    assert register(client, code, "x@example.com").status_code == 200
    taken = register(client, invite(client, admin), "X@example.com")
    assert taken.status_code == 409


def test_password_is_stored_only_as_a_hash(client, admin):
    with psycopg.connect(URL) as conn:
        stored = conn.execute("select password_hash from users").fetchone()[0]
        tokens = conn.execute("select token_hash from sessions").fetchall()
    assert PASSWORD not in stored and stored.startswith("scrypt$")
    assert all(admin not in t[0] for t in tokens)


def test_login_and_logout(client, student):
    bad = client.post("/api/auth/login", json={"email": "student@example.com", "password": "wrong password"})
    assert bad.status_code == 400 and bad.json()["detail"] == "Неверный email или пароль."
    unknown = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": PASSWORD})
    assert unknown.status_code == 400 and unknown.json()["detail"] == bad.json()["detail"]
    res = client.post("/api/auth/login", json={"email": " Student@Example.com", "password": PASSWORD})
    assert res.status_code == 200
    token = res.json()["token"]
    assert client.post("/api/auth/logout", headers=auth(token)).status_code == 200
    assert client.get("/api/me", headers=auth(token)).status_code == 401
    # the other device stays signed in
    assert client.get("/api/me", headers=auth(student)).status_code == 200


def test_too_many_wrong_passwords_are_slowed_down(client, student):
    for _ in range(10):
        client.post("/api/auth/login", json={"email": "student@example.com", "password": "wrong password"})
    res = client.post("/api/auth/login", json={"email": "student@example.com", "password": PASSWORD})
    assert res.status_code == 429
    # another student in the same network still signs in
    other = client.post("/api/auth/login", json={"email": "admin@example.com", "password": PASSWORD})
    assert other.status_code == 200


def test_many_bad_invite_codes_from_one_address_are_slowed_down(client):
    for n in range(40):
        client.get(f"/api/invites/wrong-{n}")
    assert client.get("/api/invites/wrong-x").status_code == 429


def test_change_password_signs_out_other_devices(client, student):
    other = client.post("/api/auth/login", json={"email": "student@example.com", "password": PASSWORD}).json()["token"]
    wrong = client.post("/api/me/password", json={"current": "nope", "new": "a new password"}, headers=auth(student))
    assert wrong.status_code == 400
    ok = client.post("/api/me/password", json={"current": PASSWORD, "new": "a new password"}, headers=auth(student))
    assert ok.status_code == 200
    assert client.get("/api/me", headers=auth(student)).status_code == 200
    assert client.get("/api/me", headers=auth(other)).status_code == 401
    assert client.post("/api/auth/login", json={"email": "student@example.com", "password": "a new password"}).status_code == 200


def test_rename(client, student):
    res = client.patch("/api/me", json={"name": "Новое имя"}, headers=auth(student))
    assert res.status_code == 200 and res.json()["name"] == "Новое имя"


def test_admin_resets_a_forgotten_password(client, admin, student):
    sid = [u for u in client.get("/api/admin/users", headers=auth(admin)).json() if not u["is_admin"]][0]["id"]
    code = client.post(f"/api/admin/users/{sid}/reset", headers=auth(admin)).json()["code"]
    assert client.get(f"/api/reset/{code}").json() == {"ok": True, "name": "Ученик", "email": "student@example.com"}
    assert client.post("/api/auth/reset", json={"code": code, "password": "short"}).status_code == 400
    res = client.post("/api/auth/reset", json={"code": code, "password": "brand new password"})
    assert res.status_code == 200 and res.json()["user"]["email"] == "student@example.com"
    # every old session ends; the new password works; the link works once
    assert client.get("/api/me", headers=auth(student)).status_code == 401
    assert client.get("/api/me", headers=auth(res.json()["token"])).status_code == 200
    assert client.post("/api/auth/reset", json={"code": code, "password": "another password"}).status_code == 400
    assert client.post("/api/auth/login", json={"email": "student@example.com", "password": "brand new password"}).status_code == 200


def test_admin_disables_and_enables_a_student(client, admin, student):
    users = client.get("/api/admin/users", headers=auth(admin)).json()
    assert [u["email"] for u in users] == ["admin@example.com", "student@example.com"]
    sid, aid = users[1]["id"], users[0]["id"]
    assert client.patch(f"/api/admin/users/{aid}", json={"is_active": False}, headers=auth(admin)).status_code == 400
    assert client.patch(f"/api/admin/users/{sid}", json={"is_active": False}, headers=auth(admin)).status_code == 200
    assert client.get("/api/state", headers=auth(student)).status_code == 401
    off = client.post("/api/auth/login", json={"email": "student@example.com", "password": PASSWORD})
    assert off.status_code == 403
    assert client.patch(f"/api/admin/users/{sid}", json={"is_active": True}, headers=auth(admin)).status_code == 200
    assert client.post("/api/auth/login", json={"email": "student@example.com", "password": PASSWORD}).status_code == 200


def test_students_cannot_use_admin_endpoints(client, student):
    assert client.post("/api/admin/invites", json={}, headers=auth(student)).status_code == 403
    assert client.get("/api/admin/users", headers=auth(student)).status_code == 403
    assert client.get("/api/admin/users").status_code == 401


# ---------- записи ----------

def test_each_student_has_own_records(client, admin, student):
    client.put("/api/state", json={"state": state(5), "base_revision": 0}, headers=auth(student))
    assert client.get("/api/state", headers=auth(admin)).json()["revision"] == 0
    client.put("/api/state", json={"state": state(2), "base_revision": 0}, headers=auth(admin))
    assert client.get("/api/state", headers=auth(student)).json()["state"]["activeWeek"] == 5
    assert client.get("/api/state", headers=auth(admin)).json()["state"]["activeWeek"] == 2
    assert [h["revision"] for h in client.get("/api/history", headers=auth(student)).json()] == [1]
    # someone else's version of history is not reachable by its number
    client.put("/api/state", json={"state": state(6), "base_revision": 1}, headers=auth(student))
    assert client.get("/api/history/2", headers=auth(admin)).status_code == 404


def test_empty_records_return_revision_zero(client, student):
    body = client.get("/api/state", headers=auth(student)).json()
    assert body == {"state": None, "revision": 0, "saved_at": None, "updated_at": None}


def test_save_and_read_back(client, student):
    saved = client.put("/api/state", json={"state": state(3), "base_revision": 0, "saved_at": "2026-10-27T10:00:00Z"},
                       headers=auth(student))
    assert saved.status_code == 200 and saved.json()["revision"] == 1
    body = client.get("/api/state", headers=auth(student)).json()
    assert body["revision"] == 1 and body["state"]["activeWeek"] == 3
    assert body["saved_at"].startswith("2026-10-27T10:00:00")


def test_stale_revision_is_a_conflict_with_the_current_version(client, student):
    h = auth(student)
    client.put("/api/state", json={"state": state(2), "base_revision": 0}, headers=h)
    client.put("/api/state", json={"state": state(3), "base_revision": 1}, headers=h)
    stale = client.put("/api/state", json={"state": state(9), "base_revision": 1}, headers=h)
    assert stale.status_code == 409
    detail = stale.json()["detail"]
    assert detail["revision"] == 2 and detail["state"]["activeWeek"] == 3
    assert client.get("/api/state", headers=h).json()["state"]["activeWeek"] == 3


def test_rejects_malformed_state(client, student):
    bad = state()
    del bad["days"]
    bad["version"] = 2
    res = client.put("/api/state", json={"state": bad, "base_revision": 0}, headers=auth(student))
    assert res.status_code == 422
    assert "version" in res.json()["detail"] and "days" in res.json()["detail"]


def test_rejects_notes_that_are_not_an_object(client, student):
    bad = state()
    bad["notes"] = ["x"]
    res = client.put("/api/state", json={"state": bad, "base_revision": 0}, headers=auth(student))
    assert res.status_code == 422 and "notes" in res.json()["detail"]


def test_history_keeps_every_saved_version(client, student):
    h = auth(student)
    for rev in range(3):
        client.put("/api/state", json={"state": state(rev + 1, {f"w1d{rev + 1}": {}}), "base_revision": rev}, headers=h)
    history = client.get("/api/history", headers=h).json()
    assert [x["revision"] for x in history] == [3, 2, 1]
    assert [x["days"] for x in history] == [1, 1, 1]
    assert client.get("/api/history/1", headers=h).json()["state"]["activeWeek"] == 1
    assert client.get("/api/history/99", headers=h).status_code == 404


def test_notes_only_saves_update_the_newest_version(client, student):
    h = auth(student)
    base = state(1, {"w1d1": {}})
    base["notes"] = {"recall": {}, "steps": {}, "code": {}, "journal": {}}
    client.put("/api/state", json={"state": base, "base_revision": 0}, headers=h)
    for rev in range(1, 4):
        base["notes"]["code"]["w1d1t01"] = "print(%d)" % rev
        saved = client.put("/api/state", json={"state": base, "base_revision": rev}, headers=h)
        assert saved.status_code == 200 and saved.json()["revision"] == rev + 1
    assert [x["revision"] for x in client.get("/api/history", headers=h).json()] == [4]
    assert client.get("/api/history/4", headers=h).json()["state"]["notes"]["code"]["w1d1t01"] == "print(3)"
    base["days"]["w1d2"] = {}
    base["notes"]["code"]["w1d1t01"] = "print(4)"
    client.put("/api/state", json={"state": base, "base_revision": 4}, headers=h)
    assert [x["revision"] for x in client.get("/api/history", headers=h).json()] == [5, 4]
    assert client.get("/api/history/4", headers=h).json()["state"]["notes"]["code"]["w1d1t01"] == "print(3)"


def test_a_save_without_notes_keeps_the_stored_notes(client, student):
    h = auth(student)
    with_notes = state(1, {"w1d1": {}})
    with_notes["notes"] = {"recall": {"w1d1": "ответ"}, "steps": {}, "code": {"w1d1t01": "x = 1"}, "journal": {}}
    client.put("/api/state", json={"state": with_notes, "base_revision": 0}, headers=h)
    saved = client.put("/api/state", json={"state": state(1, {"w1d1": {}, "w1d2": {}}), "base_revision": 1}, headers=h)
    assert saved.status_code == 200
    current = client.get("/api/state", headers=h).json()["state"]
    assert set(current["days"]) == {"w1d1", "w1d2"} and current["notes"] == with_notes["notes"]


def test_history_keeps_the_last_versions_by_count(client, student, monkeypatch):
    import server.main
    monkeypatch.setattr(server.main, "HISTORY_KEEP", 3)
    h = auth(student)
    for rev in range(5):
        client.put("/api/state", json={"state": state(rev + 1), "base_revision": rev}, headers=h)
    assert [x["revision"] for x in client.get("/api/history", headers=h).json()] == [5, 4, 3]


def test_history_keeps_the_last_version_of_each_day(client, student, monkeypatch):
    import server.main
    h = auth(student)
    for rev in range(3):
        client.put("/api/state", json={"state": state(rev + 1), "base_revision": rev}, headers=h)
    with psycopg.connect(URL, autocommit=True) as conn:
        for rev, days_ago in ((1, 3), (2, 2), (3, 1)):
            conn.execute("update user_history set saved_at = now() - make_interval(days => %s) where revision = %s",
                         (days_ago, rev))
    monkeypatch.setattr(server.main, "HISTORY_KEEP", 2)
    for rev in range(3, 8):
        client.put("/api/state", json={"state": state(rev + 1), "base_revision": rev}, headers=h)
    assert [x["revision"] for x in client.get("/api/history?limit=2", headers=h).json()] == [8, 7, 3, 2, 1]
    assert [x["revision"] for x in client.get("/api/history?limit=1&daily=2", headers=h).json()] == [8, 3]


# ---------- служебное ----------

def test_cors_allows_the_site_to_call_the_api(client):
    for method in ("PUT", "POST", "PATCH", "DELETE"):
        res = client.options("/api/state", headers={"Origin": "https://python-backend-quest-zycn.onrender.com",
                                                     "Access-Control-Request-Method": method,
                                                     "Access-Control-Request-Headers": "authorization,content-type"})
        assert res.status_code == 200, method
        assert res.headers["access-control-allow-origin"] == "*"


def test_too_large_body_is_rejected(client, student):
    huge = state(days={"w1d1": {"outcome": "x" * (3 * 1024 * 1024)}})
    res = client.put("/api/state", json={"state": huge, "base_revision": 0}, headers=auth(student))
    assert res.status_code == 413


def test_without_database_the_api_explains_what_is_missing(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    from fastapi.testclient import TestClient
    from server.main import app
    with TestClient(app) as c:
        res = c.post("/api/auth/login", json={"email": "a@example.com", "password": PASSWORD})
        assert res.status_code == 503 and "DATABASE_URL" in res.json()["detail"]
        assert c.get("/health").status_code == 503
