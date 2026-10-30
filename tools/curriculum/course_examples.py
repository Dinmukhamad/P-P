"""Additional technology examples for days whose syntax differs substantially."""
EXAMPLES={
(7,2):('python','''# rules.py
def reward(score):
    return 5 if score >= 80 else 0

# app.py (это второй файл)
# from rules import reward
# if __name__ == "__main__":
#     print(reward(int(input())))''','Сначала создай два файла. Импорт модуля определяет функцию; вызов выполняет её. Проверь импорт отдельной командой, затем прямой запуск.'),
(8,1):('python','''operators = {1: {"name": "Dana", "score": 80}}
print(operators.get(9))
operators[1]["score"] = 85
print(operators[1]["score"])''','get возвращает None для отсутствующего id. Изменение вложенного score не создаёт нового оператора.'),
(8,2):('python','''issued = {1, 2}
requested = {2, 3, 3}
print(sorted(requested - issued))
print(2 in issued)''','Повторы удаляются при создании множества. sorted нужен только для определённого порядка отчёта.'),
(9,3):('python','''def read_score(text):
    try:
        value = int(text)
    except ValueError:
        return None
    return value if 0 <= value <= 100 else None

print(read_score("x"))
print(read_score("100"))''','Перехват относится к преобразованию, а диапазон проверяется отдельно. Неверный тип кода программиста не должен исчезать под широким except.'),
(10,2):('python','''class Counter:
    def __init__(self):
        self.value = 0

    def increment(self):
        self.value += 1
        return self.value

a, b = Counter(), Counter()
print(a.increment(), b.value)''','self относится к конкретному экземпляру. Значение b остаётся нулём после изменения a.'),
(11,3):('python','''import pytest

@pytest.fixture
def scores():
    return [80, 90]

def test_append_is_local(scores):
    scores.append(100)
    assert len(scores) == 3

def test_new_list(scores):
    assert scores == [80, 90]''','По умолчанию fixture вызывается для каждого теста, поэтому второй тест получает новый список независимо от порядка запуска.'),
(16,2):('sql','SELECT id FROM operators WHERE score IS NULL;\nSELECT id FROM operators WHERE score >= 80 ORDER BY id;','Сначала выпиши обе ожидаемые таблицы по seed. score = NULL не эквивалентно IS NULL.'),
(16,3):('sql','SELECT id, score FROM operators\nORDER BY score DESC NULLS LAST, id ASC\nLIMIT 2 OFFSET 0;','NULLS LAST закрепляет положение неизвестных оценок. id делает порядок равных score устойчивым.'),
(16,4):('sql','BEGIN;\nUPDATE operators SET score=81 WHERE id=1;\nSELECT id, score FROM operators WHERE id=1;\nROLLBACK;','UPDATE должен затронуть одну выбранную строку. После rollback проверь прежний score повторным SELECT.'),
(17,2):('sql','SELECT o.id, COUNT(l.id) AS events\nFROM operators o LEFT JOIN ledger l ON l.operator_id=o.id\nGROUP BY o.id ORDER BY o.id;','COUNT(l.id) даст ноль для оператора без события; COUNT(*) посчитает сохранённую левую строку.'),
(17,3):('sql','SELECT operator_id, SUM(amount) AS total\nFROM ledger GROUP BY operator_id\nHAVING SUM(amount)>=10 ORDER BY operator_id;','WHERE работает до SUM. HAVING здесь выбирает операторов по итоговой сумме.'),
(21,2):('python','''from typing import Annotated
from fastapi import FastAPI, Path, Query

app = FastAPI()

@app.get("/example/{item_id}")
def example(item_id: Annotated[int, Path(gt=0)], limit: Annotated[int, Query(ge=1, le=100)] = 10):
    return {"id": item_id, "limit": limit}''','item_id берётся из пути, limit из query. Отсутствующий limit получает 10, выход за границу приводит к ошибке валидации.'),
(21,3):('python','''from pydantic import BaseModel, Field, ValidationError

class ScoreInput(BaseModel):
    score: int = Field(strict=True, ge=0, le=100)

print(ScoreInput(score=80).model_dump())
try:
    ScoreInput(score="80")
except ValidationError:
    print("invalid")''','strict=True в этом учебном контракте запрещает преобразование строки в int. Проверь также True, 0 и 100.'),
(21,4):('python','''from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class PublicUser(BaseModel):
    id: int
    name: str

@app.get("/example", response_model=PublicUser)
def example():
    return {"id": 1, "name": "Dana", "password_hash": "demo-only"}''','Публичная схема ограничивает ответ id и name. Через TestClient проверь, что password_hash отсутствует, а не только что имя правильное.'),
(23,2):('python','''from sqlalchemy import String, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class ExampleOperator(Base):
    __tablename__ = "example_operators"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40))

statement = select(ExampleOperator).where(ExampleOperator.name == "Dana")
print(statement)''','Это описание таблицы и запроса, а не автоматическая миграция схемы. Сопоставь WHERE и выбранные поля с SQL.'),
(23,3):('python','''# engine и ExampleOperator созданы в предыдущем учебном примере.
from sqlalchemy.orm import Session

# with Session(engine) as session:
#     with session.begin():
#         row = ExampleOperator(name="Dana")
#         session.add(row)
#         session.flush()
#         # row.id доступен; commit будет при успешном выходе.
#         # Исключение здесь откатит транзакцию.''','Вставь блок в свой учебный пример после engine и модели. Сначала проверь успех, затем намеренное исключение после flush и отсутствие строки в новой сессии.'),
(25,1):('python','''# get_engine() — твоя конфигурация из предыдущей недели.
from sqlalchemy.orm import Session

def session_dependency():
    with Session(get_engine()) as session:
        yield session''','Здесь get_engine — настроенная функция учебного проекта из предыдущей недели. Покажи освобождение Session при успешном запросе и исключении; это одна и та же граница ресурса.'),
(25,4):('python','''# app и исходная dependency определены в твоём учебном приложении.
# def fake_limit():
#     return 3
# app.dependency_overrides[get_limit] = fake_limit
# try:
#     response = client.get("/example")
#     assert response.json() == {"limit": 3}
# finally:
#     app.dependency_overrides.clear()''','Подмена ключуется самой функцией get_limit, а не строкой с её именем. Очистка в finally работает и при упавшем assert.'),
(31,4):('sql','SELECT operator_id, SUM(amount) AS total\nFROM ledger GROUP BY operator_id\nORDER BY total DESC, operator_id ASC;','Формула рейтинга здесь — сумма amount; id разрешает порядок одинаковых итогов. Номера мест определяй отдельным согласованным правилом.'),
(33,4):('python','''from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"])
''','Это учебный доверенный origin. CORS ограничивает браузерный доступ к ответам; проверка пользователя и прав остаётся отдельной.'),
(34,3):('yaml','''services:
  db:
    image: postgres:16
    environment:
      POSTGRES_DB: pulse_training
      POSTGRES_USER: training
      POSTGRES_PASSWORD: ${TRAINING_DB_PASSWORD:?set training password}
    volumes:
      - training_pg:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U training -d pulse_training"]
      interval: 5s
      timeout: 3s
      retries: 10
  api:
    build: .
    ports: ["8000:8000"]
    environment:
      DATABASE_URL: ${TRAINING_APP_DATABASE_URL:?use db hostname}
    depends_on:
      db:
        condition: service_healthy
volumes:
  training_pg:''','Учебный DATABASE_URL приложения должен указывать на db:5432 с нужным драйвером. Файл .env локальный и исключён из Git; Compose healthcheck не заменяет миграции.'),
(35,1):('yaml','''name: training-tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: python -m pip install -r requirements-dev.txt
      - run: python -m pytest -q --junitxml=test-results.xml''','Используй существующий файл зафиксированных dev-зависимостей учебного проекта. Падение pytest должно завершать job ошибкой; до integration-тестов следующего занятия добавь отдельную БД и миграции.'),
(37,3):('python','''import asyncio

async def limited(value, semaphore):
    async with semaphore:
        await asyncio.sleep(0.01)
        return value

async def main():
    semaphore = asyncio.Semaphore(2)
    async with asyncio.timeout(1):
        print(await asyncio.gather(*(limited(i, semaphore) for i in range(5))))

if __name__ == "__main__":
    asyncio.run(main())''','Одновременно внутри защищённой области не больше двух задач. Таймаут ограничивает весь блок; не подменяй await блокирующим sleep.'),
(38,2):('python','''from flask import Flask, request
app = Flask(__name__)

@app.get("/example")
def example():
    try:
        limit = int(request.args.get("limit", "10"))
    except ValueError:
        return {"error": "INVALID_LIMIT"}, 422
    if not 1 <= limit <= 100:
        return {"error": "INVALID_LIMIT"}, 422
    return {"limit": limit}''','query приходит строкой. Явно проверь преобразование и диапазон; автоматической Pydantic-схемы здесь нет.'),
(38,4):('python','''from flask import Blueprint, Flask
api = Blueprint("api", __name__, url_prefix="/api")

@api.get("/health")
def health():
    return {"status": "ok"}

def create_app():
    app = Flask(__name__)
    app.register_blueprint(api)
    return app''','После регистрации полный путь — /api/health. Отдельный Blueprint не запускает HTTP-приложение.'),
}
