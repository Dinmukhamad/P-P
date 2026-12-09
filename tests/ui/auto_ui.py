import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[2]  # the repository
P = Path(str(ROOT)+'/protected/lessons')
l91, l92 = json.loads((P/'9-1.json').read_text()), json.loads((P/'9-2.json').read_text())
SC = {'predict','choice','input','task','matching','sorting','fill-blanks','table'}
ids = [('9-1', s['id']) for s in l91['steps'] if s['type'] in SC] + [('9-2', s['id']) for s in l92['steps'] if s['type'] in SC]
last = next((k, s) for k, s in enumerate(l92['steps']) if s['type'] == 'input')
rest = [x for x in ids if x != ('9-2', last[1]['id'])]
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
        pg.evaluate("act(()=>{state.activeWeek=4;persist()})")
        # день засчитывается, когда сделано всё: уроки курса, шаг Pulse Lite и ответы собеседования (без API ИИ их не проверяет)
        pg.evaluate("act(()=>{state.tasks['w4d1tp']={passed:true,attempts:1,hint:'H0',code:'x',date:today()};state.notes.iv['w4d1']='1. ответ';persist()})")
        pg.evaluate("ks=>{for(const[l,s]of ks)state.notes.st[l+':'+s]={ok:true,n:1,h:0};persist()}", rest)
        check(f"{E}: пока не решено всё — занятие не засчитано", not pg.evaluate("state.days['w4d1']?.completed"))
        xp0 = pg.evaluate("xpParts().total")
        pg.goto(f"http://127.0.0.1:8765/#u9-2/{last[0]+1}"); pg.wait_for_selector('#ls-ans')
        pg.fill('#ls-ans', last[1]['answer']); pg.locator('[data-ls-answer]').dispatch_event('click')
        pg.wait_for_function("state.days['w4d1']?.completed===true", timeout=20000)
        row = pg.evaluate("state.days['w4d1']")
        check(f"{E}: последний ответ в уроке — занятие 4.1 засчитано само", row['completed'] and row['auto'] and 'Засчитано автоматически' in row['outcome'], json.dumps(row, ensure_ascii=False)[:150])
        pg.wait_for_timeout(300)
        check(f"{E}: уведомление о засчитанном занятии", 'Занятие 4.1 засчитано' in pg.locator('#toasts').inner_text())
        xp1 = pg.evaluate("xpParts().total")
        check(f"{E}: опыт за занятие начислен (+100 и +3 за вопрос)", xp1 - xp0 == 103, f"{xp0} → {xp1}")
        check(f"{E}: запись проходит проверку формата (validate)", pg.evaluate("(()=>{try{return validate(JSON.parse(JSON.stringify(state))).days['w4d1'].auto===true}catch(e){return e.message}})()") is True)
        pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest')
        check(f"{E}: «Сегодня» перешло ко дню 2", 'ДЕНЬ 2 ИЗ 5' in pg.locator('.quest').inner_text().upper())
        pg.reload(); pg.wait_for_selector('.quest')
        check(f"{E}: после перезагрузки занятие выполнено", pg.evaluate("state.days['w4d1']?.completed===true&&state.days['w4d1'].auto===true"))
        check(f"{E}: прохождение видно в журнале", pg.evaluate("completed().some(x=>x.id==='w4d1')"))
        # уже решённое ранее засчитывается при загрузке оглавления
        pg.evaluate("delete state.days['w4d1'];localStorage.setItem(KEY,JSON.stringify(state))"); pg.reload(); pg.wait_for_function("state.days['w4d1']?.completed===true", timeout=15000)
        check(f"{E}: решённое раньше засчитывается при открытии сайта", True)
        # урок 7.5 относится к двум занятиям недели 3
        l75 = json.loads((P/'7-5.json').read_text())
        pg.evaluate("ks=>{for(const s of ks)state.notes.st['7-5:'+s]={ok:true,n:1,h:2};persist()}", [s['id'] for s in l75['steps'] if s['type'] in SC])
        pg.wait_for_function("!!contentData[3]", timeout=20000); pg.evaluate("persist()")
        check(f"{E}: без ответов собеседования занятие 3.1 не засчитано", not pg.evaluate("state.days['w3d1']?.completed"), pg.evaluate("lessonGate('w3d1')")[:120])
        pg.evaluate("act(()=>{state.notes.iv['w3d1']='1. ответ';persist()})")
        check(f"{E}: урок 7.5 и собеседование засчитывают занятие 3.1 (без проекта: Pulse Lite начинается в неделе 4)", pg.evaluate("state.days['w3d1']?.completed&&state.days['w3d1'].hint==='H2'"))
        check(f"{E}: нет ошибок JS", not errs, '; '.join(errs)[:300]); b.close()
print(f"\n{sum(res)}/{len(res)}"); sys.exit(0 if all(res) else 1)
