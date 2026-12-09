from playwright.sync_api import sync_playwright
res=[]
def check(n,c,x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+(f"  [{x}]" if x else ""))
CODE="b = int(input())\nq = int(input())\nn = int(input())\nprint(b * q ** (n - 1))\n"
with sync_playwright() as p:
    for eng in (p.webkit,p.chromium):
        E=eng.name
        b=eng.launch(); c=b.new_context(viewport={'width':1280,'height':900},service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
        for pat in ("**://*.onrender.com/**","**://fonts.googleapis.com/**","**://fonts.gstatic.com/**"): c.route(pat,lambda r:r.abort())
        pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        # --- свой ввод
        pg.goto('http://127.0.0.1:8765/#u2-5/13'); pg.wait_for_selector('#ls-in')
        check(f"{E}: поле «Свой ввод» есть и заполнено примером", pg.locator('#ls-in').input_value().strip()!='' and pg.locator('#ls-want').count()==1)
        pg.fill('#ls-code',CODE); pg.fill('#ls-in','2\n3\n4'); pg.fill('#ls-want','')
        pg.locator('[data-ls-run]').dispatch_event('click'); pg.wait_for_selector('#ls-out .codeout',timeout=60000)
        check(f"{E}: запуск на своём вводе 2,3,4 → 54", '54' in pg.locator('#ls-out').inner_text(), pg.locator('#ls-out').inner_text()[:80])
        pg.fill('#ls-want','54'); pg.locator('[data-ls-run]').dispatch_event('click'); pg.wait_for_function("document.querySelector('#ls-out')?.innerText.includes('Совпало')",timeout=30000)
        check(f"{E}: совпадение с ожидаемым выводом", 'Совпало с ожидаемым' in pg.locator('#ls-out').inner_text())
        pg.fill('#ls-want','55'); pg.locator('[data-ls-run]').dispatch_event('click'); pg.wait_for_function("document.querySelector('#ls-out')?.innerText.includes('Не совпало')",timeout=30000)
        check(f"{E}: несовпадение показывает ожидалось", 'ожидалось' in pg.locator('#ls-out').inner_text().lower())
        check(f"{E}: свой тест не засчитывает задачу", pg.evaluate("!state.notes.st['2-5:'+RL.lessons['2-5'].steps[12].id]?.ok"))
        # своё значение переживает перерисовку
        pg.locator('[data-ls-step="0"]').dispatch_event('click'); pg.wait_for_timeout(300); pg.locator('[data-ls-step="12"]').dispatch_event('click'); pg.wait_for_selector('#ls-in')
        check(f"{E}: свой ввод сохраняется при переходе по шагам", pg.locator('#ls-in').input_value()=='2\n3\n4' and pg.locator('#ls-want').input_value()=='55')
        # отправка → дата решения
        pg.locator('[data-ls-check]').dispatch_event('click'); pg.wait_for_function("Object.entries(state.notes.st).some(([k,v])=>k.startsWith('2-5:t')&&v.ok)",timeout=60000)
        check(f"{E}: решённая задача получает дату", pg.evaluate("Object.entries(state.notes.st).find(([k,v])=>k.startsWith('2-5:t')&&v.ok)[1].d===today()"))
        check(f"{E}: огонёк показывает 1/5", '1/5' in pg.locator('.streak').inner_text())
        # --- серия
        pg.evaluate("""()=>{const t=today();for(let k=1;k<=4;k++)state.notes.st['9-9:t'+k]={ok:true,n:1,h:0,d:t};for(let k=1;k<=9;k++)state.notes.st['9-9:q'+k]={ok:true,n:1,h:0,d:t};persist();render()}""")
        check(f"{E}: 5 задач на код за день → серия 1", pg.evaluate("streaks().cur")==1 and pg.locator('.streak.on').count()==1, pg.evaluate("JSON.stringify(streaks())"))
        pg.evaluate("""()=>{const y=add(today(),-1),y2=add(today(),-2);for(const d of[y,y2])for(let k=1;k<=5;k++)state.notes.st[`8-${d===y?1:2}:t${k}`]={ok:true,n:1,h:0,d};persist();render()}""")
        cur=pg.evaluate("streaks().cur"); exp=pg.evaluate("(()=>{let r=1,d=add(today(),-1);for(let i=0;i<2;i++){r++;d=add(d,-1)}return r})()")
        check(f"{E}: три дня подряд → серия 3", cur==3, cur)
        check(f"{E}: вопросы не считаются", pg.evaluate("(()=>{const s=state.notes.st;const keep=JSON.stringify(s);for(const k of Object.keys(s))if(/:t/.test(k))delete s[k];const n=streaks().today;state.notes.st=JSON.parse(keep);return n})()")==0)
        pg.reload(); pg.wait_for_selector('.streak')
        check(f"{E}: после перезагрузки даты сохранены, серия 3", pg.evaluate("streaks().cur")==3)
        check(f"{E}: validate сохраняет sd у задач недель", pg.evaluate("validate({...structuredClone(state),tasks:{w7d1t01:{passed:true,attempts:1,hint:'H0',code:'x',date:today(),sd:today()}}}).tasks.w7d1t01.sd")==pg.evaluate("today()"))
        # --- «Сегодня» вместо «Уроки»
        pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest'); pg.wait_for_timeout(500)
        check(f"{E}: на «Сегодня» нет оглавления курса и блока Pulse Lite, вкладок 6", pg.locator('#tabs .tab').count()==6 and pg.locator('#course').count()==0 and pg.locator('#pulse').count()==0)
        pg.goto('http://127.0.0.1:8765/#u9-2'); pg.wait_for_selector('.ls-lesson')
        check(f"{E}: на странице урока подсвечена вкладка «Сегодня»", pg.locator('#tabs [data-view=today][aria-current=page]').count()==1)
        pg.locator('[data-ls-back]').first.dispatch_event('click'); pg.wait_for_selector('#rtTree')
        pg.wait_for_timeout(1200)
        check(f"{E}: «К карте» ведёт на карту, к неделе урока (9.2 → неделя 4)", pg.evaluate("location.hash")=='#map' and pg.evaluate("(()=>{const r=document.getElementById('week-4')?.getBoundingClientRect();return !!r&&r.bottom>0&&r.top<innerHeight})()"))
        # --- карта
        pg.evaluate("openWeek(1)"); pg.wait_for_selector('#weekDialog[open] .dayrow')
        dt=pg.locator('#weekDialog').inner_text()
        check(f"{E}: неделя 1 названа по разделам курса", 'Ввод-вывод, условный оператор и типы данных' in dt and 'Опора для Pulse' not in dt)
        check(f"{E}: экзамен недели — итоговые работы курса", 'Итоговые работы курса 3.2 и 5.1' in dt)
        go=pg.locator('#weekDialog .dayrow').first.get_attribute('data-go')
        check(f"{E}: день 1 ведёт в урок курса", go and go.startswith('u2-') and go.endswith('/next'), go)
        check(f"{E}: в строке дня — уроки и решено", 'уроки курса 2.1, 2.2, 2.3' in dt)
        pg.locator('#weekDialog .dayrow').first.dispatch_event('click'); pg.wait_for_selector('.ls-lesson')
        check(f"{E}: клик по дню открыл урок, окно закрыто", pg.evaluate("location.hash").startswith('#u2-') and pg.evaluate("!document.querySelector('#weekDialog').open"))
        pg.evaluate("openWeek(7)"); pg.wait_for_selector('#weekDialog[open] .dayrow')
        check(f"{E}: неделя 7 — дни как раньше", pg.locator('#weekDialog .dayrow[data-day]').count()==5)
        pg.screenshot(path=f'shots/new_{E}.png')
        check(f"{E}: нет ошибок JS", not errs, errs[:2])
        b.close()
print(f"\n{sum(res)}/{len(res)}")
