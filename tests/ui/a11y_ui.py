"""Accessibility basics on the main screens and dialogs: nameless buttons/links, unlabeled fields, images without alt, duplicate ids."""
from common import *
from common import SEED
JS=r"""(()=>{const out=[];const name=el=>(el.getAttribute('aria-label')||el.getAttribute('title')||el.innerText||el.getAttribute('alt')||'').trim()||[...el.querySelectorAll('img[alt],svg[aria-label]')].map(x=>x.getAttribute('alt')||x.getAttribute('aria-label')).join('');
  const vis=el=>{const r=el.getBoundingClientRect();return r.width>0&&r.height>0};
  for(const el of document.querySelectorAll('button,a[href],[role=button]'))if(vis(el)&&!el.closest('details:not([open])')&&!name(el))out.push('без названия: '+el.outerHTML.slice(0,90));
  for(const el of document.querySelectorAll('input:not([type=hidden]),select,textarea'))if(vis(el)){const id=el.id,lab=(id&&document.querySelector(`label[for="${id}"]`))||el.closest('label');if(!lab&&!el.getAttribute('aria-label')&&!el.getAttribute('aria-labelledby')&&!el.getAttribute('title'))out.push('поле без подписи: '+el.outerHTML.slice(0,90))}
  for(const el of document.querySelectorAll('img'))if(!el.hasAttribute('alt'))out.push('картинка без alt: '+el.outerHTML.slice(0,80));
  const ids={};for(const el of document.querySelectorAll('[id]'))ids[el.id]=(ids[el.id]||0)+1;for(const[k,v]of Object.entries(ids))if(v>1)out.push('повтор id: '+k+' ×'+v);
  return out})()"""
found={}
with sync_playwright() as p:
    b=p.chromium.launch();api=FakeAPI();c,pg,errs=page(b,api,'me')
    pg.goto('http://127.0.0.1:8765/#today');pg.wait_for_selector('.quest');pg.wait_for_function('!!RL.index',timeout=30000);pg.evaluate(SEED);pg.evaluate("state.plan[today()]=5;persist();render()")
    for where,js,sel in [('courses',"location.hash='#courses'",'.course-card'),('today',"go('today')",'.quest'),('map',"go('map')",'#rtTree'),('log',"go('log')",'#view'),('projects',"go('projects')",'.pl-stage'),('rules',"go('rules')",'#view'),('library',"go('library')",'#view'),
        ('review',"go('review')",'#view'),('day w4d1',"location.hash='#w4d1'",'#view'),('day w7d1',"location.hash='#w7d1'",'.lesson-strip'),('w7d1 task',"location.hash='#w7d1/t01'",'#view'),('lesson u9-2',"location.hash='#u9-2/7'",'#ls-code'),
        ('week dialog',"go('map');openWeek(4)",'#weekDialog[open]'),('streak',"closeDlg('weekDialog');openStreak()",'#streakDialog[open]'),('account',"closeDlg('streakDialog');openAccount();document.querySelector('#pwDetails').open=true",'#accountDialog[open]')]:
        pg.evaluate(js);pg.wait_for_selector(sel,timeout=30000);pg.wait_for_timeout(500)
        for x in pg.evaluate(JS):found.setdefault(x,[]).append(where)
    b.close()
for k,v in sorted(found.items(),key=lambda kv:-len(kv[1]))[:40]:print(f'  x{len(v)} {k}  [{", ".join(sorted(set(v))[:4])}]')
check('нет кнопок и полей без названий, картинок без alt и повторяющихся id', not found, f'{len(found)} находок')
print(f"\n{sum(res)}/{len(res)}")
