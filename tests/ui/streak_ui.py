from playwright.sync_api import sync_playwright
res=[]
def check(n,c,x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+(f"  [{x}]" if x else ""))
with sync_playwright() as p:
    for eng in (p.chromium,p.webkit):
        E=eng.name
        for w,h,tag in ((1280,900,'desktop'),(390,850,'phone')):
            b=eng.launch(); c=b.new_context(viewport={'width':w,'height':h},service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
            for pat in ("**://*.onrender.com/**","**://fonts.googleapis.com/**","**://fonts.gstatic.com/**"): c.route(pat,lambda r:r.abort())
            pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
            pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest')
            # today and the two days before: 6, 5, 7 code tasks (a 3-day streak); 4 days ago: 2 tasks
            pg.evaluate("""()=>{const t=today();const put=(d,n,p)=>{for(let k=1;k<=n;k++)state.notes.st[`${p}:t${k}`]={ok:true,n:1,h:0,d}};
              put(t,6,'9-1');put(add(t,-1),5,'9-2');put(add(t,-2),7,'9-3');put(add(t,-4),2,'9-4');state.plan[t]=4;state.notes.tday[t]=130;persist();render()}""")
            check(f"{E} {tag}: огонёк — кнопка", pg.locator('button.streak[data-action="streak"]').count()==1)
            pg.locator('button.streak').dispatch_event('click'); pg.wait_for_selector('#streakDialog[open] .sk-grid')
            cur=pg.evaluate("streaks().cur")
            check(f"{E} {tag}: заголовок — текущая серия", f"{cur} " in pg.locator('#streakTitle').inner_text() and cur>=1, pg.locator('#streakTitle').inner_text())
            cells=pg.evaluate("[...document.querySelectorAll('#streakDialog .sk-day[data-streak-day]')].map(x=>({d:x.dataset.streakDay,c:x.className}))")
            by={x['d']:x['c'] for x in cells}; t=pg.evaluate("today()"); y=pg.evaluate("add(today(),-1)")
            check(f"{E} {tag}: сегодня — огонёк и рамка", 'hit' in by[t] and 'now' in by[t], by.get(t))
            if y in by: check(f"{E} {tag}: соседние дни серии соединены полосой", ('ln' in by[y]) or ('lp' in by[t]) or pg.evaluate(f"(weekday('{t}')+6)%7")==0, by[y])
            d4=pg.evaluate("add(today(),-4)")
            if d4 in by: check(f"{E} {tag}: день с 2 задачами — кольцо прогресса", 'part' in by[d4] and 'hit' not in by[d4], by[d4])
            pg.locator(f'#streakDialog [data-streak-day="{t}"]').dispatch_event('click'); pg.wait_for_selector('#streakDialog .sk-detail')
            det=pg.locator('#streakDialog .sk-detail').inner_text()
            check(f"{E} {tag}: по клику — что решено в этот день", 'решено задач на код: 6' in det and 'Урок 9.1' in det and '6 задач' in det and det.count('Урок 9.1')==1 and 'на сайте 2 ч 10 мин' in det and 'план 4 ч' in det, det[:160].replace('\n',' '))
            check(f"{E} {tag}: следующий месяц недоступен", pg.locator('[data-streak-month="1"]').is_disabled())
            pg.locator('[data-streak-month="-1"]').dispatch_event('click'); pg.wait_for_timeout(200)
            check(f"{E} {tag}: листается на прошлый месяц", pg.evaluate("STK.month")<pg.evaluate("today().slice(0,7)"))
            check(f"{E} {tag}: без горизонтальной прокрутки", not pg.evaluate("document.documentElement.scrollWidth>innerWidth"))
            pg.locator('[data-streak-month="1"]').dispatch_event('click'); pg.wait_for_timeout(200)
            pg.locator('#streakDialog').screenshot(path=f'shots/streak_{E}_{tag}.png')
            check(f"{E} {tag}: нет ошибок JS", not errs, errs[:2])
            b.close()
print(f"{sum(res)}/{len(res)}")
