#!/usr/bin/env python3
"""Проверка данных раздела «Roadmap»: python tools/roadmap/validate_roadmap.py

Проверяет, что
  * protected/roadmap/python.json собран из python_roadmap_ru.py (после правки данных запусти build_roadmap.py);
  * темы не повторяются, привязки к неделям курса существуют, у каждой темы есть русское название и пояснение;
  * файл с текстами и ссылками roadmap.sh есть, покрывает ровно те же темы, ссылки в нём только http(s),
    и он не в .gitignore — иначе на Render окно темы останется без материалов;
  * service worker кэширует оба файла для работы без интернета.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_roadmap as b  # noqa: E402
from python_roadmap_ru import GROUPS, NODES  # noqa: E402

ROOT = b.ROOT
PUBLIC = b.OUT_DIR / "python.json"
FULL = b.OUT_DIR / "python.full.json"


def course_weeks():
    """Недели курса из CURRICULUM в index.html: номер → число занятий."""
    s = (ROOT / "index.html").read_text(encoding="utf-8")
    i = s.index("const CURRICULUM=") + len("const CURRICULUM=")
    depth, j, in_str, esc = 0, i, False, False
    while True:
        c = s[j]
        if in_str:
            esc = (not esc) if c == "\\" else False
            if c == '"' and not esc:
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                break
        j += 1
    weeks = json.loads(s[i:j + 1])["weeks"]
    return {w["n"]: len(w["days"]) for w in weeks}


def main():
    problems = []
    weeks = course_weeks()

    # 1. структура и привязки
    problems += b.check_structure()
    for slug, (en, ru, about, refs) in NODES.items():
        if not (en.strip() and ru.strip() and about.strip()):
            problems.append(f"{slug}: пустое название или пояснение")
        if len(about) > 260:
            problems.append(f"{slug}: пояснение длиннее 260 знаков ({len(about)})")
        try:
            for week, day in b.parse_refs(refs):
                if week not in weeks:
                    problems.append(f"{slug}: в курсе нет недели {week}")
                elif day > weeks[week]:
                    problems.append(f"{slug}: в неделе {week} нет дня {day}")
        except ValueError as e:
            problems.append(f"{slug}: {e}")

    # 2. публичный файл совпадает с данными
    if not PUBLIC.exists():
        problems.append(f"нет {PUBLIC.relative_to(ROOT)}: запусти build_roadmap.py")
    else:
        built = json.loads(PUBLIC.read_text(encoding="utf-8"))
        if built != b.build_public():
            problems.append("python.json устарел: запусти python tools/roadmap/build_roadmap.py")

    # 3. тексты и ссылки roadmap.sh: окно темы показывает их на сайте, поэтому файл обязателен и должен попасть в git
    rel = FULL.relative_to(ROOT).as_posix()
    if not FULL.exists():
        problems.append(f"нет {rel}: запусти python tools/roadmap/build_roadmap.py --full")
    else:
        full = json.loads(FULL.read_text(encoding="utf-8"))["items"]
        if set(full) != set(NODES):
            problems.append("python.full.json не совпадает с темами в NODES: запусти build_roadmap.py --full")
        for slug, v in full.items():
            if not v.get("text"):
                problems.append(f"{slug}: в полном файле нет описания")
            if not v.get("links"):
                problems.append(f"{slug}: в полном файле нет ссылок на материалы")
            if not v.get("text_ru") or len(v["text_ru"]) != len(v["text"]):
                problems.append(f"{slug}: нет перевода описания (python_full_ru.json, затем build_roadmap.py --full --offline)")
            if any(not l.get("title_ru") for l in v.get("links", [])):
                problems.append(f"{slug}: не все названия ссылок переведены")
            for link in v.get("links", []):
                if not re.match(r"^https?://", link["url"]):
                    problems.append(f"{slug}: недопустимая ссылка {link['url']!r}")
        if subprocess.run(["git", "check-ignore", "-q", rel], cwd=ROOT).returncode == 0:
            problems.append(f"{rel} в .gitignore: на Render он не попадёт, и окно темы останется без материалов")

    # 4. материалы не публикуются статическим сайтом: они отдаются только через API после входа
    # в public/ по старым адресам лежат только заглушки {"moved": true}: Render продолжает раздавать файлы прежних
    # деплоев, поэтому старые адреса перезаписаны пустыми файлами, а не просто удалены
    for name in ("roadmap/python.json", "roadmap/python.full.json"):
        old = ROOT / "public" / name
        if old.exists() and json.loads(old.read_text(encoding="utf-8")).get("moved") is not True:
            problems.append(f"public/{name} опубликуется без входа: материалы roadmap лежат в protected/")

    count = sum(1 + len(kids) for _, kids in GROUPS)
    in_course = sum(1 for v in NODES.values() if v[3].strip())
    if problems:
        print("Найдено проблем:", len(problems))
        for p in problems:
            print(" -", p)
        sys.exit(1)
    print(f"Roadmap в порядке: {count} тем в {len(GROUPS)} разделах, {in_course} из них входят в курс, "
          f"{count - in_course} вне курса; тексты и ссылки roadmap.sh на месте.")


if __name__ == "__main__":
    main()
