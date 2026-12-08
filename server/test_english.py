"""Тесты курса английского без базы и без запросов в Anthropic: модель и база подменяются заглушками.

Запуск: pytest server/test_english.py
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

from server import ai_check, english

MISTAKE = {"said": "I student", "better": "I'm a student", "why": "Нужен глагол to be.", "kind": "to be"}


class FakeMessages:
    def __init__(self):
        self.calls = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        schema = kwargs["output_format"]
        many = [english.Mistake(**MISTAKE)] * 10
        pairs = [english.Pair(en="Nice to meet you.", ru="Приятно познакомиться.")] * 10
        out = {
            english.TalkReply: lambda: english.TalkReply(reply=" Hi! What's your name? ", reply_ru="Привет!", done=False),
            english.Report: lambda: english.Report(summary="Цель выполнена.", mistakes=many, phrases=pairs,
                                                   words=pairs, next_step="Повтори to be."),
            english.Marked: lambda: english.Marked(praise="Понятно.", issues=[
                english.Issue(fragment="I student", kind="to be", hint="Чего не хватает между словами?"),
                english.Issue(fragment="not in the text", kind="другое", hint="выдумано")]),
            english.Finished: lambda: english.Finished(corrected="I'm a student.", natural="I'm a student.",
                                                       mistakes=many, comment="Хорошо."),
            english.BossGrade: lambda: english.BossGrade(
                speaking_task=15, speaking_fluency=-2, speaking_accuracy=7, speaking_phrases=8, writing_task=9,
                writing_accuracy=6, writing_coherence=11, mistakes=many, feedback="Нормально.", next_step="Ещё раз."),
            english.Placement: lambda: english.Placement(level="A2", strengths=["а"] * 5, weaknesses=["б"] * 6,
                                                         mistakes=many, comment="С недели 1."),
        }[schema]()
        usage = SimpleNamespace(input_tokens=100, cache_read_input_tokens=0, cache_creation_input_tokens=0, output_tokens=20)
        return SimpleNamespace(stop_reason="end_turn", parsed_output=out, usage=usage, model=kwargs["model"])


class MemoryStore:
    def __init__(self):
        self.states, self.used = {}, 0

    def load(self, user_id):
        data, rev = self.states.get(user_id, (None, 0))
        return {"state": data, "revision": rev, "updated_at": None}

    def save(self, user_id, data, base_revision):
        _, rev = self.states.get(user_id, (None, 0))
        if base_revision != rev:
            return False, self.load(user_id)
        self.states[user_id] = (data, rev + 1)
        return True, {"revision": rev + 1}

    def reserve(self, limit):
        self.used += 1
        if self.used > limit:
            raise HTTPException(429, "лимит")
        return self.used


@pytest.fixture()
def setup(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    for name in ("AI_EN_DAILY_LIMIT", "AI_EN_MODEL", "AI_MODEL"):
        monkeypatch.delenv(name, raising=False)
    fake = FakeMessages()
    monkeypatch.setattr(ai_check, "client", lambda: SimpleNamespace(messages=fake))

    def require_user(authorization: str | None = Header(default=None)):
        if authorization != "Bearer good":
            raise HTTPException(401, "Нужно войти.")
        return {"id": 1, "login": "tester"}

    store = MemoryStore()
    app = FastAPI()
    app.include_router(english.make_english_router(store, require_user))
    client = TestClient(app)
    client.headers["Authorization"] = "Bearer good"
    return SimpleNamespace(client=client, fake=fake, store=store)


TURNS = [{"who": "ai", "text": "Hi! Are you the new neighbor?"}, {"who": "me", "text": "yes I student"}]
TALK = {"level": "A1", "scenario": "You are Pete.", "goal": "Познакомиться", "history": TURNS}


def test_everything_needs_login(setup):
    c = TestClient(setup.client.app)
    assert c.get("/api/en/state").status_code == 401
    assert c.put("/api/en/state", json={"state": {"version": 1}, "base_revision": 0}).status_code == 401
    for path in ("talk", "report", "write", "boss", "placement"):
        assert c.post(f"/api/en/{path}", json={}).status_code in (401, 422)
    assert c.post("/api/en/talk", json=TALK).status_code == 401
    assert setup.fake.calls == []


def test_state_is_saved_with_revisions_and_conflicts_are_reported(setup):
    c = setup.client
    assert c.get("/api/en/state").json() == {"state": None, "revision": 0, "updated_at": None}
    assert c.put("/api/en/state", json={"state": {"version": 1, "a": 1}, "base_revision": 0}).json() == {"revision": 1}
    stale = c.put("/api/en/state", json={"state": {"version": 1, "a": 2}, "base_revision": 0})
    assert stale.status_code == 409 and stale.json()["detail"]["state"] == {"version": 1, "a": 1}
    assert stale.json()["detail"]["revision"] == 1
    assert c.put("/api/en/state", json={"state": {"version": 2}, "base_revision": 1}).status_code == 422


def test_talk_answers_quickly_and_counts_the_request(setup):
    r = setup.client.post("/api/en/talk", json=TALK)
    assert r.status_code == 200
    assert r.json()["reply"] == "Hi! What's your name?" and r.json()["done"] is False
    call = setup.fake.calls[-1]
    assert call["thinking"] == {"type": "disabled"} and call["output_config"] == {"effort": "low"}
    assert call["model"] == ai_check.MODEL_DEFAULT
    sent = call["messages"][0]["content"]
    assert sent.startswith("<role>talk</role>") and "STUDENT: yes I student" in sent
    assert call["system"][0]["text"] == english.TUTOR
    assert setup.store.used == 1


def test_talk_needs_the_students_turn_last(setup):
    bad = {**TALK, "history": TURNS[:1]}
    assert setup.client.post("/api/en/talk", json=bad).status_code == 422
    assert setup.fake.calls == []


def test_report_keeps_lists_short(setup):
    r = setup.client.post("/api/en/report", json={"level": "A1", "history": TURNS}).json()
    assert len(r["mistakes"]) == 4 and len(r["phrases"]) == 3 and len(r["words"]) == 5
    assert "thinking" not in setup.fake.calls[-1]


def test_writing_marks_only_what_is_in_the_text(setup):
    body = {"stage": "mark", "task": "О себе", "text": "I student from Almaty."}
    r = setup.client.post("/api/en/write", json=body).json()
    assert [i["fragment"] for i in r["issues"]] == ["I student"]
    done = setup.client.post("/api/en/write", json={**body, "stage": "final", "first": body["text"]}).json()
    assert done["corrected"] == "I'm a student." and len(done["mistakes"]) == 8
    assert "<first>" in setup.fake.calls[-1]["messages"][0]["content"]


def test_fragment_is_found_despite_quotes_case_and_spaces():
    text = "I  don't know. My name Din."
    assert english.locate("don’t", text) == "don't"
    assert english.locate("i don't", text) == "I  don't"
    assert english.locate("«My name Din»", text) == "My name Din"
    assert english.locate("I am student", text) is None
    assert english.locate("  ", text) is None


def test_placement_does_not_suggest_a_level(setup):
    setup.client.post("/api/en/placement", json={"text": "My name is Din."})
    sent = setup.fake.calls[-1]["messages"][0]["content"]
    assert "<level>" not in sent and "<efset>" not in sent
    setup.client.post("/api/en/talk", json=TALK)
    assert "<level>A1</level>" in setup.fake.calls[-1]["messages"][0]["content"]


def test_boss_scores_stay_between_0_and_10(setup):
    r = setup.client.post("/api/en/boss", json={"goal": "Знакомство", "history": TURNS, "task": "О себе"}).json()
    assert r["speaking_task"] == 10 and r["speaking_fluency"] == 0 and r["writing_coherence"] == 10
    assert setup.fake.calls[-1]["output_config"] == {"effort": "medium"}


def test_placement_sends_the_efset_score(setup):
    r = setup.client.post("/api/en/placement", json={"text": "My name is Din.", "efset": 34}).json()
    assert r["level"] == "A2" and len(r["strengths"]) == 3 and len(r["weaknesses"]) == 4
    assert "<efset>\n34\n</efset>" in setup.fake.calls[-1]["messages"][0]["content"]


def test_own_daily_limit(setup, monkeypatch):
    monkeypatch.setenv("AI_EN_DAILY_LIMIT", "1")
    assert setup.client.post("/api/en/talk", json=TALK).status_code == 200
    assert setup.client.post("/api/en/talk", json=TALK).status_code == 429
    assert len(setup.fake.calls) == 1


def test_off_without_the_anthropic_key(setup, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert setup.client.post("/api/en/talk", json=TALK).status_code == 503
    assert setup.store.used == 0
    assert setup.client.get("/api/en/state").status_code == 200  # записи работают и без ИИ


def test_prompt_describes_every_role():
    for role in ("talk", "report", "write_mark", "write_final", "boss", "placement"):
        assert f"`{role}`" in english.TUTOR


class FakeConn:
    """Повторяет только то, что PgStore спрашивает у базы: проверяется порядок действий, а не SQL."""

    def __init__(self):
        self.log, self.row, self.checks = [], None, 0

    def execute(self, sql, params=()):
        text = " ".join(sql.split())
        self.log.append(text)
        result = None
        if text.startswith("select data, revision"):
            result = self.row
        elif text.startswith("insert into course_state"):
            self.row = (params[2].obj, params[3], datetime.now(timezone.utc))
        elif text.startswith("insert into ai_usage_course"):
            self.checks += 1
            result = (self.checks,)
        return SimpleNamespace(fetchone=lambda: result)

    @contextmanager
    def transaction(self):
        yield


def test_pg_store_creates_tables_once_and_checks_revisions():
    conn = FakeConn()

    @contextmanager
    def db():
        yield conn

    store = english.PgStore(db)
    assert store.load(1)["revision"] == 0
    assert store.save(1, {"version": 1}, 0) == (True, {"revision": 1})
    ok, snap = store.save(1, {"version": 1}, 0)
    assert ok is False and snap["revision"] == 1 and snap["state"] == {"version": 1}
    assert store.reserve(1) == 1
    with pytest.raises(HTTPException):
        store.reserve(1)
    assert sum(s.startswith("create table") for s in conn.log) == len(english.PgStore.SCHEMA)


def test_site_api_serves_the_course_and_its_routes():
    from server.main import CONTENT_RE, app

    for path in ("english/program.json", "english/w00.json", "english/w01.json", "content/w01.json", "lessons/index.json"):
        assert CONTENT_RE.match(path), path
    for path in ("english/w1.json", "english/../auth.py", "english/PLAN.md"):
        assert not CONTENT_RE.match(path), path
    paths = set(app.openapi()["paths"])
    assert {"/api/en/state", "/api/en/talk", "/api/en/write", "/api/ai/check", "/api/state"} <= paths
