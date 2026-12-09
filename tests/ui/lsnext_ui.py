"""Course lessons: where «Дальше» leads from the last step, and how the right answer is shown after «Верно».

After the last step (usually «Глоссарий») the button goes to the next course lesson of the same plan day; after the day's last
lesson to the day's Pulse Lite step while it is not done (weeks 4–6), otherwise to the day's journal."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]  # the repository
SITE = 'http://127.0.0.1:8765/'
def steps(lid): return json.load(open(f'{ROOT}/protected/lessons/{lid}.json'))['steps']
def pos(lid, sid): return next(k + 1 for k, s in enumerate(steps(lid)) if s.get('id') == sid)
from playwright.sync_api import sync_playwright
res = []
def check(n, c, x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (f"  [{x}]" if x else ""))
with sync_playwright() as p:
    for eng in (p.webkit, p.chromium):
        E = eng.name
        b = eng.launch(); c = b.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
        for pat in ("**://*.onrender.com/**", "**://fonts.googleapis.com/**", "**://fonts.gstatic.com/**"): c.route(pat, lambda r: r.abort())
        pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        nxt = '.ls-lesson > .row:last-child .btn-primary'
        # 9.3 → 9.4: the same day (4.2) has one more lesson
        pg.goto(SITE + f'#u9-3/{len(steps("9-3"))}'); pg.wait_for_selector(nxt)
        bt = pg.locator(nxt)
        check(f"{E}: 9.3, «Глоссарий» — кнопка активна и ведёт в урок 9.4", not bt.is_disabled() and bt.get_attribute('data-go') == 'u9-4/next' and 'Следующий урок 9.4' in bt.inner_text(), bt.inner_text())
        bt.click(); pg.wait_for_function("location.hash.startsWith('#u9-4')&&document.querySelector('.ls-lesson .eyebrow')?.textContent.includes('урок 9.4')")
        check(f"{E}: нажатие открывает урок 9.4", 'урок 9.4' in pg.locator('.ls-lesson .eyebrow').first.inner_text())
        # 9.4 is the last lesson of day 4.2: its Pulse Lite step comes first while it is not done
        pg.goto(SITE + f'#u9-4/{len(steps("9-4"))}'); pg.wait_for_function(f"document.querySelector('{nxt}')?.dataset.step==='project'")
        bt = pg.locator(nxt)
        check(f"{E}: 9.4 — последний урок занятия 4.2, дальше проект занятия", bt.get_attribute('data-day') == '4:1' and 'Проект занятия 4.2' in bt.inner_text(), bt.inner_text())
        bt.click(); pg.wait_for_function("location.hash==='#w4d2/project'&&!!document.querySelector('#lessonPage[data-id=\"w4d2\"] #pane-project')")
        check(f"{E}: нажатие открывает проект занятия 4.2", pg.locator('#pane-project').count() == 1)
        pg.evaluate("state.tasks['w4d2tp']={passed:true,attempts:1}")
        pg.goto(SITE + f'#u9-4/{len(steps("9-4"))}'); pg.wait_for_function(f"document.querySelector('{nxt}')?.dataset.step==='log'")
        bt = pg.locator(nxt)
        check(f"{E}: проект сдан — дальше журнал занятия 4.2", bt.get_attribute('data-day') == '4:1' and 'Журнал занятия 4.2' in bt.inner_text(), bt.inner_text())
        # week 1 has no project: after the day's last lesson (2.3 in day 1.1) — the journal
        pg.goto(SITE + f'#u2-3/{len(steps("2-3"))}'); pg.wait_for_function(f"document.querySelector('{nxt}')?.dataset.step==='log'")
        bt = pg.locator(nxt)
        check(f"{E}: 2.3 — последний урок занятия 1.1, дальше журнал", bt.get_attribute('data-day') == '1:0' and 'Журнал занятия 1.1' in bt.inner_text(), bt.inner_text())
        bt.click(); pg.wait_for_function("location.hash==='#w1d1/log'&&!!document.querySelector('#lessonPage[data-id=\"w1d1\"] #pane-log')")
        check(f"{E}: нажатие открывает журнал занятия 1.1", pg.locator('#pane-log').count() == 1)
        # the right answer after «Верно»: real code formatting, not the tags as text
        pg.goto(SITE + f'#u9-3/{pos("9-3", "q3")}'); pg.wait_for_selector('#ls-ans')
        pg.fill('#ls-ans', '$12344%^$#@!'); pg.locator('[data-ls-answer]').dispatch_event('click')
        v = pg.locator('.ls-ok')
        check(f"{E}: 9.3 — верный ответ со знаками $ засчитан", v.count() == 1 and 'Верно' in v.inner_text())
        check(f"{E}: ответ показан кодом, без «<code>» в тексте", v.locator('code').inner_text() == '$12344%^$#@!' and '<code>' not in v.inner_text(), v.inner_text())
        pg.goto(SITE + f'#u7-5/{pos("7-5", "q13")}'); pg.wait_for_selector('#ls-ans')
        pg.fill('#ls-ans', '-2\n8\n8\n40'); pg.locator('[data-ls-answer]').dispatch_event('click')
        v = pg.locator('.ls-ok')
        check(f"{E}: ответ в несколько строк — блоком, строки сохранены", v.locator('.codeout pre').count() == 1 and v.locator('.codeout pre').inner_text() == '-2\n8\n8\n40', v.inner_text())
        pg.screenshot(path=f'shots/lsnext_answer_{E}.png')
        check(f"{E}: нет ошибок JS", not errs, '; '.join(errs)[:300])
        c.close(); b.close()
print(f"\n{sum(res)}/{len(res)}"); sys.exit(0 if all(res) else 1)
