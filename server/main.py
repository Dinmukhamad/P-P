"""Python Backend Quest — API синхронизации журнала.

Хранит одно состояние roadmap (тот же JSON, что сайт экспортирует в резервную копию)
и историю последних сохранений. Ключ не нужен: сайт подключается к базе сам на любом устройстве.
Защита от потерь — история: последние 200 версий и последняя версия каждого дня.

Раздел notes (код в редакторах, ответы разминки, отметки шагов проекта, черновики занятий)
меняется при наборе текста, поэтому сохранение, в котором изменились только notes,
не добавляет новую версию в историю, а обновляет последнюю. Прежние версии сайта
не знают про notes и присылают записи без этого раздела — тогда notes в базе остаются как были.

Переменные окружения:
    DATABASE_URL  строка подключения к PostgreSQL.
    ИИ-проверка заданий (POST /api/ai/check): ANTHROPIC_API_KEY, AI_CHECK_KEY, AI_DAILY_LIMIT — см. server/ai_check.py.
"""
import os
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, Field

from server.ai_check import make_router

MAX_BODY_BYTES = 3 * 1024 * 1024
HISTORY_KEEP = 200  # сколько последних версий хранит история
NOTES_KEY = "notes"
WRITE_LOCK_ID = 4401  # pg_advisory_xact_lock: сохранения выполняются строго по одному

SCHEMA = [
    """
    create table if not exists roadmap_state (
        id smallint primary key default 1 check (id = 1),
        data jsonb not null,
        revision integer not null check (revision > 0),
        client_saved_at timestamptz,
        updated_at timestamptz not null default now()
    )
    """,
    """
    create table if not exists roadmap_history (
        revision integer primary key,
        data jsonb not null,
        client_saved_at timestamptz,
        saved_at timestamptz not null default now()
    )
    """,
    # сколько ИИ-проверок сделано за сутки (UTC): для лимита AI_DAILY_LIMIT
    """
    create table if not exists ai_usage (
        day date primary key,
        checks integer not null
    )
    """,
]

pool: ConnectionPool | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global pool
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        pool = ConnectionPool(url, min_size=1, max_size=4, open=True)
        with db() as conn:
            for statement in SCHEMA:
                conn.execute(statement)
    else:
        print("DATABASE_URL не задан: API отвечает 503, пока базу не подключат.", flush=True)
    yield
    if pool:
        pool.close()
        pool = None


def db():
    if pool is None:
        raise HTTPException(503, "Сервер не подключён к базе: в настройках сервиса на Render нет DATABASE_URL.")
    return pool.connection()


app = FastAPI(title="Python Backend Quest API", lifespan=lifespan)
# Cookie не используются, поэтому любой origin безопасен: так синхронизируются и сайт на Render,
# и локально открытый index.html. Authorization разрешён: прежние версии сайта присылают в нём ключ.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "PUT", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-AI-Key"],
    max_age=86400,
)


def reserve_ai_check(limit: int) -> int:
    """Засчитывает ИИ-проверку за сегодня (UTC). Если лимит исчерпан — 429, и счётчик не растёт."""
    with db() as conn, conn.transaction():
        used = conn.execute(
            "insert into ai_usage (day, checks) values ((now() at time zone 'utc')::date, 1)"
            " on conflict (day) do update set checks = ai_usage.checks + 1 returning checks"
        ).fetchone()[0]
        if used > limit:
            raise HTTPException(429, f"На сегодня лимит ИИ-проверок исчерпан ({limit}). Он обновится в 00:00 UTC.")
    return used


app.include_router(make_router(reserve_ai_check))


@app.middleware("http")
async def limit_body(request: Request, call_next):
    size = request.headers.get("content-length")
    if size and size.isdigit() and int(size) > MAX_BODY_BYTES:
        return JSONResponse({"detail": "Слишком большой объём записей."}, status_code=413)
    return await call_next(request)


class SaveRequest(BaseModel):
    state: dict
    base_revision: int = Field(ge=0)
    saved_at: datetime | None = None


def check_state(state: dict) -> None:
    """Проверка формы, а не содержания: полную проверку записей делает сайт при загрузке."""
    problems = []
    if state.get("version") != 1:
        problems.append("version должен быть 1")
    if not isinstance(state.get("start"), str):
        problems.append("нет даты старта")
    for key in ("days", "reviews", "scores", "gates", "passed"):
        if not isinstance(state.get(key), dict):
            problems.append(f"{key} должен быть объектом")
    if not isinstance(state.get("pauses"), list):
        problems.append("pauses должен быть списком")
    if NOTES_KEY in state and not isinstance(state[NOTES_KEY], dict):
        problems.append("notes должен быть объектом")
    if problems:
        raise HTTPException(422, "Неверный формат записей: " + "; ".join(problems) + ".")


def iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def snapshot(row) -> dict:
    data, revision, client_saved_at, updated_at = row
    return {"state": data, "revision": revision, "saved_at": iso(client_saved_at), "updated_at": iso(updated_at)}


# HEAD тоже разрешён: так проверяют адрес мониторинги вроде UptimeRobot.
@app.api_route("/", methods=["GET", "HEAD"])
def root():
    return {"service": "python-backend-quest-api", "docs": "/docs"}


@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    with db() as conn:
        conn.execute("select 1")
    return {"ok": True}


@app.get("/api/state")
def get_state():
    with db() as conn:
        row = conn.execute(
            "select data, revision, client_saved_at, updated_at from roadmap_state where id = 1"
        ).fetchone()
    if not row:
        return {"state": None, "revision": 0, "saved_at": None, "updated_at": None}
    return snapshot(row)


@app.put("/api/state")
def put_state(body: SaveRequest):
    check_state(body.state)
    with db() as conn, conn.transaction():
        conn.execute("select pg_advisory_xact_lock(%s)", (WRITE_LOCK_ID,))
        row = conn.execute(
            "select data, revision, client_saved_at, updated_at from roadmap_state where id = 1"
        ).fetchone()
        current = row[1] if row else 0
        if body.base_revision != current:
            # Другое устройство успело сохранить раньше: отдаём его версию, сайт решит, какая новее.
            conflict = snapshot(row) if row else {"state": None, "revision": 0, "saved_at": None, "updated_at": None}
            raise HTTPException(409, {"message": "В базе уже есть более новая версия.", **conflict})
        revision = current + 1
        data = body.state
        if NOTES_KEY not in data and row and isinstance(row[0].get(NOTES_KEY), dict):
            # прежняя версия сайта не знает про notes: в базе они остаются как были
            data = {**data, NOTES_KEY: row[0][NOTES_KEY]}
        saved = conn.execute(
            """
            insert into roadmap_state (id, data, revision, client_saved_at, updated_at)
            values (1, %s, %s, %s, now())
            on conflict (id) do update
                set data = excluded.data, revision = excluded.revision,
                    client_saved_at = excluded.client_saved_at, updated_at = now()
            returning updated_at
            """,
            (Jsonb(data), revision, body.saved_at),
        ).fetchone()
        # изменились только notes (набор текста): последняя версия истории обновляется, новая не добавляется
        last = conn.execute(
            "select revision, (data - %s) = (%s::jsonb - %s) from roadmap_history order by revision desc limit 1",
            (NOTES_KEY, Jsonb(data), NOTES_KEY),
        ).fetchone()
        if last and last[1]:
            conn.execute(
                "update roadmap_history set revision = %s, data = %s, client_saved_at = %s, saved_at = now()"
                " where revision = %s",
                (revision, Jsonb(data), body.saved_at, last[0]),
            )
        else:
            conn.execute(
                "insert into roadmap_history (revision, data, client_saved_at) values (%s, %s, %s)",
                (revision, Jsonb(data), body.saved_at),
            )
            # остаются последние HISTORY_KEEP версий и последняя версия каждого дня:
            # поток сохранений не вытеснит из истории прошлые дни
            conn.execute(
                "delete from roadmap_history where revision not in"
                " (select revision from roadmap_history order by revision desc limit %s)"
                " and revision not in (select max(revision) from roadmap_history group by saved_at::date)",
                (HISTORY_KEEP,),
            )
    return {"revision": revision, "updated_at": iso(saved[0])}


@app.get("/api/history")
def list_history(limit: int = 20, daily: int = 30):
    """Последние версии и последняя версия каждого из прошлых дней (не больше daily дней)."""
    limit = max(1, min(limit, HISTORY_KEEP))
    daily = max(0, min(daily, 366))
    with db() as conn:
        rows = conn.execute(
            """
            select revision, client_saved_at, saved_at,
                   (select count(*) from jsonb_object_keys(data -> 'days')) as days
            from roadmap_history
            where revision in (select revision from roadmap_history order by revision desc limit %s)
               or revision in (select max(revision) from roadmap_history group by saved_at::date
                               order by 1 desc limit %s)
            order by revision desc
            """,
            (limit, daily),
        ).fetchall()
    return [
        {"revision": r[0], "saved_at": iso(r[1]), "stored_at": iso(r[2]), "days": r[3]}
        for r in rows
    ]


@app.get("/api/history/{revision}")
def get_history(revision: int):
    with db() as conn:
        row = conn.execute(
            "select data, revision, client_saved_at, saved_at from roadmap_history where revision = %s",
            (revision,),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Такой версии нет в истории.")
    return snapshot(row)
