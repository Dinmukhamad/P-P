"""Курс английского: программа для сайта из english/PLAN.md и проверка материалов недель.

python3 tools/english/build.py           собрать protected/english/program.json и проверить w*.json
python3 tools/english/build.py --links   ещё проверить, что видео и аудио уроков открываются (нужна сеть)

Заодно проверяет, что общие стили в public/english.html совпадают с index.html (tools/english/sync_style.py).

Тексты недель правятся в protected/english/wNN.json, слова игры — в protected/english/words.json,
программа — только в english/PLAN.md.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "english" / "PLAN.md"
OUT = ROOT / "protected" / "english"
WEEKS_TOTAL = 32


def section(text: str, title: str) -> str:
    """Текст раздела второго уровня «## N. title» до следующего такого раздела."""
    m = re.search(rf"^## \d+\. {re.escape(title)}.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        raise SystemExit(f"в PLAN.md нет раздела «{title}»")
    return m.group(1)


def worlds_table(text: str) -> dict[int, dict]:
    out = {}
    for row in section(text, "Миры").splitlines():
        m = re.match(r"\|\s*(\d)\. ([^|]+?)\s*\|\s*([\d–]+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", row)
        if m:
            n = int(m.group(1))
            out[n] = {"n": n, "title": m.group(2), "level": m.group(4) if m.group(4) != "—" else "", "can": m.group(5),
                      "weeks": [], "gate": "", "intro": []}
    return out


def build_program(text: str) -> dict:
    worlds = worlds_table(text)
    world = week = None
    for line in section(text, "Программа по неделям").splitlines():
        line = line.rstrip()
        if m := re.match(r"### Мир (\d)\. ", line):
            world, week = worlds[int(m.group(1))], None
        elif m := re.match(r"#### Неделя (\d+) · (.+)$", line):
            if world is None:
                raise SystemExit(f"неделя вне мира: {line}")
            week = {"n": int(m.group(1)), "title": m.group(2), "items": []}
            world["weeks"].append(week)
        elif world is None or not line or line == "---":
            continue
        elif line.startswith("- ") and week is not None:
            m = re.match(r"- \*\*([^*]+?):\*\*\s*(.*)$", line)
            week["items"].append({"k": m.group(1), "v": m.group(2)} if m else {"k": "", "v": line[2:]})
        elif line.startswith("**Ворота:**"):
            world["gate"] = line.removeprefix("**Ворота:**").strip()
        elif week is None:
            world["intro"].append(line)
    numbers = [w["n"] for x in worlds.values() for w in x["weeks"]]
    if numbers != list(range(1, WEEKS_TOTAL + 1)):
        raise SystemExit(f"в программе ожидались недели 1–{WEEKS_TOTAL} по порядку, а есть: {numbers}")
    return {"source": "english/PLAN.md", "worlds": [worlds[n] for n in sorted(worlds) if n > 0]}


def norm(s: str) -> str:
    return s.replace("’", "'").lower()


def check_choice(problems: list, where: str, q: dict) -> None:
    if not q.get("q") or len(q.get("opts", [])) < 2 or not 0 <= q.get("a", -1) < len(q.get("opts", [])):
        problems.append(f"{where}: вопрос без вариантов или с неверным номером ответа: {q.get('q')}")


def check_dictation(problems: list, where: str, lines: list, transcript: list) -> None:
    said = [norm(t) for _, t in transcript]
    for d in lines:
        if not any(norm(d) in t for t in said):
            problems.append(f"{where}: фразы диктанта нет в тексте: {d}")


def check_talk(problems: list, where: str, talk: dict) -> None:
    for key in ("title", "goal", "role", "opening", "opening_ru"):
        if not talk.get(key):
            problems.append(f"{where}: у разговора нет поля {key}")
    if not 3 <= talk.get("turns", 0) <= 20:
        problems.append(f"{where}: turns вне 3–20")


def check_grammar(problems: list, where: str, g: dict) -> None:
    if not g.get("title") or not g.get("rule") or not g.get("tasks"):
        problems.append(f"{where}: у грамматики нет названия, правила или упражнений")
        return
    for ex in g.get("examples", []):
        if len(ex) != 2 or not all(ex):
            problems.append(f"{where}: пример грамматики без перевода: {ex}")
    for t in g["tasks"]:
        kind = t.get("type")
        if kind == "choose":
            check_choice(problems, where, t)
        elif kind == "order":
            if len(t.get("words", [])) < 2 or not t.get("ru") or t.get("end", ".") not in (".", "?", "!"):
                problems.append(f"{where}: неполное задание «собери фразу»: {t.get('ru')}")
            if set(t.get("extra", [])) & set(t.get("words", [])):
                problems.append(f"{where}: лишняя плитка совпадает с нужной: {t.get('ru')}")
        elif kind == "type":
            if not t.get("ru") or not t.get("accept"):
                problems.append(f"{where}: у перевода нет ответа: {t.get('ru')}")
        else:
            problems.append(f"{where}: неизвестное упражнение {kind}")


def check_ide(problems: list, where: str, x: dict) -> None:
    if not x.get("title") or not x.get("intro") or not x.get("items"):
        problems.append(f"{where}: в блоке IDE нет названия, вступления или списка")
    for item in x.get("items", []):
        if len(item) != 3 or not item[0] or not item[1]:
            problems.append(f"{where}: строка IDE должна быть [англ., рус., пояснение]: {item}")
    for q in x.get("tasks", []):
        check_choice(problems, where, q)
    if not all(isinstance(line, str) and line.strip() for line in x.get("say", [])):
        problems.append(f"{where}: пустая фраза для чтения вслух")
    if "action" in x and not (x["action"].get("title") and x["action"].get("steps")):
        problems.append(f"{where}: у практики в IDE нет шагов")


def check_words(path: Path, weeks: dict[str, dict]) -> list[str]:
    """Слова игры: у каждого — перевод и пример, слова не повторяются, у каждого урока свой набор."""
    data, problems = json.loads(path.read_text(encoding="utf-8")), []
    seen, packs = {}, set()
    for pack in data["packs"]:
        if pack["id"] in packs or not pack.get("title") or len(pack.get("words", [])) < 5:
            problems.append(f"words.json: набор {pack['id']}: повтор, нет названия или меньше 5 слов")
        packs.add(pack["id"])
        for w in pack["words"]:
            if len(w) != 4 or not all(isinstance(x, str) and x.strip() for x in w):
                problems.append(f"words.json: {pack['id']}: нужно [слово, перевод, пример, перевод примера]: {w}")
                continue
            key = w[0].lower()
            if key in seen:
                problems.append(f"words.json: «{w[0]}» и в {seen[key]}, и в {pack['id']}")
            seen[key] = pack["id"]
    lesson_days = {d["id"] for week in weeks.values() for d in week.get("days", []) if d.get("kind") == "lesson"}
    with_pack = {p.get("day") for p in data["packs"] if p.get("day")}
    for day in sorted(lesson_days - with_pack):
        problems.append(f"words.json: у урока {day} нет набора слов (pack с day)")
    for day in sorted(with_pack - lesson_days):
        problems.append(f"words.json: набор для дня {day}, которого нет в неделях")
    return problems


def check_week(path: Path, program: dict) -> list[str]:
    data, problems = json.loads(path.read_text(encoding="utf-8")), []
    n = int(path.stem[1:])
    if data.get("week") != n:
        problems.append(f"{path.name}: week = {data.get('week')}")
    if n == 0:
        words = [v["w"] for v in data["vocab"]]
        if len(words) != len(set(words)):
            problems.append(f"{path.name}: слова повторяются")
        for v in data["vocab"]:
            check_choice(problems, path.name, {"q": v["w"], "opts": v["opts"], "a": v["a"]})
            if not 0 <= v["b"] < len(data["vocab_bands"]):
                problems.append(f"{path.name}: неизвестная частотная группа у {v['w']}")
        return problems
    title = next((w["title"] for x in program["worlds"] for w in x["weeks"] if w["n"] == n), None)
    if title != data.get("title"):
        problems.append(f"{path.name}: название «{data.get('title')}», а в плане «{title}»")
    ids = [d["id"] for d in data["days"]]
    if ids != [f"w{n}d{i}" for i in range(1, len(ids) + 1)]:
        problems.append(f"{path.name}: дни должны идти по порядку: {ids}")
    for day in data["days"]:
        where = day["id"]
        kind = day.get("kind")
        if kind == "lesson":
            for key in ("page", "video", "audio"):
                if not str(day["voa"].get(key, "")).startswith("https://"):
                    problems.append(f"{where}: нет ссылки voa.{key}")
            for q in [day["gist"], *day["questions"]]:
                check_choice(problems, where, q)
            check_dictation(problems, where, day["dictation"], day["transcript"])
            if not all(p.get("en") and p.get("ru") for p in day["phrases"]):
                problems.append(f"{where}: фраза без перевода")
            for key in ("grammar", "ide"):
                if key not in day:
                    problems.append(f"{where}: у урока нет блока {key}")
            if not isinstance(day.get("final"), str) or not day["final"].strip():
                problems.append(f"{where}: нет задания для итога голосом")
        elif kind == "review":
            for q in day["questions"]:
                check_choice(problems, where, q)
            lessons = {d["voa"]["n"] for d in data["days"] if d.get("kind") == "lesson"}
            if not set(day["replay"]) <= lessons:
                problems.append(f"{where}: replay ссылается на уроки, которых нет в неделе")
            nums = day.get("numbers", {})
            if not 5 <= nums.get("rounds", 0) <= 20 or not all(re.fullmatch(r"[A-Z]{2,8}", n) for n in nums.get("names", [""])):
                problems.append(f"{where}: у «цифр на слух» нужно 5–20 раундов и имена заглавными латинскими буквами")
        elif kind == "boss":
            for q in day["listening"]["questions"]:
                check_choice(problems, where, q)
            check_dictation(problems, where, day["listening"]["dictation"], day["listening"]["lines"])
        elif kind == "light":
            if not day.get("game", {}).get("xp", 0) > 0:
                problems.append(f"{where}: в лёгком дне нет цели игры в слова (game.xp)")
        else:
            problems.append(f"{where}: неизвестный вид дня {kind}")
        if "grammar" in day:
            check_grammar(problems, where, day["grammar"])
        if "ide" in day:
            check_ide(problems, where, day["ide"])
        if "talk" in day:
            check_talk(problems, where, day["talk"])
        if "writing" in day and not (day["writing"].get("task") and day["writing"].get("min_words", 0) > 0):
            problems.append(f"{where}: у письма нет задания или объёма")
    return problems


def media_urls(data: dict) -> list[str]:
    return [url for day in data.get("days", []) for key, url in day.get("voa", {}).items() if key not in ("n", "page")]


def check_link(url: str) -> bool:
    """Первые 100 байт файла через curl (у Python на macOS с этими серверами бывают таймауты TLS)."""
    for _ in range(3):  # серверы VOA иногда отвечают не с первого раза
        out = subprocess.run(["curl", "-sSL", "-m", "40", "-r", "0-99", "-o", "/dev/null", "-w", "%{http_code}", url],
                             capture_output=True, text=True)
        if out.returncode == 0 and out.stdout.strip() in ("200", "206"):
            return True
    return False


def main() -> None:
    program = build_program(PLAN.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    for week in (w for world in program["worlds"] for w in world["weeks"]):
        week["ready"] = (OUT / f"w{week['n']:02d}.json").exists()  # сайт открывает только недели с материалами
    (OUT / "program.json").write_text(json.dumps(program, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    problems, weeks = [], sorted(OUT.glob("w[0-9][0-9].json"))
    for path in weeks:
        problems += check_week(path, program)
        if "--links" in sys.argv:
            problems += [f"{path.name}: не открывается {u}" for u in media_urls(json.loads(path.read_text(encoding="utf-8")))
                         if not check_link(u)]
    problems += check_words(OUT / "words.json", {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in weeks})
    # оформление общее с Python-курсом: стили из index.html в english.html не должны расходиться
    style = subprocess.run([sys.executable, str(ROOT / "tools" / "english" / "sync_style.py"), "--check"], capture_output=True, text=True)
    if style.returncode:
        problems.append(style.stdout.strip() or style.stderr.strip())
    words = sum(len(p["words"]) for p in json.loads((OUT / "words.json").read_text(encoding="utf-8"))["packs"])
    print(f"программа: миров {len(program['worlds'])}, недель {sum(len(w['weeks']) for w in program['worlds'])}")
    print(f"материалы: {', '.join(p.name for p in weeks)}; слов для игры: {words}")
    if problems:
        print("\n".join(problems))
        raise SystemExit(1)
    print("проверка пройдена")


if __name__ == "__main__":
    main()
