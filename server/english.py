"""Курс английского: записи курса и ИИ — разговор, разбор, письмо, босс недели, замер уровня.

Всё про английский живёт здесь, отдельно от Python-курса: свои таблицы и свой дневной лимит ИИ.
Таблицы создаются при первом обращении к английскому, а не при старте сервера: ошибка здесь
не должна мешать Python-курсу. Промт преподавателя — server/prompts/english.md.

GET/PUT /api/en/state      записи курса английского (у каждого аккаунта свои, версии по дням).
POST /api/en/talk          реплика собеседника в ролевой игре.
POST /api/en/report        разбор разговора: ошибки, фразы, слова.
POST /api/en/write         письмо в два шага: mark — отметить ошибки, final — исправленный вариант.
POST /api/en/boss          оценка разговора и письма на боссе недели.
POST /api/en/placement     уровень письма на неделе 0.

Переменные: AI_EN_DAILY_LIMIT (по умолчанию 200 запросов в сутки UTC), AI_EN_MODEL (по умолчанию AI_MODEL).
"""
import os
import re
import threading
from pathlib import Path
from typing import Callable, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from psycopg.types.json import Jsonb

from server import ai_check

COURSE = "english"
DAILY_LIMIT_DEFAULT = 200  # реплика разговора — тоже запрос, поэтому лимит свой и больше
WRITE_LOCK_ID = 4403  # pg_advisory_xact_lock(WRITE_LOCK_ID, user_id)
TUTOR = (Path(__file__).resolve().parent / "prompts" / "english.md").read_text(encoding="utf-8")

Level = Literal["A1", "A2", "B1", "B2"]
Kind = Literal["артикль", "время", "порядок слов", "to be", "предлог", "форма глагола",
               "множественное число", "выбор слова", "правописание", "другое"]
BOSS_PARTS = ("speaking_task", "speaking_fluency", "speaking_accuracy", "speaking_phrases",
              "writing_task", "writing_accuracy", "writing_coherence")


# ---- запросы и ответы ----
class Turn(BaseModel):
    who: Literal["ai", "me"]
    text: str = Field(..., max_length=800)


class TalkRequest(BaseModel):
    level: Level = "A1"
    scenario: str = Field(..., min_length=1, max_length=2000)
    goal: str = Field("", max_length=800)
    history: list[Turn] = Field(..., min_length=1, max_length=60)


class TalkReply(BaseModel):
    reply: str
    reply_ru: str
    done: bool


class Mistake(BaseModel):
    said: str
    better: str
    why: str
    kind: Kind


class Pair(BaseModel):
    en: str
    ru: str


class ReportRequest(BaseModel):
    level: Level = "A1"
    goal: str = Field("", max_length=800)
    history: list[Turn] = Field(..., min_length=1, max_length=60)


class Report(BaseModel):
    summary: str
    mistakes: list[Mistake]
    phrases: list[Pair]
    words: list[Pair]
    next_step: str


class WriteRequest(BaseModel):
    stage: Literal["mark", "final"]
    level: Level = "A1"
    task: str = Field(..., min_length=1, max_length=600)
    text: str = Field(..., min_length=1, max_length=3000)
    first: str = Field("", max_length=3000)  # первый вариант: на шаге final видно, что исправлено


class Issue(BaseModel):
    fragment: str
    kind: Kind
    hint: str


class Marked(BaseModel):
    praise: str
    issues: list[Issue]


class Finished(BaseModel):
    corrected: str
    natural: str
    mistakes: list[Mistake]
    comment: str


class BossRequest(BaseModel):
    level: Level = "A1"
    goal: str = Field(..., min_length=1, max_length=800)
    week_phrases: str = Field("", max_length=3000)
    history: list[Turn] = Field(..., min_length=1, max_length=60)
    task: str = Field(..., min_length=1, max_length=600)
    text: str = Field("", max_length=3000)


class BossGrade(BaseModel):
    speaking_task: int
    speaking_fluency: int
    speaking_accuracy: int
    speaking_phrases: int
    writing_task: int
    writing_accuracy: int
    writing_coherence: int
    mistakes: list[Mistake]
    feedback: str
    next_step: str


class PlacementRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=3000)
    efset: int | None = Field(None, ge=0, le=100)


class Placement(BaseModel):
    level: Literal["A0", "A1", "A2", "B1", "B2", "C1"]
    strengths: list[str]
    weaknesses: list[str]
    mistakes: list[Mistake]
    comment: str


class StateSave(BaseModel):
    state: dict
    base_revision: int = Field(ge=0)


# ---- сообщения модели ----
def transcript(history: list[Turn]) -> str:
    return "\n".join(f"{'PARTNER' if t.who == 'ai' else 'STUDENT'}: {t.text}" for t in history)


def tags(role: str, level: str | None, **parts: str) -> str:
    out = [f"<role>{role}</role>"] + ([f"<level>{level}</level>"] if level else [])
    out += [f"<{k}>\n{v}\n</{k}>" for k, v in parts.items() if v]
    return "\n".join(out)


QUOTES = "'’‘`ʼ"


def locate(fragment: str, text: str) -> str | None:
    """Кусок текста ученика, на который указала модель, — так, как он написан у ученика.
    Модель иногда меняет апостроф, регистр или пробелы; кусок, которого в тексте нет совсем, не показывается."""
    fragment = fragment.strip().strip('"«»“”')
    if not fragment:
        return None
    if fragment in text:
        return fragment
    pattern = ""
    for ch in fragment:
        if ch.isspace():
            pattern += "" if pattern.endswith(r"\s+") else r"\s+"
        elif ch in QUOTES:
            pattern += "[" + re.escape(QUOTES) + "]"
        else:
            pattern += re.escape(ch)
    found = re.search(pattern, text, re.IGNORECASE)
    return found.group(0) if found else None


# ---- база ----
class PgStore:
    """Записи курсов в PostgreSQL: текущая версия и по одной копии на каждый день."""

    SCHEMA = [
        """
        create table if not exists course_state (
            user_id integer not null references users(id) on delete cascade,
            course text not null,
            data jsonb not null,
            revision integer not null check (revision > 0),
            updated_at timestamptz not null default now(),
            primary key (user_id, course)
        )
        """,
        """
        create table if not exists course_history (
            user_id integer not null references users(id) on delete cascade,
            course text not null,
            day date not null,
            data jsonb not null,
            revision integer not null,
            saved_at timestamptz not null default now(),
            primary key (user_id, course, day)
        )
        """,
        """
        create table if not exists ai_usage_course (
            day date not null,
            course text not null,
            checks integer not null,
            primary key (day, course)
        )
        """,
    ]

    def __init__(self, db: Callable):
        self.db = db
        self._ready = False
        self._lock = threading.Lock()

    def _ensure(self) -> None:
        if self._ready:
            return
        with self._lock:
            if self._ready:
                return
            with self.db() as conn:
                for statement in self.SCHEMA:
                    conn.execute(statement)
            self._ready = True

    @staticmethod
    def _snapshot(row) -> dict:
        if not row:
            return {"state": None, "revision": 0, "updated_at": None}
        return {"state": row[0], "revision": row[1], "updated_at": row[2].isoformat() if row[2] else None}

    def load(self, user_id: int) -> dict:
        self._ensure()
        with self.db() as conn:
            row = conn.execute(
                "select data, revision, updated_at from course_state where user_id = %s and course = %s",
                (user_id, COURSE),
            ).fetchone()
        return self._snapshot(row)

    def save(self, user_id: int, data: dict, base_revision: int) -> tuple[bool, dict]:
        self._ensure()
        with self.db() as conn, conn.transaction():
            conn.execute("select pg_advisory_xact_lock(%s::int, %s::int)", (WRITE_LOCK_ID, user_id))
            row = conn.execute(
                "select data, revision, updated_at from course_state where user_id = %s and course = %s",
                (user_id, COURSE),
            ).fetchone()
            current = row[1] if row else 0
            if base_revision != current:
                return False, self._snapshot(row)
            revision = current + 1
            conn.execute(
                "insert into course_state (user_id, course, data, revision, updated_at) values (%s, %s, %s, %s, now())"
                " on conflict (user_id, course) do update set data = excluded.data, revision = excluded.revision,"
                " updated_at = now()",
                (user_id, COURSE, Jsonb(data), revision),
            )
            conn.execute(
                "insert into course_history (user_id, course, day, data, revision)"
                " values (%s, %s, (now() at time zone 'utc')::date, %s, %s)"
                " on conflict (user_id, course, day) do update set data = excluded.data, revision = excluded.revision,"
                " saved_at = now()",
                (user_id, COURSE, Jsonb(data), revision),
            )
        return True, {"revision": revision}

    def reserve(self, limit: int) -> int:
        self._ensure()
        with self.db() as conn, conn.transaction():
            used = conn.execute(
                "insert into ai_usage_course (day, course, checks) values ((now() at time zone 'utc')::date, %s, 1)"
                " on conflict (day, course) do update set checks = ai_usage_course.checks + 1 returning checks",
                (COURSE,),
            ).fetchone()[0]
            if used > limit:
                raise HTTPException(429, f"На сегодня лимит ИИ английского исчерпан ({limit}). Обновится в 00:00 UTC.")
        return used


def daily_limit() -> int:
    try:
        return max(0, int(os.environ.get("AI_EN_DAILY_LIMIT", DAILY_LIMIT_DEFAULT)))
    except ValueError:
        return DAILY_LIMIT_DEFAULT


def model() -> str:
    return os.environ.get("AI_EN_MODEL") or os.environ.get("AI_MODEL", ai_check.MODEL_DEFAULT)


def make_english_router(store, require_user: Callable, ask: Callable | None = None) -> APIRouter:
    """store — PgStore или его замена в тестах; ask — запрос к модели (по умолчанию ai_check.ask)."""
    router = APIRouter()

    def run(user_msg: str, schema: type[BaseModel], **kw):
        ai_check.check_configured()
        store.reserve(daily_limit())  # до запроса: даже упавший запрос не обходит лимит
        out, used_model, _ = (ask or ai_check.ask)(TUTOR, user_msg, schema, model=model(), **kw)
        return out, used_model

    @router.get("/api/en/state")
    def get_state(user: dict = Depends(require_user)):
        return store.load(user["id"])

    @router.put("/api/en/state")
    def put_state(body: StateSave, user: dict = Depends(require_user)):
        if body.state.get("version") != 1:
            raise HTTPException(422, "Неверный формат записей курса английского.")
        ok, snap = store.save(user["id"], body.state, body.base_revision)
        if not ok:
            raise HTTPException(409, {"message": "В базе уже есть более новая версия.", **snap})
        return snap

    @router.post("/api/en/talk")
    def talk(body: TalkRequest, user: dict = Depends(require_user)):
        if body.history[-1].who != "me":
            raise HTTPException(422, "Последней должна быть твоя реплика.")
        msg = tags("talk", body.level, scenario=body.scenario, goal=body.goal, history=transcript(body.history))
        # без обдумывания: в разговоре важна быстрая реплика
        out, used_model = run(msg, TalkReply, effort="low", max_tokens=800, thinking={"type": "disabled"})
        return {"reply": out.reply.strip(), "reply_ru": out.reply_ru.strip(), "done": out.done, "model": used_model}

    @router.post("/api/en/report")
    def report(body: ReportRequest, user: dict = Depends(require_user)):
        msg = tags("report", body.level, goal=body.goal, history=transcript(body.history))
        out, used_model = run(msg, Report)
        data = out.model_dump()
        data.update(mistakes=data["mistakes"][:4], phrases=data["phrases"][:3], words=data["words"][:5], model=used_model)
        return data

    @router.post("/api/en/write")
    def write(body: WriteRequest, user: dict = Depends(require_user)):
        if body.stage == "mark":
            out, used_model = run(tags("write_mark", body.level, task=body.task, text=body.text), Marked)
            # подсказка нужна только к тому, что действительно есть в тексте
            issues = []
            for issue in out.issues:
                if fragment := locate(issue.fragment, body.text):
                    issues.append({**issue.model_dump(), "fragment": fragment})
            return {"praise": out.praise.strip(), "issues": issues[:8], "model": used_model}
        msg = tags("write_final", body.level, task=body.task, first=body.first, text=body.text)
        out, used_model = run(msg, Finished)
        data = out.model_dump()
        data.update(mistakes=data["mistakes"][:8], model=used_model)
        return data

    @router.post("/api/en/boss")
    def boss(body: BossRequest, user: dict = Depends(require_user)):
        msg = tags("boss", body.level, goal=body.goal, week_phrases=body.week_phrases,
                   history=transcript(body.history), task=body.task, text=body.text or "(пусто)")
        out, used_model = run(msg, BossGrade, effort="medium", max_tokens=6000)
        data = out.model_dump()
        for part in BOSS_PARTS:
            data[part] = max(0, min(10, int(data[part])))
        data.update(mistakes=data["mistakes"][:5], model=used_model)
        return data

    @router.post("/api/en/placement")
    def placement(body: PlacementRequest, user: dict = Depends(require_user)):
        # без <level>: уровень здесь и нужно определить, подсказка сбивала бы оценку
        msg = tags("placement", None, efset=str(body.efset) if body.efset is not None else "", text=body.text)
        out, used_model = run(msg, Placement, effort="medium", max_tokens=5000)
        data = out.model_dump()
        data.update(strengths=data["strengths"][:3], weaknesses=data["weaknesses"][:4],
                    mistakes=data["mistakes"][:6], model=used_model)
        return data

    return router
