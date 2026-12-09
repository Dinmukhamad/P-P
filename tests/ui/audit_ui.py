"""Audit of the whole Python site in server mode: JS errors, console errors, failed requests, overflow, broken images,
«undefined/NaN/[object Object]/Invalid Date/null» in visible text. Chromium walks every step; WebKit and phones the first step."""
import re, time
from common import *
from common import SEED
EXTRA = """()=>{const t=today();
  state.notes.focus[t]=[{s:Date.now()-3600e3,m:25,f:1500,a:20,n:1,r:'done',t:Date.now()-2100e3},{s:Date.now()-1800e3,m:25,f:300,a:130,n:2,r:'broken',t:Date.now()-1400e3}];
  state.notes.st['9-2:t1']={ok:false,n:2,h:2,code:'print(1)',ah:['Какой индекс?','Нужен срез `s[:n]`.']};
  state.notes.ai['w4d1t01']={v:'частично',f:'Отзыв',s:'Шаг',d:t,a:'x'};
  persist();render()}"""
SCAN = r"""(()=>{const out={ov:document.documentElement.scrollWidth>innerWidth+1,wide:[],bad:[],img:0};
  if(out.ov){for(const el of document.querySelectorAll('body *')){const r=el.getBoundingClientRect();
    if(r.right>innerWidth+1&&r.width>0&&!el.closest('pre,.code-ed,.table-wrap,.ls-html table,.rt,.mt-scroll')&&getComputedStyle(el).position!=='fixed'){out.wide.push(el.tagName.toLowerCase()+'.'+[...el.classList].slice(0,3).join('.')+' '+Math.round(r.right));if(out.wide.length>4)break}}}
  const vis=[...document.querySelectorAll('#view,.hud,dialog[open],.dock')].map(e=>{const c=e.cloneNode(true);c.querySelectorAll('pre,code,textarea,.codeblock,.ls-html').forEach(x=>x.remove());return c.innerText}).join('\n');
  for(const m of vis.matchAll(/undefined|NaN|\[object Object\]|Invalid Date/g))out.bad.push(vis.slice(Math.max(0,m.index-50),m.index+30).replace(/\s+/g,' '));
  for(const i of document.querySelectorAll('img'))if(i.complete&&i.naturalWidth===0&&i.getAttribute('src'))out.img++;
  return out})()"""
# outside the site or not in the fake API (the AI and the English course); a failed request is reported by its address below
IGNORE = re.compile(r'fonts\.googleapis|fonts\.gstatic|jsdelivr|ucarecdn|stepik\.org|onrender\.com|/api/ai/|/api/en/|favicon|ERR_ABORTED|net::ERR_FAILED|Failed to load resource')
issues = {}
def note(kind, where, what):
    k = (kind, what[:160]); issues.setdefault(k, []).append(where)

def run(eng, w, h, scheme, full):
    tag = f"{eng.name}/{w}/{scheme}"
    api = FakeAPI(); api.prefs['me'] = {'theme': scheme}
    b = eng.launch(); c, pg, errs = page(b, api, 'me'); c.set_default_timeout(30000)
    pg.set_viewport_size({'width': w, 'height': h})
    here = {'where': 'boot'}
    pg.on('console', lambda m: (m.type == 'error' and not IGNORE.search(m.text)) and note('console', f"{tag} {here['where']}", m.text))
    pg.on('pageerror', lambda e: note('JS', f"{tag} {here['where']}", str(e)))
    pg.on('response', lambda r: (r.status >= 400 and not IGNORE.search(r.url)) and note('HTTP %d' % r.status, f"{tag} {here['where']}", r.url))
    pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest'); pg.wait_for_function('!!RL.index', timeout=30000)
    pg.evaluate(SEED); pg.evaluate(EXTRA); pg.wait_for_timeout(500)
    cnt = {'n': 0, 't': time.time()}
    def visit(where, js, sel='#view', settle=250):
        here['where'] = where; cnt['n'] += 1
        if cnt['n'] % 200 == 0: print(f"  {tag}: {cnt['n']} экранов, {time.time() - cnt['t']:.0f} с, сейчас {where}, находок {len(issues)}", flush=True)
        try:
            pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
            pg.evaluate(js); pg.wait_for_selector(sel, timeout=5000); pg.wait_for_timeout(settle)
            r = pg.evaluate(SCAN)
        except Exception as e:
            note('stuck', f"{tag} {where}", str(e).split('\n')[0]); return
        if r['ov']: note('overflow', f"{tag} {where}", ', '.join(r['wide']) or 'страница шире экрана')
        for x in r['bad']: note('text', f"{tag} {where}", x)
        if r['img']: note('img', f"{tag} {where}", f"{r['img']} битых картинок")
    for v in ('courses', 'today', 'map', 'log', 'projects', 'rules', 'library', 'review'):
        visit(v, f"location.hash='#{v}'", '#view', 600)
    visit('map:list', "go('map');setPref('map','list');render()", '#view', 400); pg.evaluate("setPref('map','map')")
    visit('account', "openAccount();document.querySelector('#pwDetails').open=true", '#accountDialog[open]')
    visit('streak', "STK.sel=today();openStreak()", '#streakDialog[open]')
    for n in range(1, 45):
        visit(f'week{n}', f"go('map');openWeek({n})", '#weekDialog[open]', 120)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    for n in range(1, 45):
        for d in range(1, 6):
            visit(f'w{n}d{d}', f"location.hash='#w{n}d{d}'", '#view', 300 if d == 1 else 150)
            if full:
                keys = pg.evaluate(f"STEPS({n},{d - 1}).map(s=>s[0])")
                if len(keys) > 1:
                    for k in keys[1:]:
                        visit(f'w{n}d{d}/{k}', f"location.hash='#w{n}d{d}/{k}'", '#view', 60)
    ids = pg.evaluate("Object.values(RL.index.sections).flatMap(s=>s.lessons.filter(l=>l.ready).map(l=>l.ready))")
    for lid in ids:
        visit(f'u{lid}', f"location.hash='#u{lid}'", '.ls-lesson', 200)
        if full:
            n = pg.evaluate(f"RL.lessons['{lid}']?.steps.length||0")
            for k in range(2, n + 1):
                visit(f'u{lid}/{k}', f"location.hash='#u{lid}/{k}'", '#view', 40)
    c.close(); b.close()
    return tag

t0 = time.time()
with sync_playwright() as p:
    for eng, w, h, scheme, full in ((p.chromium, 1280, 900, 'light', True), (p.chromium, 390, 844, 'dark', False),
                                    (p.webkit, 1280, 900, 'dark', False), (p.webkit, 390, 844, 'light', False)):
        print('run', run(eng, w, h, scheme, full), f"{time.time() - t0:.0f}s", flush=True)
print(f"\n== {len(issues)} distinct issues")
check('полный обход: нет ошибок JS, упавших запросов, вылезания за экран и мусора в тексте', not issues, f'{len(issues)} находок')
for (kind, what), wheres in sorted(issues.items(), key=lambda kv: (kv[0][0], -len(kv[1]))):
    print(f"[{kind}] x{len(wheres)} {what}\n      e.g. {', '.join(sorted(set(wheres))[:4])}")
