"""Authored contracts for the browser exercises. Native practice is in course_guides.py."""
import textwrap
TOPICS = {}
def add(week, day, idea, contract, body, cases, trap, native=''):
    TOPICS[week, day] = dict(idea=idea, contract=contract,
        code='def solve(data):\n'+textwrap.indent(textwrap.dedent(body).strip(), '    ')+'\n',
        cases=cases, trap=trap, native=native)

# Environment and version control: lists/strings only until dictionaries are introduced.
add(7,1,'Виртуальное окружение изолирует установленные зависимости; интерпретатор и каталог проекта — разные вещи.',
    'data — список путей интерпретаторов. Верни пути, содержащие /.venv/ или /venv/, в исходном порядке.',
    'result=[]\nfor path in data:\n    if "/.venv/" in path or "/venv/" in path: result.append(path)\nreturn result',
    [[],['/usr/bin/python','/app/.venv/bin/python'],['/a/venv/bin/python'],['/venvish/python'],['/a/.venv/python','/b/venv/python']],
    'Установить пакет одним Python, а запустить программу другим.', 'python -m venv .venv\n.venv/bin/python -c "import sys; print(sys.prefix != sys.base_prefix)"')
add(7,2,'Модуль загружается при импорте; код под main guard выполняется только при прямом запуске.',
    'data — [имя_модуля, сообщение]. Верни сообщение только для имени __main__, иначе пустую строку.',
    'return data[1] if data[0] == "__main__" else ""',
    [['__main__','start'],['rules','start'],['__main__',''],['__main','x'],['package.rules','x']],
    'Запускать интерактивное меню на верхнем уровне импортируемого модуля.',
    'python -c "import rules; print(rules.reward(10))"\npython -m app')
add(7,3,'Коммит включает индекс, а не все правки рабочей папки. Добавление в индекс и коммит — два шага.',
    'data — список строк вида имя:статус. Статусы staged, modified, untracked. Верни имена со staged; разделителем служит последний двоеточие.',
    'result=[]\nfor entry in data:\n    if entry.rsplit(":",1)[-1]=="staged": result.append(entry.rsplit(":",1)[0])\nreturn result',
    [[],['rules.py:staged','app.py:modified'],['a:untracked'],['x:y:staged'],['a:staged','b:staged']],
    'Считать, что git commit автоматически добавляет новые файлы.',
    'git init\ngit add README.md\ngit diff --cached\ngit commit -m "Добавить описание"')
add(7,4,'Ветка — подвижное имя коммита. Конфликт требует осмысленно выбрать итоговый текст и проверить его.',
    'data — строки файла. Верни номера строк с маркерами <<<<<<<, ======= или >>>>>>> в начале строки; номера с 1.',
    'result=[]\nfor i in range(len(data)):\n    line=data[i]\n    if line.startswith("<<<<<<<") or line.startswith("=======") or line.startswith(">>>>>>>"): result.append(i+1)\nreturn result',
    [[],['ok'],['<<<<<<< HEAD','a','=======','b','>>>>>>> topic'],['x <<<<<<<'],['=======']],
    'Удалить маркеры конфликта, не проверив смысл объединённого кода.',
    'git switch -c lesson\ngit status\ngit diff\ngit log --oneline -5')
add(7,5,'Воспроизводимый запуск проверяют в новой папке: зависимости, команда запуска и входные данные должны быть описаны.',
    'data — [установлено, требуется], оба элемента — списки имён пакетов. Верни отсутствующие требуемые имена в порядке требований без повторов.',
    'result=[]\nfor name in data[1]:\n    if name not in data[0] and name not in result:\n        result.append(name)\nreturn result',
    [[[],[]],[['pytest'],['pytest','ruff']],[[],['a','a','b']],[['a','b'],['b','a']],[['A'],['a']]],
    'Подтвердить запуск только в давно настроенном окружении.')

add(8,1,'Словарь связывает уникальный ключ со значением; повторное присваивание ключа заменяет значение.',
    'data — пары [id, score]. Верни словарь с текстовыми id; при повторах оставь последнее значение.',
    'return {str(k):v for k,v in data}',
    [[],[[1,5],[2,0]],[[1,5],[1,9]],[[0,-1]],[['x',2],['x',0]]], 'Путать отсутствие ключа со значением 0.')
add(8,2,'Множество удобно для проверки принадлежности и уникальности; порядок вывода задаётся отдельно.',
    'data — [выданные_id, запрошенные_id]. Верни отсортированные уникальные запрошенные id, которые ещё не выдавались. Все id целые.',
    'return sorted(set(data[1])-set(data[0]))',
    [[[],[]],[[1,2],[2,3,3]],[[1],[1]],[[0],[-1,0,2]],[[],[3,1,2]]], 'Ожидать от set порядок добавления.')
add(8,3,'Неизменяемый кортеж можно использовать как составной ключ, если все его элементы хешируемы.',
    'data — пары [operator_id, day]. Верни число разных пар.',
    'return len({tuple(row) for row in data})',
    [[],[[1,'mon'],[1,'mon']],[[1,'mon'],[1,'tue']],[[1,'mon'],[2,'mon']],[[0,'']]], 'Использовать список как ключ словаря.')
add(8,4,'Включение выражает простое преобразование. Длинное условие лучше вынести в именованную функцию.',
    'data — словарь имя → целый балл. Верни словарь с баллами 0…100 включительно, имена приведи к lower. При совпадении нормализованных имён побеждает последняя запись.',
    'return {k.lower():v for k,v in data.items() if 0 <= v <= 100}',
    [{},{'AL':0,'bo':101},{'X':5,'x':7},{'a':-1,'b':100},{'A':50}], 'Изменять размер словаря во время обхода.')
add(8,5,'Структуру выбирают по операции: поиск по id — словарь, уникальность — множество, упорядоченный отчёт — список.',
    'data — пары [имя, балл]. Верни [[имя, максимальный_балл], ...], отсортированные по убыванию балла, затем по имени.',
    'best={}\nfor name,score in data:\n    best[name]=max(best.get(name,score),score)\nreturn [[k,v] for k,v in sorted(best.items(),key=lambda p:(-p[1],p[0]))]',
    [[],[['a',1],['b',2]],[['b',5],['a',5]],[['a',8],['a',2]],[['a',-1],['a',-2]]], 'Перезаписать лучший результат последним, более слабым.')

add(9,1,'Текстовый файл — байты плюс кодировка; with закрывает ресурс даже при исключении.',
    'data — содержимое текстового файла. Верни непустые строки с обрезанными пробелами по краям.',
    'return [s.strip() for s in data.splitlines() if s.strip()]',
    ['', ' a\n\n b ', 'Дана\r\nЛи\r\n', '  \n\t', 'одна строка'], 'Считать перенос строки частью имени.')
add(9,2,'JSON хранит данные, а не Python-код. После разбора нужно проверить форму и типы.',
    'data — строка JSON. Верни длину, если это массив; при ошибке JSON или другом верхнем типе верни -1.',
    'import json\ntry:\n    value=json.loads(data)\nexcept json.JSONDecodeError:\n    return -1\nreturn len(value) if isinstance(value,list) else -1',
    ['[]','[1,2]','{}','broken','null','[false,0,""]'], 'Ловить все исключения и скрывать ошибку программиста.')
add(9,3,'Перехватывай ожидаемый тип ошибки около операции, которая может его вызвать.',
    'data — список строк. Преобразуй каждую через int; при ValueError положи None. Порядок сохрани.',
    'result=[]\nfor value in data:\n    try:\n        result.append(int(value))\n    except ValueError:\n        result.append(None)\nreturn result',
    [[],['1','-2'],['x','','0'],[' 7 ','3.5'],['+0','001']], 'Использовать except без типа и продолжать с неверными данными.')
add(9,4,'CSV допускает разделители внутри кавычек; split по запятой не является CSV-парсером.',
    'data — CSV-текст с заголовком name,score. Верни число строк данных. Корректный CSV гарантирован, пустой текст даёт 0.',
    'import csv,io\nrows=list(csv.reader(io.StringIO(data)))\nreturn max(0,len(rows)-1)',
    ['', 'name,score\n', 'name,score\na,5\n', 'name,score\n"a,b",5\nc,6\n', 'name,score\n"a\nb",1\n'], 'Разбивать CSV сначала на физические строки.')
add(9,5,'Повреждённое хранилище нельзя молча заменять пустым. Сначала сообщи ошибку и сохрани исходные данные.',
    'data — JSON-текст хранилища. Ожидается объект с ключом operators, значением которого является список. Верни OK, BAD_JSON или BAD_SCHEMA.',
    'import json\ntry:\n    value=json.loads(data)\nexcept json.JSONDecodeError:\n    return "BAD_JSON"\nreturn "OK" if isinstance(value,dict) and isinstance(value.get("operators"),list) else "BAD_SCHEMA"',
    ['{"operators":[]}','[1]','broken','{"operators":{}}','{}'], 'При сбое чтения сразу записать пустое хранилище.')

add(10,1,'Аннотация описывает контракт для человека и анализатора; Python сам не проверяет её при вызове.',
    'data — произвольное JSON-значение. Верни True только для целого 0…100; bool считается недопустимым.',
    'return type(data) is int and 0 <= data <= 100',
    [0,100,-1,True,'50',None,100.0], 'Считать isinstance(True, int) достаточной проверкой балла.')
add(10,2,'Класс описывает поведение объектов; атрибут экземпляра принадлежит конкретному объекту.',
    'data — [начальный_баланс, изменения]. Отклоняй изменения, после которых баланс отрицателен; верни конечный баланс.',
    'balance=data[0]\nfor delta in data[1]:\n    if balance+delta >= 0:\n        balance+=delta\nreturn balance',
    [[0,[]],[10,[-11,2]],[10,[-10]],[0,[5,-2,-4]],[8,[0,2]]], 'Хранить изменяемый баланс в общем атрибуте класса.')
add(10,3,'Dataclass создаёт методы модели данных. Для изменяемого значения по умолчанию нужен default_factory.',
    'data — список имён. Создай dataclass Operator с полем name; верни имена созданных объектов в исходном порядке.',
    'from dataclasses import dataclass\n@dataclass\nclass Operator:\n    name: str\nreturn [Operator(name).name for name in data]',
    [[],['a'],['a','b'],['','a'],['Дана','Дана']], 'Общий список в значении по умолчанию связывает независимые объекты.')
add(10,4,'Композиция передаёт объекту нужную зависимость. Сервис отвечает за правило, хранилище — за данные.',
    'data — {balance: неотрицательное целое, delta: целое, active: bool}. Верни новый баланс только при active и достаточном остатке, иначе исходный.',
    'b=data["balance"]\nreturn b+data["delta"] if data["active"] and b+data["delta"]>=0 else b',
    [{'balance':10,'delta':-5,'active':True},{'balance':10,'delta':-11,'active':True},{'balance':0,'delta':5,'active':False},{'balance':5,'delta':-5,'active':True}], 'Создавать наследование ради повторного использования двух строк.')
add(10,5,'Рефакторинг сохраняет наблюдаемое поведение; изменение бизнес-правила требует новых ожидаемых результатов.',
    'data — записи с полями name и score. Верни имена записей с целым score от 0 до 100, исключая bool. Порядок сохрани.',
    'return [r["name"] for r in data if type(r.get("score")) is int and 0<=r["score"]<=100]',
    [[],[{'name':'a','score':0}],[{'name':'a','score':True}],[{'name':'a','score':101},{'name':'b','score':100}],[{'name':'a'}]], 'Менять контракт под видом улучшения структуры.')

add(11,1,'Тест сравнивает фактический результат с ожидаемым; успешное выполнение без assert ничего не доказывает.',
    'data — пары [actual, expected] целых чисел. Верни число несовпадений.',
    'return sum(a != b for a,b in data)',
    [[],[[1,1]],[[1,2],[0,0]],[[-1,1],[1,-1]],[[0,0],[2,2]]], 'Проверять только отсутствие исключения.')
add(11,2,'Параметризация запускает один контракт на наборе входов. Имена сценариев должны объяснять границу.',
    'data — целый порог k. Верни три разных граничных значения [k-1, k, k+1].',
    'return [data-1,data,data+1]',
    [0,1,-1,100,1000000], 'Тестировать десять обычных случаев и пропустить сам порог.')
add(11,3,'Fixture задаёт жизненный цикл тестовых данных; независимые тесты не должны разделять изменяемое состояние.',
    'data — список списков. Верни независимые копии с добавленным в конец 0; исходные списки не меняй.',
    'return [row+[0] for row in data]',
    [[],[[]],[[1],[2]],[[1,2],[]],[[0],[0]]], 'В тестах менять общий список, от которого зависят следующие тесты.')
add(11,4,'Гипотезу об ошибке проверяют минимальным воспроизведением и контрпримером, затем запускают регрессию.',
    'data — список результатов проверок: {name: строка, passed: bool}. Верни имя первой упавшей проверки или None.',
    'return next((r["name"] for r in data if not r["passed"]),None)',
    [[],[{'name':'a','passed':True}],[{'name':'a','passed':False}],[{'name':'a','passed':True},{'name':'b','passed':False}]], 'Одновременно менять несколько возможных причин сбоя.')
add(11,5,'Unit test проверяет маленькое правило; integration test — взаимодействие реальных частей, например с тестовой БД.',
    'data — записи {name, scope}, scope равен unit или integration. Верни имена integration-тестов в алфавитном порядке.',
    'return sorted(r["name"] for r in data if r["scope"]=="integration")',
    [[],[{'name':'x','scope':'unit'}],[{'name':'b','scope':'integration'},{'name':'a','scope':'integration'}],[{'name':'db','scope':'integration'}]], 'Заменить БД mock-объектом и утверждать, что SQL проверен.')

add(12,1,'Definition of Done перечисляет наблюдаемые условия завершения функции и её ошибочные сценарии.',
    'data — объект критерий → bool. Верни отсортированные названия незавершённых критериев.',
    'return sorted(k for k,v in data.items() if not v)',
    [{},{'readme':False,'tests':True},{'b':False,'a':False},{'run':True}], 'Считать готовностью только работающее меню.')
add(12,2,'Небольшая ветка должна закрывать один сценарий; сначала сформулируй вход, правило и результат.',
    'data — [существующие_имена, новое_имя]. Обрежь пробелы имени; верни EMPTY, DUPLICATE или OK.',
    'name=data[1].strip()\nif not name: return "EMPTY"\nreturn "DUPLICATE" if name in data[0] else "OK"',
    [[[],'a'],[['a'],' a '],[[],'  '],[['A'],'a'],[[],'Дана']], 'Исправлять всё приложение в одной ветке.')
add(12,3,'Интеграционный сценарий проходит через несколько команд и повторное открытие хранилища.',
    'data — список команд [ADD, имя] или [DEL, имя]. Верни итоговый список уникальных имён в порядке добавления; удаление отсутствующего имени ничего не меняет.',
    'names=[]\nfor cmd,name in data:\n    if cmd=="ADD" and name not in names: names.append(name)\n    if cmd=="DEL" and name in names: names.remove(name)\nreturn names',
    [[],[['ADD','a'],['ADD','a']],[['DEL','x']],[['ADD','a'],['DEL','a'],['ADD','a']]], 'Проверить каждую команду отдельно, но пропустить их совместную работу.')
add(12,4,'README позволяет другому человеку воспроизвести запуск. PR объясняет поведение и способ проверки.',
    'data — Markdown README. Верни отсутствующие обязательные заголовки из [# Цель, ## Запуск, ## Проверка] в этом порядке; сравнивай целые строки.',
    'lines=data.splitlines()\nreturn [h for h in ["# Цель","## Запуск","## Проверка"] if h not in lines]',
    ['', '# Цель\n## Запуск\n## Проверка','# Цель\n## Запуск','# Цель проекта'], 'Написать «запустить как обычно» вместо точной команды.')
add(12,5,'Защита показывает самостоятельность: новый вариант правила, ошибка и объяснение каждой важной границы.',
    'data — {tests: список bool, readme: bool, restart: bool}. Верни READY, только если тесты непустые и все три условия выполнены, иначе REWORK.',
    'return "READY" if data["tests"] and all(data["tests"]) and data["readme"] and data["restart"] else "REWORK"',
    [{'tests':[],'readme':True,'restart':True},{'tests':[True],'readme':True,'restart':True},{'tests':[True,False],'readme':True,'restart':True},{'tests':[True],'readme':False,'restart':True}], 'Показывать только счастливый путь демонстрации.')

add(13,1,'Относительный путь вычисляется от текущей папки. Нормализация пути не проверяет существование файла.',
    'data — абсолютный POSIX-путь. Сверни . и .., повторные /; выше корня подниматься нельзя.',
    'stack=[]\nfor part in data.split("/"):\n    if part=="..":\n        if stack: stack.pop()\n    elif part not in ("", "."): stack.append(part)\nreturn "/"+"/".join(stack)',
    ['/','/a/../b','/a//./b/','/../../x','/a/b/..'], 'Считать имя файла относительно каталога скрипта, хотя оно относительно cwd.', 'pwd\nls -la\nrg "reward" .')
add(13,2,'Процесс имеет stdout, stderr и код завершения. Нулевой код обычно обозначает успех.',
    'data — {code: целое, stdout: строка, stderr: строка}. При code=0 верни stdout; иначе верни ERROR: и stderr без пробелов по краям.',
    'return data["stdout"] if data["code"]==0 else "ERROR:"+data["stderr"].strip()',
    [{'code':0,'stdout':'ok','stderr':''},{'code':1,'stdout':'partial','stderr':' fail '},{'code':0,'stdout':'','stderr':'warning'},{'code':2,'stdout':'','stderr':''}], 'Считать любой текст в stderr доказательством неуспеха команды.', 'python -c "import sys; print(\'oops\', file=sys.stderr); sys.exit(2)"\necho $?')
add(13,3,'Конфигурация приходит из окружения. Нужные настройки проверяют при запуске; секреты не печатают.',
    'data — словарь переменных окружения. Верни отсортированные имена отсутствующих или пустых DATABASE_URL и APP_ENV.',
    'return sorted(k for k in ["DATABASE_URL","APP_ENV"] if not data.get(k,"" ).strip())',
    [{},{'DATABASE_URL':'db','APP_ENV':'dev'},{'DATABASE_URL':' ','APP_ENV':'test'},{'DATABASE_URL':'db'}], 'Печатать всю конфигурацию для диагностики одного поля.', 'APP_ENV=dev python -c "import os; print(os.environ[\'APP_ENV\'])"')
add(13,4,'Доступ к файлу, прослушивание порта и разрешение DNS — разные уровни диагностики.',
    'data — {mode: строка из 9 символов rwx или -, role: owner/group/other, action: r/w/x}. Верни, разрешено ли действие соответствующей тройкой прав.',
    'offset={"owner":0,"group":3,"other":6}[data["role"]]\npos={"r":0,"w":1,"x":2}[data["action"]]\nreturn data["mode"][offset+pos]==data["action"]',
    [{'mode':'rw-r-----','role':'owner','action':'w'},{'mode':'rw-r-----','role':'group','action':'w'},{'mode':'rwxr-x---','role':'group','action':'x'},{'mode':'---------','role':'other','action':'r'}], 'Исправлять любой сбой командой chmod 777.', 'ls -l README.md\nps -ef\nss -ltn')
add(13,5,'Сообщение о блокере содержит команду, ожидаемое и фактическое поведение, затем проверенную гипотезу.',
    'data — {file: bool, executable: bool, port_free: bool}. Верни первую проблему в порядке FILE_MISSING, NOT_EXECUTABLE, PORT_BUSY или OK.',
    'for field,error in [("file","FILE_MISSING"),("executable","NOT_EXECUTABLE"),("port_free","PORT_BUSY")]:\n    if not data[field]: return error\nreturn "OK"',
    [{'file':False,'executable':False,'port_free':False},{'file':True,'executable':False,'port_free':True},{'file':True,'executable':True,'port_free':False},{'file':True,'executable':True,'port_free':True}], 'Смешивать наблюдение и ещё не проверенное предположение.')

add(14,1,'HTTP-запрос состоит из метода, адреса, заголовков и тела; тело не обязано быть JSON.',
    'data — первая строка корректного HTTP-запроса: METHOD TARGET HTTP/1.1. Верни {method, path}, убрав query из TARGET.',
    'method,target,_=data.split()\nreturn {"method":method,"path":target.split("?",1)[0]}',
    ['GET /operators HTTP/1.1','POST /coins?x=1 HTTP/1.1','GET / HTTP/1.1','DELETE /operators/2 HTTP/1.1'], 'Считать query-параметры частью пути маршрута.')
add(14,2,'Безопасный HTTP-метод не запрашивает изменение состояния; идемпотентность касается эффекта повторов.',
    'data — имя метода в верхнем регистре. Верни [safe, idempotent] по HTTP: GET/HEAD/OPTIONS safe; они же и PUT/DELETE idempotent; остальные False.',
    'return [data in ["GET","HEAD","OPTIONS"],data in ["GET","HEAD","OPTIONS","PUT","DELETE"]]',
    ['GET','POST','PUT','DELETE','PATCH','HEAD'], 'Путать одинаковый ответ с одинаковым эффектом повторного запроса.')
add(14,3,'Код ответа отражает результат операции: 401 — нет подходящей аутентификации, 403 — действие запрещено.',
    'data — success/invalid/anonymous/forbidden/missing/conflict. Верни 200/422/401/403/404/409 соответственно; неизвестное событие — 500.',
    'return {"success":200,"invalid":422,"anonymous":401,"forbidden":403,"missing":404,"conflict":409}.get(data,500)',
    ['success','anonymous','forbidden','conflict','network'], 'Возвращать HTTP 200 с полем error при любом отказе.')
add(14,4,'Сетевой таймаут не доказывает, что сервер не выполнил действие. Повтор записи требует отдельного правила.',
    'data — {method, error, attempts}, attempts — уже сделанные попытки. Верни True для повтора только GET при timeout/connect и attempts<3.',
    'return data["method"]=="GET" and data["error"] in ["timeout","connect"] and data["attempts"]<3',
    [{'method':'GET','error':'timeout','attempts':1},{'method':'POST','error':'timeout','attempts':1},{'method':'GET','error':'timeout','attempts':3},{'method':'GET','error':'forbidden','attempts':0}], 'Автоматически повторять POST после любого таймаута.')
add(14,5,'Контракт описывает вход, результат и отказ. Клиент проверяет HTTP-статус до использования данных.',
    'data — {status: целое, content_type: строка}. Верни OK для 2xx с application/json до точки с запятой, HTTP_ERROR для остальных статусов, TYPE_ERROR иначе.',
    'if not 200<=data["status"]<300: return "HTTP_ERROR"\nreturn "OK" if data["content_type"].split(";",1)[0].strip().lower()=="application/json" else "TYPE_ERROR"',
    [{'status':200,'content_type':'application/json'},{'status':404,'content_type':'application/json'},{'status':200,'content_type':'text/html'},{'status':201,'content_type':'Application/JSON; charset=utf-8'}], 'Разбирать HTML-страницу ошибки как JSON.')

add(15,1,'Use case начинается с пользователя и намерения; endpoint — способ выполнить конкретное действие.',
    'data — {active: bool, amount: целое}. Верни INACTIVE, если пользователь неактивен; иначе INVALID_AMOUNT для amount<=0; иначе OK.',
    'if not data["active"]: return "INACTIVE"\nreturn "OK" if data["amount"]>0 else "INVALID_AMOUNT"',
    [{'active':False,'amount':0},{'active':True,'amount':0},{'active':True,'amount':1},{'active':True,'amount':-1}], 'Начинать с endpoint до согласования бизнес-правила.')
add(15,2,'Стабильная ошибка имеет машинный код и безопасное сообщение. Внутренний traceback клиенту не нужен.',
    'data — {code: строка, request_id: строка}. Верни {error: {code: исходный_код}, request_id: исходный_id}; другие поля входа не переноси.',
    'return {"error":{"code":data["code"]},"request_id":data["request_id"]}',
    [{'code':'NOT_FOUND','request_id':'a'},{'code':'INVALID','request_id':'b','password':'secret'},{'code':'CONFLICT','request_id':''},{'code':'DENIED','request_id':'x'}], 'Отдавать клиенту все поля внутреннего исключения.')
add(15,3,'Клиент ограничивает ожидание и различает транспортную ошибку и HTTP-ответ сервера.',
    'data — {transport: строка или None, status: целое или None}. Если transport не None — NETWORK; иначе 2xx — OK, 4xx — CLIENT, прочее — SERVER.',
    'if data["transport"] is not None: return "NETWORK"\ns=data["status"]\nreturn "OK" if 200<=s<300 else "CLIENT" if 400<=s<500 else "SERVER"',
    [{'transport':'timeout','status':None},{'transport':None,'status':200},{'transport':None,'status':422},{'transport':None,'status':503}], 'Путать отсутствие ответа с ответом 500.')
add(15,4,'Карту чужого кода строят по предоставленным файлам: route → schema → service → database. Неизвестное отмечают явно.',
    'data — {files: список имён, required: список имён}. Верни список недостающих required в исходном порядке, сохраняя повторения.',
    'return [name for name in data["required"] if name not in data["files"]]',
    [{'files':[],'required':[]},{'files':['app.py'],'required':['app.py','models.py']},{'files':[],'required':['x','x']},{'files':['x'],'required':['x']}], 'Приписывать отсутствующему файлу выдуманную реализацию.')
add(15,5,'Каждому требованию нужна воспроизводимая проверка; таблица покрытия показывает реальные пробелы.',
    'data — {requirements: список строк, tests: словарь требование → список имён тестов}. Верни требования без непустого списка тестов.',
    'return [r for r in data["requirements"] if not data["tests"].get(r)]',
    [{'requirements':[],'tests':{}},{'requirements':['a','b'],'tests':{'a':['test_a']}},{'requirements':['a'],'tests':{'a':[]}},{'requirements':['a'],'tests':{'a':['t']}}], 'Считать число тестов доказательством покрытия требований.')

add(16,1,'SELECT выбирает выражения из строк таблицы. Без ORDER BY порядок результата не гарантирован.',
    'data — список записей {id, name, score}. Верни только имена в исходном порядке: модель SELECT name.',
    'return [r["name"] for r in data]',
    [[],[{'id':1,'name':'a','score':0}],[{'id':2,'name':'b','score':5},{'id':1,'name':'a','score':3}],[{'id':1,'name':'','score':0}]], 'Переносить порядок одного запуска SELECT в контракт API.')
add(16,2,'NULL означает отсутствие значения. В SQL сравнение NULL с числом даёт UNKNOWN и не проходит WHERE.',
    'data — список score: целые или None. Верни значения >=50, пропустив None; порядок сохрани.',
    'return [v for v in data if v is not None and v>=50]',
    [[],[None,49,50,51],[None],[0,100,-1],[50,50]], 'Писать поле = NULL вместо IS NULL.')
add(16,3,'Пагинация требует стабильного порядка: при одинаковом score нужен второй ключ id.',
    'data — {rows: список {id, score}, offset: >=0, limit: >=0}. Верни id после сортировки score DESC, id ASC и среза.',
    'rows=sorted(data["rows"],key=lambda r:(-r["score"],r["id"]))\nreturn [r["id"] for r in rows[data["offset"]:data["offset"]+data["limit"]]]',
    [{'rows':[],'offset':0,'limit':5},{'rows':[{'id':2,'score':5},{'id':1,'score':5}],'offset':0,'limit':1},{'rows':[{'id':1,'score':9}],'offset':2,'limit':1},{'rows':[{'id':1,'score':9}],'offset':0,'limit':0}], 'Делать LIMIT без детерминированной сортировки.')
add(16,4,'UPDATE и DELETE без WHERE затрагивают все строки. Число изменённых строк нужно сверять с ожиданием.',
    'data — {rows: список {id, score}, id: искомое, delta: целое}. Верни новый список, изменив score только указанного id; вход не меняй.',
    'return [dict(r,score=r["score"]+data["delta"]) if r["id"]==data["id"] else dict(r) for r in data["rows"]]',
    [{'rows':[],'id':1,'delta':2},{'rows':[{'id':1,'score':4}],'id':1,'delta':-4},{'rows':[{'id':1,'score':4}],'id':2,'delta':10},{'rows':[{'id':1,'score':4},{'id':2,'score':8}],'id':2,'delta':1}], 'Проверить новое значение, но не проверить, какие строки изменены.')
add(16,5,'SQL-проверка должна включать пустую таблицу, NULL, одинаковые ключи сортировки и границы фильтра.',
    'data — список {id, score}, score может быть None. Верни id с score>=50 по убыванию score и возрастанию id.',
    'rows=[r for r in data if r["score"] is not None and r["score"]>=50]\nreturn [r["id"] for r in sorted(rows,key=lambda r:(-r["score"],r["id"]))]',
    [[],[{'id':1,'score':None}],[{'id':2,'score':50},{'id':1,'score':50}],[{'id':1,'score':49},{'id':2,'score':51}]], 'Заменить NULL нулём без бизнес-основания.')

add(17,1,'INNER JOIN выдаёт каждую совпавшую пару. Если справа несколько строк, левая запись повторяется.',
    'data — {operators: список id, events: список {operator_id, amount}}. Верни пары [id, amount] для совпадений; сначала порядок operators, внутри порядок events.',
    'return [[i,e["amount"]] for i in data["operators"] for e in data["events"] if i==e["operator_id"]]',
    [{'operators':[],'events':[]},{'operators':[1,2],'events':[{'operator_id':1,'amount':5},{'operator_id':1,'amount':7}]},{'operators':[1],'events':[{'operator_id':2,'amount':5}]},{'operators':[2,1],'events':[{'operator_id':1,'amount':0}]}], 'Ожидать одну строку на оператора после связи один-ко-многим.')
add(17,2,'LEFT JOIN сохраняет левую строку без совпадения. Фильтр правой таблицы в WHERE может убрать её.',
    'data — {operators: список id, events: список {operator_id, amount}}. Верни пары совпадений как INNER JOIN, а при отсутствии — [id, None]. Порядок тот же.',
    'result=[]\nfor i in data["operators"]:\n    found=[e["amount"] for e in data["events"] if e["operator_id"]==i]\n    result.extend([[i,x] for x in found] if found else [[i,None]])\nreturn result',
    [{'operators':[],'events':[]},{'operators':[1,2],'events':[{'operator_id':1,'amount':0}]},{'operators':[1],'events':[]},{'operators':[1],'events':[{'operator_id':1,'amount':2},{'operator_id':1,'amount':3}]}], 'Считать COUNT(*) числом правых записей при LEFT JOIN.')
add(17,3,'WHERE фильтрует строки до группировки, HAVING — группы после неё. COUNT(column) пропускает NULL.',
    'data — пары [operator_id, amount]. Сложи amount по id; верни пары с суммой >=10 по возрастанию id.',
    'totals={}\nfor i,a in data: totals[i]=totals.get(i,0)+a\nreturn [[i,totals[i]] for i in sorted(totals) if totals[i]>=10]',
    [[],[[1,4],[1,6],[2,9]],[[2,10],[1,11]],[[1,20],[1,-15]],[[0,10]]], 'Фильтровать отдельные amount вместо итоговой суммы группы.')
add(17,4,'Две связи один-ко-многим перемножают строки. Сначала агрегируй каждую сторону отдельно.',
    'data — {coins: пары [id, amount], hours: пары [id, hours]}. Верни {текстовый_id: [сумма_коинов, сумма_часов]} для объединения id.',
    'result={}\nfor index,key in enumerate(["coins","hours"]):\n    for i,v in data[key]:\n        row=result.setdefault(str(i),[0,0])\n        row[index]+=v\nreturn result',
    [{'coins':[],'hours':[]},{'coins':[[1,5],[1,7]],'hours':[[1,2],[1,3]]},{'coins':[[1,1]],'hours':[[2,3]]},{'coins':[],'hours':[[1,0]]}], 'Суммировать оба показателя после размножившего их JOIN.')
add(17,5,'Результат отчёта сверяют на маленьких данных вручную; пустая группа и отсутствие группы — разные случаи.',
    'data — {operators: список id, events: пары [id, amount]}. Верни пары [id, total] для каждого оператора, включая нулевые суммы, в порядке operators.',
    'totals={}\nfor i,a in data["events"]: totals[i]=totals.get(i,0)+a\nreturn [[i,totals.get(i,0)] for i in data["operators"]]',
    [{'operators':[],'events':[]},{'operators':[1,2],'events':[[1,3],[1,-3]]},{'operators':[2,1],'events':[[1,5]]},{'operators':[1],'events':[[2,99]]}], 'Убирать операторов без начислений из полного отчёта.')

add(18,1,'Пользователь, оператор и операция — разные сущности. Идентификатор устойчивее отображаемого имени.',
    'data — записи {id, name}. Верни True, если все id уникальны; одинаковые имена допустимы.',
    'ids=[r["id"] for r in data]\nreturn len(ids)==len(set(ids))',
    [[],[{'id':1,'name':'a'},{'id':2,'name':'a'}],[{'id':1,'name':'a'},{'id':1,'name':'b'}],[{'id':0,'name':''}]], 'Использовать изменяемое имя как первичный ключ.')
add(18,2,'Ограничения БД защищают данные независимо от того, какой клиент их записывает.',
    'data — запись {id, login, score}. Приоритет отказов: id не положительный int → PK; пустой login → NOT_NULL; score вне целых 0…100 → CHECK; иначе OK. bool не int.',
    'if type(data["id"]) is not int or data["id"]<=0: return "PK"\nif not data["login"]: return "NOT_NULL"\nif type(data["score"]) is not int or not 0<=data["score"]<=100: return "CHECK"\nreturn "OK"',
    [{'id':1,'login':'a','score':0},{'id':0,'login':'','score':-1},{'id':1,'login':'','score':10},{'id':1,'login':'a','score':101},{'id':True,'login':'a','score':5}], 'Полагаться только на валидацию HTTP-входа.')
add(18,3,'Нормализация убирает независимые факты из одной повторяющейся записи. Источник истины должен быть один.',
    'data — записи {operator_id, operator_name}. Верни отсортированные id, у которых встречаются разные operator_name.',
    'names={}\nfor r in data: names.setdefault(r["operator_id"],set()).add(r["operator_name"])\nreturn sorted(i for i,v in names.items() if len(v)>1)',
    [[],[{'operator_id':1,'operator_name':'a'},{'operator_id':1,'operator_name':'b'}],[{'operator_id':1,'operator_name':'a'},{'operator_id':1,'operator_name':'a'}],[{'operator_id':2,'operator_name':'b'}]], 'Хранить имя оператора независимо в каждой строке начисления.')
add(18,4,'Момент времени хранится с понятной зоной, а целые коины — как целое значение со знаком.',
    'data — строка ISO 8601 с часовым поясом. Верни время UTC в формате YYYY-MM-DDTHH:MM:SSZ. Дробных секунд нет.',
    'from datetime import datetime,timezone\nreturn datetime.fromisoformat(data.replace("Z","+00:00")).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")',
    ['2026-10-30T05:00:00+05:00','2026-01-01T00:00:00Z','2026-01-01T01:00:00+03:00','2026-12-31T23:00:00-02:00'], 'Сравнивать локальные времена без зоны.')
add(18,5,'Внешний ключ проверяет существование родителя, а не его бизнес-статус.',
    'data — {operators: список id, events: список {id, operator_id}}. Верни id событий с отсутствующим оператором в порядке событий.',
    'known=set(data["operators"])\nreturn [e["id"] for e in data["events"] if e["operator_id"] not in known]',
    [{'operators':[],'events':[]},{'operators':[1],'events':[{'id':5,'operator_id':2}]},{'operators':[1],'events':[{'id':5,'operator_id':1}]},{'operators':[],'events':[{'id':0,'operator_id':0}]}], 'Проверять FK вручную, но не создавать ограничение в схеме.')

add(19,1,'Транзакция объединяет изменения: все фиксируются вместе или не фиксируется ни одно.',
    'data — {balance: >=0, deltas: список целых}. Примени все изменения атомарно: если любой промежуточный баланс отрицателен, верни исходный.',
    'b=data["balance"]\nfor delta in data["deltas"]:\n    b+=delta\n    if b<0: return data["balance"]\nreturn b',
    [{'balance':10,'deltas':[]},{'balance':10,'deltas':[-5,3]},{'balance':10,'deltas':[-11,20]},{'balance':0,'deltas':[5,-5]}], 'Коммитить баланс и запись журнала раздельно.')
add(19,2,'Read-modify-write без защиты теряет обновления. Блокировка или условная запись защищает инвариант.',
    'data — {current_version, expected_version, balance, delta}. Верни {ok: bool, balance, version}; при несовпадении версии ничего не меняй, иначе примени delta и увеличь версию.',
    'ok=data["current_version"]==data["expected_version"]\nreturn {"ok":ok,"balance":data["balance"]+(data["delta"] if ok else 0),"version":data["current_version"]+int(ok)}',
    [{'current_version':1,'expected_version':1,'balance':10,'delta':2},{'current_version':2,'expected_version':1,'balance':10,'delta':2},{'current_version':0,'expected_version':0,'balance':0,'delta':0},{'current_version':3,'expected_version':2,'balance':5,'delta':-1}], 'Считать две отдельно успешные команды одной атомарной операцией.')
add(19,3,'Индекс ускоряет подходящие обращения за счёт памяти и стоимости записи. План запроса важнее догадки.',
    'data — {rows: список id, target: id}. Модель отсортированного индекса: верни число сравнений бинарного поиска до нахождения или исчерпания диапазона. rows отсортирован, id уникальны.',
    'a=data["rows"]; lo=0; hi=len(a)-1; count=0\nwhile lo<=hi:\n    mid=(lo+hi)//2; count+=1\n    if a[mid]==data["target"]: break\n    if a[mid]<data["target"]: lo=mid+1\n    else: hi=mid-1\nreturn count',
    [{'rows':[],'target':0},{'rows':[1],'target':1},{'rows':[1,2,3,4,5],'target':3},{'rows':[1,2,3,4,5],'target':7}], 'Создавать индекс на каждое поле без проверки EXPLAIN.')
add(19,4,'Журнал операций позволяет восстановить баланс. Кешированный баланс проверяют против суммы событий.',
    'data — {opening: целое, ledger: список целых, stored: целое}. Верни {calculated: opening+sum(ledger), consistent: совпадает_ли_со_stored}.',
    'value=data["opening"]+sum(data["ledger"])\nreturn {"calculated":value,"consistent":value==data["stored"]}',
    [{'opening':0,'ledger':[],'stored':0},{'opening':5,'ledger':[2,-1],'stored':6},{'opening':5,'ledger':[2],'stored':5},{'opening':10,'ledger':[-10],'stored':0}], 'Исправлять баланс без объяснимой корректирующей записи.')
add(19,5,'Повтор и частичный сбой проверяют отдельно: транзакция сама по себе не устраняет дубликат запроса.',
    'data — операции {key, amount}. Одинаковый key учитывается один раз; если его amount при повторе отличается, верни CONFLICT, иначе сумму уникальных операций.',
    'seen={}\nfor r in data:\n    if r["key"] in seen and seen[r["key"]]!=r["amount"]: return "CONFLICT"\n    seen[r["key"]]=r["amount"]\nreturn sum(seen.values())',
    [[],[{'key':'a','amount':5},{'key':'a','amount':5}],[{'key':'a','amount':5},{'key':'a','amount':6}],[{'key':'a','amount':0},{'key':'b','amount':-1}]], 'Считать любой повтор ключа успешным без сравнения payload.')

add(20,1,'Строку подключения передают через окружение. Жизненный цикл соединения и транзакции задают явно.',
    'data — {DATABASE_URL: строка или None}. Верни CONFIG_ERROR при отсутствии или пустой строке; READY для postgresql:// и postgres://; UNSUPPORTED иначе.',
    'url=data.get("DATABASE_URL")\nif not url or not url.strip(): return "CONFIG_ERROR"\nreturn "READY" if url.startswith(("postgresql://","postgres://")) else "UNSUPPORTED"',
    [{},{'DATABASE_URL':''},{'DATABASE_URL':'postgresql://demo'},{'DATABASE_URL':'sqlite:///demo'},{'DATABASE_URL':'postgres://demo'}], 'Публиковать connection string в логах.')
add(20,2,'Параметры SQL передаются отдельно от текста запроса. Идентификаторы таблиц параметрами значений не становятся.',
    'data — пользовательское имя. Верни [SQL, параметры], где SQL строго SELECT id FROM operators WHERE name = %s, параметры — список из исходного имени.',
    'return ["SELECT id FROM operators WHERE name = %s",[data]]',
    ['Дана',"x\' OR 1=1 --",'', 'a%s'], 'Склеивать SQL с пользовательским значением или вручную экранировать кавычки.')
add(20,3,'Схема и начальные данные должны создаваться повторяемой процедурой в пустой тестовой БД.',
    'data — {required: список таблиц, existing: список таблиц}. Верни отсутствующие required, сохранив порядок и убрав повторы.',
    'result=[]\nfor name in data["required"]:\n    if name not in data["existing"] and name not in result: result.append(name)\nreturn result',
    [{'required':[],'existing':[]},{'required':['operators','ledger'],'existing':['operators']},{'required':['a','a'],'existing':[]},{'required':['a'],'existing':['a']}], 'Считать ручные действия в своей БД воспроизводимой установкой.')
add(20,4,'SQL-контракт включает ограничения, результат и границу транзакции; ревью ищет нарушение конкретного инварианта.',
    'data — {operator_exists: bool, amount: целое, reason: строка}. Верни NOT_FOUND, ZERO_AMOUNT, NO_REASON или OK в этом порядке.',
    'if not data["operator_exists"]: return "NOT_FOUND"\nif data["amount"]==0: return "ZERO_AMOUNT"\nreturn "OK" if data["reason"].strip() else "NO_REASON"',
    [{'operator_exists':False,'amount':0,'reason':''},{'operator_exists':True,'amount':0,'reason':'x'},{'operator_exists':True,'amount':1,'reason':' '},{'operator_exists':True,'amount':-1,'reason':'correction'}], 'Запретить отрицательную корректировку без требования к этому.')
add(20,5,'Защита SQL опирается на запрос без ORM, проверку ограничений и объяснение отката.',
    'data — {operators: список id, ledger: пары [id, amount]}. Верни пары [id, total] по убыванию total, затем id, включая операторов без событий.',
    'totals={i:0 for i in data["operators"]}\nfor i,a in data["ledger"]:\n    if i in totals: totals[i]+=a\nreturn [[i,a] for i,a in sorted(totals.items(),key=lambda p:(-p[1],p[0]))]',
    [{'operators':[],'ledger':[]},{'operators':[1,2],'ledger':[[1,5],[1,-2]]},{'operators':[2,1],'ledger':[]},{'operators':[1],'ledger':[[9,99]]}], 'Заявлять освоенный SQL только по сгенерированным ORM-запросам.')
# HTTP applications and persistence. These are deliberately small browser models;
# real FastAPI/SQLAlchemy/Alembic work is specified in the native track.
add(21,1,'Route связывает метод и путь с обработчиком; OpenAPI описывает доступные операции.',
    'data — {method, path}. Маршруты GET /health и GET /operators возвращают 200, POST /operators — 201. Для известного пути с другим методом верни 405, иначе 404.',
    'routes={("GET","/health"):200,("GET","/operators"):200,("POST","/operators"):201}\nkey=(data["method"],data["path"])\nreturn routes.get(key,405 if data["path"] in ["/health","/operators"] else 404)',
    [{'method':'GET','path':'/health'},{'method':'POST','path':'/operators'},{'method':'DELETE','path':'/health'},{'method':'GET','path':'/missing'}], 'Путать ошибку метода и отсутствие пути.')
add(21,2,'Path-параметр выбирает ресурс, query-параметр уточняет выборку. Ограничения валидируются на входе.',
    'data — {id, limit}. Только целый id>0 и целый limit от 1 до 100 дают True; bool недопустим.',
    'return type(data["id"]) is int and data["id"]>0 and type(data["limit"]) is int and 1<=data["limit"]<=100',
    [{'id':1,'limit':1},{'id':0,'limit':100},{'id':1,'limit':101},{'id':True,'limit':10},{'id':1,'limit':100}], 'Принимать limit без верхней границы.')
add(21,3,'Pydantic проверяет форму входа. Строгость преобразования типов нужно выбрать явно и проверить тестами.',
    'data — объект. Верни список ошибок в порядке name, score: name должен быть строкой длины 2…20, score — целым 0…100, bool запрещён. Лишние поля игнорируй.',
    'errors=[]\nif not isinstance(data.get("name"),str) or not 2<=len(data["name"])<=20: errors.append("name")\nif type(data.get("score")) is not int or not 0<=data["score"]<=100: errors.append("score")\nreturn errors',
    [{},{'name':'Al','score':0},{'name':'A','score':True},{'name':'x'*20,'score':100},{'name':'x'*21,'score':'5'}], 'Считать строку "5" и число 5 всегда одним контрактом.')
add(21,4,'Модель ответа ограничивает публичные поля. Внутренние поля пользователя не должны случайно попасть в HTTP.',
    'data — запись пользователя с обязательными id и name. Верни только {id, name}, исключив пароль и любые остальные поля.',
    'return {"id":data["id"],"name":data["name"]}',
    [{'id':1,'name':'a','password_hash':'hash'},{'id':2,'name':'b'},{'id':0,'name':'','token':'x'},{'id':3,'name':'Дана','role':'admin'}], 'Возвращать ORM-объект без контроля публичной схемы.')
add(21,5,'API проверяют реальными HTTP-запросами: успех, неверный ввод и отсутствие ресурса дают разные ответы.',
    'data — {valid: bool, exists: bool}. Верни 422 при неверном вводе, иначе 200 для существующего ресурса и 404 для отсутствующего.',
    'return 422 if not data["valid"] else 200 if data["exists"] else 404',
    [{'valid':False,'exists':False},{'valid':False,'exists':True},{'valid':True,'exists':False},{'valid':True,'exists':True}], 'Проверить API только открытием /docs.')
add(22,1,'Создание сущности должно различать успешную запись и конфликт уникальности; проверка до INSERT не заменяет UNIQUE.',
    'data — {existing: список логинов, login: строка}. Верни [201, login] для нового логина и [409, None] для точного совпадения.',
    'return [409,None] if data["login"] in data["existing"] else [201,data["login"]]',
    [{'existing':[],'login':'a'},{'existing':['a'],'login':'a'},{'existing':['A'],'login':'a'},{'existing':['b'],'login':'a'}], 'Считать предварительный SELECT защитой от конкурентного дубликата.')
add(22,2,'Пустой список — успешный результат чтения коллекции; отсутствие одной записи обычно означает 404.',
    'data — {rows: список {id, name}, id: целое}. Верни запись с id или None; id уникальны.',
    'return next((dict(r) for r in data["rows"] if r["id"]==data["id"]),None)',
    [{'rows':[],'id':1},{'rows':[{'id':1,'name':'a'}],'id':1},{'rows':[{'id':1,'name':'a'}],'id':2},{'rows':[{'id':2,'name':'b'},{'id':1,'name':'a'}],'id':1}], 'Возвращать 404 для пустой коллекции.')
add(22,3,'PATCH отличает непереданное поле от явного null. Обновляй только разрешённые переданные поля.',
    'data — {current: объект, patch: объект}. Верни копию current, обновив только name и note, если ключ передан; None тоже применяется.',
    'result=dict(data["current"])\nfor key in ["name","note"]:\n    if key in data["patch"]: result[key]=data["patch"][key]\nreturn result',
    [{'current':{'name':'a','note':'x'},'patch':{}},{'current':{'name':'a','note':'x'},'patch':{'note':None}},{'current':{'id':1},'patch':{'id':2,'name':'b'}},{'current':{'note':'a'},'patch':{'note':''}}], 'Отбрасывать None вместе с отсутствующими полями.')
add(22,4,'Soft delete — изменение жизненного цикла. Нужно явно определить чтение и изменение неактивной записи.',
    'data — {exists: bool, active: bool, action: read/update/delete}. Отсутствует →404; неактивна и update →409; delete →204; read →200; active update →200.',
    'if not data["exists"]: return 404\nif data["action"]=="update" and not data["active"]: return 409\nreturn 204 if data["action"]=="delete" else 200',
    [{'exists':False,'active':False,'action':'read'},{'exists':True,'active':False,'action':'update'},{'exists':True,'active':False,'action':'delete'},{'exists':True,'active':False,'action':'read'}], 'Скрыто запретить чтение удалённого объекта без согласованного правила.')
add(22,5,'Таблица сценариев CRUD фиксирует вход, состояние до запроса, статус и состояние после запроса.',
    'data — команды [CREATE, id] и [DELETE, id]. Изначально коллекция пуста. Верни статусы: создание 201/409, удаление 204/404. Удаление физическое в этой модели.',
    'ids=set(); result=[]\nfor action,i in data:\n    if action=="CREATE":\n        result.append(409 if i in ids else 201); ids.add(i)\n    else:\n        result.append(204 if i in ids else 404); ids.discard(i)\nreturn result',
    [[],[['CREATE',1],['CREATE',1]],[['DELETE',1]],[['CREATE',1],['DELETE',1],['CREATE',1]]], 'Не проверять повтор операции.')
add(23,1,'Engine управляет соединениями, Session — единицей работы и состоянием ORM-объектов. Session не глобальна для всех запросов.',
    'data — список request_id. Верни список пар [request_id, session_number], выделяя новую сессию на каждый запрос; номера с 1.',
    'return [[r,i+1] for i,r in enumerate(data)]',
    [[],['a'],['a','a'],['a','b','c']], 'Разделять одну Session между конкурентными запросами.')
add(23,2,'ORM select должен иметь понятный SQL-смысл. Необязательный фильтр добавляется только при переданном значении.',
    'data — {rows: список {id, active}, active: bool или None}. При None верни все id, иначе id с точно совпавшим active; исходный порядок.',
    'return [r["id"] for r in data["rows"] if data["active"] is None or r["active"]==data["active"]]',
    [{'rows':[],'active':None},{'rows':[{'id':1,'active':False}],'active':False},{'rows':[{'id':1,'active':False},{'id':2,'active':True}],'active':None},{'rows':[{'id':1,'active':False}],'active':True}], 'Использовать if active и потерять фильтр False.')
add(23,3,'flush отправляет изменения в БД внутри транзакции, commit фиксирует её. После ошибки транзакцию нужно откатить.',
    'data — список действий add/flush/commit/error/rollback. Изначально ACTIVE. error переводит в FAILED; rollback возвращает ACTIVE; commit в ACTIVE даёт COMMITTED. После COMMITTED состояние не меняется. Верни итог.',
    'state="ACTIVE"\nfor action in data:\n    if state=="COMMITTED": continue\n    if action=="error": state="FAILED"\n    elif action=="rollback": state="ACTIVE"\n    elif action=="commit" and state=="ACTIVE": state="COMMITTED"\nreturn state',
    [[],['add','flush'],['error','commit'],['error','rollback','commit'],['commit','error']], 'Принимать успешный flush за зафиксированную запись.')
add(23,4,'N+1 возникает, когда после одного запроса коллекции делается отдельный запрос связей для каждой записи.',
    'data — {count: >=0, strategy: lazy/selectin}. Верни число запросов в модели: lazy=1+count; selectin=1 при count=0, иначе 2.',
    'return 1+data["count"] if data["strategy"]=="lazy" else 1+int(data["count"]>0)',
    [{'count':0,'strategy':'lazy'},{'count':5,'strategy':'lazy'},{'count':5,'strategy':'selectin'},{'count':0,'strategy':'selectin'}], 'Оптимизировать по числу строк кода, не измерив запросы.')
add(23,5,'При замене SQL на ORM HTTP-контракт должен сохраниться; тесты сравнивают наблюдаемое поведение.',
    'data — {before: список пар [status, body], after: такой же длины}. Верни индексы несовпадений с 0.',
    'return [i for i,(a,b) in enumerate(zip(data["before"],data["after"])) if a!=b]',
    [{'before':[],'after':[]},{'before':[[200,{}]],'after':[[200,{}]]},{'before':[[404,{}]],'after':[[200,{}]]},{'before':[[200,1],[200,2]],'after':[[200,1],[200,3]]}], 'Одновременно менять ORM и формат публичного ответа.')
add(24,1,'Миграции образуют историю версий схемы. Нельзя считать номер файла доказательством применённой миграции.',
    'data — {revisions: список уникальных имён в линейном порядке, current: имя или None}. Верни оставшиеся имена после current; при None — все. current гарантированно существует.',
    'return data["revisions"][:] if data["current"] is None else data["revisions"][data["revisions"].index(data["current"])+1:]',
    [{'revisions':[],'current':None},{'revisions':['a','b'],'current':None},{'revisions':['a','b'],'current':'a'},{'revisions':['a','b'],'current':'b'}], 'Редактировать уже применённую миграцию вместо создания следующей.')
add(24,2,'Autogenerate предлагает изменение схемы. Преобразования данных, rename и ограничения требуют ручного ревью.',
    'data — записи с ключом score, который может отсутствовать или быть None. Верни копии с score=0 только в этих двух случаях.',
    'return [dict(r,score=0 if r.get("score") is None else r["score"]) for r in data]',
    [[],[{}],[{'score':None}],[{'score':5},{'score':0}]], 'Добавить NOT NULL до заполнения старых строк.')
add(24,3,'Downgrade может потерять данные. Обратимость схемы и восстановимость данных — разные свойства.',
    'data — {drops_data: bool, backup_verified: bool, approved: bool}. Верни BLOCKED при потере данных без проверенной копии или согласования, иначе ALLOWED.',
    'return "BLOCKED" if data["drops_data"] and not (data["backup_verified"] and data["approved"]) else "ALLOWED"',
    [{'drops_data':False,'backup_verified':False,'approved':False},{'drops_data':True,'backup_verified':False,'approved':True},{'drops_data':True,'backup_verified':True,'approved':False},{'drops_data':True,'backup_verified':True,'approved':True}], 'Считать наличие downgrade резервной копией.')
add(24,4,'Тестовая БД должна быть изолирована от рабочей. Очистка данных и откат транзакций планируются до тестов.',
    'data — {name: строка, production: строка}. Верни True только если name отличается от production и заканчивается _test.',
    'return data["name"]!=data["production"] and data["name"].endswith("_test")',
    [{'name':'pulse_test','production':'pulse'},{'name':'pulse','production':'pulse'},{'name':'pulse_test','production':'pulse_test'},{'name':'test_pulse','production':'pulse'}], 'Запускать integration-тесты с рабочим DATABASE_URL.')
add(24,5,'Миграцию проверяют на пустой БД и на БД со старой схемой и репрезентативными данными.',
    'data — {empty_ok: bool, upgrade_ok: bool, preserved: bool}. Верни READY только при трёх True, иначе REWORK.',
    'return "READY" if all(data[k] for k in ["empty_ok","upgrade_ok","preserved"]) else "REWORK"',
    [{'empty_ok':True,'upgrade_ok':True,'preserved':True},{'empty_ok':True,'upgrade_ok':False,'preserved':True},{'empty_ok':False,'upgrade_ok':True,'preserved':True},{'empty_ok':True,'upgrade_ok':True,'preserved':False}], 'Проверить только upgrade на пустой базе.')
add(25,1,'Depends задаёт зависимости запроса и их жизненный цикл; освобождение ресурса выполняется и при ошибке.',
    'data — {acquired: список ресурсов, failed: bool}. Верни порядок освобождения: обратный порядок acquired независимо от failed.',
    'return data["acquired"][::-1]',
    [{'acquired':[],'failed':False},{'acquired':['db'],'failed':True},{'acquired':['db','lock'],'failed':False},{'acquired':['a','b','c'],'failed':True}], 'Закрывать сессию только при успешном ответе.')
add(25,2,'Сервис выражает бизнес-правило и не обязан знать про HTTP. Router переводит доменную ошибку в статус.',
    'data — доменный результат ok/not_found/conflict/forbidden. Верни HTTP-статус 200/404/409/403; неизвестное —500.',
    'return {"ok":200,"not_found":404,"conflict":409,"forbidden":403}.get(data,500)',
    ['ok','not_found','conflict','forbidden','unknown'], 'Бросать HTTPException в каждой функции расчёта.')
add(25,3,'Граница теста определяется тем, какие реальные компоненты участвуют. Mock нужен для конкретной внешней зависимости.',
    'data — список имён использованных компонентов. Верни integration, если есть database или http_client, иначе unit.',
    'return "integration" if set(data)&{"database","http_client"} else "unit"',
    [[],['service'],['service','database'],['http_client'],['mock_database']], 'Считать тест unit только потому, что он выполняется быстро.')
add(25,4,'Подмена зависимости в тесте должна сниматься после него, иначе следующий тест получает чужую конфигурацию.',
    'data — {original: объект подмен, temporary: объект подмен}. Верни [объединённые_подмены, исходные_подмены_после_очистки]; вход не меняй.',
    'merged=dict(data["original"]); merged.update(data["temporary"])\nreturn [merged,dict(data["original"])]',
    [{'original':{},'temporary':{}},{'original':{},'temporary':{'db':'test'}},{'original':{'db':'old'},'temporary':{'db':'new'}},{'original':{'a':1},'temporary':{'b':2}}], 'Оставлять dependency_overrides между тестами.')
add(25,5,'Вертикальный сценарий соединяет HTTP, правило и данные. Дополнительный слой оправдан ясной обязанностью.',
    'data — список имён шагов. Верни True только для точной цепочки router, service, database, service, router.',
    'return data==["router","service","database","service","router"]',
    [[],['router','service','database','service','router'],['router','database','router'],['router','service','database']], 'Создавать repository, который лишь переименовывает каждый вызов ORM.')
add(26,1,'Перед интеграцией каркаса составь реестр endpoints с методами, схемами и статусами.',
    'data — записи {method, path}. Верни True, если пары method/path уникальны.',
    'keys=[(r["method"],r["path"]) for r in data]\nreturn len(keys)==len(set(keys))',
    [[],[{'method':'GET','path':'/x'}],[{'method':'GET','path':'/x'},{'method':'GET','path':'/x'}],[{'method':'GET','path':'/x'},{'method':'POST','path':'/x'}]], 'Дублировать route и зависеть от порядка регистрации.')
add(26,2,'Сквозная запись завершается одним commit после всех проверок; ошибка оставляет прежнее состояние.',
    'data — {balance: целое, delta: целое, db_error: bool}. Верни {status, balance}; ошибка БД →500 и старый баланс, отрицательный остаток →409 и старый, иначе 200 и новый. Проверка остатка раньше БД.',
    'b=data["balance"]; new=b+data["delta"]\nif new<0: return {"status":409,"balance":b}\nif data["db_error"]: return {"status":500,"balance":b}\nreturn {"status":200,"balance":new}',
    [{'balance':5,'delta':2,'db_error':False},{'balance':5,'delta':-6,'db_error':True},{'balance':5,'delta':1,'db_error':True},{'balance':0,'delta':0,'db_error':False}], 'Успеть вернуть успех до фиксации транзакции.')
add(26,3,'Контрактный тест должен устойчиво проверять обязательные поля, а не случайный порядок JSON-ключей.',
    'data — {body: объект, required: список ключей}. Верни отсортированные отсутствующие ключи; присутствующий None не считается отсутствием.',
    'return sorted(k for k in data["required"] if k not in data["body"])',
    [{'body':{},'required':[]},{'body':{'a':None},'required':['a']},{'body':{},'required':['b','a']},{'body':{'a':1},'required':['a','b']}], 'Использовать get для различения отсутствующего ключа и null.')
add(26,4,'OpenAPI и README проверяют против фактического API. Устаревший пример запуска является дефектом.',
    'data — {documented: список путей, actual: список путей}. Верни {missing_docs: отсортированные новые, stale_docs: отсортированные устаревшие}, без повторов.',
    'd=set(data["documented"]); a=set(data["actual"])\nreturn {"missing_docs":sorted(a-d),"stale_docs":sorted(d-a)}',
    [{'documented':[],'actual':[]},{'documented':['/a'],'actual':['/b']},{'documented':['/a','/a'],'actual':['/a']},{'documented':[],'actual':['/health']}], 'Считать автоматически созданную OpenAPI достаточным руководством запуска.')
add(26,5,'Защита API требует объяснить путь запроса и SQL, затем изменить одно правило и сохранить регрессии.',
    'data — {scenarios: объект имя → bool}. Верни READY, только если присутствуют и успешны success, invalid, missing, conflict, rollback.',
    'return "READY" if all(data["scenarios"].get(k,False) for k in ["success","invalid","missing","conflict","rollback"]) else "REWORK"',
    [{'scenarios':{}},{'scenarios':dict.fromkeys(['success','invalid','missing','conflict','rollback'],True)},{'scenarios':{'success':True}},{'scenarios':dict(success=True,invalid=True,missing=True,conflict=True,rollback=False)}], 'Защитить приложение только по одной успешной операции.')

add(27,1,'Аутентификация устанавливает личность; авторизация решает, какое действие этой личности разрешено.',
    'data — {authenticated: bool, allowed: bool}. Верни 401 без аутентификации, 403 без разрешения, иначе 200.',
    'return 401 if not data["authenticated"] else 403 if not data["allowed"] else 200',
    [{'authenticated':False,'allowed':False},{'authenticated':False,'allowed':True},{'authenticated':True,'allowed':False},{'authenticated':True,'allowed':True}], 'Доверять user_id из тела запроса.')
add(27,2,'Пароль хранят как адаптивный хеш с солью. Самодельная криптография и обычный SHA256 для паролей не подходят.',
    'data — объект пользователя. Верни копию без полей password, password_hash, salt; остальные поля сохрани.',
    'return {k:v for k,v in data.items() if k not in {"password","password_hash","salt"}}',
    [{},{'id':1,'password':'x'},{'password_hash':'h','salt':'s','name':'a'},{'id':0,'name':''}], 'Печатать хеш пароля, считая его безопасной публичной строкой.')
add(27,3,'Подпись токена подтверждает целостность, а не шифрует данные. Срок действия проверяется на сервере.',
    'data — {signature_ok: bool, expires: целое, now: целое, revoked: bool}. Верни True только при валидной подписи, now<expires и отсутствии отзыва.',
    'return data["signature_ok"] and data["now"]<data["expires"] and not data["revoked"]',
    [{'signature_ok':True,'expires':10,'now':9,'revoked':False},{'signature_ok':True,'expires':10,'now':10,'revoked':False},{'signature_ok':False,'expires':10,'now':0,'revoked':False},{'signature_ok':True,'expires':10,'now':0,'revoked':True}], 'Использовать декодированный payload без проверки подписи.')
add(27,4,'Текущий пользователь получается из проверенных сервером учётных данных; блокировка должна учитываться при запросе.',
    'data — {token_ok: bool, user_exists: bool, active: bool}. Верни 200 только при всех True, иначе 401.',
    'return 200 if all(data[k] for k in ["token_ok","user_exists","active"]) else 401',
    [{'token_ok':True,'user_exists':True,'active':True},{'token_ok':False,'user_exists':True,'active':True},{'token_ok':True,'user_exists':False,'active':True},{'token_ok':True,'user_exists':True,'active':False}], 'Считать токен навсегда актуальным после блокировки учётной записи.')
add(27,5,'Проверки входа включают неверный пароль, истёкший токен, отозванную сессию и заблокированную учётку.',
    'data — записи {case, passed}. Верни названия упавших случаев в исходном порядке.',
    'return [r["case"] for r in data if not r["passed"]]',
    [[],[{'case':'expired','passed':False}],[{'case':'valid','passed':True}],[{'case':'revoked','passed':False},{'case':'blocked','passed':False}]], 'Тестировать только получение токена с правильным паролем.')
add(28,1,'Матрица доступа задаёт роль, действие и объект. Любое неразрешённое сочетание должно отклоняться.',
    'data — {role, action}. admin может read/write/grant, supervisor — read/write, operator — read. Остальные сочетания False.',
    'return data["action"] in {"admin":["read","write","grant"],"supervisor":["read","write"],"operator":["read"]}.get(data["role"],[])',
    [{'role':'admin','action':'grant'},{'role':'supervisor','action':'grant'},{'role':'operator','action':'read'},{'role':'guest','action':'read'}], 'Скрыть кнопку в интерфейсе вместо серверной проверки.')
add(28,2,'Permission проверяется сервером перед побочным эффектом, даже если клиентский интерфейс действие скрывает.',
    'data — {role, action, balance, delta}. write разрешён admin/supervisor. Верни новый balance только для разрешённого write; иначе исходный.',
    'return data["balance"]+data["delta"] if data["action"]=="write" and data["role"] in ["admin","supervisor"] else data["balance"]',
    [{'role':'admin','action':'write','balance':0,'delta':5},{'role':'operator','action':'write','balance':0,'delta':5},{'role':'supervisor','action':'read','balance':3,'delta':9},{'role':'supervisor','action':'write','balance':3,'delta':-1}], 'Менять состояние, а потом проверять права.')
add(28,3,'Проверка роли не заменяет доступ к конкретному объекту. Списки тоже фильтруются по владельцу.',
    'data — {user_id, role, rows: список {id, owner_id}}. admin видит все id, остальные — только собственные; порядок сохрани.',
    'return [r["id"] for r in data["rows"] if data["role"]=="admin" or r["owner_id"]==data["user_id"]]',
    [{'user_id':1,'role':'operator','rows':[]},{'user_id':1,'role':'operator','rows':[{'id':2,'owner_id':2}]},{'user_id':1,'role':'admin','rows':[{'id':2,'owner_id':2}]},{'user_id':1,'role':'operator','rows':[{'id':2,'owner_id':1}]}], 'Проверять доступ к карточке, но раскрывать её в общем списке.')
add(28,4,'Mass assignment позволяет изменить запрещённое поле, если слепо копировать тело запроса в объект.',
    'data — {current: объект, patch: объект}. Разрешено менять только display_name. Верни новую запись, не меняя id, role и прочее.',
    'result=dict(data["current"])\nif "display_name" in data["patch"]: result["display_name"]=data["patch"]["display_name"]\nreturn result',
    [{'current':{'role':'operator'},'patch':{'role':'admin'}},{'current':{'id':1},'patch':{'display_name':'a','id':2}},{'current':{},'patch':{}},{'current':{'display_name':'a'},'patch':{'display_name':'b'}}], 'Принимать role в обычной форме редактирования профиля.')
add(28,5,'Доступ проверяют декартовым набором роль × действие × свой/чужой объект, включая запрещённые варианты.',
    'data — {roles: список строк, actions: список строк}. Верни все тройки [роль, действие, ownership] в порядке ролей, действий и ownership=[own, other].',
    'return [[r,a,o] for r in data["roles"] for a in data["actions"] for o in ["own","other"]]',
    [{'roles':[],'actions':[]},{'roles':['admin'],'actions':['read']},{'roles':['a','b'],'actions':['x']},{'roles':['a'],'actions':[]}], 'Проверять только разрешённые роли.')
add(29,1,'Спецификация функции перечисляет триггер, вход, правило, ошибки, права, данные и критерии приёмки до кода.',
    'data — объект спецификации. Верни отсутствующие ключи из actor,input,rule,errors,permissions,acceptance в этом порядке. Пустое значение тоже отсутствует.',
    'return [k for k in ["actor","input","rule","errors","permissions","acceptance"] if not data.get(k)]',
    [{},{'actor':'admin'},{'actor':'a','input':'x','rule':'r','errors':'e','permissions':'p','acceptance':'t'},{'actor':''}], 'Начать реализацию без отрицательных сценариев.')
add(29,2,'Изменение модели согласуют со схемой входа и миграцией. Схема API и таблица БД имеют разные обязанности.',
    'data — {api: список полей, model: список полей}. Верни поля API, отсутствующие в модели, отсортированно и без повторов.',
    'return sorted(set(data["api"])-set(data["model"]))',
    [{'api':[],'model':[]},{'api':['name','score'],'model':['name']},{'api':['name'],'model':['name','id']},{'api':['x','x'],'model':[]}], 'Объявить поле в Pydantic, но забыть его сохранение.')
add(29,3,'Бизнес-операция проверяет права и состояние до изменения; ошибка не оставляет частичной записи.',
    'data — {allowed: bool, exists: bool, active: bool}. Верни FORBIDDEN, NOT_FOUND, INACTIVE или OK в этом порядке.',
    'for k,error in [("allowed","FORBIDDEN"),("exists","NOT_FOUND"),("active","INACTIVE")]:\n    if not data[k]: return error\nreturn "OK"',
    [{'allowed':False,'exists':False,'active':False},{'allowed':True,'exists':False,'active':False},{'allowed':True,'exists':True,'active':False},{'allowed':True,'exists':True,'active':True}], 'Размещать разные варианты одного бизнес-правила в нескольких routes.')
add(29,4,'Аудит фиксирует кто, что, когда и какие поля изменил. Секреты в аудит не попадают.',
    'data — {before: объект, after: объект}. Верни отсортированные имена изменившихся ключей из объединения ключей, кроме password и token. Отсутствие отличается от None.',
    'a=data["before"]; b=data["after"]; missing=object()\nreturn sorted(k for k in a.keys()|b.keys() if k not in {"password","token"} and a.get(k,missing)!=b.get(k,missing))',
    [{'before':{},'after':{}},{'before':{'name':'a'},'after':{'name':'b'}},{'before':{},'after':{'note':None}},{'before':{'token':'a'},'after':{'token':'b'}}], 'Записывать весь объект с секретами вместо разрешённых изменений.')
add(29,5,'Приёмка проверяет создание, изменение, отказ в доступе, аудит и повтор операции.',
    'data — {required: список сценариев, passed: список сценариев}. Верни True, если каждый required есть в passed.',
    'return set(data["required"])<=set(data["passed"])',
    [{'required':[],'passed':[]},{'required':['audit'],'passed':[]},{'required':['create','deny'],'passed':['create','deny']},{'required':['a','a'],'passed':['a']}], 'Закрыть задачу без проверки её критериев приёмки.')
add(30,1,'Ledger — журнал операций со знаком и причиной. Исправление делается новой записью, а не стиранием истории.',
    'data — {amount, reason}. Верни True для ненулевого целого amount и непустой строки reason после strip; bool запрещён.',
    'return type(data["amount"]) is int and data["amount"]!=0 and isinstance(data["reason"],str) and bool(data["reason"].strip())',
    [{'amount':1,'reason':'work'},{'amount':0,'reason':'x'},{'amount':-1,'reason':'correction'},{'amount':True,'reason':'x'},{'amount':2,'reason':' '}], 'Терять причину отрицательной корректировки.')
add(30,2,'Уникальный ключ операции и внешний ключ должны защищаться в БД, а не только проверкой в Python.',
    'data — {known_ids: список id, records: записи {key, operator_id}}. Верни первый отказ DUPLICATE или FK, проверяя записи по порядку, duplicate раньше FK внутри строки; иначе OK.',
    'seen=set()\nfor r in data["records"]:\n    if r["key"] in seen: return "DUPLICATE"\n    if r["operator_id"] not in data["known_ids"]: return "FK"\n    seen.add(r["key"])\nreturn "OK"',
    [{'known_ids':[],'records':[]},{'known_ids':[1],'records':[{'key':'x','operator_id':1}]},{'known_ids':[1],'records':[{'key':'x','operator_id':2}]},{'known_ids':[1],'records':[{'key':'x','operator_id':1},{'key':'x','operator_id':1}]}], 'Полагаться на SELECT перед записью вместо UNIQUE.')
add(30,3,'Баланс и ledger меняются в одной транзакции. Проверка инварианта должна пережить сбой между действиями.',
    'data — {balance, ledger: список целых, amount, fail: bool}. При fail верни исходные balance и ledger; иначе добавь amount и к балансу, и в ledger. Результат — [balance, ledger].',
    'return [data["balance"],data["ledger"][:]] if data["fail"] else [data["balance"]+data["amount"],data["ledger"]+[data["amount"]]]',
    [{'balance':0,'ledger':[],'amount':5,'fail':False},{'balance':0,'ledger':[],'amount':5,'fail':True},{'balance':5,'ledger':[5],'amount':-2,'fail':False},{'balance':5,'ledger':[5],'amount':0,'fail':True}], 'Проверять только баланс, не сверяя журнал.')
add(30,4,'Идемпотентность требует сравнить payload повторного ключа. Ключ и результат фиксируются атомарно с операцией.',
    'data — {saved: объект key → amount, key, amount}. Верни NEW для нового ключа, REPLAY для равного amount, CONFLICT для другого amount.',
    'if data["key"] not in data["saved"]: return "NEW"\nreturn "REPLAY" if data["saved"][data["key"]]==data["amount"] else "CONFLICT"',
    [{'saved':{},'key':'x','amount':5},{'saved':{'x':5},'key':'x','amount':5},{'saved':{'x':5},'key':'x','amount':6},{'saved':{'x':0},'key':'x','amount':0}], 'Считать два разных ключа одним повтором только из-за одинаковой суммы.')
add(30,5,'Экономику проверяют на повтор, конфликт, конкурентную запись и откат. Сумма ledger остаётся источником проверки баланса.',
    'data — {opening, records: список {key, amount}}. Учти первую операцию каждого key и верни opening+сумма; конфликт значения повторного ключа даёт None.',
    'seen={}\nfor r in data["records"]:\n    if r["key"] in seen and seen[r["key"]]!=r["amount"]: return None\n    seen[r["key"]]=r["amount"]\nreturn data["opening"]+sum(seen.values())',
    [{'opening':0,'records':[]},{'opening':0,'records':[{'key':'a','amount':5},{'key':'a','amount':5}]},{'opening':2,'records':[{'key':'a','amount':-1}]},{'opening':0,'records':[{'key':'a','amount':1},{'key':'a','amount':2}]}], 'Тестировать конкурентность последовательным вызовом одной сессии.')
add(31,1,'Для периода удобно использовать полуоткрытый интервал: начало включено, конец исключён. Это исключает двойной учёт границы.',
    'data — {start: целое UTC-время, end: целое, rows: записи {id,time}}. Верни id с start<=time<end в исходном порядке.',
    'return [r["id"] for r in data["rows"] if data["start"]<=r["time"]<data["end"]]',
    [{'start':0,'end':10,'rows':[]},{'start':0,'end':10,'rows':[{'id':1,'time':0},{'id':2,'time':10}]},{'start':5,'end':5,'rows':[{'id':1,'time':5}]},{'start':0,'end':10,'rows':[{'id':1,'time':9}]}], 'Использовать обе включённые границы в соседних периодах.')
add(31,2,'Фильтры применяются до пагинации; иначе страница содержит случайное неполное число подходящих записей.',
    'data — {rows: записи {id,active}, active: bool}. Верни id только нужного active, исходный порядок.',
    'return [r["id"] for r in data["rows"] if r["active"]==data["active"]]',
    [{'rows':[],'active':True},{'rows':[{'id':1,'active':False}],'active':False},{'rows':[{'id':1,'active':False}],'active':True},{'rows':[{'id':1,'active':True},{'id':2,'active':True}],'active':True}], 'Выполнять фильтрацию после LIMIT.')
add(31,3,'Размер страницы ограничивают, а порядок делают детерминированным. Offset может давать сдвиги при новых вставках.',
    'data — {ids: список целых, offset: целое, limit: целое}. offset<0 или limit вне 1…100 дают None. Иначе отсортируй id по возрастанию и верни срез.',
    'if data["offset"]<0 or not 1<=data["limit"]<=100: return None\nreturn sorted(data["ids"])[data["offset"]:data["offset"]+data["limit"]]',
    [{'ids':[],'offset':0,'limit':1},{'ids':[3,1,2],'offset':1,'limit':1},{'ids':[1],'offset':-1,'limit':5},{'ids':[1],'offset':0,'limit':101}], 'Давать клиенту неограниченный limit.')
add(31,4,'Рейтинг требует явной формулы и правила ничьей. Dense rank увеличивает место только при изменении результата.',
    'data — записи {id, score}. Верни [id, rank] по score DESC, id ASC; одинаковому score одинаковое место, следующее место без пропуска.',
    'rows=sorted(data,key=lambda r:(-r["score"],r["id"])); result=[]; prev=None; rank=0\nfor r in rows:\n    if prev is None or r["score"]!=prev: rank+=1\n    result.append([r["id"],rank]); prev=r["score"]\nreturn result',
    [[],[{'id':1,'score':0}],[{'id':2,'score':5},{'id':1,'score':5},{'id':3,'score':4}],[{'id':1,'score':-1},{'id':2,'score':-2}]], 'Оставить поведение ничьей на усмотрение порядка БД.')
add(31,5,'Проверка списка включает права, фильтр, порядок и пагинацию в правильной последовательности.',
    'data — {user_id, rows: записи {id,owner_id,score}, limit: >=0}. Сначала оставь свои, затем score DESC/id ASC, затем первые limit; верни id.',
    'rows=[r for r in data["rows"] if r["owner_id"]==data["user_id"]]\nreturn [r["id"] for r in sorted(rows,key=lambda r:(-r["score"],r["id"]))[:data["limit"]]]',
    [{'user_id':1,'rows':[],'limit':10},{'user_id':1,'rows':[{'id':1,'owner_id':2,'score':99},{'id':2,'owner_id':1,'score':1}],'limit':1},{'user_id':1,'rows':[{'id':2,'owner_id':1,'score':5},{'id':1,'owner_id':1,'score':5}],'limit':2},{'user_id':1,'rows':[{'id':1,'owner_id':1,'score':5}],'limit':0}], 'Сначала взять страницу чужих данных и только потом фильтровать доступ.')
add(32,1,'Матрица приёмки связывает каждое требование с проверкой и известным ограничением.',
    'data — записи {requirement, covered: bool, passed: bool}. Верни требования без покрытия или с неуспешной проверкой.',
    'return [r["requirement"] for r in data if not r["covered"] or not r["passed"]]',
    [[],[{'requirement':'a','covered':True,'passed':True}],[{'requirement':'a','covered':False,'passed':True}],[{'requirement':'a','covered':True,'passed':False}]], 'Считать зелёные имеющиеся тесты доказательством полной готовности.')
add(32,2,'Регрессия прав обязана доказывать отсутствие побочного эффекта при отказе.',
    'data — {status: целое, before: JSON-значение, after: JSON-значение}. Верни True для 401/403 только при before==after; для прочих статусов верни True.',
    'return data["before"]==data["after"] if data["status"] in [401,403] else True',
    [{'status':403,'before':0,'after':0},{'status':403,'before':0,'after':1},{'status':401,'before':[],'after':[1]},{'status':200,'before':0,'after':1}], 'Проверять код 403 и не проверять, что данные остались прежними.')
add(32,3,'Сбой и конкуренция проверяют инварианты состояния, а не только отсутствие исключения.',
    'data — {balance: целое, opening: целое, ledger: список {key,amount}}. Верни True, если ключи уникальны и balance=opening+сумма amount.',
    'rows=data["ledger"]\nreturn len({r["key"] for r in rows})==len(rows) and data["balance"]==data["opening"]+sum(r["amount"] for r in rows)',
    [{'balance':0,'opening':0,'ledger':[]},{'balance':5,'opening':0,'ledger':[{'key':'a','amount':5}]},{'balance':10,'opening':0,'ledger':[{'key':'a','amount':5},{'key':'a','amount':5}]},{'balance':4,'opening':0,'ledger':[{'key':'a','amount':5}]}], 'Называть проверку конкуренции надёжной без двух реальных транзакций.')
add(32,4,'Чистый запуск исключает скрытые ручные шаги: окружение, миграции и учебный seed воспроизводимы.',
    'data — {steps: список строк}. Верни True, если env, migrate, seed, start встречаются именно в этом порядке как подпоследовательность.',
    'wanted=iter(["env","migrate","seed","start"]); current=next(wanted,None)\nfor step in data["steps"]:\n    if step==current: current=next(wanted,None)\nreturn current is None',
    [{'steps':[]},{'steps':['env','migrate','seed','start']},{'steps':['start','env','migrate','seed']},{'steps':['env','install','migrate','seed','start']}], 'Зависеть от записей, созданных вручную в своей БД.')
add(32,5,'Защита MVP включает независимое изменение, чтение схемы и объяснение модели доверия.',
    'data — объект критическое_требование → bool. Непустой объект со всеми True даёт PASS, иначе REWORK.',
    'return "PASS" if data and all(data.values()) else "REWORK"',
    [{},{'api':True,'rights':True},{'api':True,'rights':False},{'rollback':False}], 'Считать презентацию заменой рабочей демонстрации.')
# Operations, delivery, and independent work.
add(33,1,'Конфигурация окружения проверяется при запуске. dev, test и prod используют разные подключения и настройки.',
    'data — {env, debug: bool}. Верни INVALID для env вне dev/test/prod или debug=True в prod, иначе OK.',
    'return "INVALID" if data["env"] not in ["dev","test","prod"] or data["env"]=="prod" and data["debug"] else "OK"',
    [{'env':'dev','debug':True},{'env':'prod','debug':True},{'env':'prod','debug':False},{'env':'other','debug':False}], 'Запускать production с debug и тестовой конфигурацией.')
add(33,2,'Структурированный лог содержит уровень, request_id и событие. Секреты не должны попадать в контекст.',
    'data — объект лога. Верни только присутствующие поля level, request_id, event, status, исключив остальные.',
    'return {k:data[k] for k in ["level","request_id","event","status"] if k in data}',
    [{},{'event':'login','password':'x'},{'level':'ERROR','request_id':'r','status':500,'token':'t'},{'event':'ready'}], 'Печатать тело запроса с паролем для удобства отладки.')
add(33,3,'Клиент получает безопасную ошибку и идентификатор запроса, а оператор — подробную причину в защищённом логе.',
    'data — {request_id, exception}. Верни {error: INTERNAL_ERROR, request_id}; exception не публикуй.',
    'return {"error":"INTERNAL_ERROR","request_id":data["request_id"]}',
    [{'request_id':'a','exception':'password=x'},{'request_id':'b','exception':'db down'},{'request_id':'','exception':''},{'request_id':'r','exception':'traceback'}], 'Раскрывать connection string в сообщении HTTP 500.')
add(33,4,'Liveness отвечает, жив ли процесс; readiness — готов ли он обслуживать запросы, включая необходимые зависимости.',
    'data — {process: bool, database: bool}. Верни {live: 200/503, ready: 200/503}; ready=200 только при обоих True.',
    'return {"live":200 if data["process"] else 503,"ready":200 if data["process"] and data["database"] else 503}',
    [{'process':True,'database':True},{'process':True,'database':False},{'process':False,'database':True},{'process':False,'database':False}], 'Проверять readiness статическим текстом, когда БД обязательна.')
add(33,5,'Инцидент разбирают по временной линии: симптом, проверенная гипотеза, исправление и проверка восстановления.',
    'data — записи {time: целое, level, request_id}. Верни request_id записей ERROR, отсортированных по time; равное время сохраняет порядок входа.',
    'return [r["request_id"] for r in sorted(data,key=lambda r:r["time"]) if r["level"]=="ERROR"]',
    [[],[{'time':1,'level':'INFO','request_id':'a'}],[{'time':2,'level':'ERROR','request_id':'b'},{'time':1,'level':'ERROR','request_id':'a'}],[{'time':1,'level':'ERROR','request_id':'b'},{'time':1,'level':'ERROR','request_id':'a'}]], 'Выбирать причину по последней строке лога без временной связи.')
add(34,1,'Образ — неизменяемый шаблон; контейнер — запущенный экземпляр образа с собственным изменяемым слоем.',
    'data — список инструкций Dockerfile. Верни индекс первой изменившейся инструкции между before и after или -1. data={before: список строк, after: список той же длины}.',
    'return next((i for i,(a,b) in enumerate(zip(data["before"],data["after"])) if a!=b),-1)',
    [{'before':[],'after':[]},{'before':['FROM python'],'after':['FROM python']},{'before':['FROM x','COPY a'],'after':['FROM x','COPY b']},{'before':['FROM x'],'after':['FROM y']}], 'Путать пересборку образа с перезапуском старого контейнера.')
add(34,2,'Volume живёт отдельно от контейнера. Пересоздание контейнера не должно стирать данные PostgreSQL.',
    'data — файлы {path, mounted: bool}. Верни пути файлов, переживающих пересоздание контейнера: только mounted=True.',
    'return [r["path"] for r in data if r["mounted"]]',
    [[],[{'path':'db','mounted':True}],[{'path':'tmp','mounted':False}],[{'path':'db','mounted':True},{'path':'log','mounted':False}]], 'Хранить единственную БД в изменяемом слое контейнера.')
add(34,3,'В Compose сервисы общаются по имени сервиса и внутреннему порту. localhost внутри контейнера означает его самого.',
    'data — {service: строка, internal_port: целое}. Верни строку service:port; это адрес в учебной Compose-сети.',
    'return data["service"]+":"+str(data["internal_port"])',
    [{'service':'db','internal_port':5432},{'service':'api','internal_port':8000},{'service':'cache','internal_port':6379},{'service':'worker','internal_port':9000}], 'Подключать API-контейнер к БД по localhost.')
add(34,4,'Миграции выполняются перед готовностью новой версии. Порядок запуска не означает готовность зависимости.',
    'data — {db_ready: bool, migration_ok: bool, app_started: bool}. Верни WAIT_DB, MIGRATION_FAILED, START_APP или READY в этом порядке.',
    'if not data["db_ready"]: return "WAIT_DB"\nif not data["migration_ok"]: return "MIGRATION_FAILED"\nreturn "READY" if data["app_started"] else "START_APP"',
    [{'db_ready':False,'migration_ok':False,'app_started':False},{'db_ready':True,'migration_ok':False,'app_started':False},{'db_ready':True,'migration_ok':True,'app_started':False},{'db_ready':True,'migration_ok':True,'app_started':True}], 'Запускать несколько конкурентных autogenerate при старте приложения.')
add(34,5,'Проверка контейнеров включает чистый build, readiness, запись данных и их сохранность после пересоздания.',
    'data — {before: список id, after: список id}. Верни отсортированные пропавшие id без повторов.',
    'return sorted(set(data["before"])-set(data["after"]))',
    [{'before':[],'after':[]},{'before':[1,2],'after':[2]},{'before':[1],'after':[1,2]},{'before':[1,1],'after':[]}], 'Считать успешный build доказательством работоспособности контейнера.')
add(35,1,'Pipeline запускается событием и состоит из jobs и steps. Успех следующего шага зависит от результата предыдущего.',
    'data — список кодов завершения steps. Верни индекс первого ненулевого кода или -1.',
    'return next((i for i,x in enumerate(data) if x!=0),-1)',
    [[],[0,0],[0,1,0],[2],[0,-1]], 'Игнорировать ненулевой exit code команды тестирования.')
add(35,2,'CI устанавливает зависимости из проекта в чистом окружении. Кеш ускоряет установку, но не заменяет её.',
    'data — {lock: список строк зависимостей, cache: список строк}. Верни записи lock, которых нет в cache, в порядке lock.',
    'return [r for r in data["lock"] if r not in data["cache"]]',
    [{'lock':[],'cache':[]},{'lock':['a==1'],'cache':['a==2']},{'lock':['a==1','b==2'],'cache':['a==1']},{'lock':['a==1'],'cache':['a==1']}], 'Использовать старый кеш после изменения зависимостей без установки.')
add(35,3,'CI использует отдельную тестовую БД и применяет миграции перед integration-тестами.',
    'data — {db_ready: bool, migrations: bool, tests_exit: целое}. Верни PASS только при готовой БД, применённых миграциях и коде 0, иначе FAIL.',
    'return "PASS" if data["db_ready"] and data["migrations"] and data["tests_exit"]==0 else "FAIL"',
    [{'db_ready':True,'migrations':True,'tests_exit':0},{'db_ready':False,'migrations':True,'tests_exit':0},{'db_ready':True,'migrations':False,'tests_exit':0},{'db_ready':True,'migrations':True,'tests_exit':1}], 'Заменить тестовую БД рабочей ради зелёного CI.')
add(35,4,'Отчёт упавшего CI должен сохранять полезные логи и результат тестов, даже если тестовая команда завершилась ошибкой.',
    'data — записи {name, passed: bool}. Верни {total, failed: список имён упавших} в исходном порядке.',
    'return {"total":len(data),"failed":[r["name"] for r in data if not r["passed"]]}',
    [[],[{'name':'a','passed':True}],[{'name':'a','passed':False}],[{'name':'a','passed':False},{'name':'b','passed':True}]], 'Скрывать упавший тест повторным запуском до случайного успеха.')
add(35,5,'PR проверяется на конкретном коммите. Зелёный CI старой версии не подтверждает новую правку.',
    'data — {head: строка, checked: строка, passed: bool}. Верни True только если passed и head==checked.',
    'return data["passed"] and data["head"]==data["checked"]',
    [{'head':'a','checked':'a','passed':True},{'head':'b','checked':'a','passed':True},{'head':'a','checked':'a','passed':False},{'head':'','checked':'a','passed':True}], 'Ссылаться на зелёный workflow другого коммита.')
add(36,1,'План релиза включает совместимость миграции, настройки, бюджет и способ отката приложения.',
    'data — {tests, backup, migration_review, config}, все bool. Верни список неподготовленных пунктов в этом порядке.',
    'return [k for k in ["tests","backup","migration_review","config"] if not data[k]]',
    [dict.fromkeys(['tests','backup','migration_review','config'],True),dict.fromkeys(['tests','backup','migration_review','config'],False),{'tests':True,'backup':False,'migration_review':True,'config':True},{'tests':True,'backup':True,'migration_review':False,'config':True}], 'Начинать релиз без проверенного пути восстановления.')
add(36,2,'Веб-сервис слушает назначенный порт на доступном интерфейсе; секреты передаются настройками окружения.',
    'data — {host, port: целое, expected_port: целое}. Верни True только для host=0.0.0.0 и совпавшего порта.',
    'return data["host"]=="0.0.0.0" and data["port"]==data["expected_port"]',
    [{'host':'0.0.0.0','port':8000,'expected_port':8000},{'host':'127.0.0.1','port':8000,'expected_port':8000},{'host':'0.0.0.0','port':8000,'expected_port':10000},{'host':'localhost','port':10000,'expected_port':10000}], 'Проверять запуск только внутри контейнера по localhost.')
add(36,3,'Smoke test подтверждает ключевой сценарий после релиза и сообщает фактическую версию приложения.',
    'data — {expected_version, actual_version, health: целое, scenario: bool}. Верни PASS только при совпавшей версии, health=200 и успешном сценарии.',
    'return "PASS" if data["expected_version"]==data["actual_version"] and data["health"]==200 and data["scenario"] else "FAIL"',
    [{'expected_version':'a','actual_version':'a','health':200,'scenario':True},{'expected_version':'b','actual_version':'a','health':200,'scenario':True},{'expected_version':'a','actual_version':'a','health':503,'scenario':True},{'expected_version':'a','actual_version':'a','health':200,'scenario':False}], 'Считать завершение deploy доказательством успешного релиза.')
add(36,4,'Резервная копия полезна только после учебного восстановления и проверки данных в отдельной БД.',
    'data — {source: объект таблица → список id, restored: такой же объект}. Верни отсортированные имена таблиц с несовпавшим набором id; отсутствие таблицы отличается от пустой.',
    'a=data["source"]; b=data["restored"]\nreturn sorted(k for k in a.keys()|b.keys() if k not in a or k not in b or sorted(a[k])!=sorted(b[k]))',
    [{'source':{},'restored':{}},{'source':{'a':[1,2]},'restored':{'a':[2,1]}},{'source':{'a':[]},'restored':{}},{'source':{'a':[1]},'restored':{'a':[2]}}], 'Проверять только существование backup-файла.')
add(36,5,'Откат приложения не всегда откатывает схему и данные. Решение выбирают по совместимости версий.',
    'data — {app_healthy: bool, previous_compatible: bool, restore_verified: bool}. Верни KEEP, ROLLBACK_APP, RESTORE_PLAN или INVESTIGATE в этом порядке.',
    'if data["app_healthy"]: return "KEEP"\nif data["previous_compatible"]: return "ROLLBACK_APP"\nreturn "RESTORE_PLAN" if data["restore_verified"] else "INVESTIGATE"',
    [{'app_healthy':True,'previous_compatible':False,'restore_verified':False},{'app_healthy':False,'previous_compatible':True,'restore_verified':False},{'app_healthy':False,'previous_compatible':False,'restore_verified':True},{'app_healthy':False,'previous_compatible':False,'restore_verified':False}], 'Автоматически откатывать разрушительную миграцию без проверки данных.')
add(37,1,'Coroutine начинает работу после await или планирования; async сам по себе не ускоряет вычисления CPU.',
    'data — список неотрицательных длительностей I/O. Верни [последовательное_время, идеальное_конкурентное_время] без накладных расходов: сумма и максимум, для пустого списка [0,0].',
    'return [sum(data),max(data,default=0)]',
    [[],[5],[1,2,3],[0,0],[4,4]], 'Считать async автоматическим параллелизмом вычислений.')
add(37,2,'Блокирующий вызов внутри async задерживает event loop. Используй совместимый async-клиент или обоснованный перенос в поток.',
    'data — список типов вызовов sleep_sync/http_sync/cpu/await_io. Верни индексы блокирующих вызовов: все кроме await_io.',
    'return [i for i,v in enumerate(data) if v!="await_io"]',
    [[],['await_io'],['sleep_sync','await_io','cpu'],['http_sync']], 'Вызывать time.sleep внутри асинхронного endpoint.')
add(37,3,'Конкурентность ограничивают, чтобы не перегрузить БД и внешние сервисы. Таймаут задаётся на разумной границе.',
    'data — {durations: список >=0, timeout: >=0}. Верни индексы операций, длительность которых строго больше timeout.',
    'return [i for i,v in enumerate(data["durations"]) if v>data["timeout"]]',
    [{'durations':[],'timeout':0},{'durations':[1,2,3],'timeout':2},{'durations':[0],'timeout':0},{'durations':[5,5],'timeout':1}], 'Запускать неограниченное число задач через gather.')
add(37,4,'Отмена — часть управления жизненным циклом. Cleanup освобождает ресурс и не превращает отмену в успех.',
    'data — {acquired: список ресурсов, cancelled: bool}. Верни {status: CANCELLED/OK, cleanup: ресурсы в обратном порядке}.',
    'return {"status":"CANCELLED" if data["cancelled"] else "OK","cleanup":data["acquired"][::-1]}',
    [{'acquired':[],'cancelled':True},{'acquired':['db'],'cancelled':False},{'acquired':['db','lock'],'cancelled':True},{'acquired':[],'cancelled':False}], 'Проглотить CancelledError общим перехватом.')
add(37,5,'Решение об async опирается на измерение I/O-нагрузки и наличие совместимых библиотек.',
    'data — {io_bound: bool, async_driver: bool, measured_gain: bool}. Верни ASYNC только при всех True, иначе SYNC.',
    'return "ASYNC" if all(data[k] for k in ["io_bound","async_driver","measured_gain"]) else "SYNC"',
    [{'io_bound':True,'async_driver':True,'measured_gain':True},{'io_bound':False,'async_driver':True,'measured_gain':True},{'io_bound':True,'async_driver':False,'measured_gain':True},{'io_bound':True,'async_driver':True,'measured_gain':False}], 'Переписывать работающий sync API без измеримой причины.')
add(38,1,'Flask — WSGI-приложение: запрос получает контекст, обработчик возвращает тело, статус и заголовки.',
    'data — {path}. Только /health даёт [200, OK], остальные пути [404, NOT_FOUND].',
    'return [200,"OK"] if data["path"]=="/health" else [404,"NOT_FOUND"]',
    [{'path':'/health'},{'path':'/'},{'path':'/health/'},{'path':'/missing'}], 'Считать встроенный debug-сервер production-сервером.')
add(38,2,'request.args содержит строки, даже если ожидается число. Проверка формы входа нужна и во Flask.',
    'data — строковое значение limit. Верни целое 1…100 после int, иначе None.',
    'try: value=int(data)\nexcept ValueError: return None\nreturn value if 1<=value<=100 else None',
    ['1','100','0','101','abc',' 5 '], 'Считать query-параметр готовым числом.')
add(38,3,'Application factory создаёт отдельное приложение с заданной конфигурацией; это упрощает тестирование.',
    'data — {base: объект, override: объект}. Верни независимую конфигурацию: base с заменами override; вход не меняй.',
    'result=dict(data["base"]); result.update(data["override"]); return result',
    [{'base':{},'override':{}},{'base':{'TESTING':False},'override':{'TESTING':True}},{'base':{'a':1},'override':{'b':2}},{'base':{'a':1},'override':{'a':None}}], 'Создавать единственный глобальный app с production-настройками для всех тестов.')
add(38,4,'Blueprint группирует routes, но не является самостоятельным приложением. Его регистрируют в factory.',
    'data — {prefix: строка без конечного /, routes: пути с начальным /}. Верни полные пути, конкатенируя prefix и route.',
    'return [data["prefix"]+r for r in data["routes"]]',
    [{'prefix':'/api','routes':[]},{'prefix':'/api','routes':['/operators','/coins']},{'prefix':'','routes':['/']},{'prefix':'/v1','routes':['/health']}], 'Объявить Blueprint и забыть register_blueprint.')
add(38,5,'Flask и FastAPI решают похожие задачи разными средствами. Сравнивай обязанности и контракт, а не декораторы.',
    'data — имя обязанности. Верни Flask-аналог: router→Blueprint, input→request, app→create_app, test→test_client; неизвестное→None.',
    'return {"router":"Blueprint","input":"request","app":"create_app","test":"test_client"}.get(data)',
    ['router','input','app','test','unknown'], 'Приписывать Flask автоматическую Pydantic-валидацию без подключённого кода.')
add(39,1,'Jinja экранирует данные в HTML-контексте при подходящей конфигурации. safe отключает защиту для строки.',
    'data — строка пользователя. Верни HTML-экранирование через html.escape с quote=True.',
    'import html\nreturn html.escape(data,quote=True)',
    ['', '<script>x</script>','A&B','"hello"',"a\'b"], 'Помечать пользовательский текст safe.')
add(39,2,'После успешного POST форма обычно перенаправляет на GET: это уменьшает случайную повторную отправку.',
    'data — {method: GET/POST, valid: bool}. GET→200, валидный POST→303, неверный POST→422.',
    'return 200 if data["method"]=="GET" else 303 if data["valid"] else 422',
    [{'method':'GET','valid':False},{'method':'GET','valid':True},{'method':'POST','valid':False},{'method':'POST','valid':True}], 'Использовать redirect вместо реальной защиты операции от повтора.')
add(39,3,'Cookie-сессия подтверждается серверной подписью; CSRF защищает применимые запросы, где браузер автоматически добавляет cookie.',
    'data — {method: строка, session_ok: bool, csrf_ok: bool}. Без сессии 401; для POST/PUT/PATCH/DELETE без CSRF —403; иначе 200.',
    'if not data["session_ok"]: return 401\nreturn 403 if data["method"] in ["POST","PUT","PATCH","DELETE"] and not data["csrf_ok"] else 200',
    [{'method':'POST','session_ok':False,'csrf_ok':False},{'method':'POST','session_ok':True,'csrf_ok':False},{'method':'GET','session_ok':True,'csrf_ok':False},{'method':'POST','session_ok':True,'csrf_ok':True}], 'Считать CORS полноценной защитой от CSRF.')
add(39,4,'Application/request context имеет ограниченный срок жизни. Соединение с БД освобождают на teardown.',
    'data — {opened: целое >=0, closed: целое >=0}. Верни число незакрытых ресурсов; closed>opened даёт None.',
    'return None if data["closed"]>data["opened"] else data["opened"]-data["closed"]',
    [{'opened':0,'closed':0},{'opened':2,'closed':1},{'opened':1,'closed':1},{'opened':0,'closed':1}], 'Хранить request за пределами его контекста.')
add(39,5,'Веб-сценарий проверяют test_client: GET формы, отказ в неверном POST, редирект после успеха и защита от CSRF.',
    'data — список {method,status}. Верни True, если в наборе есть GET/200, POST/422, POST/303 и POST/403.',
    'return {("GET",200),("POST",422),("POST",303),("POST",403)}<={(r["method"],r["status"]) for r in data}',
    [[],[{'method':'GET','status':200}],[{'method':'GET','status':200},{'method':'POST','status':422},{'method':'POST','status':303},{'method':'POST','status':403}],[{'method':'POST','status':200}]], 'Проверять шаблон только по его наличию в репозитории.')
add(40,1,'Разведка начинается с README и точки входа. Карта вызовов строится по реальным предоставленным файлам.',
    'data — {provided: список путей, referenced: список путей}. Верни отсортированные уникальные ссылки на отсутствующие файлы.',
    'return sorted(set(data["referenced"])-set(data["provided"]))',
    [{'provided':[],'referenced':[]},{'provided':['app.py'],'referenced':['models.py']},{'provided':['x'],'referenced':['x']},{'provided':[],'referenced':['b','a','a']}], 'Выдумывать корпоративную архитектуру по названию endpoint.')
add(40,2,'Маленькое изменение начинается с разницы между текущим и желаемым поведением и списка затронутых сценариев.',
    'data — {before: объект сценарий → результат, after: такой же объект}. Верни отсортированные ключи, чьи результаты изменились. Наборы ключей одинаковы.',
    'return sorted(k for k in data["before"] if data["before"][k]!=data["after"][k])',
    [{'before':{},'after':{}},{'before':{'a':1},'after':{'a':2}},{'before':{'a':1},'after':{'a':1}},{'before':{'b':1,'a':2},'after':{'b':0,'a':0}}], 'Менять поведение, не записав ожидаемый результат.')
add(40,3,'Небольшой diff легче проверить. Совместимость с существующими пользователями подтверждается тестами.',
    'data — {changed: список файлов, allowed: список файлов}. Верни изменённые файлы за границами задачи в исходном порядке.',
    'return [p for p in data["changed"] if p not in data["allowed"]]',
    [{'changed':[],'allowed':[]},{'changed':['a','b'],'allowed':['a']},{'changed':['a'],'allowed':['a']},{'changed':['x','y'],'allowed':[]}], 'Рефакторить соседние модули без необходимости для задачи.')
add(40,4,'Регрессия должна включать старое поведение, новый сценарий и контрпример исходной ошибки.',
    'data — {old_tests: список bool, new_test: bool, regression: bool}. Верни True только если old_tests непустой, все старые тесты и обе новые проверки успешны.',
    'return bool(data["old_tests"]) and all(data["old_tests"]) and data["new_test"] and data["regression"]',
    [{'old_tests':[],'new_test':True,'regression':True},{'old_tests':[True],'new_test':True,'regression':True},{'old_tests':[False],'new_test':True,'regression':True},{'old_tests':[True],'new_test':False,'regression':True}], 'Удалить упавшую старую проверку, чтобы получить зелёный результат.')
add(40,5,'PR объясняет проблему, итоговое поведение и проверку. Неизвестные ограничения нужно назвать прямо.',
    'data — объект PR. Верни отсутствующие или пустые поля problem, change, validation, risks в этом порядке.',
    'return [k for k in ["problem","change","validation","risks"] if not data.get(k)]',
    [{},{'problem':'p'},{'problem':'p','change':'c','validation':'v','risks':'нет известных'},{'problem':'p','change':'c','validation':''}], 'Написать в PR только список отредактированных файлов.')
add(41,1,'Сравнение архитектур опирается на ответственность частей и путь данных, а не на похожие имена файлов.',
    'data — список [слой, обязанность]. Верни словарь слой → список обязанностей без повторов, сохраняя их порядок.',
    'result={}\nfor layer,job in data:\n    values=result.setdefault(layer,[])\n    if job not in values: values.append(job)\nreturn result',
    [[],[['router','http']],[['service','rule'],['service','rule']],[['router','http'],['db','save']]], 'Делать вывод о назначении слоя только по имени.')
add(41,2,'Root cause подтверждают минимальным воспроизведением; последняя ошибка может быть лишь следствием первой.',
    'data — события {time: целое, cause: bool, name: строка}. Верни name самого раннего cause=True; при равном time сохраняй входной порядок; если нет —None.',
    'causes=[r for r in data if r["cause"]]\nreturn min(causes,key=lambda r:r["time"])["name"] if causes else None',
    [[],[{'time':1,'cause':False,'name':'symptom'}],[{'time':2,'cause':True,'name':'b'},{'time':1,'cause':True,'name':'a'}],[{'time':1,'cause':True,'name':'a'},{'time':1,'cause':True,'name':'b'}]], 'Считать последствие первопричиной без проверки гипотезы.')
add(41,3,'Рефакторинг сохраняет контракт; сначала зафиксируй поведение тестами, затем меняй одну границу.',
    'data — {old: список результатов, new: список результатов}. Верни True только при полностью одинаковых результатах и длине.',
    'return data["old"]==data["new"]',
    [{'old':[],'new':[]},{'old':[1,2],'new':[1,2]},{'old':[1,2],'new':[2,1]},{'old':[1],'new':[1,2]}], 'Называть рефакторингом изменение результата функции.')
add(41,4,'Сообщение о блокере содержит цель, воспроизведение, факты и конкретно недостающую информацию.',
    'data — объект сообщения. Верни True, если goal, command, observed, needed — непустые строки после strip.',
    'return all(isinstance(data.get(k),str) and bool(data[k].strip()) for k in ["goal","command","observed","needed"])',
    [{},{'goal':'g','command':'c','observed':'o','needed':'n'},{'goal':'g','command':' ','observed':'o','needed':'n'},{'goal':'g','command':'c','observed':'o','needed':None}], 'Сообщать «не работает» без команды и фактического вывода.')
add(41,5,'Хорошая техническая защита отделяет факт по коду от предположения и вопроса, который требует дополнительных файлов.',
    'data — записи {claim, evidence: список строк}. Верни claim без подтверждающих evidence, исходный порядок.',
    'return [r["claim"] for r in data if not r["evidence"]]',
    [[],[{'claim':'uses db','evidence':['models.py:4']}],[{'claim':'atomic','evidence':[]}],[{'claim':'a','evidence':[]},{'claim':'b','evidence':['x']}]], 'Уверенно объяснять отсутствующую часть корпоративной системы.')
add(42,1,'Диагностика пробелов использует новые варианты, а не узнавание старого решения.',
    'data — записи {topic, score: 0…100}. Верни темы со score<80 в порядке возрастания score; равные сохраняют порядок.',
    'return [r["topic"] for r in sorted(data,key=lambda r:r["score"]) if r["score"]<80]',
    [[],[{'topic':'python','score':80}],[{'topic':'sql','score':60},{'topic':'http','score':40}],[{'topic':'a','score':79},{'topic':'b','score':79}]], 'Путать повтор знакомого кода с независимым решением.')
add(42,2,'Хеш-таблица даёт средний O(1) поиск, но порядок и разрешение повторов задаются контрактом.',
    'data — список целых. Верни первое число, встретившееся второй раз при обходе слева направо, иначе None.',
    'seen=set()\nfor x in data:\n    if x in seen: return x\n    seen.add(x)\nreturn None',
    [[],[1,2,1,2],[1,2,3],[0,0],[-1,2,-1]], 'Вернуть минимальное повторяющееся значение вместо первого повтора.')
add(42,3,'Алгоритм строят от инварианта и граничных случаев. Два указателя требуют объяснить, почему сдвиг не теряет ответ.',
    'data — {nums: отсортированный список целых, target: целое}. Верни индексы двух разных элементов с нужной суммой или []; если решений несколько — любое? Для детерминизма верни найденное методом lo=0, hi=n-1: сумма меньше —lo++, больше —hi--.',
    'a=data["nums"]; lo=0; hi=len(a)-1\nwhile lo<hi:\n    total=a[lo]+a[hi]\n    if total==data["target"]: return [lo,hi]\n    if total<data["target"]: lo+=1\n    else: hi-=1\nreturn []',
    [{'nums':[],'target':0},{'nums':[1,2,4],'target':6},{'nums':[1],'target':2},{'nums':[-2,0,2],'target':0}], 'Использовать два указателя без требования отсортированности.')
add(42,4,'Повторение SQL и API связывает запрос, права, транзакцию и контракт отказа.',
    'data — {allowed: bool, found: bool, conflict: bool}. Верни 403, 404, 409 или 200 с таким приоритетом.',
    'return 403 if not data["allowed"] else 404 if not data["found"] else 409 if data["conflict"] else 200',
    [{'allowed':False,'found':False,'conflict':True},{'allowed':True,'found':False,'conflict':True},{'allowed':True,'found':True,'conflict':True},{'allowed':True,'found':True,'conflict':False}], 'Проверять знакомую тему без отрицательного сценария.')
add(42,5,'Переход к следующей теме требует повторного подтверждения на разных занятиях и самостоятельности не ниже 2.',
    'data — {score: 0…100, independence: 0…4, dates: список строк дат}. Верни NEXT при score>=80, independence>=2 и минимум двух разных датах; иначе REPEAT.',
    'return "NEXT" if data["score"]>=80 and data["independence"]>=2 and len(set(data["dates"]))>=2 else "REPEAT"',
    [{'score':80,'independence':2,'dates':['a','b']},{'score':79,'independence':4,'dates':['a','b']},{'score':100,'independence':1,'dates':['a','b']},{'score':100,'independence':3,'dates':['a','a']}], 'Продвигаться по календарю при красном результате.')
add(43,1,'Портфолио показывает реальный вклад и воспроизводимый проект. Секреты и рабочие данные туда не входят.',
    'data — список путей. Верни подозрительные пути: basename .env или окончание .pem/.key, исходный порядок.',
    'return [p for p in data if p.rsplit("/",1)[-1]==".env" or p.endswith((".pem",".key"))]',
    [[],['README.md','.env'],['cert/key.pem','app.py'],['.env.example'],['keys/a.key']], 'Считать удаление секрета из последнего коммита удалением из истории.')
add(43,2,'README начинается с назначения и быстрого запуска, затем описывает архитектуру, проверки и ограничения.',
    'data — объект раздел → текст. Верни отсутствующие или пустые purpose, setup, run, tests, architecture, limits в этом порядке.',
    'return [k for k in ["purpose","setup","run","tests","architecture","limits"] if not data.get(k)]',
    [{},{'purpose':'p','setup':'s','run':'r','tests':'t','architecture':'a','limits':'l'},{'purpose':'p'},{'run':'','tests':'t'}], 'Заполнить README рекламой навыков без команды запуска.')
add(43,3,'Демонстрация показывает один законченный сценарий, отказ в доступе и проверку состояния.',
    'data — список шагов. Верни True, если есть login, success, forbidden и verify, без требования порядка.',
    'return {"login","success","forbidden","verify"}<=set(data)',
    [[],['login','success'],['login','success','forbidden','verify'],['success','forbidden','verify']], 'Показывать только красивые ответы Swagger без объяснения данных.')
add(43,4,'На интервью полезнее точное объяснение с примером, чем перечисление незнакомых терминов.',
    'data — ответы {topic, correct: bool, explained: bool}. Верни темы, где неверно или нет объяснения.',
    'return [r["topic"] for r in data if not r["correct"] or not r["explained"]]',
    [[],[{'topic':'SQL','correct':True,'explained':True}],[{'topic':'HTTP','correct':False,'explained':True}],[{'topic':'Python','correct':True,'explained':False}]], 'Заявлять освоенный инструмент без собственного примера.')
add(43,5,'Разбор интервью превращает слабый ответ в маленькую проверяемую учебную задачу.',
    'data — записи {topic, severity: целое}. Верни первые три темы после сортировки severity DESC, topic ASC.',
    'return [r["topic"] for r in sorted(data,key=lambda r:(-r["severity"],r["topic"]))[:3]]',
    [[],[{'topic':'a','severity':1}],[{'topic':'b','severity':2},{'topic':'a','severity':2}],[{'topic':'a','severity':1},{'topic':'b','severity':2},{'topic':'c','severity':3},{'topic':'d','severity':4}]], 'Повторять всё подряд вместо конкретных слабых ответов.')
add(44,1,'Независимая функция начинается с требований и плана проверок. Готовый сгенерированный код не доказывает навык.',
    'data — {requirements, contract, model, tests}, значения bool. Верни True только при всех True.',
    'return all(data[k] for k in ["requirements","contract","model","tests"])',
    [dict.fromkeys(['requirements','contract','model','tests'],True),dict.fromkeys(['requirements','contract','model','tests'],False),{'requirements':True,'contract':True,'model':False,'tests':True},{'requirements':True,'contract':True,'model':True,'tests':False}], 'Начинать писать функцию без самостоятельного плана.')
add(44,2,'Реализацию защищают не объёмом кода, а выполненными сценариями и независимым изменением требования.',
    'data — {passed: список bool, copied: bool, can_modify: bool}. Верни PASS для непустых успешных проверок, copied=False и can_modify=True, иначе REWORK.',
    'return "PASS" if data["passed"] and all(data["passed"]) and not data["copied"] and data["can_modify"] else "REWORK"',
    [{'passed':[True],'copied':False,'can_modify':True},{'passed':[True],'copied':True,'can_modify':True},{'passed':[],'copied':False,'can_modify':True},{'passed':[True],'copied':False,'can_modify':False}], 'Засчитывать скопированное решение по зелёным тестам.')
add(44,3,'Чистый запуск — проверка поставляемого результата: новый клон, окружение, миграции и учебные данные.',
    'data — объект шаг → exit code. Верни True, если clone, install, migrate, test, start присутствуют и имеют код 0.',
    'return all(k in data and data[k]==0 for k in ["clone","install","migrate","test","start"])',
    [{},dict.fromkeys(['clone','install','migrate','test','start'],0),{'clone':0,'install':0,'migrate':1,'test':0,'start':0},{'clone':0,'install':0,'migrate':0,'start':0}], 'Подменять чистый запуск давно настроенным рабочим каталогом.')
add(44,4,'Техническая защита связывает код, SQL, HTTP, права и транзакции в один объяснимый сценарий.',
    'data — объект тема → балл. Верни минимум по обязательным python, http, sql, security, tests; отсутствующая тема даёт 0.',
    'return min(data.get(k,0) for k in ["python","http","sql","security","tests"])',
    [{},dict.fromkeys(['python','http','sql','security','tests'],80),{'python':100,'http':90,'sql':50,'security':90,'tests':80},{'python':100}], 'Компенсировать незнание SQL высоким баллом за презентацию.')
add(44,5,'Следующие 90 дней строятся по фактическим пробелам. Незнакомые инструменты не записываются в освоенные.',
    'data — записи {topic, score}. Верни темы со score<80, отсортированные score ASC, topic ASC, без ограничения числа.',
    'return [r["topic"] for r in sorted(data,key=lambda r:(r["score"],r["topic"])) if r["score"]<80]',
    [[],[{'topic':'sql','score':79}],[{'topic':'a','score':80}],[{'topic':'b','score':60},{'topic':'a','score':60}]], 'Составлять следующий план по моде, а не по проверенным пробелам.')
