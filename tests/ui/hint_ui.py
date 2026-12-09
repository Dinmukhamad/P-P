"""AI hints H1–H3 for the course tasks without written hints, then H4 (the solution)."""
import json
from urllib.parse import urlparse
from common import *

CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'authorization,content-type', 'Access-Control-Allow-Methods': 'GET,PUT,POST,OPTIONS'}
TEXT = {1: 'Какой индекс у **13-го** символа?', 2: 'Нужен срез с пустым началом: `s[:n]`.',
        3: '1. Возьми срез от начала строки.\n2. Конец среза — 12.\n```python\nprint(s[:12])\n```'}

class HintAPI(FakeAPI):
    def __init__(s): super().__init__(); s.asked = []; s.fail = False
    def handle(s, route):
        rq = route.request
        if urlparse(rq.url).path == '/api/ai/hint' and rq.method == 'POST':
            body = json.loads(rq.post_data); s.asked.append(body)
            if s.fail: return route.fulfill(status=429, headers={**CORS, 'Content-Type': 'application/json'}, body=json.dumps({'detail': 'Лимит ИИ-запросов на сегодня исчерпан.'}))
            return route.fulfill(status=200, headers={**CORS, 'Content-Type': 'application/json'},
                                 body=json.dumps({'level': body['level'], 'hint': TEXT[body['level']], 'today': {'used': len(s.asked), 'limit': 150}}))
        return super().handle(route)

with sync_playwright() as p:
    for eng in (p.webkit, p.chromium):
        E = eng.name; api = HintAPI(); b = eng.launch()
        c, pg, errs = page(b, api, 'me')
        pg.goto('http://127.0.0.1:8765/#u9-2'); pg.wait_for_selector('.ls-lesson', timeout=30000)
        k = pg.evaluate("RL.lessons['9-2'].steps.findIndex(s=>s.id==='t1')")
        pg.evaluate(f"location.hash='#u9-2/{k + 1}'"); pg.wait_for_selector('#ls-code')
        btn = pg.locator('[data-ls-hint="t1"]')
        check(f"{E}: до своей попытки — «Подсказка ИИ · H1» закрыта", btn.inner_text().strip() == 'Подсказка ИИ · H1' and btn.is_disabled())
        # one's own attempt (the check itself is covered by course_ui)
        pg.evaluate("lsSet('9-2','t1',{n:1,code:'s = \"In 2010, someone paid 10k Bitcoin for two pizzas.\"\\nprint(s[12])'});persist();lsRefresh()")
        pg.wait_for_function("!document.querySelector('[data-ls-hint=\"t1\"]').disabled")
        btn.dispatch_event('click'); pg.wait_for_function("(lsRec('9-2','t1').ah||[]).length===1", timeout=20000)
        q = api.asked[-1]
        check(f"{E}: H1 — запрос с условием, кодом ученика, эталоном и без прежних подсказок",
              q['level'] == 1 and 'первые 12 символов' in q['task'] and 'print(s[12])' in q['code'] and 'print(s[:12])' in q['reference'] and q['previous'] == [] and '9.2' in q['lesson'], json.dumps(q, ensure_ascii=False)[:300])
        note = pg.locator('.ai-hint').first.inner_html()
        check(f"{E}: подсказка H1 на месте, уровень записан", '<b>H1 · ИИ.</b>' in note and '<b>13-го</b>' in note and pg.evaluate("lsRec('9-2','t1').h") == 1)
        check(f"{E}: следующая — «Подсказка ИИ · H2»", btn.inner_text().strip() == 'Подсказка ИИ · H2')
        btn.dispatch_event('click'); pg.wait_for_function("(lsRec('9-2','t1').ah||[]).length===2", timeout=20000)
        check(f"{E}: H2 знает про H1", api.asked[-1]['level'] == 2 and api.asked[-1]['previous'] == [TEXT[1]])
        btn.dispatch_event('click'); pg.wait_for_function("(lsRec('9-2','t1').ah||[]).length===3", timeout=20000)
        h3 = pg.locator('.ai-hint').nth(2).inner_html()
        check(f"{E}: H3 — план по строкам и строка кода", api.asked[-1]['previous'] == [TEXT[1], TEXT[2]] and '<br>' in h3 and 'codeblock' in h3 and pg.evaluate("lsRec('9-2','t1').h") == 3, h3[:200])
        check(f"{E}: после H3 — «H4 · Решение»", btn.inner_text().strip() == 'H4 · Решение' and not btn.is_disabled())
        btn.dispatch_event('click'); pg.wait_for_selector('details.solution')
        check(f"{E}: H4 — решение, уровень 4, ИИ больше не спрашивали", pg.evaluate("lsRec('9-2','t1').h") == 4 and len(api.asked) == 3)
        pg.wait_for_function("ui.srv.rev>0&&!ui.srv.dirty", timeout=20000)
        st = api.states['me']['state']['notes']['st']['9-2:t1']
        check(f"{E}: подсказки и уровень — в записях базы", st.get('ah') == [TEXT[1], TEXT[2], TEXT[3]] and st.get('h') == 4)
        pg.reload(); pg.wait_for_selector('#ls-code')
        check(f"{E}: после перезагрузки подсказки видны", pg.locator('.ai-hint').count() == 3)
        # an error of the AI: a readable message, nothing recorded, the button works again
        k2 = pg.evaluate("RL.lessons['9-2'].steps.findIndex(s=>s.id==='t2')")
        pg.evaluate(f"location.hash='#u9-2/{k2 + 1}'"); pg.wait_for_selector('[data-ls-hint="t2"]')
        pg.evaluate("lsSet('9-2','t2',{n:1});persist();lsRefresh()"); pg.wait_for_function("!document.querySelector('[data-ls-hint=\"t2\"]').disabled")
        api.fail = True; pg.locator('[data-ls-hint="t2"]').dispatch_event('click')
        pg.wait_for_function("document.querySelector('#toasts')?.innerText.includes('Лимит')", timeout=20000)
        pg.wait_for_function("!document.querySelector('[data-ls-hint=\"t2\"]').disabled", timeout=20000)
        check(f"{E}: ошибка ИИ — сообщение, уровень не изменился", pg.evaluate("lsRec('9-2','t2').h||0") == 0 and not pg.evaluate("lsRec('9-2','t2').ah"))
        api.fail = False
        # solved: no AI hints, H4 as before
        pg.evaluate("lsSet('9-2','t2',{ok:true,d:today()});persist();lsRefresh()")
        check(f"{E}: решённая задача — без подсказок ИИ, сразу H4", pg.locator('[data-ls-hint="t2"]').inner_text().strip() == 'H4 · Решение')
        # a task with written hints keeps them and never asks the AI
        k9 = pg.evaluate("RL.lessons['9-2'].steps.findIndex(s=>s.id==='t9')"); n = len(api.asked)
        pg.evaluate(f"location.hash='#u9-2/{k9 + 1}'"); pg.wait_for_selector('[data-ls-hint="t9"]')
        pg.evaluate("lsSet('9-2','t9',{n:1});persist();lsRefresh()"); pg.wait_for_function("!document.querySelector('[data-ls-hint=\"t9\"]').disabled")
        pg.locator('[data-ls-hint="t9"]').dispatch_event('click'); pg.wait_for_timeout(500)
        check(f"{E}: у задачи с подсказками урока — свои H1–H3, ИИ не спрашивается", 'Нужен срез с пустым началом.' in pg.locator('.ls-step').inner_text() and len(api.asked) == n and pg.locator('.ai-hint').count() == 0)
        check(f"{E}: нет ошибок JS", not errs, errs[:2]); c.close(); b.close()
print(f"\n{sum(res)}/{len(res)}")
