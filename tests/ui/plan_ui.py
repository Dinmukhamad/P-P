from playwright.sync_api import sync_playwright
res=[]
def check(n,c,x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+(f"  [{x}]" if x else ""))
with sync_playwright() as p:
    for eng in (p.webkit,p.chromium):
        E=eng.name
        b=eng.launch(); c=b.new_context(viewport={'width':1280,'height':900},service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
        for pat in ("**://*.onrender.com/**","**://fonts.googleapis.com/**","**://fonts.gstatic.com/**"): c.route(pat,lambda r:r.abort())
        pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest')
        check(f"{E}: без плана — вопрос о часах, кнопки квеста нет", pg.locator('.plan-box').count()==1 and pg.locator('.quest-cta').count()==0)
        pg.fill('#planOwn','3'); pg.locator('[data-plan-own]').dispatch_event('click'); pg.wait_for_timeout(200)
        check(f"{E}: меньше 4 часов нельзя", pg.evaluate("planOf(today())")==0 and pg.locator('.quest-cta').count()==0)
        pg.locator('[data-plan="5"]').dispatch_event('click'); pg.wait_for_selector('.quest-cta')
        check(f"{E}: выбрал 5 ч — квест открыт, план виден", pg.evaluate("planOf(today())")==5 and 'План на сегодня: 5 ч' in pg.locator('.quest').inner_text() and 'план 5 ч' in pg.locator('.quest').inner_text())
        pg.locator('[data-plan-edit]').dispatch_event('click'); pg.wait_for_selector('.plan-box'); pg.fill('#planOwn','10'); pg.locator('[data-plan-own]').dispatch_event('click'); pg.wait_for_timeout(200)
        check(f"{E}: своё число 10 ч", pg.evaluate("planOf(today())")==10)
        pg.reload(); pg.wait_for_selector('.quest-cta')
        check(f"{E}: план сохраняется после перезагрузки", pg.evaluate("planOf(today())")==10)
        check(f"{E}: план проходит проверку и слияние записей", pg.evaluate("validate(structuredClone(state)).plan[today()]")==10 and pg.evaluate("merge3({},state,{...structuredClone(state),plan:{'2026-01-05':6}},true).plan[today()]")==10)
        check(f"{E}: неверный план отбрасывается", pg.evaluate("Object.keys(validate({...structuredClone(state),plan:{'2026-12-01':2,'x':5,'2026-12-02':20}}).plan).length")==0)
        check(f"{E}: план попадает в документы claude.ai", pg.evaluate("joinDocs(splitDocs(state)).plan[today()]")==10)
        pg.evaluate("location.hash='#w3d5/log'"); pg.wait_for_selector('#f-min')
        check(f"{E}: в журнале дня видно план", 'план на сегодня: 10 ч' in pg.locator('#dayForm').inner_text())
        pg.goto('http://127.0.0.1:8765/#rules'); pg.wait_for_selector('.plan-rule')
        rt=pg.locator('#view').inner_text()
        check(f"{E}: правила — план часов обязателен, не меньше 4", 'План часов на день' in rt and 'не меньше 4 часов' in rt and 'Тяжёлый день' not in rt)
        pg.goto('http://127.0.0.1:8765/#map'); pg.wait_for_selector('#rtTree')
        check(f"{E}: на карте у поиска нет ссылки roadmap.sh", pg.locator('.map-tools a[href*="roadmap.sh"]').count()==0)
        check(f"{E}: нет ошибок JS", not errs, errs[:2])
        b.close()
print(f"\\n{sum(res)}/{len(res)}")
