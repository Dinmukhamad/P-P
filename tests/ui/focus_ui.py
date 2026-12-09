"""Focus blocks: 25 minutes of study and 5 of rest; leaving the site for over a minute breaks the block (fake clock)."""
from common import *

LEAVE = "window.dispatchEvent(new Event('blur'))"
BACK = "window.dispatchEvent(new Event('focus'))"
run = lambda pg: pg.evaluate("(()=>{const b=focusRun();return b&&{f:Math.round(b.f),a:b.a,n:b.n,r:b.r}})()")
last = lambda pg: pg.evaluate("(()=>{const l=focusDay(today());return l.length?{r:l[l.length-1].r,a:l[l.length-1].a,n:l[l.length-1].n,f:Math.round(l[l.length-1].f)}:null})()")

with sync_playwright() as p:
    for eng in (p.webkit, p.chromium):
        E = eng.name; api = FakeAPI(); b = eng.launch()
        c, pg, errs = page(b, api, 'me')
        pg.clock.install()
        pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest')
        pg.evaluate("state.plan[today()]=5;persist();render()"); pg.wait_for_selector('[data-focus="start"]')
        check(f"{E}: на «Сегодня» — «Фокус-блок · 25 мин»", 'Фокус-блок · 25 мин' in pg.locator('[data-focus="start"]').inner_text())
        pg.locator('[data-focus="start"]').dispatch_event('click'); pg.wait_for_selector('.hud .focus-pill.run')
        check(f"{E}: блок идёт, таймер в шапке 25:00", pg.locator('.hud .focus-pill').inner_text().strip() == '25:00' and run(pg)['r'] == 'run')
        pg.clock.fast_forward('10:00'); pg.wait_for_timeout(1300)
        check(f"{E}: через 10 минут осталось 15:00", pg.locator('.hud .focus-pill').inner_text().strip() in ('15:00', '14:59'), pg.locator('.hud .focus-pill').inner_text())
        # a short absence only moves the end
        pg.evaluate(LEAVE); pg.clock.fast_forward('00:40'); pg.evaluate(BACK); pg.wait_for_timeout(1300)
        r = run(pg)
        check(f"{E}: уход на 40 с — блок продлён, не сорван", r and r['r'] == 'run' and r['a'] == 40 and r['n'] == 1 and 'продлён' in pg.locator('#toasts').inner_text(), r)
        check(f"{E}: время вне сайта не идёт в учёбу", pg.locator('.hud .focus-pill').inner_text().strip() in ('15:00', '14:59', '14:58'), pg.locator('.hud .focus-pill').inner_text())
        # Stepik opened from the site: the time there is study
        pg.evaluate("(()=>{document.body.insertAdjacentHTML('beforeend','<a id=\"tl\" href=\"https://stepik.org/lesson/1\" target=\"_blank\">x</a>');const a=document.getElementById('tl');a.addEventListener('click',e=>e.preventDefault());a.click();a.remove()})()")
        pg.evaluate(LEAVE); pg.clock.fast_forward('05:00'); pg.evaluate(BACK); pg.wait_for_timeout(1300)
        r = run(pg)
        check(f"{E}: 5 минут на Stepik по ссылке сайта — учёба, блок цел", r and r['r'] == 'run' and r['n'] == 1 and r['f'] >= 15 * 60 - 3, r)
        # a long absence breaks the block
        pg.evaluate(LEAVE); pg.clock.fast_forward('01:30'); pg.evaluate(BACK); pg.wait_for_timeout(800)
        l = last(pg)
        check(f"{E}: уход на 1,5 минуты — блок сорван и не засчитан", l['r'] == 'broken' and l['a'] >= 130 and 'сорван' in pg.locator('#toasts').inner_text() and pg.evaluate("focusMins(today())") == 0, l)
        check(f"{E}: на «Сегодня» — «сорвано 1»", 'сорвано 1' in pg.locator('.focus-row').inner_text())
        # a whole block
        pg.locator('[data-focus="start"]').dispatch_event('click'); pg.wait_for_selector('.hud .focus-pill.run')
        pg.clock.fast_forward('25:01'); pg.wait_for_timeout(1500)
        check(f"{E}: 25 минут — блок засчитан, отдых 5 минут", last(pg)['r'] == 'done' and pg.locator('.hud .focus-pill.rest').count() == 1 and 'засчитан' in pg.locator('#toasts').inner_text())
        check(f"{E}: в плане дня — «фокус 25 мин»", 'фокус 25 мин' in pg.locator('.plan-line').inner_text(), pg.locator('.plan-line').inner_text())
        pg.clock.fast_forward('05:01'); pg.wait_for_timeout(1500)
        check(f"{E}: отдых окончен — сообщение, таймер ушёл", 'Отдых окончен' in pg.locator('#toasts').inner_text() and pg.locator('.hud .focus-pill').count() == 0)
        pg.wait_for_function("ui.srv.rev>0&&!ui.srv.dirty", timeout=20000)
        t = pg.evaluate("today()"); saved = api.states['me']['state']['notes'].get('focus', {}).get(t, [])
        check(f"{E}: блоки — в записях базы", [x['r'] for x in saved] == ['broken', 'done'], [x['r'] for x in saved])
        # the streak calendar and the rules
        pg.evaluate(f"STK.sel='{t}';openStreak()"); pg.wait_for_selector('#streakDialog[open]')
        check(f"{E}: в календаре серии — фокус-блоки дня", 'фокус-блоков 1 (25 мин), сорвано 1' in pg.locator('#streakDialog').inner_text())
        pg.evaluate("closeDlg('streakDialog');go('rules')"); pg.wait_for_selector('#view')
        check(f"{E}: в правилах описаны фокус-блоки", 'Фокус-блоки' in pg.locator('#view').inner_text())
        # a reload continues the block; two minutes with the page closed break it
        pg.evaluate("go('today')"); pg.wait_for_selector('[data-focus="start"]'); pg.locator('[data-focus="start"]').dispatch_event('click')
        pg.clock.fast_forward('00:30'); pg.reload(); pg.wait_for_selector('.quest'); pg.wait_for_selector('.hud .focus-pill.run', timeout=8000)
        check(f"{E}: после перезагрузки блок продолжается", run(pg) and run(pg)['r'] == 'run' and pg.locator('.hud .focus-pill.run').count() == 1)
        pg.evaluate(LEAVE); pg.clock.fast_forward('02:00'); pg.reload(); pg.wait_for_selector('.quest'); pg.wait_for_timeout(800)
        check(f"{E}: вкладка закрыта на 2 минуты — блок сорван", last(pg)['r'] == 'broken' and pg.locator('.hud .focus-pill').count() == 0)
        check(f"{E}: нет ошибок JS", not errs, errs[:2]); c.close(); b.close()
print(f"\n{sum(res)}/{len(res)}")
