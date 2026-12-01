#!/usr/bin/env python3
"""Проверка данных раздела «Roadmap»: python tools/roadmap/validate_roadmap.py

Проверяет, что
  * public/roadmap/python.json собран из python_roadmap_ru.py (после правки данных запусти build_roadmap.py);
  * темы не повторяются, привязки к неделям курса существуют, у каждой темы есть русское название и пояснение;
  * полный файл roadmap.sh (если он есть) покрывает ровно те же темы и ссылки в нём только http(s);
  * полный файл не отслеживается git и игнорируется, то есть не попадёт на Render;
  * service worker кэширует public/roadmap/python.json.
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

    # 3. полный файл (необязательный, только локально)
    rel = FULL.relative_to(ROOT).as_posix()
    if FULL.exists():
        full = json.loads(FULL.read_text(encoding="utf-8"))["items"]
        if set(full) != set(NODES):
            problems.append("python.full.json не совпадает с темами в NODES: запусти build_roadmap.py --full")
        for slug, v in full.items():
            if not v.get("text"):
                problems.append(f"{slug}: в полном файле нет описания")
            for link in v.get("links", []):
                if not re.match(r"^https?://", link["url"]):
                    problems.append(f"{slug}: недопустимая ссылка {link['url']!r}")
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=ROOT, capture_output=True).returncode == 0
        ignored = subprocess.run(["git", "check-ignore", "-q", rel], cwd=ROOT).returncode == 0
        if tracked:
            problems.append(f"{rel} лежит в git: это тексты roadmap.sh, их нельзя публиковать (git rm --cached {rel})")
        if not ignored:
            problems.append(f"{rel} не в .gitignore: он может случайно попасть на Render")

    # 4. офлайн
    if "roadmap/python.json" not in (ROOT / "public" / "sw.js").read_text(encoding="utf-8"):
        problems.append("public/sw.js не кэширует roadmap/python.json")

    count = sum(1 + len(kids) for _, kids in GROUPS)
    in_course = sum(1 for v in NODES.values() if v[3].strip())
    if problems:
        print("Найдено проблем:", len(problems))
        for p in problems:
            print(" -", p)
        sys.exit(1)
    print(f"Roadmap в порядке: {count} тем в {len(GROUPS)} разделах, {in_course} из них входят в курс, "
          f"{count - in_course} вне курса; полный файл: {'есть' if FULL.exists() else 'нет (так и должно быть на Render)'}.")


if __name__ == "__main__":
    main()
