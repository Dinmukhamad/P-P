"""AI hints H1–H4 with clarifying questions: course tasks without written hints (then the reference apart), lesson-day tasks, the journal."""
import json
from urllib.parse import urlparse
from common import *

CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'authorization,content-type', 'Access-Control-Allow-Methods': 'GET,PUT,POST,OPTIONS'}
TEXT = {1: 'Какой индекс у **13-го** символа?', 2: 'Нужен срез с пустым началом: `s[:n]`.',
        3: '1. Возьми срез от начала строки.\n2. Конец среза — 12.\n```python\nprint(s[:12])\n```',
        4: '1. Строка уже в переменной `s`.\n2. Срез `s[:12]` берёт символы с 0 по 11.\n3. Выведи его — проверь на примере из условия.'}
QUESTIONS = ['Что именно непонятно: условие или почему печатается одна буква?', 'Какой вывод ты ожидаешь?']

class HintAPI(FakeAPI):
    """the mentor: questions once when asked to (only while the learner has not answered yet), otherwise the hint of the level"""
    def __init__(s): super().__init__(); s.asked = []; s.fail = False; s.ask_back = False
    def handle(s, route):
        rq = route.request
        if urlparse(rq.url).path == '/api/ai/hint' and rq.method == 'POST':
            body = json.loads(rq.post_data); s.asked.append(body)
            if s.fail: return route.fulfill(status=429, headers={**CORS, 'Content-Type': 'application/json'}, body=json.dumps({'detail': 'Лимит ИИ-запросов на сегодня исчерпан.'}))
            ask_back = s.ask_back and not body.get('dialog')
            reply = {'level': body['level'], 'understood': 'Нужно вывести первые 12 символов строки.', 'questions': QUESTIONS if ask_back else [],
                     'hint': '' if ask_back else TEXT[body['level']], 'today': {'used': len(s.asked), 'limit': 150}}
            return route.fulfill(status=200, headers={**CORS, 'Content-Type': 'application/json'}, body=json.dumps(reply))
        return super().handle(route)

with sync_playwright() as p:
    for eng in (p.webkit, p.chromium):
        E = eng.name; api = HintAPI(); b = eng.launch()
        c, pg, errs = page(b, api, 'me')
        pg.goto('http://127.0.0.1:8765/#u9-2'); pg.wait_for_selector('.ls-lesson', timeout=30000)
        k = pg.evaluate("RL.lessons['9-2'].steps.findIndex(s=>s.id==='t1')")
        pg.evaluate(f"location.hash='#u9-2/{k + 1}'"); pg.wait_for_selector('#ls-code')
        btn = pg.locator('[data-hc-ask="9-2:t1"]')
        check(f"{E}: до своей попытки — «Подсказка ИИ · H1» закрыта", btn.inner_text().strip() == 'Подсказка ИИ · H1' and btn.is_disabled())
        # one's own attempt (the check itself is covered by course_ui)
        pg.evaluate("lsSet('9-2','t1',{n:1,code:'s = \"In 2010, someone paid 10k Bitcoin for two pizzas.\"\\nprint(s[12])'});persist();lsRefresh()")
        pg.wait_for_function("!document.querySelector('[data-hc-ask=\"9-2:t1\"]').disabled")
        btn.dispatch_event('click'); pg.wait_for_function("(lsRec('9-2','t1').ah||[]).length===1", timeout=20000)
        q = api.asked[-1]
        check(f"{E}: H1 — запрос с условием, кодом ученика, эталоном и без прежних подсказок",
              q['level'] == 1 and q['place'] == 'lesson' and 'первые 12 символов' in q['task'] and 'print(s[12])' in q['code'] and 'print(s[:12])' in q['reference']
              and q['previous'] == [] and '9.2' in q['lesson'] and q['ask'] == '' and q['dialog'] == [], json.dumps(q, ensure_ascii=False)[:300])
        note = pg.locator('.ai-hint').first.inner_html()
        check(f"{E}: подсказка H1 на месте, уровень записан", '<b>H1 · ИИ.</b>' in note and '<b>13-го</b>' in note and pg.evaluate("lsRec('9-2','t1').h") == 1)
        check(f"{E}: следующая — «Подсказка ИИ · H2»", btn.inner_text().strip() == 'Подсказка ИИ · H2')
        # «что непонятно» → ИИ сначала спрашивает: ступень не тратится; ответ ученика уходит вместе с вопросами
        api.ask_back = True
        pg.fill('#hc-9-2-t1', 'не понимаю, почему печатается одна буква')
        btn.dispatch_event('click'); pg.wait_for_selector('.hc-q li', timeout=20000)
        q = api.asked[-1]
        check(f"{E}: «что непонятно» ушло ИИ, он уточняет, ступень не потрачена",
              q['level'] == 2 and q['ask'] == 'не понимаю, почему печатается одна буква' and pg.locator('.hc-q li').count() == 2
              and pg.evaluate("lsRec('9-2','t1').h") == 1 and pg.locator('[data-hc-reply="9-2:t1"]').is_visible())
        pg.fill('#hc-9-2-t1', 'жду первые 12 символов, а выходит одна буква')
        pg.locator('[data-hc-reply="9-2:t1"]').dispatch_event('click'); pg.wait_for_function("(lsRec('9-2','t1').ah||[]).length===2", timeout=20000)
        q = api.asked[-1]
        check(f"{E}: после ответа — подсказка H2; ИИ получил вопросы, ответ и прежнюю подсказку",
              q['level'] == 2 and q['previous'] == [TEXT[1]] and q['ask'] == 'не понимаю, почему печатается одна буква'
              and q['dialog'] == [{'who': 'ai', 'text': '\n'.join(QUESTIONS)}, {'who': 'me', 'text': 'жду первые 12 символов, а выходит одна буква'}]
              and pg.evaluate("lsRec('9-2','t1').h") == 2 and pg.locator('.hc-q').count() == 0, json.dumps(q, ensure_ascii=False)[:300])
        api.ask_back = False
        btn.dispatch_event('click'); pg.wait_for_function("(lsRec('9-2','t1').ah||[]).length===3", timeout=20000)
        h3 = pg.locator('.ai-hint').nth(2).inner_html()
        check(f"{E}: H3 — план по строкам и строка кода", api.asked[-1]['previous'] == [TEXT[1], TEXT[2]] and '<br>' in h3 and 'codeblock' in h3 and pg.evaluate("lsRec('9-2','t1').h") == 3, h3[:200])
        check(f"{E}: после H3 — «Подсказка ИИ · H4»", btn.inner_text().strip() == 'Подсказка ИИ · H4' and not btn.is_disabled())
        btn.dispatch_event('click'); pg.wait_for_function("(lsRec('9-2','t1').ah||[]).length===4", timeout=20000)
        sol = pg.locator('details.solution')
        check(f"{E}: H4 — разбор от ИИ, эталон отдельно и закрыт, кнопок подсказок больше нет",
              api.asked[-1]['level'] == 4 and pg.evaluate("lsRec('9-2','t1').h") == 4 and pg.locator('.ai-hint').count() == 4
              and sol.count() == 1 and 'Эталонное решение' in sol.inner_text() and not sol.evaluate("d=>d.open") and btn.count() == 0)
        pg.wait_for_function("ui.srv.rev>0&&!ui.srv.dirty", timeout=20000)
        st = api.states['me']['state']['notes']['st']['9-2:t1']
        check(f"{E}: подсказки и уровень — в записях базы", st.get('ah') == [TEXT[1], TEXT[2], TEXT[3], TEXT[4]] and st.get('h') == 4)
        pg.reload(); pg.wait_for_selector('#ls-code')
        check(f"{E}: после перезагрузки подсказки видны", pg.locator('.ai-hint').count() == 4)
        # an error of the AI: a readable message, nothing recorded, the button works again
        k2 = pg.evaluate("RL.lessons['9-2'].steps.findIndex(s=>s.id==='t2')")
        pg.evaluate(f"location.hash='#u9-2/{k2 + 1}'"); pg.wait_for_selector('[data-hc-ask="9-2:t2"]')
        pg.evaluate("lsSet('9-2','t2',{n:1});persist();lsRefresh()"); pg.wait_for_function("!document.querySelector('[data-hc-ask=\"9-2:t2\"]').disabled")
        api.fail = True; pg.locator('[data-hc-ask="9-2:t2"]').dispatch_event('click')
        pg.wait_for_function("document.querySelector('#toasts')?.innerText.includes('Лимит')", timeout=20000)
        pg.wait_for_function("!document.querySelector('[data-hc-ask=\"9-2:t2\"]').disabled", timeout=20000)
        check(f"{E}: ошибка ИИ — сообщение, уровень не изменился", pg.evaluate("lsRec('9-2','t2').h||0") == 0 and not pg.evaluate("lsRec('9-2','t2').ah"))
        api.fail = False
        # solved: no AI hints, H4 as before
        pg.evaluate("lsSet('9-2','t2',{ok:true,d:today()});persist();lsRefresh()")
        check(f"{E}: решённая задача — без подсказок ИИ, сразу H4", pg.locator('[data-ls-hint="t2"]').inner_text().strip() == 'H4 · Решение' and pg.locator('[data-hc-ask="9-2:t2"]').count() == 0)
        # a task with written hints keeps them and never asks the AI
        k9 = pg.evaluate("RL.lessons['9-2'].steps.findIndex(s=>s.id==='t9')"); n = len(api.asked)
        pg.evaluate(f"location.hash='#u9-2/{k9 + 1}'"); pg.wait_for_selector('[data-ls-hint="t9"]')
        pg.evaluate("lsSet('9-2','t9',{n:1});persist();lsRefresh()"); pg.wait_for_function("!document.querySelector('[data-ls-hint=\"t9\"]').disabled")
        pg.locator('[data-ls-hint="t9"]').dispatch_event('click'); pg.wait_for_timeout(500)
        check(f"{E}: у задачи с подсказками урока — свои H1–H3, ИИ не спрашивается", 'Нужен срез с пустым началом.' in pg.locator('.ls-step').inner_text() and len(api.asked) == n and pg.locator('.ai-hint').count() == 0)
        # a lesson-day task: written hints plus the AI helper; the AI hint opens the level like a written one
        pg.evaluate("location.hash='#w7d1/t01'"); pg.wait_for_selector('#task-w7d1t01', timeout=30000)
        pg.evaluate("state.tasks['w7d1t01']={passed:false,attempts:1,hint:'H0',code:'',date:today()};persist();rerenderTask('w7d1t01')")
        tb = pg.locator('[data-hc-ask="w7d1t01"]'); pg.wait_for_function("!document.querySelector('[data-hc-ask=\"w7d1t01\"]').disabled")
        check(f"{E}: у задачи занятия — «Подсказка ИИ · H1» рядом со своими подсказками", tb.inner_text().strip() == 'Подсказка ИИ · H1' and pg.locator('#task-w7d1t01 [data-hint]').count() >= 1)
        tb.dispatch_event('click'); pg.wait_for_function("(state.notes.hints['w7d1t01']||[]).length===1", timeout=20000)
        q = api.asked[-1]
        check(f"{E}: задача занятия — ИИ знает задачу и занятие, уровень H1 записан, своя H1 тоже открыта",
              q['place'] == 'task' and q['level'] == 1 and 'Неделя 7, занятие 1' in q['lesson'] and len(q['task']) > 20
              and pg.evaluate("state.tasks['w7d1t01'].hint") == 'H1' and pg.locator('#task-w7d1t01 .ai-hint').count() == 1
              and pg.locator('#task-w7d1t01 .hints .note').count() == 2, json.dumps(q, ensure_ascii=False)[:200])
        # the journal: the learner writes where they are stuck; the mentor asks first, the level goes into «Максимальная помощь»
        pg.evaluate("location.hash='#w4d1/log'"); pg.wait_for_selector('#dayForm'); pg.wait_for_selector('#jhelp')
        api.ask_back = True
        pg.fill('#hc-j-w4d1', 'застрял в задаче про срезы')
        pg.locator('[data-hc-ask="j:w4d1"]').dispatch_event('click'); pg.wait_for_selector('#jhelp .hc-q li', timeout=20000)
        q = api.asked[-1]
        check(f"{E}: журнал — ИИ получает занятие и сначала уточняет", q['place'] == 'journal' and 'Неделя 4' in q['task'] and q['ask'] == 'застрял в задаче про срезы' and q['level'] == 1)
        pg.fill('#hc-j-w4d1', 'не понимаю, как взять первые символы')
        pg.locator('[data-hc-reply="j:w4d1"]').dispatch_event('click'); pg.wait_for_function("(state.notes.hints['w4d1']||[]).length===1", timeout=20000)
        check(f"{E}: журнал — подсказка H1 на месте, «Максимальная помощь» стала H1 и ушла в черновик",
              pg.locator('#jhelp .ai-hint').count() == 1 and pg.evaluate("document.querySelector('#f-hint').value") == 'H1'
              and pg.evaluate("state.notes.journal['w4d1']?.hint") == 'H1' and api.asked[-1]['dialog'][1]['text'] == 'не понимаю, как взять первые символы')
        api.ask_back = False
        pg.wait_for_function("ui.srv.rev>0&&!ui.srv.dirty", timeout=20000)
        notes = api.states['me']['state']['notes']
        check(f"{E}: подсказки задачи занятия и журнала — в записях базы", notes.get('hints', {}).get('w7d1t01') == [TEXT[1]] and notes.get('hints', {}).get('w4d1') == [TEXT[1]])
        check(f"{E}: нет ошибок JS", not errs, errs[:2]); c.close(); b.close()
print(f"\n{sum(res)}/{len(res)}")
