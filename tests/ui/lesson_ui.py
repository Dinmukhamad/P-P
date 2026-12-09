import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]  # the repository
L92 = json.load(open(str(ROOT)+'/protected/lessons/9-2.json'))
NO = {st['title']: k + 1 for k, st in enumerate(L92['steps'])}
ID = {st['title']: st['id'] for st in L92['steps']}
from playwright.sync_api import sync_playwright
res = []
def check(n, c, x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (f"  [{x}]" if x else ""))
with sync_playwright() as p:
    for eng in (p.webkit, p.chromium):
        E = eng.name
        b = eng.launch(); c = b.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
        for pat in ("**://*.onrender.com/**", "**://fonts.googleapis.com/**", "**://fonts.gstatic.com/**"): c.route(pat, lambda r: r.abort())
        pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://127.0.0.1:8765/#lessons'); pg.wait_for_selector('#rtTree button[data-go^="u"]')
        check(f"{E}: #lessons ведёт на карту, на ней 60 уроков курса", pg.evaluate("location.hash") == '#map' and pg.locator('#rtTree button[data-go^="u"]').count() == 60)
        check(f"{E}: вкладки «Уроки» нет", pg.locator('[data-view=lessons]').count() == 0)
        pg.goto('http://127.0.0.1:8765/#u9-2'); pg.wait_for_selector('.ls-lesson')
        check(f"{E}: открывается урок 9.2, адрес #u9-2", pg.evaluate("location.hash") == '#u9-2' and 'Срезы' in pg.locator('.ls-lesson h1').inner_text())
        check(f"{E}: все шаги в полосе", pg.locator('.ls-sq').count() == len(L92['steps']))
        check(f"{E}: теория курса показана", pg.locator('.ls-step .ls-html').count() == 1)
        check(f"{E}: открытая теория засчитана", pg.evaluate("state.notes.st['9-2:r1']?.ok") is True)
        # тренажёр
        pg.goto('http://127.0.0.1:8765/#u9-2/'+str(NO['Тренажёр срезов'])); pg.wait_for_selector('.ls-cells')
        check(f"{E}: тренажёр s[1:4] → 'yth'", "'yth'" in pg.locator('#ls-play-out').inner_text())
        pg.locator('[data-ls-preset=",,-1"]').dispatch_event('click')
        check(f"{E}: тренажёр s[::-1] → 'nohtyP'", "'nohtyP'" in pg.locator('#ls-play-out').inner_text())
        pg.fill('[data-ls-play="a"]', '-2'); pg.fill('[data-ls-play="b"]', '0'); pg.fill('[data-ls-play="c"]', '-1')
        check(f"{E}: тренажёр s[-2:0:-1] → 'ohtyP'? (как в Python)", "'ohty'" in pg.locator('#ls-play-out').inner_text(), pg.locator('#ls-play-out .ls-res').inner_text())
        pg.fill('[data-ls-play="c"]', '0')
        check(f"{E}: шаг 0 — предупреждение", 'Шаг 0' in pg.locator('#ls-play-out').inner_text())
        ok = pg.evaluate("""()=>{const cases=[['Python',null,null,-1],['Python',-100,100,1],['Python',5,-10,-2],['abc',1,1,1],['abcdefg',1,6,2],['Karaganda',-3,null,1],['xy',null,null,3],['hello',10,null,-1],['hello',-10,2,1]];
          return cases.map(([s,a,b,c])=>pySlice(s.length,a,b,c).map(i=>s[i]).join(''))}""")
        check(f"{E}: срезы считаются как в Python", ok == ['nohtyP','Python','nhy','','bdf','nda','x','olleh','he'], str(ok))
        pg.screenshot(path=f'shots/ls_play_{E}.png')
        # вопрос «что выведет»
        pg.goto('http://127.0.0.1:8765/#u9-2/'+str(NO['Первые и последние'])); pg.wait_for_selector('#ls-ans')
        pg.fill('#ls-ans', 'Kar'); pg.locator('[data-ls-answer]').dispatch_event('click')
        check(f"{E}: неверный ответ — «Неверно»", 'Неверно' in pg.locator('.ls-step').inner_text())
        pg.fill('#ls-ans', 'Kar nda'); pg.locator('[data-ls-answer]').dispatch_event('click')
        check(f"{E}: верный ответ засчитан, полоса зелёная", 'Верно' in pg.locator('.ls-step').inner_text() and 'done' in pg.locator('.ls-sq').nth(NO['Первые и последние']-1).get_attribute('class'))
        # выбор варианта
        pg.goto('http://127.0.0.1:8765/#u9-2/'+str(NO['Без первого и последнего'])); pg.wait_for_selector('.ls-opt')
        pg.locator('.ls-opt').nth(2).dispatch_event('click'); pg.locator('[data-ls-answer]').dispatch_event('click')
        check(f"{E}: вариант s[1:-1] верный", 'Верно' in pg.locator('.ls-step').inner_text())
        # задача: Python в браузере
        pg.goto('http://127.0.0.1:8765/#u9-2/'+str(NO['Первые три'])); pg.wait_for_selector('#ls-code')
        check(f"{E}: задача — подсказки закрыты до попытки", pg.locator('[data-ls-hint]').is_disabled())
        pg.fill('#ls-code', 's = input()\nprint(s[:2])\n'); pg.locator('[data-ls-check]').dispatch_event('click')
        pg.wait_for_selector('#ls-out .tdots, #ls-out .fail, #ls-out p', timeout=90000); pg.wait_for_function("document.querySelector('#ls-out')?.textContent.includes('тестов') || document.querySelector('#ls-out')?.textContent.includes('Python не')", timeout=90000)
        out = pg.locator('#ls-out').inner_text().lower()
        check(f"{E}: неверное решение — тест не пройден, видно ожидание и факт", 'не пройден' in out and 'ожидалось' in out, out[:80])
        pg.locator('[data-ls-hint]').dispatch_event('click')
        check(f"{E}: после попытки открывается H1", 'H1.' in pg.locator('.ls-step').inner_text())
        pg.fill('#ls-code', 's = input()\nprint(s[:3])\n'); pg.locator('[data-ls-check]').dispatch_event('click')
        pg.wait_for_function("document.querySelector('#ls-out')?.textContent.includes('все тесты пройдены')", timeout=60000)
        check(f"{E}: верное решение — 5 из 5, задача засчитана", '5 из 5' in pg.locator('#ls-out').inner_text() and pg.evaluate(f"state.notes.st['9-2:{ID['Первые три']}'].ok") is True)
        check(f"{E}: код сохраняется в записях", 'print(s[:3])' in pg.evaluate(f"state.notes.st['9-2:{ID['Первые три']}'].code"))
        pg.reload(); pg.wait_for_selector('#ls-code')
        check(f"{E}: после перезагрузки код и отметка на месте", 'print(s[:3])' in pg.locator('#ls-code').input_value() and 'done' in pg.locator('.ls-sq').nth(NO['Первые три']-1).get_attribute('class'))
        pg.screenshot(path=f'shots/ls_task_{E}.png')
        # итог и формат записей
        pg.goto('http://127.0.0.1:8765/#u9-2/'+str(NO['Первые три'])); pg.wait_for_selector('.ls-step')
        check(f"{E}: баллы урока учитывают решённое", pg.locator('.ls-lesson .row .small.muted').first.inner_text().startswith('3 из'), pg.locator('.ls-lesson .row .small.muted').first.inner_text())
        v = pg.evaluate("""()=>{const s=JSON.parse(JSON.stringify(state));s.notes.st['bad key']={ok:true};s.notes.st['9-2:t9']={ok:'yes',n:-3,h:9};
          const x=validate(s);const back=joinDocs(splitDocs(state));return [Object.keys(x.notes.st).includes('bad key'),x.notes.st['9-2:t9'],canon(validate(back))===canon(validate(state))]}""")
        check(f"{E}: validate чистит записи уроков, claude.ai-копия их хранит", v[0] is False and v[1] == {'ok': False, 'n': 0, 'h': 0} and v[2], str(v))
        pg.goto('http://127.0.0.1:8765/#map'); pg.wait_for_selector('#rtTree [data-go="u9-2/next"]')
        check(f"{E}: на карте у урока 9.2 видно «решено 3»", 'решено 3' in pg.locator('#rtTree [data-go="u9-2/next"]').text_content())
        check(f"{E}: раздела 16 (нет в данных курса) на карте нет", pg.locator('#rtTree [data-go^="u16-"]').count() == 0)
        check(f"{E}: нет ошибок JS", not errs, '; '.join(errs)[:300])
        c.close()
        # телефон
        c = b.new_context(viewport={'width': 375, 'height': 812}, service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
        pg = c.new_page(); pg.goto('http://127.0.0.1:8765/#u9-2/'+str(NO['Тренажёр срезов'])); pg.wait_for_selector('.ls-cells')
        check(f"{E}: 375px — без горизонтальной прокрутки", not pg.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth"))
        pg.screenshot(path=f'shots/ls_phone_{E}.png'); c.close(); b.close()
print(f"\n{sum(res)}/{len(res)}"); sys.exit(0 if all(res) else 1)
