#!/usr/bin/env python3
"""Сборка вкладки «Уроки»: python tools/lessons/build_lessons.py

Пишет protected/lessons/index.json (оглавление) и protected/lessons/<id>.json (уроки).
Тексты, вопросы и задачи написаны здесь. Ответы вопросов «что выведет» получаются запуском кода, а эталонные
решения задач прогоняются по всем тестам: если что-то не сходится, сборка падает.

Оглавление повторяет структуру курса, по которой учится владелец (разделы 2–16); разделы 2–8 пройдены.
Уроки курса Stepik «Поколение Python» собираются из tools/stepik (см. stepik_lessons.py); к уроку 9.2 в конце добавляются
собственные тренажёр, вопросы и задачи этого файла. Урок без шагов ведёт к неделе основного курса (поле week).
"""
import contextlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "protected" / "lessons"

# --- оглавление: (номер раздела, название, пройден, [(номер урока, название, неделя курса или None)]) ----------
OUTLINE = [
    (2, "Ввод-вывод данных", True, [("2.1", "Введение. Знакомство с Python", 1), ("2.2", "Команды print() и input(), переменные", 1),
        ("2.3", "Параметры sep и end, PEP 8", 1), ("2.4", "Целочисленная арифметика. Часть 1", 1), ("2.5", "Целочисленная арифметика. Часть 2", 1)]),
    (3, "Итоговая работа на ввод-вывод", True, [("3.1", "Часть 1", 1), ("3.2", "Часть 2", 1)]),
    (4, "Условный оператор", True, [("4.1", "Выбор из двух", 1), ("4.2", "Логические операции", 1), ("4.3", "Вложенные и каскадные условия", 1)]),
    (5, "Итоговая работа на условный оператор", True, [("5.1", "Задачи на программирование", 1)]),
    (6, "Типы данных", True, [("6.1", "Числовые типы: int, float", 1), ("6.2", "Строковый тип данных", 4), ("6.3", "Модуль math", 1)]),
    (7, "Циклы for и while", True, [("7.1", "Цикл for", 2), ("7.2", "Цикл for: функция range", 2), ("7.3", "Частые сценарии. Часть 1", 2),
        ("7.4", "Частые сценарии. Часть 2", 2), ("7.5", "Цикл while", 3), ("7.6", "Обработка цифр числа", 3), ("7.7", "break, continue и else", 3),
        ("7.8", "Поиск ошибок и ревью кода", 3), ("7.9", "Вложенные циклы. Часть 1", 3), ("7.10", "Вложенные циклы. Часть 2", 3)]),
    (8, "Итоговая работа на циклы", True, [("8.1", "Часть 1", 3), ("8.2", "Часть 2", 3)]),
    (9, "Строковый тип данных", False, [("9.1", "Индексация", 4), ("9.2", "Срезы", 4), ("9.3", "Методы строк. Часть 1", 4),
        ("9.4", "Методы строк. Часть 2", 4), ("9.5", "Методы строк. Часть 3", 4), ("9.6", "Форматирование строк", 4),
        ("9.7", "Строки в памяти и таблица символов Unicode", 4), ("9.8", "Сравнение строк", 4)]),
    (10, "Итоговая работа на строки", False, [("10.1", "Часть 1", 4), ("10.2", "Часть 2", 4)]),
    (11, "Списки", False, [("11.1", "Введение в списки", 5), ("11.2", "Основы работы со списками", 5), ("11.3", "Методы списков. Часть 1", 5),
        ("11.4", "Вывод элементов списка", 5), ("11.5", "Методы строк: split(), join()", 4), ("11.6", "Методы списков. Часть 2", 5),
        ("11.7", "Списочные выражения", 8), ("11.8", "Сортировка списков", 5)]),
    (12, "Итоговая работа на списки", False, [("12.1", "Часть 1", 5), ("12.2", "Часть 2", 5)]),
    (13, "Функции", False, [("13.1", "Функции без параметров", 6), ("13.2", "Функции с параметрами", 6), ("13.3", "Локальные и глобальные переменные", 6),
        ("13.4", "Функции с возвратом значения. Часть 1", 6), ("13.5", "Функции с возвратом значения. Часть 2", 6),
        ("13.6", "Функции с возвратом значения. Часть 3", 6)]),
    (14, "Итоговая работа на функции", False, [("14.1", "Задачи на программирование", 6)]),
    (15, "Работа над мини-проектом", False, [("15.1", "Модуль random", None), ("15.2", "Числовая угадайка", None), ("15.3", "Магический шар 8", None),
        ("15.4", "Генератор безопасных паролей", None), ("15.5", "Шифр Цезаря", None), ("15.6", "Калькулятор систем счисления", None),
        ("15.7", "Угадайка слов", None)]),
    (16, "Новые возможности Python", False, [("16.1", "Об этом модуле", None), ("16.2", "Python 3.14", None), ("16.3", "Python 3.15", None)]),
]


def run(code, stdin=""):
    """Запускает фрагмент и возвращает напечатанное."""
    buf, old = io.StringIO(), sys.stdin
    sys.stdin = io.StringIO(stdin)
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(code, "<урок>", "exec"), {"__name__": "__main__"})
    finally:
        sys.stdin = old
    return buf.getvalue().rstrip("\n")


def say(title, text, code=None):
    step = {"type": "theory", "title": title, "text": text}
    if code:
        step["code"], step["out"] = code, run(code)
    return step


def predict(title, code, explain):
    """Вопрос «что выведет»: ответ получается запуском кода."""
    return {"type": "predict", "title": title, "code": code, "answer": run(code), "explain": explain}


def choice(title, question, options, right, explain):
    return {"type": "choice", "title": title, "question": question, "options": options, "right": right, "explain": explain}


def task(title, text, inp, out, samples, solution, hints):
    """Задача с автотестами. samples — входы; ожидаемый вывод получается эталонным решением. Первые два теста видны."""
    tests = [{"in": s, "out": run(solution, s), "shown": k < 2} for k, s in enumerate(samples)]
    return {"type": "task", "title": title, "text": text, "input": inp, "output": out, "tests": tests,
            "starter": "s = input()\n", "solution": solution, "hints": hints}


SLICES = {
    "id": "9-2",
    "num": "9.2",
    "title": "Срезы",
    "section": "Строковый тип данных",
    "goal": "Брать любую часть строки одним выражением: начало, конец, середину, каждую вторую букву, строку задом наперёд.",
    "steps": [
        say("Зачем нужны срезы",
            "Индекс `s[i]` достаёт **один** символ. Срез достаёт **кусок строки**: первые три буквы телефона, расширение файла, "
            "всё после знака `@`.\n\nЗапись среза: `s[a:b]` — символы с индекса `a` до индекса `b`, **не включая** `b`.",
            's = "Python"\nprint(s[0:2])\nprint(s[2:5])\nprint(s)'),
        say("Границы: почему конец не входит",
            "Удобно думать, что индексы стоят **между** буквами, а не на буквах:\n\n`| P | y | t | h | o | n |`\n`0   1   2   3   4   5   6`\n\n"
            "`s[1:4]` — режем по разрезам 1 и 4, получаем `yth`. Отсюда два правила:\n- длина куска равна `b - a`;\n"
            "- `s[:i] + s[i:]` всегда даёт исходную строку.",
            's = "Python"\nprint(s[1:4], len(s[1:4]))\nprint(s[:3] + s[3:])'),
        say("Пропущенные границы",
            "Если границу не писать, Python берёт «до конца»:\n- `s[:3]` — первые три символа;\n- `s[3:]` — всё начиная с индекса 3;\n"
            "- `s[:]` — вся строка (копия).",
            's = "backend"\nprint(s[:4])\nprint(s[4:])\nprint(s[:])'),
        say("Отрицательные индексы",
            "Отрицательный индекс считает **с конца**: `-1` — последний символ.\n- `s[-3:]` — последние три символа;\n"
            "- `s[:-3]` — всё, кроме последних трёх;\n- `s[1:-1]` — без первого и последнего.",
            's = "report.pdf"\nprint(s[-3:])\nprint(s[:-4])\nprint(s[1:-1])'),
        say("Срез не падает",
            "Индекс за границей даёт ошибку `IndexError`. **Срез ошибки не даёт**: он вернёт то, что есть, или пустую строку.\n\n"
            "Поэтому «первые 5 символов» безопасно брать даже у короткой строки.",
            's = "Ош"\nprint(s[:5])\nprint(repr(s[5:]))\nprint(len(s[10:20]))'),
        say("Шаг: третье число",
            "Полная запись среза — `s[a:b:step]`. Шаг говорит, **через сколько** брать символы:\n- `s[::2]` — каждый второй, начиная с первого;\n"
            "- `s[1::2]` — каждый второй, начиная со второго;\n- `s[2:9:3]` — с индекса 2 по 8 через три.",
            's = "0123456789"\nprint(s[::2])\nprint(s[1::2])\nprint(s[2:9:3])'),
        say("Отрицательный шаг: строка наоборот",
            "При шаге `-1` идём **справа налево**. Самое известное применение: `s[::-1]` — перевёрнутая строка.\n\n"
            "Если шаг отрицательный, начало должно быть **правее** конца, иначе получится пустая строка.",
            's = "Python"\nprint(s[::-1])\nprint(s[4:1:-1])\nprint(repr(s[1:4:-1]))'),
        say("Строку нельзя изменить",
            "Строки **неизменяемы**: `s[0] = \"p\"` вызовет `TypeError`. Новую строку собирают из срезов:\n\n"
            "`s[:i] + новый_символ + s[i+1:]` — замена символа по индексу `i`.\n\nСрез всегда создаёт **новую** строку, исходная не меняется.",
            's = "cat"\nt = "b" + s[1:]\nprint(t, s)'),
        say("Частые ошибки",
            "- Ждать, что `s[a:b]` включает `b`. Не включает.\n- Путать `s[-1]` (последний символ) и `s[:-1]` (всё, кроме последнего).\n"
            "- Писать `s[::-1]`, а потом ждать, что изменилась `s`. Результат нужно сохранить: `r = s[::-1]`.\n"
            "- Забывать, что при шаге `-1` порядок границ обратный."),
        {"type": "playground", "title": "Тренажёр срезов"},
        predict("Первые и последние", 's = "Karaganda"\nprint(s[:3], s[-3:])', "`s[:3]` — первые три, `s[-3:]` — последние три."),
        predict("Границы и длина", 's = "123456"\nprint(s[2:4])', "Берутся индексы 2 и 3; индекс 4 не входит."),
        predict("Шаг", 's = "abcdefg"\nprint(s[1:6:2])', "Индексы 1, 3, 5."),
        predict("Задом наперёд", 's = "level up"\nprint(s[::-1])', "Шаг -1 читает строку справа налево."),
        predict("За границей", 's = "abc"\nprint(s[2:100])', "Срез не падает: берёт то, что есть."),
        choice("Без первого и последнего", "Какой срез вернёт строку без первого и последнего символа?",
               ["s[1:]", "s[:-1]", "s[1:-1]", "s[-1:1]"], 2, "`1` — пропустить первый, `-1` — остановиться перед последним."),
        choice("Замена символа", "Как получить строку, где первая буква `s` заменена на `Z`?",
               ['s[0] = "Z"', '"Z" + s[1:]', 's.first("Z")', '"Z" + s[:1]'], 1, "Строки неизменяемы: собираем новую из `\"Z\"` и всего после первого символа."),
        task("Первые три", "Прочитай строку и выведи её первые три символа. Если строка короче, выведи всё, что есть.",
             "Одна строка.", "Не больше трёх первых символов.", ["Python\n", "Ош\n", "abc\n", "x\n", "hello world\n"],
             "s = input()\nprint(s[:3])\n",
             ["Нужен срез с пустым началом.", "Срез не падает на короткой строке.", "Запись: s[:3]."]),
        task("Без краёв", "Прочитай строку и выведи её без первого и последнего символа.",
             "Строка из двух и более символов.", "Строка без краёв (может быть пустой).", ["Python\n", "[ok]\n", "ab\n", "срезы\n", "12345\n"],
             "s = input()\nprint(s[1:-1])\n",
             ["Нужен срез с двумя границами.", "Последний символ имеет индекс -1.", "s[1:-1]."]),
        task("Хвост файла", "Дано имя файла с расширением из трёх букв. Выведи расширение.",
             "Имя файла, например report.pdf.", "Три последние буквы.", ["report.pdf\n", "photo.jpg\n", "a.b.txt\n", "x.csv\n"],
             "s = input()\nprint(s[-3:])\n",
             ["Считай с конца.", "Нужны три последних символа.", "s[-3:]."]),
        task("Через один", "Выведи символы строки, стоящие на чётных индексах (0, 2, 4, …), без пробелов между ними.",
             "Одна строка.", "Символы с чётными индексами.", ["abcdef\n", "Python\n", "a\n", "0123456789\n", "привет\n"],
             "s = input()\nprint(s[::2])\n",
             ["Пригодится шаг.", "Начало и конец можно не писать.", "s[::2]."]),
        task("Палиндром", "Палиндром читается одинаково слева направо и справа налево. Выведи YES, если строка палиндром, иначе NO.",
             "Строка из строчных букв без пробелов.", "YES или NO.", ["level\n", "python\n", "a\n", "abba\n", "abca\n", "казак\n"],
             's = input()\nif s == s[::-1]:\n    print("YES")\nelse:\n    print("NO")\n',
             ["Сравни строку с ней же, перевёрнутой.", "Переворот — шаг -1.", "if s == s[::-1]: ..."]),
        task("Две половины", "Поменяй местами половины строки. Если длина нечётная, первая половина должна быть длиннее на один символ.",
             "Одна непустая строка.", "Сначала вторая половина, затем первая.", ["abcdef\n", "abcde\n", "a\n", "Python!\n", "12\n"],
             "s = input()\nm = (len(s) + 1) // 2\nprint(s[m:] + s[:m])\n",
             ["Найди индекс разреза через len и //.", "Для нечётной длины разрез — (len(s) + 1) // 2.", "print(s[m:] + s[:m])."]),
        task("Замена по индексу", "Дана строка и номер позиции (с нуля). Замени символ на этой позиции на *.",
             "Строка, затем целое число i (0 ≤ i < длина).", "Новая строка.", ["secret\n0\n", "secret\n5\n", "abc\n1\n", "x\n0\n", "пароль\n3\n"],
             "s = input()\ni = int(input())\nprint(s[:i] + \"*\" + s[i + 1:])\n",
             ["Строку менять нельзя: собери новую.", "Три части: до i, звёздочка, после i.", 's[:i] + "*" + s[i+1:].']),
        {"type": "done", "title": "Итог урока"},
    ],
}

def with_ids(lesson):
    """Постоянные идентификаторы шагов: по ним хранятся отметки ученика (r — теория, g — тренажёр, q — вопрос, t — задача)."""
    letter = {"theory": "r", "playground": "g", "predict": "q", "choice": "q", "task": "t"}
    seen = {}
    for step in lesson["steps"]:
        kind = letter.get(step["type"])
        if kind:
            seen[kind] = seen.get(kind, 0) + 1
            step["id"] = f"{kind}{seen[kind]}"
    return lesson


LESSONS = {"9.2": with_ids(SLICES)}


def merge(course, own):
    """Уроки курса + собственные шаги: для урока из обоих источников свои шаги идут в конце, номера шагов продолжаются."""
    out = dict(course)
    for num, mine in own.items():
        if num not in out:
            out[num] = mine
            continue
        base = out[num]
        counters = {}
        for st in base["steps"]:
            k = st["id"][0]
            counters[k] = max(counters.get(k, 0), int(st["id"][1:]))
        extra = [{"type": "html", "title": "Тренажёр и дополнительные задачи",
                  "html": "<p>Дальше — собственные шаги этого сайта: тренажёр, вопросы «что выведет» и задачи на ту же тему.</p>"}]
        extra += [dict(st) for st in mine["steps"] if st["type"] not in ("theory", "done")]
        for st in extra:
            k = "r" if st["type"] == "html" else st["id"][0]
            counters[k] = counters.get(k, 0) + 1
            st["id"] = f"{k}{counters[k]}"
        base["steps"] = base["steps"] + extra
    return out


QUIZ = {"predict", "choice", "input", "matching", "sorting", "fill-blanks", "table"}


def counts(lesson):
    """Сколько в уроке задач и вопросов: по этим числам сайт считает прогресс, не загружая сам урок."""
    if not lesson:
        return {}
    steps = lesson["steps"]
    return {"tasks": sum(s["type"] == "task" for s in steps), "questions": sum(s["type"] in QUIZ for s in steps)}


def lesson_days():
    """{"9.2": ["w4d1"]}: занятия недель плана, практика которых — этот урок курса (поле stepik в protected/content/wNN.json)."""
    out = {}
    for f in sorted((ROOT / "protected" / "content").glob("w*.json")):
        w = json.loads(f.read_text(encoding="utf-8"))
        for d, day in enumerate(w["days"], 1):
            for num in day.get("stepik") or []:
                out.setdefault(num, []).append(f"w{w['week']}d{d}")
    return out


def build(all_lessons):
    days = lesson_days()
    sections = []
    for n, title, passed, lessons in OUTLINE:
        sections.append({"n": n, "title": title, "passed": passed, "lessons": [
            {"num": num, "title": t, "week": week, "ready": all_lessons.get(num, {}).get("id"), **counts(all_lessons.get(num)),
             **({"days": days[num]} if num in days and all_lessons.get(num) else {})}
            for num, t, week in lessons]})
    return {"version": 1, "sections": sections}


def check(lesson):
    """Эталоны должны проходить все тесты, а варианты ответов — быть согласованы."""
    problems = []
    for k, s in enumerate(lesson["steps"]):
        where = f"{lesson['num']} шаг {k + 1} «{s['title']}»"
        if s["type"] == "task":
            for t in s["tests"]:
                if run(s["solution"], t["in"]) != t["out"]:
                    problems.append(f"{where}: эталон не проходит тест {t['in']!r}")
            if not s["tests"][0]["shown"] or len(s["tests"]) < 4:
                problems.append(f"{where}: мало тестов")
        if s["type"] == "choice" and not 0 <= s["right"] < len(s["options"]):
            problems.append(f"{where}: неверный номер правильного варианта")
        if s["type"] == "predict" and not s["answer"].strip():
            problems.append(f"{where}: пустой ответ")
    return problems


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    sys.path.insert(0, str(ROOT / "tools" / "stepik"))
    import stepik_lessons
    nums = {num for _, _, _, ls in OUTLINE for num, _, _ in ls}
    problems = [f"урока {num} нет в оглавлении" for num in LESSONS if num not in nums]
    for lesson in LESSONS.values():
        problems += check(lesson)
    course, course_problems = stepik_lessons.build(OUTLINE)
    problems += course_problems
    if problems:
        sys.exit("Найдены проблемы:\n  " + "\n  ".join(problems))
    all_lessons = merge(course, LESSONS)
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*-*.json"):
        f.unlink()
    write(OUT / "index.json", build(all_lessons))
    for lesson in all_lessons.values():
        write(OUT / f"{lesson['id']}.json", lesson)
    kinds = [s["type"] for l in all_lessons.values() for s in l["steps"]]
    print(f"разделов: {len(OUTLINE)}, уроков в оглавлении: {len(nums)}, готовых: {len(all_lessons)}")
    print(f"шагов {len(kinds)}: теории {kinds.count('html') + kinds.count('theory')}, задач {kinds.count('task')}, "
          f"вопросов {len(kinds) - kinds.count('html') - kinds.count('theory') - kinds.count('task') - kinds.count('playground')}, "
          f"тренажёров {kinds.count('playground')}")


if __name__ == "__main__":
    main()
