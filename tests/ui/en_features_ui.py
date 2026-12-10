"""English: счётчики «Прогресса», «Тогда и сейчас», напоминание о нём на «Сегодня», стендап по Python-курсу,
недели 2+ на карте и в «Сегодня» (локальный режим, без API)."""
import sys
from playwright.sync_api import sync_playwright
res = []
def check(n, c, x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (f"  [{x}]" if x else ""))
SITE = 'http://127.0.0.1:8765/english.html'
with sync_playwright() as p:
    for eng in (p.chromium, p.webkit):
        E = eng.name
        b = eng.launch(); c = b.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
        for pat in ("**://*.onrender.com/**", "**://fonts.googleapis.com/**", "**://fonts.gstatic.com/**"): c.route(pat, lambda r: r.abort())
        pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(SITE); pg.wait_for_selector('main .grid-2')
        # счётчики: копилка секунд → state.stats; разбор речи (wpm) и первые черновики письма
        pg.evaluate("""()=>{addStat('listen',600);addStat('speak',125);flushStats();
          const d=today();state.recs['w1d1:diary']={at:'2026-12-01',sec:60,check:{wpm:60,words:60},upd:1};
          state.recs['w1d2:diary']={at:'2026-12-02',sec:60,check:{wpm:70,words:70},upd:2};
          state.recs['w1d3:diary']={at:'2026-12-03',sec:60,check:{wpm:80,words:80},upd:3};
          state.recs['w1d4:diary']={at:'2026-12-04',sec:60,check:{wpm:110,words:110},upd:4};
          const t=n=>Array(n).fill('word').join(' ');
          state.steps['w1d1:write']={marks:{text:t(20),issues:[{},{}],praise:''},upd:1};
          state.steps['w1d2:write']={marks:{text:t(20),issues:[{}],praise:''},upd:2};
          state.steps['w1d3:write']={marks:{text:t(20),issues:[],praise:''},upd:3};
          state.steps['w1d4:write']={marks:{text:t(40),issues:[],praise:''},upd:4};
          location.hash='progress'}""")
        pg.wait_for_selector('#then-now')
        st = pg.evaluate("state.stats")
        check(f"{E}: addStat/flushStats копят секунды по дням", list(st['listen'].values()) == [600] and list(st['speak'].values()) == [125], str(st))
        tile = pg.locator('section.tile', has=pg.locator('h2', has_text='Счётчики')).inner_text()
        check(f"{E}: счётчики — слушание 10 мин, речь 2 мин", '10 мин' in tile and '2 мин' in tile, tile[:200])
        check(f"{E}: слов в минуту — 3 последних (87) против 3 первых (70)", '87' in tile and 'в начале 70' in tile, tile)
        check(f"{E}: ошибок на 100 слов — 3 последних (1,7) против 3 первых (5)", '1,7' in tile and 'в начале 5' in tile, tile)
        tn = pg.locator('#then-now')
        check(f"{E}: «Тогда и сейчас» — три вопроса недели 0 и запись этого месяца", tn.locator('.then-q').count() == 3 and tn.locator('[data-act="record"][data-key^="then:"]').count() == 3)
        # напоминание на «Сегодня»: после недели 0 и через три недели — пока нет записи этого месяца
        pg.evaluate("()=>{state.recs['w0:q1']={at:'2026-11-01',sec:40,upd:5};state.start=addDays(today(),-30);location.hash='today'}")
        pg.wait_for_selector('main .grid-2')
        check(f"{E}: на «Сегодня» — напоминание «Тогда и сейчас»", 'Тогда и сейчас' in pg.locator('main').inner_text())
        pg.evaluate("()=>{state.recs['then:'+monthKey()+':q1']={at:today(),sec:40,upd:6};render()}")
        pg.wait_for_selector('main .grid-2'); pg.wait_for_timeout(200)
        check(f"{E}: записал в этом месяце — напоминания нет", 'Новый месяц' not in pg.locator('main').inner_text())
        # стендап по Python-курсу: без сервера журнала нет — тимлид попросит рассказать самому
        pg.evaluate("location.hash='practice-standup'"); pg.wait_for_selector('#body-practice .chat')
        body = pg.locator('#body-practice').inner_text()
        check(f"{E}: стендап — чат и пояснение про журнал Python-курса", 'журнале Python-курса' in body and pg.locator('#body-practice .chat').count() == 1, body[:160])
        role = pg.evaluate("standupRole('You are Sam.',[{week:4,day:2,date:'2026-12-09',minutes:50,outcome:'решил задачи на срезы',error:'путался в индексах',done:true}])")
        check(f"{E}: сценарий стендапа — факты журнала и правила, не длиннее 2000", 'week 4, day 2' in role and 'Problem: путался' in role and len(role) <= 2000, role[-160:])
        check(f"{E}: подпись записи «Тогда и сейчас»", pg.evaluate("voiceLabel('then:2026-12:q2')").startswith('Тогда и сейчас · декабрь 2026 · вопрос 2'), pg.evaluate("voiceLabel('then:2026-12:q2')"))
        # варианты ответа перемешаны, но порядок постоянный, а ответ хранится номером варианта из файла
        pg.evaluate("location.hash='w1d2'"); pg.wait_for_selector('#st-ide .q .opt')
        orders = pg.evaluate("[...document.querySelectorAll('#st-ide .q')].map(q=>[...q.querySelectorAll('.opt')].map(b=>+b.dataset.j))")
        check(f"{E}: варианты ответа перемешаны (не у всех вопросов порядок как в файле)", any(o != sorted(o) for o in orders) and all(sorted(o) == list(range(len(o))) for o in orders), str(orders))
        pg.evaluate("render()"); pg.wait_for_selector('#st-ide .q .opt')
        check(f"{E}: порядок вариантов не меняется при перерисовке", pg.evaluate("[...document.querySelectorAll('#st-ide .q')].map(q=>[...q.querySelectorAll('.opt')].map(b=>+b.dataset.j))") == orders)
        a = pg.evaluate("ctx.day.ide.tasks[0].a")
        pg.locator(f'#st-ide .q >> nth=0').locator(f'.opt[data-j="{a}"]').click()
        check(f"{E}: верный вариант засчитан по номеру из файла", 'right' in pg.locator('#st-ide .q >> nth=0').locator(f'.opt[data-j="{a}"]').get_attribute('class') and pg.evaluate(f"rec('w1d2:ide').ans[0]") == a)
        same = pg.evaluate("""[["I'll help you.","I will help you."],["We won't go.","We will not go."],["I've been there.","I have been there."],
          ["She didn't come.","She did not come."],["I'd like tea.","I would like tea."],["They couldn't call.","They could not call."]].map(([a,b])=>normEn(a)===normEn(b))""")
        check(f"{E}: перевод — сокращения засчитываются как полные формы", all(same), str(same))
        # «Числа на слух»: виды раундов под тему недели, числа словами — как говорят американцы
        words = pg.evaluate("[yearWords(2019),yearWords(1905),yearWords(2008),yearWords(1990),ordWords(23),ordWords(30),ordWords(12),words999(214),pairWords(214),words99(45)]")
        check(f"{E}: числа словами (годы, порядковые, комнаты)", words == ['twenty nineteen', 'nineteen oh five', 'two thousand eight', 'nineteen ninety', 'twenty-third', 'thirtieth', 'twelfth', 'two hundred fourteen', 'fourteen', 'forty-five'], str(words))
        bad = pg.evaluate("""['teen','phone','spell','apt','address','floor','room','price','money','time','year','date','weekday','percent','temp','score','age','distance']
          .flatMap(k=>Array.from({length:30},()=>numberTask(['ANNA'],[k]))).filter(t=>!t.q||!t.say||!t.answer||(t.opts&&!t.opts.includes(t.answer))||(!t.opts&&t.kind!=='spell'&&t.kind!=='apt'&&!/\\d/.test(t.answer))).map(t=>t.kind)""")
        check(f"{E}: у каждого вида раунда есть вопрос, озвучка и ответ", not bad, str(bad[:5]))
        check(f"{E}: нет ошибок JS", not errs, '; '.join(errs)[:300])
        b.close()
print(f"\n{sum(res)}/{len(res)}"); sys.exit(0 if all(res) else 1)
