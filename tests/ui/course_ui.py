import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[2]  # the repository
L = Path(str(ROOT)+'/protected/lessons')
res = []
def check(n, c, x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (f"  [{x}]" if x else ""))
def step_no(lesson, sid): return next(k for k, s in enumerate(lesson['steps']) if s['id'] == sid) + 1
l92 = json.loads((L/'9-2.json').read_text()); l61 = json.loads((L/'6-1.json').read_text())
num_task = next(s for s in l61['steps'] if s['type'] == 'task' and s['num'])
with sync_playwright() as p:
    for eng in (p.webkit, p.chromium):
        E = eng.name
        b = eng.launch(); c = b.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
        for pat in ("**://*.onrender.com/**", "**://fonts.googleapis.com/**", "**://fonts.gstatic.com/**"): c.route(pat, lambda r: r.abort())
        c.route("**://*.ucarecdn.com/**", lambda r: r.abort()); c.route("https://stepik.org/**", lambda r: r.abort())
        pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://127.0.0.1:8765/#map'); pg.wait_for_selector('#rtTree button[data-go^="u"]')
        ready = pg.locator('#rtTree button[data-go^="u"]').count()
        check(f"{E}: на карте 60 уроков курса", ready == 60, str(ready))
        pg.goto('http://127.0.0.1:8765/#u9-2'); pg.wait_for_selector('.ls-html')
        check(f"{E}: теория курса показана, таблица и код на месте", pg.locator('.ls-html table').count() > 0 and pg.locator('.ls-html pre, .ls-html code').count() > 0)
        bad = pg.evaluate("[...document.querySelectorAll('.ls-html *')].filter(e=>e.tagName==='SCRIPT'||e.tagName==='IFRAME'||[...e.attributes].some(a=>a.name.startsWith('on')||a.name==='style')).length")
        check(f"{E}: в HTML курса нет скриптов, обработчиков и стилей", bad == 0)
        # вопрос с вводом
        q = next(s for s in l92['steps'] if s['type'] == 'input')
        pg.goto(f"http://127.0.0.1:8765/#u9-2/{step_no(l92, q['id'])}"); pg.wait_for_selector('#ls-ans')
        pg.fill('#ls-ans', q['answer']); pg.locator('[data-ls-answer]').dispatch_event('click')
        check(f"{E}: вопрос «что покажет код» засчитан", 'Верно' in pg.locator('.ls-step').inner_text())
        # задача-заготовка курса: эталон проходит в браузере
        t = next(s for s in l92['steps'] if s['type'] == 'task' and s['starter'])
        pg.goto(f"http://127.0.0.1:8765/#u9-2/{step_no(l92, t['id'])}"); pg.wait_for_selector('#ls-code')
        check(f"{E}: заготовка подставлена в редактор", pg.locator('#ls-code').input_value().strip() == t['starter'].strip())
        check(f"{E}: решение H4 закрыто до попытки", pg.locator('[data-ls-hint]').is_disabled())
        pg.fill('#ls-code', 'print("не то")'); pg.locator('[data-ls-check]').dispatch_event('click')
        pg.wait_for_function("(document.querySelector('#ls-out')?.textContent||'').includes('тест')", timeout=120000)
        check(f"{E}: неверный код не проходит", 'все тесты пройдены' not in pg.locator('#ls-out').inner_text())
        pg.fill('#ls-code', t['solution']); pg.locator('[data-ls-check]').dispatch_event('click')
        pg.wait_for_function("(document.querySelector('#ls-out')?.textContent||'').includes('все тесты пройдены')", timeout=60000)
        check(f"{E}: эталон курса проходит все тесты в браузере", True)
        pg.locator('[data-ls-hint]').dispatch_event('click')
        check(f"{E}: после попытки открывается H4 · решение", pg.locator('details.solution').count() == 1)
        # задача с дробными числами
        pg.goto(f"http://127.0.0.1:8765/#u6-1/{step_no(l61, num_task['id'])}"); pg.wait_for_selector('#ls-code')
        pg.fill('#ls-code', num_task['solution']); pg.locator('[data-ls-check]').dispatch_event('click')
        pg.wait_for_function("(document.querySelector('#ls-out')?.textContent||'').includes('из')", timeout=60000)
        check(f"{E}: задача с дробями проходит (сравнение с допуском)", 'все тесты пройдены' in pg.locator('#ls-out').inner_text(), num_task['title'])
        pg.screenshot(path=f'shots/course_task_{E}.png')
        pg.goto('http://127.0.0.1:8765/#u9-2'); pg.wait_for_selector('.ls-html'); pg.screenshot(path=f'shots/course_theory_{E}.png')
        check(f"{E}: нет ошибок JS", not errs, '; '.join(errs)[:300]); b.close()
print(f"\n{sum(res)}/{len(res)}"); sys.exit(0 if all(res) else 1)
