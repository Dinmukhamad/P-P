"""Unexpected errors: a screen that fails shows a way out; an uncaught error gets one notice; network failures stay quiet."""
from playwright.sync_api import sync_playwright
res=[]
def check(n,c,x=""):res.append(bool(c));print(("PASS " if c else "FAIL ")+n+(f"  [{x}]" if x else ""))
with sync_playwright() as p:
    for eng in (p.chromium,p.webkit):
        E=eng.name;b=eng.launch();c=b.new_context(service_workers='block');c.add_init_script("window.PBQ_API_URL='';")
        pg=c.new_page();pg.goto('http://127.0.0.1:8765/#today');pg.wait_for_selector('.quest')
        pg.evaluate("VIEW_FN.log=()=>{throw Error('boom in log')};go('log')");pg.wait_for_selector('#view h2')
        t=pg.locator('#view').inner_text()
        check(f"{E}: экран с ошибкой — понятное сообщение и выход",'Этот экран не открылся' in t and 'boom in log' in t and pg.locator('#view [data-view="today"]').count()==1,t[:120])
        pg.locator('#view [data-view="today"]').dispatch_event('click');pg.wait_for_selector('.quest')
        check(f"{E}: «На «Сегодня»» работает",pg.locator('.quest').count()==1)
        pg.evaluate("setTimeout(()=>{throw Error('kaboom')},0)");pg.wait_for_timeout(400)
        check(f"{E}: непойманная ошибка — одно уведомление",'kaboom' in pg.locator('#toasts').inner_text())
        pg.evaluate("document.querySelector('#toasts').innerHTML='';oopsAt=0;(()=>{Promise.reject(new TypeError('Failed to fetch'))})()");pg.wait_for_timeout(400)
        check(f"{E}: сбой сети без интернета — без уведомления",'Что-то пошло не так' not in pg.locator('#toasts').inner_text())
        pg.evaluate("oopsAt=0;(()=>{Promise.reject(new Error('first'))})();setTimeout(()=>Promise.reject(new Error('second')),50)");pg.wait_for_timeout(500)
        tt=pg.locator('#toasts').inner_text()
        check(f"{E}: не чаще раза в минуту",'first' in tt and 'second' not in tt,tt[:120]);b.close()
print(f"\n{sum(res)}/{len(res)}")
