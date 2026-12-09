"""Курс английского: записи курса, голосовые и ИИ — разговор, разбор, письмо, речь, босс недели, замер уровня.

Всё про английский живёт здесь, отдельно от Python-курса: свои таблицы и свой дневной лимит ИИ.
Таблицы создаются при первом обращении к английскому, а не при старте сервера: ошибка здесь
не должна мешать Python-курсу. Промт преподавателя — server/prompts/english.md.

GET/PUT /api/en/state      записи курса английского (у каждого аккаунта свои, версии по дням).
GET /api/en/audio          список голосовых в базе и занятое место.
PUT/GET/DELETE /api/en/audio/{key}   одна запись голоса: тело запроса — сам звук (audio/webm, audio/mp4…).
POST /api/en/speech        проверка речи по тексту, который распознал браузер: фраза — сравнение по словам
                           и разбор звуков, свободный ответ — ошибки и исправленный вариант.
POST /api/en/talk          реплика собеседника в ролевой игре.
POST /api/en/report        разбор разговора: ошибки, фразы, слова.
POST /api/en/write         письмо в два шага: mark — отметить ошибки, final — исправленный вариант.
POST /api/en/boss          оценка разговора и письма на боссе недели.
POST /api/en/placement     уровень письма на неделе 0.
POST /api/en/translate     перевод на русский по кнопке «RU» в режиме без русского (миры 4–6).

Режим без русского: запросы недель с "lang": "en" приходят с lang = "en" — модель пишет объяснения простым
английским (тег <lang>en</lang>, правило в промте).

Модели Claude не принимают звук, поэтому речь проверяется по распознанному тексту: распознаёт браузер
ученика, а сервер сравнивает и объясняет. Сам звук хранится в базе, чтобы слушать его с любого устройства.

Переменные: AI_EN_DAILY_LIMIT (по умолчанию 200 запросов в сутки UTC), AI_EN_MODEL (по умолчанию AI_MODEL),
AUDIO_EN_QUOTA_MB (место под голосовые одного аккаунта, по умолчанию 200 МБ).
"""
import difflib
import os
import re
import threading
from pathlib import Path
from typing import Callable, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from psycopg.types.json import Jsonb

from server import ai_check

COURSE = "english"
DAILY_LIMIT_DEFAULT = 200  # реплика разговора — тоже запрос, поэтому лимит свой и больше
WRITE_LOCK_ID = 4403  # pg_advisory_xact_lock(WRITE_LOCK_ID, user_id)
AUDIO_LOCK_ID = 4404  # то же для голосовых: место считается и пишется под одной блокировкой
AUDIO_QUOTA_MB_DEFAULT = 200
MAX_AUDIO_BYTES = 2 * 1024 * 1024  # минута речи в webm/opus — около 250 КБ, в mp4/aac — до 1 МБ
AUDIO_TYPES = ("audio/webm", "audio/mp4", "audio/ogg", "audio/mpeg", "audio/aac", "audio/x-m4a", "audio/wav")
AUDIO_KEY = re.compile(r"^[a-z0-9][a-z0-9:._-]{0,79}$")
TUTOR = (Path(__file__).resolve().parent / "prompts" / "english.md").read_text(encoding="utf-8")

Level = Literal["A1", "A2", "B1", "B2"]
Lang = Literal["ru", "en"]  # язык объяснений: en — режим без русского (миры 4–6)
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
    lang: Lang = "ru"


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
    lang: Lang = "ru"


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
    lang: Lang = "ru"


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
    lang: Lang = "ru"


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


class SpeechRequest(BaseModel):
    kind: Literal["phrase", "free"]
    level: Level = "A1"
    target: str = Field("", max_length=1500)  # phrase: что нужно было сказать (строка или весь диалог)
    task: str = Field("", max_length=600)  # free: задание, на которое отвечали голосом
    heard: str = Field(..., max_length=4000)  # что распознал браузер
    seconds: float = Field(0, ge=0, le=900)
    lang: Lang = "ru"


class TranslateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)


class Translation(BaseModel):
    ru: str


class Sound(BaseModel):
    word: str
    heard: str
    tip: str


class PhraseCheck(BaseModel):
    verdict: str
    sounds: list[Sound]
    focus: str


class FreeCheck(BaseModel):
    summary: str
    mistakes: list[Mistake]
    better: str
    focus: str


# ---- сообщения модели ----
def transcript(history: list[Turn]) -> str:
    return "\n".join(f"{'PARTNER' if t.who == 'ai' else 'STUDENT'}: {t.text}" for t in history)


def tags(role: str, level: str | None, lang: str = "ru", **parts: str) -> str:
    out = [f"<role>{role}</role>"] + ([f"<level>{level}</level>"] if level else []) + (["<lang>en</lang>"] if lang == "en" else [])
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


# ---- сравнение сказанного с образцом ----
CONTRACTIONS = {
    "i'm": "i am", "you're": "you are", "he's": "he is", "she's": "she is", "it's": "it is", "we're": "we are",
    "they're": "they are", "that's": "that is", "what's": "what is", "where's": "where is", "who's": "who is",
    "there's": "there is", "here's": "here is", "how's": "how is", "isn't": "is not", "aren't": "are not",
    "wasn't": "was not", "don't": "do not", "doesn't": "does not", "didn't": "did not", "can't": "can not",
    "cannot": "can not", "won't": "will not", "i've": "i have", "you've": "you have", "we've": "we have",
    "they've": "they have", "i'll": "i will", "you'll": "you will", "we'll": "we will", "i'd": "i would",
    "let's": "let us", "ok": "okay", "mr": "mister", "mrs": "missus",
}
RAW_WORD = re.compile(r"[A-Za-z0-9]+(?:['’‘ʼ][A-Za-z0-9]+)*")


def tokens(text: str) -> list[tuple[str, list[str]]]:
    """Слова текста: (как написано, части для сравнения).

    Распознавание и образец пишут одно и то же по-разному, поэтому сравниваются части:
    I'm = i am, цифры — по одной (555-8986 и 5558986 совпадут), буквы по одной — одним словом (A-N-N-A = anna)."""
    raw = RAW_WORD.findall(text)
    out: list[tuple[str, list[str]]] = []
    i = 0
    while i < len(raw):
        j = i
        while j < len(raw) and len(raw[j]) == 1 and raw[j].isalpha():
            j += 1
        if j - i >= 3:  # имя по буквам (три буквы подряд: «I a» в обычной фразе — не имя)
            out.append(("-".join(raw[i:j]), ["".join(raw[i:j]).lower()]))
            i = j
            continue
        word = raw[i].lower().replace("’", "'").replace("‘", "'").replace("ʼ", "'")
        parts = list(word) if word.isdigit() else CONTRACTIONS.get(word, word).split()
        out.append((raw[i], parts))
        i += 1
    return out


def compare(target: str, heard: str) -> dict:
    """Какие слова образца распознаны. score — доля распознанных слов образца, 0–100."""
    want, got = tokens(target), tokens(heard)
    a = [(k, p) for k, (_, parts) in enumerate(want) for p in parts]
    b = [(k, p) for k, (_, parts) in enumerate(got) for p in parts]
    matcher = difflib.SequenceMatcher(a=[p for _, p in a], b=[p for _, p in b], autojunk=False)
    missed: set[int] = set()
    pairs = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        ws = sorted({a[i][0] for i in range(i1, i2)})
        hs = sorted({b[j][0] for j in range(j1, j2)})
        missed.update(ws)
        pairs.append({"want": " ".join(want[k][0] for k in ws), "heard": " ".join(got[k][0] for k in hs)})
    marks = [{"w": w, "ok": k not in missed} for k, (w, _) in enumerate(want)]
    score = round(100 * sum(m["ok"] for m in marks) / len(marks)) if marks else 0
    return {"score": score, "marks": marks, "pairs": pairs}


def diff_text(pairs: list[dict]) -> str:
    lines = []
    for p in pairs:
        if p["want"] and p["heard"]:
            lines.append(f'- "{p["want"]}" → распознано "{p["heard"]}"')
        elif p["want"]:
            lines.append(f'- "{p["want"]}" → не распознано')
        else:
            lines.append(f'- лишнее, чего нет в образце: "{p["heard"]}"')
    return "\n".join(lines)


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
        # голосовые: по одной записи на ключ (фраза, ответ, дневник) — новая запись заменяет старую
        """
        create table if not exists course_audio (
            user_id integer not null references users(id) on delete cascade,
            course text not null,
            key text not null,
            mime text not null,
            data bytea not null,
            size integer not null,
            seconds real not null default 0,
            saved_at timestamptz not null default now(),
            primary key (user_id, course, key)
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

    def put_audio(self, user_id: int, key: str, mime: str, data: bytes, seconds: float, quota: int) -> dict:
        self._ensure()
        with self.db() as conn, conn.transaction():
            conn.execute("select pg_advisory_xact_lock(%s::int, %s::int)", (AUDIO_LOCK_ID, user_id))
            used = conn.execute(
                "select coalesce(sum(size), 0) from course_audio where user_id = %s and course = %s and key <> %s",
                (user_id, COURSE, key),
            ).fetchone()[0]
            if used + len(data) > quota:
                raise HTTPException(413, f"Место под голосовые закончилось ({quota // 1048576} МБ). "
                                         "Удали старые записи в «Прогрессе».")
            saved = conn.execute(
                "insert into course_audio (user_id, course, key, mime, data, size, seconds, saved_at)"
                " values (%s, %s, %s, %s, %s, %s, %s, now())"
                " on conflict (user_id, course, key) do update set mime = excluded.mime, data = excluded.data,"
                " size = excluded.size, seconds = excluded.seconds, saved_at = now() returning saved_at",
                (user_id, COURSE, key, mime, data, len(data), seconds),
            ).fetchone()[0]
        return {"key": key, "mime": mime, "size": len(data), "seconds": seconds, "saved_at": saved.isoformat(),
                "used": used + len(data), "quota": quota}

    def get_audio(self, user_id: int, key: str) -> tuple[str, bytes] | None:
        self._ensure()
        with self.db() as conn:
            row = conn.execute(
                "select mime, data from course_audio where user_id = %s and course = %s and key = %s",
                (user_id, COURSE, key),
            ).fetchone()
        return (row[0], bytes(row[1])) if row else None

    def list_audio(self, user_id: int) -> list[dict]:
        self._ensure()
        with self.db() as conn:
            rows = conn.execute(
                "select key, mime, size, seconds, saved_at from course_audio where user_id = %s and course = %s"
                " order by saved_at desc",
                (user_id, COURSE),
            ).fetchall()
        return [{"key": r[0], "mime": r[1], "size": r[2], "seconds": r[3], "saved_at": r[4].isoformat()} for r in rows]

    def delete_audio(self, user_id: int, key: str) -> bool:
        self._ensure()
        with self.db() as conn:
            row = conn.execute(
                "delete from course_audio where user_id = %s and course = %s and key = %s returning key",
                (user_id, COURSE, key),
            ).fetchone()
        return row is not None


def audio_quota() -> int:
    """Место под голосовые одного аккаунта в байтах."""
    try:
        mb = int(os.environ.get("AUDIO_EN_QUOTA_MB", AUDIO_QUOTA_MB_DEFAULT))
    except ValueError:
        mb = AUDIO_QUOTA_MB_DEFAULT
    return max(0, mb) * 1024 * 1024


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

    # ---- голосовые ----
    def audio_key(key: str) -> str:
        if not AUDIO_KEY.match(key):
            raise HTTPException(422, "Неверное имя записи.")
        return key

    @router.get("/api/en/audio")
    def list_audio(user: dict = Depends(require_user)):
        items = store.list_audio(user["id"])
        return {"items": items, "used": sum(i["size"] for i in items), "quota": audio_quota()}

    @router.put("/api/en/audio/{key}")
    async def put_audio(key: str, request: Request, seconds: float = 0, user: dict = Depends(require_user)):
        key = audio_key(key)
        mime = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
        if mime not in AUDIO_TYPES:
            raise HTTPException(415, "Такой формат записи сервер не принимает.")
        data = await request.body()
        if len(data) < 100:
            raise HTTPException(422, "Запись пустая.")
        if len(data) > MAX_AUDIO_BYTES:
            raise HTTPException(413, "Запись слишком большая: до 2 МБ.")
        seconds = round(max(0.0, min(float(seconds), 900.0)), 1)
        return await run_in_threadpool(store.put_audio, user["id"], key, mime, data, seconds, audio_quota())

    @router.get("/api/en/audio/{key}")
    def get_audio(key: str, user: dict = Depends(require_user)):
        found = store.get_audio(user["id"], audio_key(key))
        if not found:
            raise HTTPException(404, "Такой записи в базе нет.")
        return Response(content=found[1], media_type=found[0], headers={"Cache-Control": "private, no-store"})

    @router.delete("/api/en/audio/{key}")
    def delete_audio(key: str, user: dict = Depends(require_user)):
        return {"deleted": store.delete_audio(user["id"], audio_key(key))}

    # ---- проверка речи ----
    @router.post("/api/en/speech")
    def speech(body: SpeechRequest, user: dict = Depends(require_user)):
        heard = body.heard.strip()
        if not tokens(heard):
            raise HTTPException(422, "Речь не распознана. Скажи ещё раз — громче и ближе к микрофону.")
        if body.kind == "phrase":
            if not tokens(body.target):
                raise HTTPException(422, "Нет образца фразы.")
            cmp = compare(body.target, heard)
            base = {"score": cmp["score"], "marks": cmp["marks"], "heard": heard}
            if not cmp["pairs"]:  # всё распознано: объяснять нечего, запрос к модели не нужен
                verdict = "The speech recognizer understood every word." if body.lang == "en" else "Распознавание поняло каждое слово."
                return {**base, "verdict": verdict, "sounds": [], "focus": "", "model": None}
            msg = tags("speech_phrase", body.level, body.lang, target=body.target, heard=heard, diff=diff_text(cmp["pairs"]))
            out, used_model = run(msg, PhraseCheck, max_tokens=2000)
            sounds = [s.model_dump() for s in out.sounds if s.word.strip() and s.tip.strip()][:4]
            return {**base, "verdict": out.verdict.strip(), "sounds": sounds, "focus": out.focus.strip(), "model": used_model}
        if not body.task.strip():
            raise HTTPException(422, "Нет задания, на которое был ответ.")
        n = sum(len(parts) for _, parts in tokens(heard))
        wpm = round(n * 60 / body.seconds) if body.seconds >= 5 else None
        msg = tags("speech_free", body.level, body.lang, task=body.task, heard=heard,
                   seconds=str(round(body.seconds)) if body.seconds else "")
        out, used_model = run(msg, FreeCheck, max_tokens=3000)
        data = out.model_dump()
        data.update(mistakes=data["mistakes"][:4], summary=out.summary.strip(), better=out.better.strip(),
                    focus=out.focus.strip(), words=n, wpm=wpm, heard=heard, model=used_model)
        return data

    @router.post("/api/en/talk")
    def talk(body: TalkRequest, user: dict = Depends(require_user)):
        if body.history[-1].who != "me":
            raise HTTPException(422, "Последней должна быть твоя реплика.")
        msg = tags("talk", body.level, body.lang, scenario=body.scenario, goal=body.goal, history=transcript(body.history))
        # без обдумывания: в разговоре важна быстрая реплика
        out, used_model = run(msg, TalkReply, effort="low", max_tokens=800, thinking={"type": "disabled"})
        return {"reply": out.reply.strip(), "reply_ru": out.reply_ru.strip(), "done": out.done, "model": used_model}

    @router.post("/api/en/report")
    def report(body: ReportRequest, user: dict = Depends(require_user)):
        msg = tags("report", body.level, body.lang, goal=body.goal, history=transcript(body.history))
        out, used_model = run(msg, Report)
        data = out.model_dump()
        data.update(mistakes=data["mistakes"][:4], phrases=data["phrases"][:3], words=data["words"][:5], model=used_model)
        return data

    @router.post("/api/en/write")
    def write(body: WriteRequest, user: dict = Depends(require_user)):
        if body.stage == "mark":
            out, used_model = run(tags("write_mark", body.level, body.lang, task=body.task, text=body.text), Marked)
            # подсказка нужна только к тому, что действительно есть в тексте
            issues = []
            for issue in out.issues:
                if fragment := locate(issue.fragment, body.text):
                    issues.append({**issue.model_dump(), "fragment": fragment})
            return {"praise": out.praise.strip(), "issues": issues[:8], "model": used_model}
        msg = tags("write_final", body.level, body.lang, task=body.task, first=body.first, text=body.text)
        out, used_model = run(msg, Finished)
        data = out.model_dump()
        data.update(mistakes=data["mistakes"][:8], model=used_model)
        return data

    @router.post("/api/en/boss")
    def boss(body: BossRequest, user: dict = Depends(require_user)):
        msg = tags("boss", body.level, body.lang, goal=body.goal, week_phrases=body.week_phrases,
                   history=transcript(body.history), task=body.task, text=body.text or "(пусто)")
        out, used_model = run(msg, BossGrade, effort="medium", max_tokens=6000)
        data = out.model_dump()
        for part in BOSS_PARTS:
            data[part] = max(0, min(10, int(data[part])))
        data.update(mistakes=data["mistakes"][:5], model=used_model)
        return data

    @router.post("/api/en/translate")
    def translate(body: TranslateRequest, user: dict = Depends(require_user)):
        # короткий перевод по нажатию: без обдумывания, как реплика разговора
        out, used_model = run(tags("translate", None, text=body.text), Translation, effort="low", max_tokens=1500,
                              thinking={"type": "disabled"})
        return {"ru": out.ru.strip(), "model": used_model}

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
