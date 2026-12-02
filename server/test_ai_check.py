"""Тесты ИИ-проверки без базы и без запросов в Anthropic: модель подменяется заглушкой.

Запуск: pytest server/test_ai_check.py
"""
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException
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
        out = ai_check.Review(verdict="частично", feedback=" Сумма считается без `n`. ",
                              next_step=" Проверь, какое последнее число даёт `range(n)`. ") if self.parsed else None
        usage = SimpleNamespace(input_tokens=900, cache_read_input_tokens=1100, cache_creation_input_tokens=0, output_tokens=350)
        return SimpleNamespace(stop_reason=self.stop_reason, parsed_output=out, usage=usage, model=kwargs["model"])


@pytest.fixture()
def setup(monkeypatch):
    monkeypatch.setenv("AI_CHECK_KEY", "secret")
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

    app = FastAPI()
    app.include_router(ai_check.make_router(reserve))
    return TestClient(app), fake, used


def post(c, body=BODY, key="secret"):
    return c.post("/api/ai/check", json=body, headers={"X-AI-Key": key} if key else {})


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


def test_requires_the_password(setup):
    c, fake, used = setup
    assert post(c, key=None).status_code == 401
    assert post(c, key="wrong").status_code == 401
    assert fake.calls == [] and used == []  # чужой запрос не тратит ни деньги, ни лимит


def test_disabled_without_server_keys(setup, monkeypatch):
    c, fake, used = setup
    monkeypatch.delenv("AI_CHECK_KEY")
    assert post(c).status_code == 503
    monkeypatch.setenv("AI_CHECK_KEY", "secret")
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


def test_optional_parts_are_left_out():
    req = ai_check.CheckRequest(kind="warm", task="1. Что такое список?", answer="Изменяемая коллекция.")
    msg = ai_check.build_user_message(req)
    assert "<tests>" not in msg and "<reference>" not in msg
    assert msg.endswith("<answer>\nИзменяемая коллекция.\n</answer>")
