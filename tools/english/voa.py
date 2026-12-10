"""Уроки VOA Let's Learn English для недель курса: ссылки на видео и аудио и текст диалога.

python3 tools/english/voa.py           скачать списки уровней 1 и 2 и страницы уроков в кэш work/english/voa (вне git)
python3 tools/english/voa.py 1-04      показать один урок из кэша: ссылки и диалог по репликам
python3 tools/english/voa.py --table   таблица: какие уроки есть и чего в них не хватает
python3 tools/english/voa.py --reparse разобрать сохранённые страницы заново (без сети)

Материалы VOA — общественное достояние (https://learningenglish.voanews.com/p/6021.html), источник указывается
в неделе (поле credit). На странице урока: сам урок (mp4), «Speaking Practice», «Pronunciation Practice» (mp4),
«Conversation» (mp3) и диалог строками «Имя: реплика» до следующего заголовка.
"""
import html
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "work" / "english" / "voa"
SITE = "https://learningenglish.voanews.com"
LEVELS = {1: f"{SITE}/p/5644.html", 2: f"{SITE}/p/6765.html"}
SPEAKER = re.compile(r"^([A-Z][A-Za-z0-9.'’ -]{0,30}?)\s*:\s*(.+)$")  # «Chef 1: …» — тоже имя
END = re.compile(r"^(?:Listening Quiz|Quiz\b|See how well you understand|Play each short video|Start the Quiz|Learning Strategy|\*)")


def get(url: str) -> str:
    """Страница через curl (как в build.py: у Python на macOS с этими серверами бывают таймауты TLS)."""
    for attempt in range(3):
        out = subprocess.run(["curl", "-sSL", "-m", "60", "-A", "Mozilla/5.0", url], capture_output=True)
        if out.returncode == 0 and len(out.stdout) > 5000:
            return out.stdout.decode("utf-8", "replace")
        time.sleep(2 + attempt * 3)
    raise SystemExit(f"не открылась страница {url}")


def lesson_links(level: int) -> dict[int, tuple[str, str]]:
    """{номер урока: (адрес, название)} со страницы уровня."""
    out = {}
    for href, text in re.findall(r'href="(/a/[^"]+?\.html)"[^>]*>(.*?)</a>', get(LEVELS[level]), re.S):
        title = html.unescape(re.sub(r"<[^>]+>", "", text)).strip()
        m = re.match(r"Lesson (\d+)\s*[:–-]\s*(.+)$", title)
        if m and int(m.group(1)) not in out:
            out[int(m.group(1))] = (SITE + href, m.group(2).strip())
    return out


def media(page: str) -> dict[str, str]:
    """Видео урока, Speaking Practice, Pronunciation Practice и mp3 «Conversation» — по подписи перед ссылкой."""
    out = {}
    for m in re.finditer(r"https://[^\"' ?]+?\.(mp4|mp3)", page):
        url = m.group(0)
        if re.search(r"_(hq|mobile|fullhd)\.(mp4|mp3)$", url):
            continue  # берём основной файл, как в неделе 1
        before = page[max(0, m.start() - 4000):m.start()]
        labels = re.findall(r'(?:title|data-title|aria-label)="([^"]{4,160})"', before)
        label = html.unescape(labels[-1]) if labels else ""
        if m.group(1) == "mp3":
            key = "audio"
        elif "Speaking Practice" in label:
            key = "speaking"
        elif "Pronunciation" in label:
            key = "pron"
        elif re.search(r"Lesson \d+", label) and not re.search(r"Speaking|Pronunciation|Strategy|Quiz|Writing", label):
            key = "video"
        else:
            continue
        out.setdefault(key, url)
    return out


def dialog(page: str) -> list[list[str]]:
    """Реплики [имя, текст] после плеера «Conversation» до следующего непустого заголовка раздела."""
    start = page.find("Pop-out player")
    if start < 0:  # урок без mp3 (уровень 2, урок 8): диалог — после заголовка «Conversation»
        m = re.search(r">\s*Conversation\s*<", page)
        start = m.start() if m else 0
    body = page[start:]
    # конец диалога — следующий заголовок (любой h2) или виджет теста «Listening Quiz»
    stop = re.search(r'<h2 class="wsw__h2">\s*[^<\s][^<]*</h2>|<h2[^>]*>[^<]*Quiz|<div[^>]*(?:id="quizId|class="quiz\b)', body)
    if stop:
        body = body[:stop.start()]
    body = re.sub(r"<figure\b.*?</figure>|<figcaption\b.*?</figcaption>", "\n", body, flags=re.S)  # фото и подписи к ним
    lines: list[list[str]] = []
    # блоки и переносы — новые строки (реплика может стоять и вне <div>: «</div><br />Anna: …»),
    # строчные теги (<strong>, <em>, <a>) убираются без пробела: иначе «memorial<strong>s</strong>» → «memorial s»
    body = re.sub(r"<br\s*/?>|</?(?:div|p|li|ul|ol|h\d|button|figure)\b[^>]*>", "\n", body)
    for raw in re.sub(r"<[^>]+>", "", body).split("\n"):
        text = re.sub(r"\s+([,.!?;:])", r"\1", re.sub(r"\s+", " ", html.unescape(raw).replace("\u200b", ""))).strip()
        text = re.sub(r"([a-z][.!?])([A-Z])", r"\1 \2", text)  # «Jonathan.</em>Taxi!» → «Jonathan. Taxi!» («D.C.» не трогаем)
        if not text or text in ("Pop-out player", "Direct link") or "kbps" in text:
            continue
        if END.match(text):
            break  # после диалога: тест, «Learning Strategy», сноска со звёздочкой
        m = SPEAKER.match(text)
        if m and len(m.group(1).split()) <= 3:
            lines.append([m.group(1).strip(), m.group(2).strip()])
        elif lines and len(text) < 400:
            lines[-1][1] += " " + text  # реплика продолжается без имени
    return lines


def parse(level: int, n: int, url: str, title: str, page: str) -> dict:
    return {"level": level, "n": n, "title": title, "page": url, **media(page), "transcript": dialog(page)}


def save(f: Path, data: dict) -> None:
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"  {f.stem} {data['title']}: реплик {len(data['transcript'])}, {', '.join(k for k in ('video', 'audio', 'speaking', 'pron') if k in data)}")


def fetch() -> None:
    (CACHE / "raw").mkdir(parents=True, exist_ok=True)
    for level in LEVELS:
        links = lesson_links(level)
        print(f"уровень {level}: уроков в списке {len(links)}")
        for n, (url, title) in sorted(links.items()):
            f, raw = CACHE / f"{level}-{n:02d}.json", CACHE / "raw" / f"{level}-{n:02d}.html"
            if f.exists() and raw.exists():
                continue
            page = get(url)
            raw.write_text(page, encoding="utf-8")
            save(f, parse(level, n, url, title, page))
            time.sleep(1)


def reparse() -> None:
    for raw in sorted((CACHE / "raw").glob("*.html")):
        f = CACHE / f"{raw.stem}.json"
        old = json.loads(f.read_text(encoding="utf-8"))
        save(f, parse(old["level"], old["n"], old["page"], old["title"], raw.read_text(encoding="utf-8")))


def table() -> None:
    for f in sorted(CACHE.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        miss = [k for k in ("video", "audio", "speaking", "pron") if k not in d]
        print(f"{f.stem}  {d['title'][:40]:40}  реплик {len(d['transcript']):3}  {'нет: ' + ', '.join(miss) if miss else ''}")


if __name__ == "__main__":
    if "--table" in sys.argv:
        table()
    elif "--reparse" in sys.argv:
        reparse()
    elif len(sys.argv) > 1:
        d = json.loads((CACHE / f"{sys.argv[1]}.json").read_text(encoding="utf-8"))
        print(json.dumps({k: v for k, v in d.items() if k != "transcript"}, ensure_ascii=False, indent=1))
        for who, text in d["transcript"]:
            print(f"{who}: {text}")
    else:
        fetch()
