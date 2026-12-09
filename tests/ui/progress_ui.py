import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[2]  # the repository
idx = json.loads(Path(str(ROOT)+'/protected/lessons/index.json').read_text())
meta = {l['ready']: l for s in idx['sections'] for l in s['lessons'] if l['ready']}
l91, l92 = json.loads(Path(str(ROOT)+'/protected/lessons/9-1.json').read_text()), json.loads(Path(str(ROOT)+'/protected/lessons/9-2.json').read_text())
res = []
def check(n, c, x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (f"  [{x}]" if x else ""))
with sync_playwright() as p:
    for eng in (p.webkit, p.chromium):
        E = eng.name
        b = eng.launch(); c = b.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
        for pat in ("**://*.onrender.com/**", "**://fonts.googleapis.com/**", "**://fonts.gstatic.com/**", "**://cdn.jsdelivr.net/**", "**://*.ucarecdn.com/**"): c.route(pat, lambda r: r.abort())
        pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest')
        pg.evaluate("act(()=>{state.activeWeek=4;state.plan[today()]=4;persist()})"); pg.wait_for_function("lessonData(4,0)&&RL.index", timeout=20000); pg.evaluate("render()")
        q = pg.locator('.quest').inner_text()
        tot = meta['9-1']['tasks'] + meta['9-1']['questions'] + meta['9-2']['tasks'] + meta['9-2']['questions']
        check(f"{E}: «Сегодня» — курс: решено 0 из {tot}, кнопка «Практика курса · 9.1»", f'курс: решено 0 из {tot}' in q and 'Начать квест · урок 9.1' in q, q.replace('\n', ' | ')[:160])
        xp0 = pg.evaluate("xpParts().total"); pts0 = pg.evaluate("lessonPoints(4,0)")
        # решаем: первую задачу 9.1 без подсказок и первый вопрос 9.2
        t1 = next(s['id'] for s in l91['steps'] if s['type'] == 'task'); q1 = next(s['id'] for s in l92['steps'] if s['type'] in ('input', 'choice', 'predict'))
        pg.evaluate(f"state.notes.st['9-1:{t1}']={{ok:true,n:1,h:0,code:'x'}};state.notes.st['9-2:{q1}']={{ok:true,n:1,h:0}};persist();render()")
        q = pg.locator('.quest').inner_text()
        check(f"{E}: после решения «Сегодня» показывает решено 2", f'курс: решено 2 из {tot}' in q)
        xp1 = pg.evaluate("xpParts().total"); pts1 = pg.evaluate("lessonPoints(4,0)")
        check(f"{E}: опыт вырос на 15 + 3", xp1 - xp0 == 18, f"{xp0} → {xp1}")
        check(f"{E}: баллы занятия 4.1 выросли на 2 и учитывают все задачи и вопросы курса", pts1['got'] - pts0['got'] == 2 and pts1['max'] >= tot, f"{pts0} → {pts1}")
        check(f"{E}: достижение «Зелёные тесты» получено", pg.evaluate("achievements().find(a=>a.id==='task1').got") is True)
        gate = pg.evaluate("lessonGate('w4d1')")
        check(f"{E}: «выполнено» требует задачи уроков курса", 'уроки курса 9.1, 9.2 (решено' in gate and 'шаг проекта' in gate, gate[:140])
        pg.goto('http://127.0.0.1:8765/#w4d1/log'); pg.wait_for_selector('#siteEvidence')
        ev = pg.locator('#siteEvidence').inner_text()
        check(f"{E}: «Результаты на сайте» показывают уроки курса", 'уроки курса 9.1, 9.2' in ev and 'задачи 1 из' in ev, ev.replace('\n', ' ')[:160])
        pg.goto('http://127.0.0.1:8765/#w4d1/stepik'); pg.wait_for_selector('#stepikBox .dayrow')
        check(f"{E}: шаг «Практика курса» — задачи 1 из N", 'задачи 1 из' in pg.locator('#stepikBox').inner_text())
        pg.goto('http://127.0.0.1:8765/#map'); pg.wait_for_selector('#rtTree [data-go="u9-1/next"]')
        check(f"{E}: на карте «решено 1 из {meta['9-1']['tasks'] + meta['9-1']['questions']}»", f"решено 1 из {meta['9-1']['tasks'] + meta['9-1']['questions']}" in pg.locator('#rtTree [data-go="u9-1/next"]').text_content())
        # весь урок решён → галочка и «урок решён»
        pg.evaluate("""ids=>{for(const id of ids)state.notes.st['9-1:'+id]={ok:true,n:1,h:0};persist();render()}""", [s['id'] for s in l91['steps'] if s['type'] not in ('html', 'theory', 'playground')])
        check(f"{E}: полностью решённый урок — «урок решён»", 'урок решён' in pg.locator('#rtTree [data-go="u9-1/next"]').text_content())
        pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest')
        check(f"{E}: кнопка ведёт дальше, к 9.2", 'урок 9.2' in pg.locator('.quest').inner_text())
        pg.screenshot(path=f'shots/today_course_{E}.png')
        check(f"{E}: нет ошибок JS", not errs, '; '.join(errs)[:300]); b.close()
print(f"\n{sum(res)}/{len(res)}"); sys.exit(0 if all(res) else 1)
