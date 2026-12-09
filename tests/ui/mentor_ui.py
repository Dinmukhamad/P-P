import json
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[2]  # the repository
PROT=(ROOT / 'protected')
W4=json.loads((PROT/'content/w04.json').read_text())
SOL=W4['days'][0]['project']['task']['solution']['code']
res=[]
def check(n,c,x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+(f"  [{x}]" if x else ""))

class Fake:
    """auth + records + AI routes of the API, in memory; the AI answers are scripted"""
    def __init__(s): s.state=None; s.rev=0; s.calls=[]; s.project_verdicts=['частично','верно']
    def handle(s, route):
        rq=route.request; path=urlparse(rq.url).path; m=rq.method
        cors={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET,PUT,POST,OPTIONS'}
        def out(code,body): route.fulfill(status=code,headers={**cors,'Content-Type':'application/json'},body=json.dumps(body,ensure_ascii=False))
        if m=='OPTIONS': return route.fulfill(status=204,headers=cors)
        if (rq.headers.get('authorization') or '')!='Bearer tok': return out(401,{'detail':'Нужно войти.'})
        body=json.loads(rq.post_data) if rq.post_data else {}
        if path.startswith('/api/ai/'): s.calls.append((path,body))
        today={'used':1,'limit':150}
        if path=='/api/auth/me': return out(200,{'login':'me'})
        if path=='/api/state':
            if m=='GET': return out(200,{'state':s.state,'revision':s.rev,'saved_at':None,'updated_at':None})
            if body['base_revision']!=s.rev: return out(409,{'detail':{'state':s.state,'revision':s.rev,'saved_at':None}})
            s.state=body['state']; s.rev+=1; return out(200,{'revision':s.rev,'updated_at':None})
        if path=='/api/history': return out(200,[])
        if path.startswith('/api/content/'):
            f=PROT/path[len('/api/content/'):]
            return route.fulfill(status=200,headers={**cors,'Content-Type':'application/json'},body=f.read_bytes())
        if path=='/api/ai/prompt': return out(200,{'prompt':'# ИИ-наставник\n\n## Роль `journal`\n- пишет журнал по фактам'})
        if path=='/api/ai/check':
            v='верно'
            if body['kind']=='project': v=s.project_verdicts.pop(0) if s.project_verdicts else 'верно'
            return out(200,{'verdict':v,'feedback':'Отзыв наставника.','next_step':'Проверь границы.','today':today})
        if path=='/api/ai/journal':
            return out(200,{'outcome':'Решил уроки 9.1 и 9.2 и первый шаг Pulse Lite.','evidence':'Уроки 9.1, 9.2; шаг «старт: короткий логин»','tests':'Все автотесты прошли.',
                            'error':'Шаг проекта вернули на доработку: не было разделения.','docs':'Теория уроков курса','independence':3,'decision':'двигаться дальше','today':today})
        if path=='/api/ai/exam':
            return out(200,{'task':{'title':'Палиндром','text':'Ввод: строка. Вывод: YES, если строка читается одинаково в обе стороны, иначе NO.',
                     'solution':"s = input()\nprint('YES' if s == s[::-1] else 'NO')",'tests':['abba','abc','a','','xyzzyx','ab','level']},
                     'bug':{'text':'Программа должна напечатать строку задом наперёд.','code':'print(input()[::1])','solution':'print(input()[::-1])','tests':['abc','xy','q'],'note':'шаг среза 1 вместо -1'},
                     'questions':['Что вернёт s[::-1]?','Чем срез отличается от индекса?','Что будет при s[5:2]?'],'answers':['строку наоборот','срез — новая строка','пустая строка'],'today':today})
        if path=='/api/ai/grade':
            return out(200,{'theory':18,'practice':24,'independent':20,'debug':13,'explain':12,'total':87,'evidence':'Все тесты задачи пройдены, ошибка найдена.',
                            'decision':'двигаться дальше','next_step':'Повтори отрицательный шаг среза.','feedback':'- Задача решена чисто.\n- Вопрос 3 раскрыт не полностью.','today':today})
        return out(404,{'detail':'нет'})

with sync_playwright() as p:
    for eng in (p.chromium,p.webkit):
        E=eng.name; api=Fake()
        b=eng.launch(); c=b.new_context(viewport={'width':1280,'height':900},service_workers='block')
        c.add_init_script("window.PBQ_API_URL='https://api.test';localStorage.setItem('dinmukhamad_python_roadmap_44_v1_auth',JSON.stringify({token:'tok',login:'me'}));")
        for pat in ("**://*.onrender.com/**","**://fonts.googleapis.com/**","**://fonts.gstatic.com/**"): c.route(pat,lambda r:r.abort())
        c.route("https://api.test/**",api.handle)
        pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('#tabs .tab'); pg.wait_for_function("!!RL.index",timeout=30000)
        pg.evaluate("act(()=>{state.activeWeek=4;state.plan[today()]=5;persist()})")
        pg.wait_for_function("!!contentData[4]",timeout=30000)
        # solve every course step of 9.1 and 9.2
        pg.evaluate("""async()=>{for(const id of['9-1','9-2']){const L=await getContent(`lessons/${id}.json`);RL.lessons[id]=L;
          for(const s of L.steps)if(s.id&&(LS_QUIZ.has(s.type)||s.type==='html'||s.type==='theory'||s.type==='playground'))state.notes.st[`${id}:${s.id}`]={ok:true,n:1,h:0,d:today()}}
          persist();render()}""")
        pg.wait_for_timeout(300)
        g=pg.evaluate("lessonGate('w4d1')")
        check(f"{E}: уроки решены, но день ждёт проект и собеседование", not pg.evaluate("state.days.w4d1?.completed") and 'шаг проекта' in g and 'собеседования' in g, g[:160])
        # interview is open now that the lessons are solved
        pg.goto('http://127.0.0.1:8765/#w4d1/iv'); pg.wait_for_selector('#ivNotes')
        check(f"{E}: собеседование открылось после уроков", pg.locator('#ivNotes').count()==1)
        pg.fill('#ivNotes','1. Строки неизменяемы: s[0]="x" — ошибка.\n2. find вернёт -1, index — ошибку.\n3. len считает символы.')
        pg.locator('[data-ai="w4d1:iv"]').dispatch_event('click'); pg.wait_for_function("state.notes.ai['w4d1:iv']?.v==='верно'",timeout=20000)
        # the project step: tests, then the AI review by itself
        pg.goto('http://127.0.0.1:8765/#w4d1/project'); pg.wait_for_selector('#ed-w4d1tp')
        pg.fill('#ed-w4d1tp',SOL); pg.evaluate("checkTask('w4d1tp')")
        pg.wait_for_function("state.notes.ai['w4d1tp']",timeout=60000)
        check(f"{E}: после тестов шаг проекта сам ушёл на проверку ИИ (kind project)", any(x[0]=='/api/ai/check' and x[1]['kind']=='project' for x in api.calls))
        check(f"{E}: «частично» — день не засчитан", pg.evaluate("state.notes.ai['w4d1tp'].v")=='частично' and not pg.evaluate("state.days.w4d1?.completed"))
        pg.fill('#ed-w4d1tp',SOL+'\n# разделил ввод и вывод\n'); pg.evaluate("checkTask('w4d1tp')")
        pg.wait_for_function("state.notes.ai['w4d1tp']?.v==='верно'",timeout=60000)
        pg.wait_for_function("state.days.w4d1?.aj===true",timeout=30000)
        d=pg.evaluate("state.days.w4d1")
        check(f"{E}: «верно» — день засчитан сам, журнал написал ИИ", d['completed'] and d['aj'] and d['outcome'].startswith('Решил уроки 9.1') and d['independence']=='3', json.dumps(d,ensure_ascii=False)[:200])
        check(f"{E}: минуты в журнале — по времени на сайте или плану (5 ч)", d['minutes'] in ('300',) or int(d['minutes'])>0, d['minutes'])
        jb=[x[1] for x in api.calls if x[0]=='/api/ai/journal'][-1]
        check(f"{E}: ИИ получил факты дня: уроки курса, проект, собеседование, время", 'Урок курса 9.2' in jb['facts'] and 'Задача проекта' in jb['facts'] and 'собеседования' in jb['facts'] and 'Время на сайте' in jb['facts'])
        pg.goto('http://127.0.0.1:8765/#w4d1/log'); pg.wait_for_selector('#dayForm')
        check(f"{E}: в журнале пометка «написал ИИ-наставник»", 'написал ИИ-наставник' in pg.locator('#lessonPage').inner_text())
        # rules: the prompt
        pg.goto('http://127.0.0.1:8765/#rules'); pg.wait_for_selector('#mentor')
        pg.wait_for_function("document.querySelector('#mentor .mentor-doc h4')",timeout=20000)
        check(f"{E}: «Правила» показывают промт наставника", 'Роль journal' in pg.locator('#mentor').text_content().replace('`',''))
        # the week exam
        pg.evaluate("act(()=>{for(let i=1;i<5;i++)state.days[dkey(4,i)]={...state.days.w4d1,aj:true};persist()})")
        pg.evaluate("openScore(4)"); pg.wait_for_selector('[data-exam-make="4"]')
        pg.locator('[data-exam-make="4"]').dispatch_event('click'); pg.wait_for_selector('.exam-part',timeout=90000)
        ex=pg.evaluate("state.notes.exam[4]")
        check(f"{E}: экзамен составлен, ответы тестов получены запуском эталона", len(ex['task']['tests'])==6 and ex['task']['tests'][0]=={'in':'abba','out':'YES'} and all(t['in']!='' for t in ex['task']['tests']), [t['in'] for t in ex['task']['tests']])
        check(f"{E}: у кода с ошибкой есть тесты, на которых она видна", len(ex['bug']['tests'])==3 and ex['ans']['fix']=='print(input()[::1])')
        pg.fill('[data-exam-field="code"]',"s = input()\nprint('YES' if s == s[::-1] else 'NO')")
        pg.fill('[data-exam-field="fix"]','print(input()[::-1])')
        pg.fill('[data-exam-field="why"]','Шаг среза был 1, а нужен -1.')
        for k in range(3): pg.fill(f'[data-exam-field="q{k}"]',f'Ответ {k+1} своими словами.')
        pg.locator('[data-exam-grade="4"]').dispatch_event('click'); pg.wait_for_function("state.notes.exam[4]?.res?.graded",timeout=90000)
        gb=[x[1] for x in api.calls if x[0]=='/api/ai/grade'][-1]
        check(f"{E}: ИИ получил результаты тестов экзамена", 'тесты: 6 из 6' in gb['answer'] and 'тесты: 3 из 3' in gb['answer'] and 'Эталон ответа' in gb['exam'])
        sc=pg.evaluate("({t:scoreTotal(state.scores[4]),r:state.scores[4].reviewer,d:state.scores[4].decision})")
        check(f"{E}: проверка недели записана ИИ: 87, двигаться дальше", sc['t']==87 and 'ИИ-наставник' in sc['r'] and sc['d']=='двигаться дальше', sc)
        check(f"{E}: окно показывает результат и отзыв", 'Задача решена чисто' in pg.locator('#scoreDialog').inner_text())
        pg.screenshot(path=f'shots/exam_{E}.png')
        check(f"{E}: нет ошибок JS", not errs, errs[:2])
        b.close()
print(f"{sum(res)}/{len(res)}")
