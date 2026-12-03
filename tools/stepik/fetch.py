#!/usr/bin/env python3
"""Скачивание курса Stepik 58852 в кэш work/stepik/raw (вне git).

    python tools/stepik/fetch.py              # структура, теория, условия и примеры — открытое API, вход не нужен
    python tools/stepik/fetch.py --datasets   # варианты ответов к вопросам — нужен OAuth-ключ владельца

Ключ: приложение на https://stepik.org/oauth2/applications/ (Confidential, Client credentials); client id и secret лежат
в ~/.config/stepik/credentials (CLIENT_ID=…, CLIENT_SECRET=…, права 600). Скрипт ключ не печатает и передаёт его curl
через стандартный ввод. Для каждого вопроса создаётся попытка только чтобы прочитать варианты; ответы не отправляются,
прогресс на Stepik не меняется.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "work" / "stepik" / "raw"
API = "https://stepik.org/api/"
CRED = Path.home() / ".config" / "stepik" / "credentials"
QUIZ = {"choice", "matching", "sorting", "fill-blanks", "table"}


def curl(args, config=""):
    r = subprocess.run(["curl", "-sS", "-f", "-m", "60", "-K", "-", *args], input=config, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or f"curl {r.returncode}")
    return r.stdout


def get(path, cache):
    f = RAW / cache
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    data = curl([API + path])
    f.write_text(data, encoding="utf-8")
    time.sleep(0.25)
    return json.loads(data)


def batch(kind, ids, size=30):
    out = []
    for k in range(0, len(ids), size):
        part = ids[k:k + size]
        out += get(kind + "?" + "&".join(f"ids[]={i}" for i in part), f"{kind}_{part[0]}_{len(part)}.json")[kind]
    return out


def fetch_course():
    RAW.mkdir(parents=True, exist_ok=True)
    course = get("courses/58852", "course.json")["courses"][0]
    sections = batch("sections", course["sections"])
    units = {u["id"]: u for u in batch("units", [u for s in sections for u in s["units"]])}
    lessons = {l["id"]: l for l in batch("lessons", [u["lesson"] for u in units.values()])}
    steps = {s["id"]: s for s in batch("steps", [i for l in lessons.values() for i in l["steps"]])}
    tree = [{"position": s["position"], "title": s["title"], "lessons": [
        {"id": lessons[units[u]["lesson"]]["id"], "title": lessons[units[u]["lesson"]]["title"],
         "steps": [steps[i] for i in lessons[units[u]["lesson"]]["steps"] if i in steps]} for u in s["units"]]} for s in sections]
    (RAW / "tree.json").write_text(json.dumps(tree, ensure_ascii=False), encoding="utf-8")
    print(f"разделов {len(tree)}, уроков {len(lessons)}, шагов {len(steps)}")
    return tree


def credentials():
    if not CRED.exists():
        sys.exit(f"нет {CRED}: см. описание в начале файла")
    kv = dict(line.split("=", 1) for line in CRED.read_text().splitlines() if "=" in line)
    cid, secret = kv.get("CLIENT_ID", "").strip(), kv.get("CLIENT_SECRET", "").strip()
    if not cid or not secret:
        sys.exit(f"в {CRED} нет CLIENT_ID или CLIENT_SECRET")
    return cid, secret


def token():
    cid, secret = credentials()
    cfg = f'user = "{cid}:{secret}"\n'
    data = json.loads(curl(["-X", "POST", "-d", "grant_type=client_credentials", "https://stepik.org/oauth2/token/"], cfg))
    return data["access_token"]


def fetch_datasets(tree):
    out_f = RAW / "datasets.json"
    datasets = json.loads(out_f.read_text(encoding="utf-8")) if out_f.exists() else {}
    want = [(st["id"], st["block"]["name"]) for sec in tree for l in sec["lessons"] for st in l["steps"]
            if st["block"]["name"] in QUIZ and str(st["id"]) not in datasets]
    if not want:
        print(f"варианты уже скачаны: {len(datasets)}")
        return
    auth = f'header = "Authorization: Bearer {token()}"\nheader = "Content-Type: application/json"\n'
    failed = []
    for k, (sid, kind) in enumerate(want, 1):
        try:
            r = json.loads(curl(["-X", "POST", "--data-binary", json.dumps({"attempt": {"step": sid}}), API + "attempts"], auth))
            datasets[str(sid)] = {"kind": kind, "dataset": r["attempts"][0]["dataset"]}
        except Exception as e:  # noqa: BLE001 — один неудачный вопрос не останавливает остальные
            failed.append(f"{sid}: {e}")
        if k % 25 == 0 or k == len(want):
            out_f.write_text(json.dumps(datasets, ensure_ascii=False), encoding="utf-8")
            print(f"{k}/{len(want)}")
        time.sleep(0.35)
    print(f"скачано вариантов: {len(datasets)}, ошибок: {len(failed)}")
    for f in failed[:10]:
        print("  ", f)


if __name__ == "__main__":
    tree = fetch_course()
    if "--datasets" in sys.argv:
        fetch_datasets(tree)
