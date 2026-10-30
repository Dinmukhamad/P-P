"""Python Backend Quest — API учебной платформы.

Ученики входят по email и паролю. Зарегистрироваться можно только по приглашению администратора.
У каждого ученика свои записи (тот же JSON, что сайт экспортирует в резервную копию) и своя история:
последние 200 версий и последняя версия каждого дня. Чужие записи никому не видны, администратору тоже.

Раздел notes (код в редакторах, ответы разминки, отметки шагов проекта, черновики занятий)
меняется при наборе текста, поэтому сохранение, в котором изменились только notes,
не добавляет новую версию в историю, а обновляет последнюю.

Переменные окружения:
    DATABASE_URL  строка подключения к PostgreSQL.
    ADMIN_INVITE  код, по которому регистрируется первый администратор. Работает, пока администратора нет.
                  Администратор получает записи, которые хранились в базе до появления аккаунтов.
"""
import base64
import hashlib
import hmac
import os
import re
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, Field

MAX_BODY_BYTES = 3 * 1024 * 1024
HISTORY_KEEP = 200  # сколько последних версий хранит история каждого ученика
NOTES_KEY = "notes"
WRITE_LOCK_ID = 4401  # pg_advisory_xact_lock(WRITE_LOCK_ID, user_id): сохранения ученика идут строго по одному
ACCOUNTS_LOCK_ID = 4402  # регистрации идут строго по одной: так не появятся два администратора
SESSION_DAYS = 180  # сессия продлевается при каждом использовании
INVITE_DAYS = 14
RESET_HOURS = 72
SCRYPT_N = 2 ** 14
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

SCHEMA = [
    """
    create table if not exists users (
        id serial primary key,
        email text not null unique,
        name text not null,
        password_hash text not null,
        is_admin boolean not null default false,
        is_active boolean not null default true,
        legacy boolean not null default false,
        created_at timestamptz not null default now(),
        last_seen_at timestamptz
    )
    """,
    """
    create table if not exists sessions (
        token_hash text primary key,
        user_id integer not null references users(id) on delete cascade,
        created_at timestamptz not null default now(),
        last_used_at timestamptz not null default now(),
        expires_at timestamptz not null
    )
    """,
    "create index if not exists sessions_user_id on sessions (user_id)",
    """
    create table if not exists invites (
        id serial primary key,
        code_hash text not null unique,
        note text not null default '',
        created_by integer references users(id) on delete set null,
        created_at timestamptz not null default now(),
        expires_at timestamptz not null,
        used_by integer references users(id) on delete set null,
        used_at timestamptz
    )
    """,
    """
    create table if not exists password_resets (
        code_hash text primary key,
        user_id integer not null references users(id) on delete cascade,
        created_at timestamptz not null default now(),
        expires_at timestamptz not null,
        used_at timestamptz
    )
    """,
    """
    create table if not exists user_state (
        user_id integer primary key references users(id) on delete cascade,
        data jsonb not null,
        revision integer not null check (revision > 0),
        client_saved_at timestamptz,
        updated_at timestamptz not null default now()
    )
    """,
    """
    create table if not exists user_history (
        user_id integer not null references users(id) on delete cascade,
        revision integer not null,
        data jsonb not null,
        client_saved_at timestamptz,
        saved_at timestamptz not null default now(),
        primary key (user_id, revision)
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
# Cookie не используются: сайт присылает токен в заголовке Authorization, поэтому любой origin безопасен.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "PUT", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=86400,
)


@app.middleware("http")
async def limit_body(request: Request, call_next):
    size = request.headers.get("content-length")
    if size and size.isdigit() and int(size) > MAX_BODY_BYTES:
        return JSONResponse({"detail": "Слишком большой объём записей."}, status_code=413)
    return await call_next(request)


# ---------- пароли, токены и защита от перебора ----------

def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N, r=8, p=1, dklen=32)
    return f"scrypt${SCRYPT_N}$8$1${_b64(salt)}${_b64(digest)}"


def check_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, digest = stored.split("$")
        want = _unb64(digest)
        got = hashlib.scrypt(password.encode(), salt=_unb64(salt), n=int(n), r=int(r), p=int(p), dklen=len(want))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(got, want)


# сравнивается с паролем, когда email не найден: ответ занимает столько же времени
DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


def code_hash(code: str) -> str:
    """Токены, приглашения и коды сброса хранятся только как хеш."""
    return hashlib.sha256(code.encode()).hexdigest()


class Limiter:
    """Не больше limit неудачных попыток за window секунд с одного ключа: IP или email."""

    def __init__(self, limit: int, window: int):
        self.limit, self.window = limit, window
        self.hits: dict[str, deque] = defaultdict(deque)

    def _recent(self, key: str) -> deque:
        q, edge = self.hits[key], time.monotonic() - self.window
        while q and q[0] < edge:
            q.popleft()
        return q

    def check(self, key: str) -> None:
        if len(self._recent(key)) >= self.limit:
            raise HTTPException(429, "Слишком много неудачных попыток. Подожди 15 минут и попробуй снова.")

    def fail(self, key: str) -> None:
        self._recent(key).append(time.monotonic())

    def clear(self, key: str) -> None:
        self.hits.pop(key, None)


# с одного IP пробуют чаще: группа в одной сети выходит в интернет с одного адреса
by_email = Limiter(limit=10, window=15 * 60)
by_ip = Limiter(limit=40, window=15 * 60)


def client_ip(request: Request) -> str:
    # Render ставит адрес клиента первым в X-Forwarded-For
    forwarded = request.headers.get("x-forwarded-for", "")
    return (forwarded.split(",")[0].strip() or (request.client.host if request.client else "?"))


def clean_email(email: str) -> str:
    email = email.strip().lower()
    if len(email) > 254 or not EMAIL_RE.match(email):
        raise HTTPException(400, "Проверь email: он должен выглядеть как name@example.com.")
    return email


def clean_name(name: str) -> str:
    name = " ".join(name.split())
    if not 1 <= len(name) <= 60:
        raise HTTPException(400, "Имя — от 1 до 60 символов.")
    return name


def check_new_password(password: str) -> None:
    if not 8 <= len(password) <= 200:
        raise HTTPException(400, "Пароль — от 8 до 200 символов.")


# ---------- текущий пользователь ----------

@dataclass
class User:
    id: int
    email: str
    name: str
    is_admin: bool
    legacy: bool
    created_at: datetime
    token_hash: str

    def public(self) -> dict:
        return {"id": self.id, "email": self.email, "name": self.name, "is_admin": self.is_admin,
                "legacy": self.legacy, "created_at": iso(self.created_at)}


def current_user(request: Request) -> User:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise HTTPException(401, "Войди в аккаунт.")
    th = code_hash(token.strip())
    with db() as conn:
        row = conn.execute(
            """
            select u.id, u.email, u.name, u.is_admin, u.legacy, u.created_at, s.last_used_at < now() - interval '10 minutes'
            from sessions s join users u on u.id = s.user_id
            where s.token_hash = %s and s.expires_at > now() and u.is_active
            """,
            (th,),
        ).fetchone()
        if not row:
            raise HTTPException(401, "Сессия закончилась: войди снова.")
        if row[6]:  # продлеваем сессию и отмечаем активность не чаще раза в 10 минут
            conn.execute(
                "update sessions set last_used_at = now(), expires_at = now() + make_interval(days => %s)"
                " where token_hash = %s",
                (SESSION_DAYS, th),
            )
            conn.execute("update users set last_seen_at = now() where id = %s", (row[0],))
    return User(*row[:6], token_hash=th)


def admin_user(user: User = Depends(current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(403, "Это может только администратор.")
    return user


def open_session(conn, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    conn.execute(
        "insert into sessions (token_hash, user_id, expires_at) values (%s, %s, now() + make_interval(days => %s))",
        (code_hash(token), user_id, SESSION_DAYS),
    )
    conn.execute("update users set last_seen_at = now() where id = %s", (user_id,))
    return token


def load_user(conn, user_id: int) -> User:
    row = conn.execute(
        "select id, email, name, is_admin, legacy, created_at from users where id = %s", (user_id,)
    ).fetchone()
    return User(*row, token_hash="")


def adopt_legacy(conn, user_id: int) -> None:
    """Записи, которые хранились в базе до появления аккаунтов, становятся записями администратора."""
    conn.execute("update users set legacy = true where id = %s", (user_id,))
    if conn.execute("select to_regclass('roadmap_state')").fetchone()[0] is None:
        return
    conn.execute(
        "insert into user_state (user_id, data, revision, client_saved_at, updated_at)"
        " select %s, data, revision, client_saved_at, updated_at from roadmap_state where id = 1"
        " on conflict (user_id) do nothing",
        (user_id,),
    )
    if conn.execute("select to_regclass('roadmap_history')").fetchone()[0] is not None:
        conn.execute(
            "insert into user_history (user_id, revision, data, client_saved_at, saved_at)"
            " select %s, revision, data, client_saved_at, saved_at from roadmap_history"
            " on conflict do nothing",
            (user_id,),
        )


def bootstrap_code(code: str) -> bool:
    expected = os.environ.get("ADMIN_INVITE", "").strip()
    return bool(expected) and hmac.compare_digest(code.encode(), expected.encode())


def has_admin(conn) -> bool:
    return conn.execute("select exists (select 1 from users where is_admin)").fetchone()[0]


def iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


# ---------- служебное ----------

# HEAD тоже разрешён: так проверяют адрес мониторинги вроде UptimeRobot.
@app.api_route("/", methods=["GET", "HEAD"])
def root():
    return {"service": "python-backend-quest-api", "docs": "/docs"}


@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    with db() as conn:
        conn.execute("select 1")
    return {"ok": True}


# ---------- вход, регистрация, сброс пароля ----------

class RegisterRequest(BaseModel):
    code: str = Field(max_length=200)
    email: str = Field(max_length=300)
    name: str = Field(max_length=200)
    password: str = Field(max_length=300)


class LoginRequest(BaseModel):
    email: str = Field(max_length=300)
    password: str = Field(max_length=300)


class ResetRequest(BaseModel):
    code: str = Field(max_length=200)
    password: str = Field(max_length=300)


@app.get("/api/invites/{code}")
def check_invite(code: str, request: Request):
    """Сайт проверяет приглашение до того, как показать форму регистрации."""
    ip = client_ip(request)
    by_ip.check(ip)
    with db() as conn:
        if bootstrap_code(code) and not has_admin(conn):
            return {"ok": True, "admin": True, "note": ""}
        row = conn.execute(
            "select note from invites where code_hash = %s and used_by is null and expires_at > now()",
            (code_hash(code),),
        ).fetchone()
    if not row:
        by_ip.fail(ip)
        raise HTTPException(404, "Приглашение недействительно: оно уже использовано, отозвано или истекло.")
    return {"ok": True, "admin": False, "note": row[0]}


@app.post("/api/auth/register")
def register(body: RegisterRequest, request: Request):
    ip = client_ip(request)
    by_ip.check(ip)
    email, name = clean_email(body.email), clean_name(body.name)
    check_new_password(body.password)
    with db() as conn, conn.transaction():
        conn.execute("select pg_advisory_xact_lock(%s)", (ACCOUNTS_LOCK_ID,))
        admin = bootstrap_code(body.code) and not has_admin(conn)
        invite = None
        if not admin:
            invite = conn.execute(
                "select id from invites where code_hash = %s and used_by is null and expires_at > now() for update",
                (code_hash(body.code),),
            ).fetchone()
            if not invite:
                by_ip.fail(ip)
                raise HTTPException(400, "Приглашение недействительно: оно уже использовано, отозвано или истекло.")
        if conn.execute("select 1 from users where email = %s", (email,)).fetchone():
            raise HTTPException(409, "Этот email уже зарегистрирован. Войди или попроси администратора сбросить пароль.")
        user_id = conn.execute(
            "insert into users (email, name, password_hash, is_admin) values (%s, %s, %s, %s) returning id",
            (email, name, hash_password(body.password), admin),
        ).fetchone()[0]
        if invite:
            conn.execute("update invites set used_by = %s, used_at = now() where id = %s", (user_id, invite[0]))
        if admin:
            adopt_legacy(conn, user_id)
        token = open_session(conn, user_id)
        user = load_user(conn, user_id)
    return {"token": token, "user": user.public()}


@app.post("/api/auth/login")
def login(body: LoginRequest, request: Request):
    ip, email = client_ip(request), body.email.strip().lower()
    by_ip.check(ip)
    by_email.check(email)
    with db() as conn, conn.transaction():
        row = conn.execute(
            "select id, password_hash, is_active from users where email = %s", (email,)
        ).fetchone()
        ok = check_password(body.password, row[1] if row else DUMMY_HASH) and row is not None
        if not ok:
            by_ip.fail(ip)
            by_email.fail(email)
            raise HTTPException(400, "Неверный email или пароль.")
        if not row[2]:
            raise HTTPException(403, "Аккаунт отключён. Напиши администратору группы.")
        by_email.clear(email)
        token = open_session(conn, row[0])
        user = load_user(conn, row[0])
    return {"token": token, "user": user.public()}


@app.post("/api/auth/logout")
def logout(user: User = Depends(current_user)):
    with db() as conn:
        conn.execute("delete from sessions where token_hash = %s", (user.token_hash,))
    return {"ok": True}


@app.get("/api/reset/{code}")
def check_reset(code: str, request: Request):
    ip = client_ip(request)
    by_ip.check(ip)
    with db() as conn:
        row = conn.execute(
            "select u.name, u.email from password_resets r join users u on u.id = r.user_id"
            " where r.code_hash = %s and r.used_at is null and r.expires_at > now() and u.is_active",
            (code_hash(code),),
        ).fetchone()
    if not row:
        by_ip.fail(ip)
        raise HTTPException(404, "Ссылка для сброса пароля недействительна: она уже использована или истекла.")
    return {"ok": True, "name": row[0], "email": row[1]}


@app.post("/api/auth/reset")
def reset_password(body: ResetRequest, request: Request):
    ip = client_ip(request)
    by_ip.check(ip)
    check_new_password(body.password)
    with db() as conn, conn.transaction():
        row = conn.execute(
            "select r.user_id from password_resets r join users u on u.id = r.user_id"
            " where r.code_hash = %s and r.used_at is null and r.expires_at > now() and u.is_active for update of r",
            (code_hash(body.code),),
        ).fetchone()
        if not row:
            by_ip.fail(ip)
            raise HTTPException(400, "Ссылка для сброса пароля недействительна: она уже использована или истекла.")
        conn.execute("update password_resets set used_at = now() where code_hash = %s", (code_hash(body.code),))
        conn.execute("update users set password_hash = %s where id = %s", (hash_password(body.password), row[0]))
        conn.execute("delete from sessions where user_id = %s", (row[0],))  # выход на всех устройствах
        token = open_session(conn, row[0])
        user = load_user(conn, row[0])
    return {"token": token, "user": user.public()}


# ---------- свой аккаунт ----------

class ProfileRequest(BaseModel):
    name: str = Field(max_length=200)


class PasswordRequest(BaseModel):
    current: str = Field(max_length=300)
    new: str = Field(max_length=300)


@app.get("/api/me")
def me(user: User = Depends(current_user)):
    return user.public()


@app.patch("/api/me")
def update_me(body: ProfileRequest, user: User = Depends(current_user)):
    name = clean_name(body.name)
    with db() as conn:
        conn.execute("update users set name = %s where id = %s", (name, user.id))
        return load_user(conn, user.id).public()


@app.post("/api/me/password")
def change_password(body: PasswordRequest, user: User = Depends(current_user)):
    check_new_password(body.new)
    with db() as conn, conn.transaction():
        stored = conn.execute("select password_hash from users where id = %s", (user.id,)).fetchone()[0]
        if not check_password(body.current, stored):
            raise HTTPException(400, "Текущий пароль неверный.")
        conn.execute("update users set password_hash = %s where id = %s", (hash_password(body.new), user.id))
        # другие устройства выходят из аккаунта, это остаётся
        conn.execute("delete from sessions where user_id = %s and token_hash <> %s", (user.id, user.token_hash))
    return {"ok": True}


# ---------- администратор: приглашения и ученики ----------

class InviteRequest(BaseModel):
    note: str = Field(default="", max_length=200)
    days: int = Field(default=INVITE_DAYS, ge=1, le=60)


class UserUpdate(BaseModel):
    is_active: bool


@app.post("/api/admin/invites")
def create_invite(body: InviteRequest, admin: User = Depends(admin_user)):
    code = secrets.token_urlsafe(16)
    with db() as conn:
        row = conn.execute(
            "insert into invites (code_hash, note, created_by, expires_at)"
            " values (%s, %s, %s, now() + make_interval(days => %s)) returning id, expires_at",
            (code_hash(code), " ".join(body.note.split()), admin.id, body.days),
        ).fetchone()
    # код показывается один раз: в базе остаётся только его хеш
    return {"id": row[0], "code": code, "note": body.note, "expires_at": iso(row[1])}


@app.get("/api/admin/invites")
def list_invites(admin: User = Depends(admin_user)):
    with db() as conn:
        rows = conn.execute(
            """
            select i.id, i.note, i.created_at, i.expires_at, i.used_at, u.name, u.email,
                   case when i.used_by is not null then 'used' when i.expires_at <= now() then 'expired' else 'active' end
            from invites i left join users u on u.id = i.used_by
            order by i.created_at desc limit 100
            """
        ).fetchall()
    return [
        {"id": r[0], "note": r[1], "created_at": iso(r[2]), "expires_at": iso(r[3]), "used_at": iso(r[4]),
         "used_by": {"name": r[5], "email": r[6]} if r[5] else None, "status": r[7]}
        for r in rows
    ]


@app.delete("/api/admin/invites/{invite_id}")
def revoke_invite(invite_id: int, admin: User = Depends(admin_user)):
    with db() as conn:
        gone = conn.execute("delete from invites where id = %s and used_by is null returning id", (invite_id,)).fetchone()
    if not gone:
        raise HTTPException(404, "Такого неиспользованного приглашения нет.")
    return {"ok": True}


@app.get("/api/admin/users")
def list_users(admin: User = Depends(admin_user)):
    with db() as conn:
        rows = conn.execute(
            "select id, email, name, is_admin, is_active, created_at, last_seen_at from users order by created_at"
        ).fetchall()
    return [
        {"id": r[0], "email": r[1], "name": r[2], "is_admin": r[3], "is_active": r[4],
         "created_at": iso(r[5]), "last_seen_at": iso(r[6])}
        for r in rows
    ]


@app.post("/api/admin/users/{user_id}/reset")
def create_reset(user_id: int, admin: User = Depends(admin_user)):
    code = secrets.token_urlsafe(16)
    with db() as conn, conn.transaction():
        if not conn.execute("select 1 from users where id = %s", (user_id,)).fetchone():
            raise HTTPException(404, "Такого ученика нет.")
        conn.execute("delete from password_resets where user_id = %s and used_at is null", (user_id,))
        row = conn.execute(
            "insert into password_resets (code_hash, user_id, expires_at)"
            " values (%s, %s, now() + make_interval(hours => %s)) returning expires_at",
            (code_hash(code), user_id, RESET_HOURS),
        ).fetchone()
    return {"code": code, "expires_at": iso(row[0])}


@app.patch("/api/admin/users/{user_id}")
def update_user(user_id: int, body: UserUpdate, admin: User = Depends(admin_user)):
    if user_id == admin.id:
        raise HTTPException(400, "Свой аккаунт администратор отключить не может.")
    with db() as conn, conn.transaction():
        found = conn.execute(
            "update users set is_active = %s where id = %s returning id", (body.is_active, user_id)
        ).fetchone()
        if not found:
            raise HTTPException(404, "Такого ученика нет.")
        if not body.is_active:
            conn.execute("delete from sessions where user_id = %s", (user_id,))
    return {"ok": True}


# ---------- записи ученика ----------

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


EMPTY = {"state": None, "revision": 0, "saved_at": None, "updated_at": None}


def snapshot(row) -> dict:
    data, revision, client_saved_at, updated_at = row
    return {"state": data, "revision": revision, "saved_at": iso(client_saved_at), "updated_at": iso(updated_at)}


@app.get("/api/state")
def get_state(user: User = Depends(current_user)):
    with db() as conn:
        row = conn.execute(
            "select data, revision, client_saved_at, updated_at from user_state where user_id = %s", (user.id,)
        ).fetchone()
    return snapshot(row) if row else EMPTY


@app.put("/api/state")
def put_state(body: SaveRequest, user: User = Depends(current_user)):
    check_state(body.state)
    with db() as conn, conn.transaction():
        conn.execute("select pg_advisory_xact_lock(%s, %s)", (WRITE_LOCK_ID, user.id))
        row = conn.execute(
            "select data, revision, client_saved_at, updated_at from user_state where user_id = %s", (user.id,)
        ).fetchone()
        current = row[1] if row else 0
        if body.base_revision != current:
            # другое устройство успело сохранить раньше: отдаём его версию, сайт решит, какая новее
            raise HTTPException(409, {"message": "В базе уже есть более новая версия.",
                                      **(snapshot(row) if row else EMPTY)})
        revision = current + 1
        data = body.state
        if NOTES_KEY not in data and row and isinstance(row[0].get(NOTES_KEY), dict):
            data = {**data, NOTES_KEY: row[0][NOTES_KEY]}
        saved = conn.execute(
            """
            insert into user_state (user_id, data, revision, client_saved_at, updated_at)
            values (%s, %s, %s, %s, now())
            on conflict (user_id) do update
                set data = excluded.data, revision = excluded.revision,
                    client_saved_at = excluded.client_saved_at, updated_at = now()
            returning updated_at
            """,
            (user.id, Jsonb(data), revision, body.saved_at),
        ).fetchone()
        # изменились только notes (набор текста): последняя версия истории обновляется, новая не добавляется
        last = conn.execute(
            "select revision, (data - %s) = (%s::jsonb - %s) from user_history where user_id = %s"
            " order by revision desc limit 1",
            (NOTES_KEY, Jsonb(data), NOTES_KEY, user.id),
        ).fetchone()
        if last and last[1]:
            conn.execute(
                "update user_history set revision = %s, data = %s, client_saved_at = %s, saved_at = now()"
                " where user_id = %s and revision = %s",
                (revision, Jsonb(data), body.saved_at, user.id, last[0]),
            )
        else:
            conn.execute(
                "insert into user_history (user_id, revision, data, client_saved_at) values (%s, %s, %s, %s)",
                (user.id, revision, Jsonb(data), body.saved_at),
            )
            # остаются последние HISTORY_KEEP версий и последняя версия каждого дня:
            # поток сохранений не вытеснит из истории прошлые дни
            conn.execute(
                "delete from user_history where user_id = %(u)s"
                " and revision not in (select revision from user_history where user_id = %(u)s"
                "                      order by revision desc limit %(keep)s)"
                " and revision not in (select max(revision) from user_history where user_id = %(u)s"
                "                      group by saved_at::date)",
                {"u": user.id, "keep": HISTORY_KEEP},
            )
    return {"revision": revision, "updated_at": iso(saved[0])}


@app.get("/api/history")
def list_history(limit: int = 20, daily: int = 30, user: User = Depends(current_user)):
    """Последние версии и последняя версия каждого из прошлых дней (не больше daily дней)."""
    limit = max(1, min(limit, HISTORY_KEEP))
    daily = max(0, min(daily, 366))
    with db() as conn:
        rows = conn.execute(
            """
            select revision, client_saved_at, saved_at,
                   (select count(*) from jsonb_object_keys(data -> 'days')) as days
            from user_history
            where user_id = %(u)s
              and (revision in (select revision from user_history where user_id = %(u)s
                                order by revision desc limit %(limit)s)
                   or revision in (select max(revision) from user_history where user_id = %(u)s
                                   group by saved_at::date order by 1 desc limit %(daily)s))
            order by revision desc
            """,
            {"u": user.id, "limit": limit, "daily": daily},
        ).fetchall()
    return [
        {"revision": r[0], "saved_at": iso(r[1]), "stored_at": iso(r[2]), "days": r[3]}
        for r in rows
    ]


@app.get("/api/history/{revision}")
def get_history(revision: int, user: User = Depends(current_user)):
    with db() as conn:
        row = conn.execute(
            "select data, revision, client_saved_at, saved_at from user_history where user_id = %s and revision = %s",
            (user.id, revision),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Такой версии нет в истории.")
    return snapshot(row)
