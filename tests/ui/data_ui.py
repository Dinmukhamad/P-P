"""Records: validation is stable, a save → reload and the claude.ai documents keep everything, two devices merge the new notes."""
from playwright.sync_api import sync_playwright
from common import SEED
res = []
def check(n, c, x=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (f"  [{x}]" if x else ""))

RICH = """()=>{const t=today(),y=add(t,-1);
  state.notes.focus[t]=[{s:1,m:25,f:1500,a:20,n:1,r:'done',t:2},{s:3,m:25,f:301.5,a:130,n:2,r:'broken',t:4}];
  state.notes.rv[t]={n:3,res:{'w1d1@2026-12-01+1#0':{ok:true,tries:2},'w1d1@2026-12-01+1#2':{ok:false,v:'частично',f:'отзыв',s:'шаг'},'x#1':{ok:true,given:[1,'b'],self:true}},code:{'x#1':'print(1)'},ans:{'x#2':'ответ'},tries:{'x#1':3}};
  state.notes.st['9-2:t1']={ok:false,n:2,h:2,code:'print(1)',ah:['Какой индекс?','Нужен срез `s[:n]`.']};
  persist()}"""

with sync_playwright() as p:
    for eng in (p.chromium, p.webkit):
        E = eng.name; b = eng.launch(); c = b.new_context(service_workers='block'); c.add_init_script("window.PBQ_API_URL='';")
        for pat in ("**://*.onrender.com/**", "**://fonts.googleapis.com/**", "**://fonts.gstatic.com/**"): c.route(pat, lambda r: r.abort())
        pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://127.0.0.1:8765/#today'); pg.wait_for_selector('.quest'); pg.wait_for_function('!!RL.index', timeout=30000)
        pg.evaluate(SEED); pg.evaluate(RICH)
        check(f"{E}: проверка записей ничего не меняет при повторе", pg.evaluate("(()=>{const a=validate(state),b=validate(JSON.parse(JSON.stringify(a)));return canon(a)===canon(b)})()"))
        check(f"{E}: новые разделы проходят проверку целиком",
              pg.evaluate("(()=>{const v=validate(state),t=today();return v.notes.focus[t].length===2&&v.notes.rv[t].res['x#1'].given[1]==='b'&&v.notes.st['9-2:t1'].ah.length===2&&v.notes.rv[t].tries['x#1']===3})()"))
        before = pg.evaluate("canon(state)"); pg.reload(); pg.wait_for_selector('.quest')
        check(f"{E}: сохранение и перезагрузка — записи те же", pg.evaluate("canon(state)") == before)
        check(f"{E}: документы claude.ai — туда и обратно без потерь", pg.evaluate("canon(validate(joinDocs(splitDocs(state))))===canon(state)"))
        bad = pg.evaluate("""(()=>{const x=JSON.parse(JSON.stringify(state)),t=today();
          x.notes.focus[t].push({r:'hack'},{s:'x',m:999,f:-5,a:'z',n:'q',r:'done',t:null},null);x.notes.focus['не дата']=[{r:'done'}];
          x.notes.rv['2026-13-45']={n:3};x.notes.rv[t].res['y']={ok:'yes',tries:'x',given:{a:1}};x.notes.st['9-2:t1'].ah=[{},'ok',7];
          try{const v=validate(x);return{f:v.notes.focus[t].map(b=>[b.r,b.m,b.f,b.a]),keys:Object.keys(v.notes.focus),rv:Object.keys(v.notes.rv),y:v.notes.rv[t].res['y'],ah:v.notes.st['9-2:t1'].ah}}catch(e){return{err:e.message}}})()""")
        check(f"{E}: битые блоки, повторения и подсказки отбрасываются без падения",
              'err' not in bad and bad['f'][2] == ['stop', 25, 0, 0] and len(bad['f']) == 3 and bad['keys'] == [pg.evaluate('today()')] and len(bad['rv']) == 1 and bad['y'] == {'ok': False} and bad['ah'] == ['', 'ok', ''], bad)
        m = pg.evaluate("""(()=>{const t=today(),base=JSON.parse(JSON.stringify(state)),sig=signature(base);
          const local=JSON.parse(JSON.stringify(base)),remote=JSON.parse(JSON.stringify(base));
          local.notes.focus[t]=[...local.notes.focus[t],{s:5,m:25,f:60,a:0,n:0,r:'run',t:6}];    /* this device: a new block */
          remote.notes.rv[t]={...remote.notes.rv[t],ans:{'x#2':'ответ с телефона'}};             /* the other: an answer of the review */
          delete remote.notes.st['9-2:t1'];                                                          /* the other: the record removed */
          const mg=merge3(sig,local,remote,false);
          return{focus:mg.notes.focus[t].length,ans:mg.notes.rv[t].ans['x#2'],st:mg.notes.st['9-2:t1']===undefined}})()""")
        check(f"{E}: слияние двух устройств — новый блок, ответ повторения и удаление сохраняются", m == {'focus': 3, 'ans': 'ответ с телефона', 'st': True}, m)
        check(f"{E}: время меньше часа — «25 мин», ровно час — «1 ч»", pg.evaluate("[hm(25),hm(60),hm(75),hm(0)]") == ['25 мин', '1 ч', '1 ч 15 мин', '0 мин'])
        check(f"{E}: нет ошибок JS", not errs, errs[:2]); b.close()
print(f"\n{sum(res)}/{len(res)}")
