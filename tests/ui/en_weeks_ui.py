"""English: каждая собранная неделя (w02.json и дальше) — каждый день открывается без ошибок JS, «undefined/NaN» и
вылезания за экран, все шаги дня на месте, у урока есть слова дня и видео (или свой диалог), у недели — карта.

Программа и слова собираются в памяти тем же кодом, что в tools/english/build.py, и подставляются вместо файлов
сайта: так недели проверяются до полной сборки. Запуск: python3 en_weeks_ui.py [номера недель через пробел]."""
import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools' / 'english'))
import build as B  # noqa: E402

def compose():
    program = B.build_program(B.PLAN.read_text(encoding='utf-8'))
    data = {}
    for p in sorted(B.OUT.glob('w[0-9][0-9].json')):
        try:
            data[p.stem] = json.loads(p.read_text(encoding='utf-8'))
        except ValueError:
            print('пропускаю недописанный', p.name)  # неделю ещё пишут
    for w in (w for x in program['worlds'] for w in x['weeks']):
        got = data.get(f"w{w['n']:02d}")
        w['ready'] = got is not None
        if got:
            w.update(B.week_outline(got))
    words = json.loads((B.OUT / 'words.json').read_text(encoding='utf-8'))
    extra = [p for k in sorted(data) if k not in ('w00',) for p in data[k].get('packs', [])]
    ids = {p['id'] for p in extra}
    words['packs'] = [p for p in words['packs'] if p['id'] not in ids] + extra
    return program, words, data

program, words, data = compose()
want = [int(a) for a in sys.argv[1:]] or sorted(int(k[1:]) for k in data if k not in ('w00', 'w01'))
REQUIRED = {'lesson': 9, 'review': 8, 'boss': 4, 'light': 3}
res, found = [], []
def check(n, c, x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (f"  [{x}]" if x else ""))
with sync_playwright() as p:
    for eng in (p.chromium, p.webkit):
        E = eng.name
        for w, h in ((1280, 900), (390, 844)):
            b = eng.launch(); c = b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
            for pat in ("**://*.onrender.com/**", "**://fonts.googleapis.com/**", "**://fonts.gstatic.com/**", "**://*.akamaized.net/**", "**://*.voanews.eu/**"): c.route(pat, lambda r: r.abort())
            c.route('**/protected/english/program.json', lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps(program, ensure_ascii=False)))
            c.route('**/protected/english/words.json', lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps(words, ensure_ascii=False)))
            pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto('http://127.0.0.1:8765/english.html#map'); pg.wait_for_selector('#rtTree')
            for n in want:
                wk = data[f'w{n:02d}']
                pg.evaluate(f"location.hash='week{n}'"); pg.wait_for_function(f"document.querySelector('main h1')?.textContent.includes('Неделя {n}')")
                tiles = pg.locator('main section.tile').count()
                if tiles != len(wk['days']): found.append((E, w, f'week{n}', f'дней на странице недели {tiles}, а в файле {len(wk["days"])}'))
                for i, d in enumerate(wk['days'], 1):
                    pg.evaluate(f"location.hash='w{n}d{i}'"); pg.wait_for_selector('#st-' + {'lesson': 'final', 'review': 'final', 'boss': 'grade', 'light': 'final'}[d['kind']])
                    pg.wait_for_timeout(250)
                    steps = pg.locator('main section.step').count()
                    if steps != REQUIRED[d['kind']]: found.append((E, w, d['id'], f'шагов {steps}, нужно {REQUIRED[d["kind"]]}'))
                    if d['kind'] == 'lesson':
                        try: pg.wait_for_selector('#st-words [data-act="gStart"]', timeout=5000)
                        except Exception: found.append((E, w, d['id'], 'нет слов дня (набор с day)'))
                        if not pg.locator('#st-listen video, #st-listen [data-act="playLines"]').count(): found.append((E, w, d['id'], 'в «Слушаю» нет ни видео, ни диалога'))
                    t = pg.evaluate("document.querySelector('main').innerText")
                    for m in re.finditer(r'undefined|NaN|\[object Object\]|Invalid Date', t): found.append((E, w, d['id'], t[max(0, m.start() - 50):m.end() + 20].replace('\n', ' ')))
                    if pg.evaluate("document.documentElement.scrollWidth>innerWidth+1"): found.append((E, w, d['id'], 'страница шире экрана'))
            pg.evaluate("location.hash='map'"); pg.wait_for_selector('#rtTree')
            for n in want:
                if not pg.locator(f'#week-{n} .mt-do').count(): found.append((E, w, 'map', f'у недели {n} на карте нет дней'))
            for e in errs: found.append((E, w, 'js', e[:200]))
            b.close()
for f in found[:40]: print('  ', f)
check(f"недели {', '.join(map(str, want))}: все дни открываются, шаги на месте, нет ошибок и вылезания за экран", not found, f"{len(found)} находок")
print(f"\n{sum(res)}/{len(res)}"); sys.exit(0 if all(res) else 1)
