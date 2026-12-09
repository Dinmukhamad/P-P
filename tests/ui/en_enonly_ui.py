"""English: режим без русского (неделя с "lang": "en", миры 4–6) — кнопки RU у заданий, перевод по нажатию и
lang = en в запросах к ИИ; у обычных недель кнопок нет. Сервер подменён: материалы — с диска, перевод — заготовка."""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[2]
res, sent = [], []
def check(n, c, x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (f"  [{x}]" if x else ""))
def fake(route):
    req, url = route.request, route.request.url
    path = url.split('https://fake.test', 1)[1].split('?')[0]
    if path.startswith('/api/content/english/'):
        f = ROOT / 'protected' / 'english' / path.rsplit('/', 1)[1]
        return route.fulfill(status=200, content_type='application/json', body=f.read_text(encoding='utf-8'))
    if path.startswith('/api/en/') and req.method == 'POST':
        sent.append((path, json.loads(req.post_data or '{}')))
        if path == '/api/en/translate':
            return route.fulfill(status=200, content_type='application/json', body=json.dumps({'ru': 'Перевод: ' + json.loads(req.post_data)['text'][:30]}))
        return route.fulfill(status=200, content_type='application/json', body=json.dumps({'reply': 'Hi!', 'reply_ru': 'Привет!', 'done': False}))
    body = {'/api/en/state': {'state': None, 'revision': 0}, '/api/prefs': {'prefs': {}}, '/api/en/audio': {'items': [], 'used': 0, 'quota': 1}}.get(path, {})
    return route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
with sync_playwright() as p:
    for eng in (p.chromium, p.webkit):
        E = eng.name
        b = eng.launch(); c = b.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block')
        c.add_init_script("window.PBQ_API_URL='https://fake.test';localStorage.setItem('dinmukhamad_python_roadmap_44_v1_auth',JSON.stringify({login:'tester',token:'t'}));")
        c.route('https://fake.test/**', fake)
        for pat in ("**://*.onrender.com/**", "**://fonts.googleapis.com/**", "**://fonts.gstatic.com/**"): c.route(pat, lambda r: r.abort())
        pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://127.0.0.1:8765/english.html#w1d1'); pg.wait_for_selector('#st-talk .chat')
        check(f"{E}: обычная неделя — кнопок RU нет", pg.locator('.tr-btn').count() == 0)
        pg.evaluate("loaded.w01.lang='en'; render()"); pg.wait_for_selector('.head .tr-btn')
        n = pg.locator('.tr-btn').count()
        check(f"{E}: неделя с lang en — у заданий кнопки RU", n >= 6, str(n))
        pg.locator('.head .tr-btn').click(); pg.wait_for_function("document.querySelector('.head .tr-ru')?.textContent.startsWith('Перевод:')")
        check(f"{E}: RU — перевод под текстом", pg.locator('.head .tr-ru').inner_text().startswith('Перевод:'), pg.locator('.head .tr-ru').inner_text())
        pg.locator('.head .tr-btn').click()
        check(f"{E}: второе нажатие RU прячет перевод", pg.locator('.head .tr-ru').is_hidden())
        before = len(sent); pg.evaluate("ai('talk',{level:'A1',scenario:'x',goal:'y',history:[{who:'me',text:'hi'}]})"); pg.wait_for_timeout(300)
        check(f"{E}: запрос к ИИ из такой недели — с lang en", any(pth == '/api/en/talk' and body.get('lang') == 'en' for pth, body in sent[before:]), str(sent[before:])[:200])
        pg.evaluate("loaded.w01.lang=undefined; ai('talk',{level:'A1',scenario:'x',goal:'y',history:[{who:'me',text:'hi'}]})"); pg.wait_for_timeout(300)
        check(f"{E}: из обычной недели — без lang", sent[-1][0] == '/api/en/talk' and 'lang' not in sent[-1][1], str(sent[-1])[:200])
        check(f"{E}: нет ошибок JS", not errs, '; '.join(errs)[:300])
        b.close()
print(f"\n{sum(res)}/{len(res)}"); sys.exit(0 if all(res) else 1)
