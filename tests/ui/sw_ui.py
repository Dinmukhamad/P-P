"""Offline: after one visit the service worker opens the site and a lesson without network."""
from playwright.sync_api import sync_playwright
res=[]
def check(n,c,x=""):res.append(bool(c));print(("PASS " if c else "FAIL ")+n+(f"  [{x}]" if x else ""))
with sync_playwright() as p:
    b=p.chromium.launch();c=b.new_context(viewport={'width':1280,'height':900});c.add_init_script("window.PBQ_API_URL='';")
    for pat in ("**://*.onrender.com/**","**://fonts.googleapis.com/**","**://fonts.gstatic.com/**"):c.route(pat,lambda r:r.abort())
    pg=c.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('http://127.0.0.1:8765/#today');pg.wait_for_selector('.quest')
    pg.evaluate("navigator.serviceWorker.ready.then(()=>true)");pg.reload();pg.wait_for_selector('.quest')
    check("сервис-воркер управляет страницей",pg.evaluate("!!navigator.serviceWorker.controller"))
    pg.evaluate("location.hash='#w4d1'");pg.wait_for_selector('#view');pg.wait_for_timeout(1500)
    c.set_offline(True)
    pg.reload();pg.wait_for_selector('#view',timeout=20000);pg.wait_for_timeout(1500)
    check("без сети сайт открывается",pg.locator('.hud').count()==1 and 'Курс Stepik' in pg.locator('#view').inner_text(),pg.locator('#view').inner_text()[:80])
    pg.evaluate("location.hash='#today'");pg.wait_for_selector('.quest')
    check("без сети — «Сегодня» и карта",pg.locator('.quest').count()==1 and (pg.evaluate("go('map')") or True) and pg.wait_for_selector('#rtTree') is not None)
    check("нет ошибок JS",not errs,errs[:2]);c.set_offline(False);b.close()
print(f"\n{sum(res)}/{len(res)}")
