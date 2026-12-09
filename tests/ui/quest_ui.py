import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[2]  # the repository
l91 = json.loads(Path(str(ROOT)+'/protected/lessons/9-1.json').read_text())
res = []
def check(n, c, x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (f"  [{x}]" if x else ""))
with sync_playwright() as p:
    for eng in (p.webkit, p.chromium):
        E = eng.name
        b = eng.launch(); c = b.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
        for pat in ("**://*.onrender.com/**", "**://fonts.googleapis.com/**", "**://fonts.gstatic.com/**", "**://cdn.jsdelivr.net/**", "**://*.ucarecdn.com/**"): c.route(pat, lambda r: r.abort())
        pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest'); pg.wait_for_function("RL.index", timeout=20000)
        pg.evaluate("act(()=>{state.activeWeek=4;state.plan[today()]=5;persist()})")  # без плана часов кнопки квеста нет; pg.wait_for_function("lessonData(4,0)", timeout=20000); pg.evaluate("render()")
        # the button points to the course lesson once the lessons' index is read (it may come a moment after the first paint)
        pg.wait_for_function("document.querySelector('.quest .btn-gold')?.dataset.go==='u9-1/next'", timeout=20000)
        cta = pg.locator('.quest .btn-gold')
        check(f"{E}: «Начать квест · урок 9.1» ведёт в урок курса", cta.count() == 1 and cta.get_attribute('data-go') == 'u9-1/next' and 'Начать квест · урок 9.1' in cta.inner_text(), f"{cta.count()} {cta.first.get_attribute('data-go') if cta.count() else ''} {cta.first.inner_text() if cta.count() else ''}")
        check(f"{E}: на «Сегодня» темы дня — уроки курса", '9.1 Индексация' in pg.locator('.quest').inner_text() and 'Индексация и срезы строк' in pg.locator('.quest').inner_text())
        cta.dispatch_event('click'); pg.wait_for_selector('.ls-lesson')
        check(f"{E}: открылся урок 9.1, шаг 1", pg.evaluate("location.hash") == '#u9-1/1')
        # решили первые шаги: урок продолжится с первого нерешённого
        first_quiz = next(k for k, s in enumerate(l91['steps']) if s['type'] not in ('html',))
        pg.evaluate("ks=>{for(const s of ks)state.notes.st['9-1:'+s]={ok:true,n:1,h:0};persist()}", [s['id'] for s in l91['steps'][:first_quiz + 1]])
        pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest .btn-gold')
        check(f"{E}: после начала — «Продолжить квест»", 'Продолжить квест' in pg.locator('.quest .btn-gold').inner_text())
        pg.locator('.quest .btn-gold').dispatch_event('click'); pg.wait_for_selector('.ls-lesson')
        check(f"{E}: продолжает с первого нерешённого шага", pg.evaluate("location.hash") == f'#u9-1/{first_quiz + 2}', pg.evaluate("location.hash"))
        pg.locator('[data-day="4:0"][data-step="log"]').click(); pg.wait_for_selector('#dayForm')
        check(f"{E}: «Журнал занятия 4.1» из урока открывает журнал дня", pg.evaluate("location.hash") == '#w4d1/log')
        keys = pg.evaluate("STEPS(4,0).map(s=>s[0])")
        check(f"{E}: части дня — курс (с вопросами собеседования внутри), проект, журнал", keys == ['stepik', 'project', 'log'], str(keys))
        k1 = pg.evaluate("(async()=>{await loadContent(1);return STEPS(1,4).map(s=>s[0])})()")
        check(f"{E}: день 1.5 — курс и журнал (в неделях 1–3 проекта нет)", k1 == ['stepik', 'log'], str(k1))
        k7 = pg.evaluate("(async()=>{await loadContent(7);return STEPS(7,0).map(s=>s[0]).slice(0,3)})()")
        check(f"{E}: неделя 7 по-прежнему со своими шагами", k7 == ['warm', 'theory', 'q1'], str(k7))
        pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest')
        pg.locator('.quest [data-step="log"]').dispatch_event('click'); pg.wait_for_selector('#dayForm')
        check(f"{E}: «Журнал дня» на «Сегодня»", pg.evaluate("location.hash") == '#w4d1/log')
        pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest'); pg.screenshot(path=f'shots/quest_{E}.png')
        check(f"{E}: нет ошибок JS", not errs, '; '.join(errs)[:300]); b.close()
print(f"\n{sum(res)}/{len(res)}"); sys.exit(0 if all(res) else 1)
