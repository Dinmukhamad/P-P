import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[2]  # the repository
L = Path(str(ROOT)+'/protected/lessons')
lessons = {f.stem: json.loads(f.read_text()) for f in L.glob('*-*.json')}
def find(pred):
    for lid, l in sorted(lessons.items()):
        for k, s in enumerate(l['steps']):
            if pred(s): return lid, k + 1, s
picks = {
 'выбор одного': find(lambda s: s['type'] == 'choice' and 'html' in s and not s['multiple'] and len(s['options']) > 2),
 'выбор нескольких': find(lambda s: s['type'] == 'choice' and 'html' in s and s['multiple'] and 0 < len(s['right']) < len(s['options'])),
 'сортировка': find(lambda s: s['type'] == 'sorting' and s['order'] != sorted(s['order'])),
 'сопоставление': find(lambda s: s['type'] == 'matching' and s['match'] != list(range(len(s['match'])))),
 'пропуски-поля': find(lambda s: s['type'] == 'fill-blanks' and any(p['t'] == 'input' and not p['options'] for p in s['parts'])),
 'пропуски-списки': find(lambda s: s['type'] == 'fill-blanks' and all(p['options'] for p in s['parts'] if p['t'] == 'input')),
 'таблица': find(lambda s: s['type'] == 'table'),
}
res = []
def check(n, c, x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (f"  [{x}]" if x else ""))
def answer(pg, s, right=True):
    t = s['type']
    if t == 'choice':
        idx = s['right'] if right else [k for k in range(len(s['options'])) if k not in s['right']][:1]
        for k in range(len(s['options'])):
            box = pg.locator(f'input[name="ls-opt"][value="{k}"]')
            if (k in idx) != box.is_checked(): box.dispatch_event('click')
    elif t == 'sorting':
        want = s['order'] if right else list(range(len(s['order'])))
        for target, item in enumerate(want):
            cur = pg.evaluate('lsSort.slice()'); pos = cur.index(item)
            while pos > target:
                pg.locator(f'[data-ls-move="{pos}:-1"]').dispatch_event('click'); pos -= 1
    elif t == 'matching':
        m = s['match'] if right else list(range(len(s['match'])))
        for i, j in enumerate(m): pg.select_option(f'[data-ls-m="{i}"]', str(j))
    elif t == 'fill-blanks':
        inputs = [p for p in s['parts'] if p['t'] == 'input']
        for k, (p, b) in enumerate(zip(inputs, s['blanks'])):
            sel = f'[data-ls-b="{k}"]'
            if p['options']:
                val = b[0] if right else next(o for o in p['options'] if o not in b)
                pg.select_option(sel, label=val)
            else:
                pg.fill(sel, b[0] if right else 'неверно')
    elif t == 'table':
        cells = s['cells'] if right else [[(c[0] + 1) % len(s['cols'])] if c else [0] for c in s['cells']]
        for i, row in enumerate(cells):
            for j in range(len(s['cols'])):
                box = pg.locator(f'[data-ls-t="{i}:{j}"]')
                if (j in row) != box.is_checked(): box.dispatch_event('click')
    pg.locator('[data-ls-answer]').dispatch_event('click')
with sync_playwright() as p:
    for eng in (p.webkit, p.chromium):
        E = eng.name
        b = eng.launch(); c = b.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
        for pat in ("**://*.onrender.com/**", "**://fonts.googleapis.com/**", "**://fonts.gstatic.com/**", "**://*.ucarecdn.com/**", "https://stepik.org/**"): c.route(pat, lambda r: r.abort())
        pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        for name, (lid, no, s) in picks.items():
            pg.goto(f'http://127.0.0.1:8765/#u{lid}/{no}'); pg.wait_for_selector('[data-ls-answer]')
            answer(pg, s, right=False)
            wrong_ok = 'Неверно' in pg.locator('.ls-step').inner_text()
            answer(pg, s, right=True)
            ok = 'Верно' in pg.locator('.ls-step').inner_text()
            saved = pg.evaluate(f"state.notes.st['{lid}:{s['id']}']")
            check(f"{E}: {name} ({lid} шаг {no}) — неверно не засчитано, верно засчитано, сохранено", wrong_ok and ok and saved and saved['ok'] and saved['n'] == 2, json.dumps(saved, ensure_ascii=False)[:90])
            if name in ('сортировка', 'сопоставление', 'таблица'): pg.screenshot(path=f'shots/quiz_{name}_{E}.png')
        pg.reload(); pg.wait_for_selector('[data-ls-answer]')
        lid, no, s = picks['таблица']
        check(f"{E}: после перезагрузки выбор в таблице восстановлен", all(pg.locator(f'[data-ls-t="{i}:{j}"]').is_checked() for i, r in enumerate(s['cells']) for j in r))
        check(f"{E}: нет ошибок JS", not errs, '; '.join(errs)[:300]); b.close()
print(f"\n{sum(res)}/{len(res)}"); sys.exit(0 if all(res) else 1)
