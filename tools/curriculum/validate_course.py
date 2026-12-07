"""Content contract and executable reference audit (no remote services)."""
import contextlib, copy, io, json, signal, sys, time, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).parent))
from comparison import same
def norm(value): return '\n'.join(line.strip() for line in str(value).replace('\r','').split('\n')).strip()
def decode(x,dirs):
    # Test arguments keep Python types across JSON; {"$fn"} is a function (a correct or a broken version),
    # {"$dir"} a fresh temporary folder with files.
    if isinstance(x,list): return [decode(v,dirs) for v in x]
    if isinstance(x,dict):
        if '$fn' in x:
            ns={'__name__':'impl'}; exec(compile(x['$fn'],'impl.py','exec'),ns); return ns[x['$name']]
        if '$dict' in x: return {decode(k,dirs):decode(v,dirs) for k,v in x['$dict']}
        if '$tuple' in x: return tuple(decode(v,dirs) for v in x['$tuple'])
        if '$set' in x: return set(decode(v,dirs) for v in x['$set'])
        if '$dir' in x:
            import os,tempfile
            root=tempfile.mkdtemp()
            for rel,content in x['$dir'].items():
                path=os.path.join(root,*rel.split('/')); os.makedirs(os.path.dirname(path),exist_ok=True)
                with open(path,'wb') as fh: fh.write(bytes(content['$bytes']) if isinstance(content,dict) else content.encode('utf-8'))
            dirs.append(root); return root
        return {k:decode(v,dirs) for k,v in x.items()}
    return x
def snapshot(root):
    import os
    files={}
    for base,_,names in os.walk(root):
        for name in names:
            path=os.path.join(base,name); rel=os.path.relpath(path,root).replace(os.sep,'/')
            data=open(path,'rb').read()
            try: files[rel]=data.decode('utf-8')
            except UnicodeDecodeError: files[rel]={'$bytes':list(data)}
    return dict(sorted(files.items()))
def plainv(x):
    if isinstance(x,(set,frozenset)): return {'$set':sorted((plainv(v) for v in x),key=repr)}
    if isinstance(x,(list,tuple)): return [plainv(v) for v in x]
    if isinstance(x,dict): return {str(k):plainv(v) for k,v in x.items()}
    return x
def execute(code,stdin='',fn=None,args=None,raises=None,files=False):
    feed=io.StringIO(stdin); output=io.StringIO()
    def read(prompt=''):
        value=feed.readline()
        if value=='': raise EOFError('input() exceeded the supplied input')
        return value[:-1] if value.endswith('\n') else value
    namespace={'__name__':'__main__','input':read}
    error=None; value=None
    signal.setitimer(signal.ITIMER_REAL,2)
    try:
        with contextlib.redirect_stdout(output):
            exec(compile(code,'solution.py','exec'),namespace)
            if fn:
                dirs=[]
                try:
                    try:
                        value=namespace[fn](*decode(copy.deepcopy(args),dirs))
                        if raises: error=f'expected {raises}, got a value'
                    except Exception as exc:
                        if not (raises and any(c.__name__==raises for c in type(exc).__mro__)): raise
                        value=None
                    if files: value=[value,snapshot(dirs[0]) if dirs else {}]
                    value=plainv(value)
                finally:
                    import shutil
                    for d in dirs: shutil.rmtree(d,ignore_errors=True)
    except SystemExit: pass
    except BaseException as exc: error=f'{type(exc).__name__}: {exc}'
    finally: signal.setitimer(signal.ITIMER_REAL,0)
    return (value if fn else output.getvalue()),error
def timeout(*_): raise TimeoutError('reference exceeded 2 seconds')
signal.signal(signal.SIGALRM,timeout)
def equivalent(task,actual,expected):
    if task['kind']=='fn': return same(actual,expected)
    if norm(actual)==norm(expected): return True
    if not task.get('num'): return False
    aa=norm(actual).splitlines(); bb=norm(expected).splitlines()
    if len(aa)!=len(bb): return False
    for a,b in zip(aa,bb):
        if len(a.split())!=len(b.split()): return False
        for x,y in zip(a.split(),b.split()):
            if x==y: continue
            try:
                if abs(float(x)-float(y))>1e-6*max(1,abs(float(y))): return False
            except ValueError: return False
    return True
def sql_probe(con,sql):
    import sqlite3
    try: cur=con.execute(sql)
    except sqlite3.Error: return 'ошибка'
    if cur.description:
        row=cur.fetchone(); return 'NULL' if row is None or row[0] is None else str(row[0])
    return 'ok'
def sql_run(db,code,check,probes=None,tolerate=False):
    import sqlite3
    con=sqlite3.connect(':memory:')
    try:
        con.executescript(db)
        if probes:
            con.execute('PRAGMA foreign_keys = ON'); con.executescript(code)
            return dict(cols=['проверка','результат'],rows=[[label,sql_probe(con,q)] for label,q in probes]),None
        if check:
            try: con.executescript(code)
            except sqlite3.Error:
                if not tolerate: raise
                if con.in_transaction: con.rollback()
            cur=con.execute(check)
        else: cur=con.execute(code)
        return dict(cols=[d[0] for d in cur.description] if cur.description else [],rows=[list(r) for r in cur.fetchall()]),None
    except Exception as exc: return None,f'{type(exc).__name__}: {exc}'
    finally: con.close()
def sql_key(row): return json.dumps([float(v) if isinstance(v,(int,float)) and not isinstance(v,bool) else v for v in row],ensure_ascii=False)
def sql_same(t,got,expected):
    if got is None or len(got['cols'])!=len(expected['cols']): return False
    if t.get('cols') and [c.lower() for c in got['cols']]!=[c.lower() for c in expected['cols']]: return False
    a,b=got['rows'],expected['rows']
    if not t.get('ordered'): a,b=sorted(a,key=sql_key),sorted(b,key=sql_key)
    return same(a,b)
def passes(t,code,test):
    if t['kind']=='sql':
        got,err=sql_run(test['db'],code,t.get('check'),t.get('probes'),t.get('tolerate'))
        return not err and sql_same(t,got,test['out']),got,err
    got,err=execute(code,test.get('in',''),t.get('fn'),test.get('args'),test.get('raises'),test.get('files',False))
    return not err and equivalent(t,got,test['out']),got,err
errors=[]; count=checks=quiz_count=0; started=time.monotonic()
for n in range(1,45):
    path=ROOT/f'protected/content/w{n:02}.json'; w=json.loads(path.read_text())
    assert w['week']==n and len(w['days'])==5
    for d,day in enumerate(w['days'],1):
        key=f'w{n}d{d}'; ids=[t['id'] for t in day['tasks']]
        assert len(ids)==len(set(ids)) and 'p' not in ids
        assert len(day['interview'])>=3
        # weeks 1–6 are the Stepik course: no own notes or quiz, only course lessons, project and interview
        assert (day['quiz']==[] and day['notes']==[]) if n<=6 else 7<=len(day['quiz'])<=8, (key,'quiz')
        assert len(day['resources'])<=2
        # weeks 1–6: practice is the Stepik course in the «Уроки» tab, the day lists those lessons instead of own tasks
        # Pulse Lite starts from scratch at lesson 9.2 (week 4): weeks 1–3 have no project, weeks 4–6 a step on the site
        if n<=6: assert day['tasks']==[] and day.get('stepik') and day['interview'], (key,'expected Stepik lessons and interview')
        if n<=3: assert 'project' not in day, (key,'weeks 1–3 have no Pulse Lite step')
        else: assert day['project'].get('task'), (key,'expected a Pulse Lite step with tests')
        for t in day['tasks']+([day['project']['task']] if day.get('project') else []):
            count+=1; name=key+'t'+t['id']; assert len(t['hints'])==3
            assert t.get('solution') and t['solution'].get('steps')
            if t['kind']=='answer': continue
            if not t['solution'].get('code'): errors.append((name,'missing executable reference')); continue
            if len(t['tests'])<4 and any(x.get('in','').strip() for x in t['tests']): errors.append((name,'too few tests'))
            starter_fails=False
            for i,test in enumerate(t['tests']):
                checks+=1; ok,got,err=passes(t,t['solution']['code'],test)
                if not ok: errors.append((name,i,'expected',test['out'],'got',err or got))
                if not starter_fails: starter_fails=not passes(t,t.get('starter',''),test)[0]
            if not starter_fails: errors.append((name,'starter passes all tests'))
        for q in day['quiz']:
            quiz_count+=1
            if q['t']=='out' and 'input(' not in q['code']:
                got,err=execute(q['code']); actual=err.split(':')[0] if err else got
                if norm(actual) not in [norm(a) for a in q['a']]: errors.append((key,'quiz',actual,q['a']))
        for b in day['notes']:
            if 'code' not in b or b.get('native') or 'input(' in b['code']: continue
            if b.get('out') is None and not b.get('err'): continue
            got,err=execute(b['code'])
            if b.get('err'):
                if not err or err.split(':')[0]!=b['err'].split(':')[0]: errors.append((key,'note error',err,b['err']))
            elif err or norm(got)!=norm(b['out']): errors.append((key,'note output',err or got,b['out']))
    if n>=7:
        for d,day in enumerate(w['days'],1):
            expected=[3,2,1] if d==5 else [5,3,1]
            # optional tasks ("Дополнительно", e.g. the transfer task after H3/H4) have no level and are never an exam
            main=[t for t in day['tasks'] if not t.get('bonus')]
            assert [sum(t['level']==k for t in main) for k in [1,2,3]]==expected
            assert all(t['exam']==(d==5) for t in main)
print(json.dumps(dict(weeks=44,lessons=220,tasks=count,test_cases=checks,quiz_questions=quiz_count,seconds=round(time.monotonic()-started,2),errors=errors),ensure_ascii=False,indent=2))
(ROOT/'work').mkdir(exist_ok=True)
(ROOT/'work/validation.json').write_text(json.dumps(dict(weeks=44,lessons=220,tasks=count,test_cases=checks,quiz_questions=quiz_count,errors=errors),ensure_ascii=False,indent=2))
sys.exit(bool(errors))
