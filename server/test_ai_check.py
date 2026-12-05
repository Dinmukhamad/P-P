"""Тесты ИИ-проверки без базы и без запросов в Anthropic: модель подменяется заглушкой.

Запуск: pytest server/test_ai_check.py
"""
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

from server import ai_check

BODY = {"kind": "code", "topic": "Цикл for", "task": "Выведи сумму чисел от 1 до n.",
        "answer": "n = int(input())\nprint(sum(range(n)))", "reference": "print(sum(range(1, n + 1)))",
        "tests": "Автотесты не пройдены: 2 из 5"}


class FakeMessages:
    def __init__(self, stop_reason="end_turn", parsed=True):
        self.calls, self.stop_reason, self.parsed = [], stop_reason, parsed

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        if not self.parsed:
            out = None
        elif kwargs["output_format"] is ai_check.JournalDraft:
            out = ai_check.JournalDraft(outcome=" Решил 3 задачи из 4. ", evidence="Задачи на сайте 1.1", tests="5/5 тестов",
                                        error="Задача 2 прошла с 3-й попытки. [допиши: причина]", docs="[допиши: что читал]",
                                        decision="частично повторить", missing=["минуты", " ", "причина ошибки"])
        else:
            out = ai_check.Review(verdict="частично", feedback=" Сумма считается без `n`. ",
                                  next_step=" Проверь, какое последнее число даёт `range(n)`. ")
        usage = SimpleNamespace(input_tokens=900, cache_read_input_tokens=1100, cache_creation_input_tokens=0, output_tokens=350)
        return SimpleNamespace(stop_reason=self.stop_reason, parsed_output=out, usage=usage, model=kwargs["model"])


@pytest.fixture()
def setup(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.delenv("AI_DAILY_LIMIT", raising=False)
    monkeypatch.delenv("AI_MODEL", raising=False)
    fake = FakeMessages()
    monkeypatch.setattr(ai_check, "client", lambda: SimpleNamespace(messages=fake))
    used = []

    def reserve(limit):
        used.append(limit)
        if len(used) > limit:
            raise HTTPException(429, "лимит")
        return len(used)

    def require_user(authorization: str | None = Header(default=None)):
        # вместо настоящей сессии (server/auth.py): вошёл тот, кто прислал «Bearer good»
        if authorization != "Bearer good":
            raise HTTPException(401, "Нужно войти.")
        return {"id": 1, "login": "me", "token": "good"}

    app = FastAPI()
    app.include_router(ai_check.make_router(reserve, require_user))
    return TestClient(app), fake, used


AUTH = {"Authorization": "Bearer good"}


def post(c, body=BODY, key="good"):
    return c.post("/api/ai/check", json=body, headers={"Authorization": f"Bearer {key}"} if key else {})


def test_returns_review_and_counts_the_check(setup):
    c, fake, used = setup
    r = post(c)
    assert r.status_code == 200
    data = r.json()
    assert data["verdict"] == "частично"
    assert data["feedback"] == "Сумма считается без `n`."
    assert data["next_step"].startswith("Проверь")
    assert data["today"] == {"used": 1, "limit": 150}
    assert data["usage"]["cache_read"] == 1100
    call = fake.calls[0]
    assert call["model"] == "claude-haiku-5-5"
    assert call["output_format"] is ai_check.Review
    assert call["output_config"] == {"effort": "low"}
    # правила одинаковы для всех запросов и кэшируются; всё изменчивое — в сообщении ученика
    assert call["system"][0]["text"] == ai_check.SYSTEM
    assert call["system"][0]["cache_control"] == {"type": "ephemeral"}
    msg = call["messages"][0]["content"]
    for tag in ("<kind>code</kind>", "<topic>Цикл for</topic>", "<task>", "<tests>", "<reference>", "<answer>"):
        assert tag in msg
    assert msg.index("<answer>") > msg.index("<reference>")


def test_requires_login(setup):
    c, fake, used = setup
    assert post(c, key=None).status_code == 401
    assert post(c, key="wrong").status_code == 401
    assert fake.calls == [] and used == []  # запрос без входа не тратит ни деньги, ни лимит


def test_disabled_without_server_keys(setup, monkeypatch):
    c, fake, used = setup
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert post(c).status_code == 503
    assert fake.calls == []


def test_daily_limit(setup, monkeypatch):
    c, fake, used = setup
    monkeypatch.setenv("AI_DAILY_LIMIT", "2")
    assert post(c).status_code == 200
    assert post(c).status_code == 200
    r = post(c)
    assert r.status_code == 429
    assert len(fake.calls) == 2  # после лимита модель не вызывается


def test_refusal_and_unfinished_answer(setup, monkeypatch):
    c, fake, used = setup
    fake.stop_reason = "refusal"
    assert post(c).status_code == 422
    fake.stop_reason, fake.parsed = "max_tokens", False
    assert post(c).status_code == 502


def test_validates_the_request(setup):
    c, fake, used = setup
    assert post(c, {**BODY, "answer": ""}).status_code == 422
    assert post(c, {**BODY, "kind": "essay"}).status_code == 422
    assert post(c, {**BODY, "answer": "x" * 12001}).status_code == 422
    assert fake.calls == []


def test_journal_and_week_kinds(setup):
    c, fake, used = setup
    for kind in ("journal", "week"):
        r = post(c, {"kind": kind, "task": "Неделя 3", "answer": "Теория: 18/20", "tests": "Выполнено занятий: 5 из 5"})
        assert r.status_code == 200
        assert f"<kind>{kind}</kind>" in fake.calls[-1]["messages"][0]["content"]


DRAFT = {"topic": "Ввод и типы", "week": "Неделя 1: Опора. Выполнено 0 из 5.", "lesson": "Темы: str, int",
         "facts": "Задача «Сложение»: решена со 2-й попытки, помощь H1.", "notes": ""}


def test_journal_draft(setup):
    c, fake, used = setup
    r = c.post("/api/ai/draft", json=DRAFT, headers=AUTH)
    assert r.status_code == 200
    data = r.json()
    assert data["outcome"] == "Решил 3 задачи из 4."
    assert data["decision"] == "частично повторить"
    assert data["missing"] == ["минуты", "причина ошибки"]
    call = fake.calls[-1]
    assert call["output_format"] is ai_check.JournalDraft
    assert call["system"][0]["text"] == ai_check.DRAFT_SYSTEM
    msg = call["messages"][0]["content"]
    for tag in ("<week>", "<lesson>", "<facts>", "<notes>"):
        assert tag in msg
    assert "ученик пока ничего не вписал" in msg


def test_draft_needs_password_and_shares_the_limit(setup, monkeypatch):
    c, fake, used = setup
    assert c.post("/api/ai/draft", json=DRAFT).status_code == 401
    monkeypatch.setenv("AI_DAILY_LIMIT", "1")
    assert post(c).status_code == 200
    assert c.post("/api/ai/draft", json=DRAFT, headers=AUTH).status_code == 429


def test_week_context_goes_to_the_reviewer(setup):
    c, fake, used = setup
    post(c, {**BODY, "week": "Неделя 2: цикл for. Выполнено 3 из 5."})
    msg = fake.calls[-1]["messages"][0]["content"]
    assert "<week>\nНеделя 2: цикл for." in msg and msg.index("<week>") < msg.index("<task>")


def test_decision_options_match_the_site():
    html = open("index.html", encoding="utf-8").read()
    for d in ai_check.DECISIONS:
        assert f"'{d}'" in html


def test_optional_parts_are_left_out():
    req = ai_check.CheckRequest(kind="warm", task="1. Что такое список?", answer="Изменяемая коллекция.")
    msg = ai_check.build_user_message(req)
    assert "<tests>" not in msg and "<reference>" not in msg
    assert msg.endswith("<answer>\nИзменяемая коллекция.\n</answer>")
