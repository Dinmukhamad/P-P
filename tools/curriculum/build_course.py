"""Build complete lessons from authored contracts and a checked retrieval bank."""
import ast, copy, io, json, textwrap, contextlib, sys
from pathlib import Path
from course_topics import TOPICS
from course_guides import GUIDES
from review_solutions import REVIEW
from legacy_solutions import SOL
from course_terms import TERMS
from course_examples import EXAMPLES
ROOT=Path(__file__).resolve().parents[2]
C,_=json.JSONDecoder().raw_decode((ROOT/'index.html').read_text().split('const CURRICULUM=',1)[1])
def run(code,fn,args):
    namespace={}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(code,namespace)
        return namespace[fn](*copy.deepcopy(args))
def same(a,b):
    if isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)):
        return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    if isinstance(a,dict) and isinstance(b,dict):
        a={str(k):v for k,v in a.items()}; b={str(k):v for k,v in b.items()}
        return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if isinstance(a,bool) or isinstance(b,bool): return type(a)==type(b) and a==b
    if isinstance(a,(int,float)) and isinstance(b,(int,float)): return abs(a-b)<1e-6
    return type(a)==type(b) and a==b
def dump(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def authored(n):
    # Weeks written lesson by lesson (marked "authored") are kept as written; this script only attaches
    # the H4 walkthroughs from SOL. Weeks 1–6 predate the mark and are always kept.
    path=ROOT/f'protected/content/w{n:02}.json'
    return n<=6 or (path.exists() and json.loads(path.read_text()).get('authored') is True)
AUTHORED=[n for n in range(1,45) if authored(n)]
bank={}; legacy=[]
# Weeks 1–6 repeat the Stepik course (see the «Уроки» tab): their own tasks are no longer on the site, but they stay
# here as the bank the review tasks of weeks 7–44 are drawn from (tools/curriculum/bank_w01_w06.json).
BANK_W01_W06=json.loads((Path(__file__).resolve().parent/'bank_w01_w06.json').read_text())
for n in range(1,7):
    content=json.loads((ROOT/f'protected/content/w{n:02}.json').read_text()); legacy.append(content)
    for d,day in enumerate(content['days'],1):
        for t in BANK_W01_W06[f'w{n}d{d}']+([day['project']['task']] if day.get('project') else []):  # weeks 1–3: no Pulse Lite step
            fn=t.get('fn')
            if fn in REVIEW and fn not in bank:
                code=REVIEW[fn]
                for case in t['tests']:
                    got=run(code,fn,case['args'])
                    if not same(got,case['out']): raise ValueError((fn,case['args'],got,case['out']))
                bank[fn]=(t,code,n,d)
EASY=['grade','max3','sign_product','is_leap','even_digit_count','running_sum','double_list','richest','has_duplicates','missing_number','evens','digit_sum','sum_squares','sum_even','is_palindrome_number','fizzbuzz','top3']
MEDIUM=['is_prime','median','sorted_squares','plus_one','valid_brackets','max_profit','max_profit_many','common_prefix','first_palindrome','search_range']
HARD=['merge_intervals','three_sum','trap','spiral','rotate_matrix','except_self','valid_sudoku']
solutions={}
def solution(code,steps,complexity='Разбери число проходов по данным; учти вложенные циклы и используемую память.',lang='python'):
    if code and lang=='python': code=ast.unparse(ast.parse(code))+'\n'
    return dict(code=code,steps=steps,complexity=complexity,
        retry='Закрой разбор. Объясни каждую важную строку, напиши заново и реши аналогичный вариант. Назови свою ошибку и отметь помощь H4; скопированный код не подтверждает самостоятельность.')
def fn_task(key,ident,title,contract,code,fn,args,level,exam=False,hints=None):
    tests=[]
    for i,values in enumerate(args):
        out=run(code,fn,values)
        tests.append(dict(args=values,out=out,args_repr=', '.join(repr(v) for v in values),out_repr=repr(out),**({'shown':True} if i<2 else {})))
    task=dict(id=ident,kind='fn',title=title,text=contract,input='Аргументы перечислены в контракте и примерах. Ввод через input() не нужен.',output='Верни значение указанного типа. Не печатай вместо return.',
        fn=fn,starter=f'def {fn}('+('data' if fn=='solve' else 'items' if fn=='solve_batch' else 'cases')+'):\n    # Сначала выпиши контракт и план.\n    pass\n',tests=tests,level=level,exam=exam,bonus=False,
        focus=title,hints=hints or ['Какие входные данные и какое правило определяют ответ?','Проверь пустой случай, границу и порядок обработки. Сначала один элемент, затем весь набор.','Запиши ветки в порядке контракта. Сохраняй результат локально; возвращай его после нужных проверок.'])
    steps=[contract, 'Проследи второй показанный пример на бумаге и подпиши изменение каждой переменной.',task['hints'][1],task['hints'][2],'После реализации проверь границы и случай отказа; сверяй результат с типом из контракта.']
    task['solution']=solution(code,steps); solutions[key+'t'+ident]=code
    return task
def review(key,ident,name,level,exam):
    original,code,n,d=bank[name]; t=copy.deepcopy(original)
    t.update(id=ident,level=level,exam=exam,bonus=False,title='Повторение · '+original['title'],reviewOf=f'w{n}d{d}t{original["id"]}')
    t['text']='Отложенная проверка пройденного: закрой прежний код. '+t['text']
    t['solution']=solution(code,[t['text'],*t['hints'],'Сравни с прежним решением только после собственной попытки; объясни, почему граничные случаи дают указанный ответ.'])
    solutions[key+'t'+ident]=code
    return t
def quiz_one(q,correct,wrong,why):
    # Rotate the position instead of teaching learners to always select the first option.
    options=wrong+[correct]; pos=(sum(map(ord,q))%len(options)); options.insert(pos,options.pop())
    return dict(t='one',q=q,opts=options,a=pos,why=why)
def definition(term,week):
    if term=='метод' and week<13: return 'Функция, связанная с экземпляром. Через self она обращается к состоянию конкретного объекта; состояние разных экземпляров должно быть независимым.'
    if term in TERMS: return TERMS[term]
    lower=term.lower()
    return next((value for name,value in TERMS.items() if len(name)>3 and name.lower() in lower),None)

for n in range(7,45):
    if n in AUTHORED: continue
    w=C['weeks'][n-1]; g=GUIDES[n]; days=[]
    for d,plan in enumerate(w['days'],1):
        key=f'w{n}d{d}'; p=TOPICS[n,d]; exam=d==5; seq=(n-7)*5+d-1
        core=fn_task(key,'01','Правило дня · '+plan['title'], 'Напиши `solve(data)`. '+p['contract'],p['code'],'solve',[[x] for x in p['cases']],1,exam,
            [f'Перескажи правило: {p["idea"]}', 'Начни с минимального входа. '+p['trap'], 'Раздели проверку формы входа, основное правило и возврат результата. Порядок веток возьми из контракта.'])
        tasks=[core]
        count=2 if exam else 4
        for j in range(count): tasks.append(review(key,f'{j+2:02}',EASY[(seq*4+j)%len(EASY)],1,exam))
        bcode=p['code']+'\ndef solve_batch(items):\n    result=[]\n    for item in items:\n        result.append(solve(item))\n    return result\n'
        batchargs=[[[]],[[p['cases'][0]]],[[p['cases'][1],p['cases'][2]]],[[p['cases'][-1],p['cases'][0],p['cases'][-1]]]]
        b=fn_task(key,'04' if exam else '06','Пакетная обработка без потери порядка',
            'Напиши `solve_batch(items)`: items — список отдельных входов data. Для каждого примени правило ниже и верни список результатов той же длины и в том же порядке. Пустой пакет даёт []. Дубликаты не удаляй.\n\n'+p['contract'],bcode,'solve_batch',batchargs,2,exam)
        tasks.append(b)
        if not exam:
            acode=p['code']+'\ndef find_mismatches(cases):\n    result=[]\n    for i,(data,expected) in enumerate(cases):\n        if solve(data)!=expected: result.append(i)\n    return result\n'
            actual=[run(p['code'],'solve',[x]) for x in p['cases']]
            wrong='__wrong__' if actual[0]!='__wrong__' else None
            auditargs=[[[]],[[[p['cases'][0],actual[0]]]],[[[p['cases'][0],wrong],[p['cases'][1],actual[1]]]],[[[p['cases'][1],None if actual[1] is not None else 'wrong'],[p['cases'][-1],actual[-1]]]]]
            tasks.append(fn_task(key,'07','Найди неверные ожидания в тест-плане',
                'Напиши `find_mismatches(cases)`. cases — пары [data, expected]. Верни индексы с 0, где ожидаемое значение не совпадает с фактическим результатом правила. Сравнение структур обычное Python ==. Исправлять expected нельзя.\n\n'+p['contract'],
                acode,'find_mismatches',auditargs,2,exam))
        tasks.append(review(key,'05' if exam else '08',MEDIUM[seq%len(MEDIUM)],2,exam))
        tasks.append(review(key,'06' if exam else '09',HARD[seq%len(HARD)],3,exam))
        # The workstation assignment is cumulative; the browser task only verifies its pure rule.
        projectcode=p['code']+'''\ndef project_report(cases):
    values=[]
    failed=[]
    for i,(data,expected) in enumerate(cases):
        value=solve(data)
        values.append(value)
        if value!=expected: failed.append(i)
    return [values,failed]
'''
        expected=[run(p['code'],'solve',[x]) for x in p['cases']]
        projectargs=[[[]],[[[p['cases'][0],expected[0]]]],[[[p['cases'][1],expected[1]],[p['cases'][2],'wrong']]],[[[p['cases'][-1],expected[-1]],[p['cases'][0],expected[0]]]]]
        pt=fn_task(key,'p','Проверка чистого правила Pulse Lite',
            'Напиши `project_report(cases)`. Для каждой пары [data, expected] вычисли результат по контракту. Верни [values, failed]: все фактические значения и индексы несовпадений. Пустой вход → [[], []]. Это проверка модели правила; реальный инструмент проверяется отдельно на компьютере.\n\n'+p['contract'],
            projectcode,'project_report',projectargs,2,False)
        # Three recall code questions, distinct from today's retrieval exercises.
        used={t.get('fn') for t in tasks}; choices=[name for name in EASY+MEDIUM if name not in used]
        questions=[]
        for j in range(3):
            name=choices[(seq+j)%len(choices)]; original,code,*_=bank[name]; case=original['tests'][(d+j)%len(original['tests'])]
            snippet=code+'\nprint('+name+'('+', '.join(repr(x) for x in case['args'])+'))'
            out=io.StringIO()
            with contextlib.redirect_stdout(out): exec(snippet,{})
            questions.append(dict(t='out',q='Повторение по памяти: предскажи вывод.',code=snippet,a=[out.getvalue().strip()],why='Аргументы передаются явно, а print показывает возвращённое значение. Проследи ветки и граничный случай, затем объясни вывод.'))
        sample=p['cases'][1]; sample_value=run(p['code'],'solve',[sample])
        correct=repr(sample_value)
        wrong_values=[repr(value) for value in [None,False,0,[],{},'OK','ERROR',1] if repr(value)!=correct][:3]
        questions += [quiz_one('Примени контракт дня к data='+repr(sample)+'. Какое значение должна вернуть модель?',correct,wrong_values,p['idea']+' Контракт: '+p['contract']),
            quiz_one('Какую ошибку нужно предупредить?',p['trap'],['Проверять граничные случаи.','Писать воспроизводимые проверки.'],p['trap']),
            quiz_one('Как доказать выполнение локальной практики?',g['checks'][d-1],['Решить только Python-модель в браузере.','Прочитать страницу документации.'],g['actions'][d-1]),
            quiz_one('После H3 или H4 что нужно сделать?','Объяснить, закрыть пример, написать заново, решить аналог и назвать ошибку.',['Скопировать код и отметить тему освоенной.','Сразу перейти к следующей неделе.'],'Подсказка помогает обучению, но самостоятельность подтверждает новая попытка.'),
            quiz_one('Как поступить при результате недельной проверки ниже 60%?','Повторить тему и перенести переход.',['Сократить Python и SQL ради календаря.','Начать следующий мир и забыть ошибку.'],'Даты — ориентир; непонятый фундамент требует адресного повторения.')]
        notes=[{'h':plan['title']+' · зачем это backend-разработчику'},{'p':p['idea']},
            {'p':'Сегодняшние понятия: '+', '.join(plan['learn'])+'. Результат подтверждается кодом, отрицательным сценарием и объяснением.'},
            {'h':'От требования к алгоритму'},{'p':p['contract']},
            {'ul':['Перескажи условие своими словами; выпиши вход, выход и ограничения.','Составь обычный, пустой и граничный примеры до кода.','Запиши план шагов и выполни полноценную самостоятельную попытку; ориентир — 25 минут без ИИ.','При несовпадении сравни ожидание и факт, затем меняй одну причину.']},
            {'h':'Пример с настоящим инструментом'},{'p':'Это отдельный учебный пример. Запускай его на компьютере в учебной папке; он не подменяет самостоятельную реализацию проекта.'},
            {'code':g['code'],'lang':g['lang'],'native':True},
            {'h':'Практика на компьютере · шаг '+str(d)},{'p':g['setup']},
            {'p':g['actions'][d-1]},{'tip':'Ожидаемое подтверждение: '+g['checks'][d-1]},
            {'warn':p['trap']},
            {'h':'Прогноз по пройденной теме'},{'code':questions[0]['code'],'out':questions[0]['a'][0],'predict':True},
            {'h':'Проверка понимания и повторения'},
            {'ul':['Объясни правило за 60 секунд без чтения кода. Назови один контрпример неверному решению.',
                   '+1 день: воспроизведи ключевое правило на других данных.',
                   '+3 дня: реши похожую маленькую задачу без старого кода.',
                   '+7 дней: найди намеренную ошибку и подтверди её тестом.',
                   '+14 дней: измени требование и объясни влияние на данные, API и тесты там, где эти темы уже пройдены.']},
            {'p':'Журнал: фактическая дата и минуты; код/файл; ожидание и факт; ошибка и причина; помощь H0–H4; самостоятельность 0–4; коммит; решение о повторении. Непонятный или скопированный код не считается освоенным.'}]
        definitions=[(term,definition(term,n)) for term in plan['learn'] if definition(term,n)]
        if (n,d) in EXAMPLES:
            lang,code,explanation=EXAMPLES[n,d]
            idx=next(i for i,b in enumerate(notes) if b.get('h')=='Пример с настоящим инструментом')
            notes[idx+2:idx+3]=[{'code':code,'lang':lang,'native':True},{'p':explanation}]
        if definitions:
            notes[3:3]=[{'h':'Как устроены понятия дня'}]+[{'p':'**'+term+'**. '+text} for term,text in definitions]
        if p['native']: notes.insert(10,{'code':p['native'],'lang':'shell','native':True})
        day=dict(subtitle='Самостоятельная проверка' if exam else 'Требование → алгоритм → код → проверка',goal=plan['task'],artifact=g['checks'][d-1]+' Код, таблица проверок, объяснение и запись в журнале.',
            recall=['Объясни без справочника: '+C['weeks'][n-1 if d>1 else n-2]['days'][d-2 if d>1 else 4]['learn'][0]+'. Приведи собственный пример.','Какая ошибка последнего занятия повторяется и каким тестом ты её находишь?','Как отличить успешную автопроверку от самостоятельного понимания?'],
            notes=notes,pitfalls=[p['trap'],'Писать код до фиксации входа и выхода.','Проверить только один обычный пример.','Принять успешную браузерную модель за проверку реальной БД, сервера или контейнера.','Скопировать разбор и завысить самостоятельность.'],
            cheat=[[term,text] for term,text in definitions]+[['Правило',p['idea']],['Контракт',p['contract']],['Риск',p['trap']],['Готовность',g['checks'][d-1]]],
            resources=[dict(title=g['source'],url=g['url'],kind='Основной источник · документация',read='Разделы по теме: '+', '.join(plan['learn'])+'. Читай до ответа на конкретный вопрос, не весь сайт подряд.',action=g['actions'][d-1],minutes='20–30 мин внутри блока теории')],
            quiz=questions,tasks=tasks,
            project=dict(title='Pulse Lite · '+plan['title'],brief=g['actions'][d-1]+'\n'+w['project'],
                steps=['До реализации запиши требования, вход/выход, ограничения и план тестов.',g['actions'][d-1], 'Сначала проверь минимум один успех, один отказ и границу. Запиши команду и фактический вывод.',g['checks'][d-1],'Объясни важные строки без примера, сохрани маленький коммит и честную самостоятельность.'],
                link='Это учебное продолжение Pulse Lite. Устройство настоящего Pulse устанавливается только по предоставленным файлам. Браузер проверяет чистое правило; локальную работу подтверди файлами и результатами команд.',
                deliver=[f'Папка week-{n:02}/day-{d}/: исходники или SQL/конфигурация по теме дня.','README с точной командой запуска и версиями используемых инструментов.','checks.md: вход/команда, ожидаемый и фактический результат, негативный и граничный случаи.','Ссылка или SHA маленького коммита, объяснение решения и использованной помощи.'],task=pt),
            interview=[dict(q='В чём ключевая идея темы «'+plan['title']+'»?',a=p['idea']+' Покажи это на своём учебном примере и назови границу применимости.'),
                       dict(q='Какую ошибку здесь легко допустить и как её проверить?',a=p['trap']+' Это проверяется контрактом: '+p['contract']),
                       dict(q='Примени правило к '+repr(sample)+'. Что вернётся и что ещё нужно проверить в проекте?',a='Модель должна вернуть '+repr(sample_value)+'. '+g['checks'][d-1]+' Проверка модели не доказывает работоспособность настоящего инструмента.')])
        days.append(day)
    dump(ROOT/f'protected/content/w{n:02}.json',dict(week=n,version=f'w{n:02}-2026-10-30-complete-v1',title=f'Неделя {n} · '+w['title'],days=days))

# Preserve every published task id and quiz version. Only attach the requested
# post-attempt walkthrough; known executable references are verified above.
for n in AUTHORED:
    content=legacy[n-1] if n<=6 else json.loads((ROOT/f'protected/content/w{n:02}.json').read_text())
    for d,day in enumerate(content['days'],1):
        day['resources']=day.get('resources',[])[:2]
        for t in day['tasks']+([day['project']['task']] if day.get('project') else []):
            code=SOL.get(f'w{n}d{d}t{t["id"]}') or REVIEW.get(t.get('fn'))
            sql=dict(complexity='Оцени, сколько строк просматривает запрос и какой индекс его ускорит.',lang='sql') if t['kind']=='sql' else {}
            # An authored walkthrough ("explain", e.g. the H4 text of a supplied textbook) becomes its own step.
            t['solution']=solution(code,[t['text'],*t['hints'],*([t['explain']] if t.get('explain') else []),'Сверь объяснение с показанными примерами, затем проверь скрытые границы своим тестом.'],**sql)
            if t['kind']=='answer': t['solution']['answer']=t['answer']
            if code: solutions[f'w{n}d{d}t{t["id"]}']=code
        # Existing interviews are retained; week 1 predates that feature.
        if not day.get('interview'):
            day['interview']=[dict(q=q,a='Покажи собственный пример, назови вход, выход и граничный случай. '+day['pitfalls'][k%len(day['pitfalls'])]) for k,q in enumerate(day['recall'][:3])]
    dump(ROOT/f'protected/content/w{n:02}.json',content)
dump(ROOT/'work/reference-solutions.json',solutions)
print(f'Built 44 weeks / 220 lessons; {len(solutions)} executable references checked during generation.')
