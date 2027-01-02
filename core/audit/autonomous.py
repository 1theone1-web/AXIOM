"""Bounded local research cycle. The library contains grammar IDs, never code."""
import json,sqlite3,os,sys,secrets,subprocess,time,fcntl,signal
from functools import lru_cache
from pathlib import Path
from collections import Counter
from autolab import digest,learn,generated,investigate
from synthesis import synthesize,grammar,formula,evaluate,LIMIT
HERE=Path(__file__).resolve().parent
STATE=Path(os.getenv('XDG_STATE_HOME') or Path.home()/'.local/state')/'axiom'
VERSION='research-loop-1'


def regression(old,new):
    return (old=='exact' and new!='exact') or (old!='wrong' and new=='wrong')


def check_fixed():
    baseline=json.loads((HERE/'reference600.json').read_text())
    if len(baseline)!=600:raise ValueError('baseline')
    scores=Counter()
    failures=[]
    cache={}
    for idx,(kind,v) in enumerate(generated(8164,600)):
        key=tuple(v[:12])
        if key not in cache:cache[key]=synthesize(list(key))['prediction']
        p=cache[key]
        verdict='abstain' if p is None else 'exact' if p==v[12:] else 'wrong'
        scores[(kind=='hidden_change',verdict)]+=1
        if regression(baseline[idx],verdict):failures.append(idx)
    return dict(regressions=failures,unique=len(cache),**{
        name:{k:scores[flag,k] for k in ('exact','wrong','abstain')}
        for flag,name in [(True,'hidden_change'),(False,'ordinary')]})


@lru_cache(maxsize=1)
def catalog_index():
    return {formula(t):t for t in grammar()}


def proposals(names,values):
    if type(values)!=list or not 12<=len(values)<=128 or any(type(x)!=int or abs(x)>LIMIT for x in values):
        raise ValueError('12..128 integers required')
    catalog=catalog_index()
    answers={}
    for name in names:
        if name not in catalog:raise ValueError('unknown grammar entry')
        path=values[:2]
        try:
            for i in range(2,len(values)+3):
                y=evaluate(catalog[name],i,path[-1],path[-2])
                if abs(y)>LIMIT or (i<len(values) and y!=values[i]):break
                path.append(y)
        except ArithmeticError:continue
        if len(path)==len(values)+3:answers[name]=path[-3:]
    return answers


def state(db):
    db.execute('CREATE TABLE IF NOT EXISTS cycles (id INTEGER PRIMARY KEY, stamp INTEGER, digest TEXT, payload TEXT)')
    row=db.execute('SELECT digest,payload FROM cycles ORDER BY id DESC LIMIT 1').fetchone()
    if row is None:return {}
    report=json.loads(row[1])
    if digest(report)!=row[0] or report['version']!=VERSION:raise ValueError('state mismatch')
    return report


def decide(old,trial):
    # Re-evaluate older templates on fresh blocks before separate fixed controls.
    updated={}
    for name,validation in trial['gate'].items():
        final=trial['final'].get(name)
        if not final or validation['wrong'] or final['wrong'] or min(validation['correct'],final['correct'])<2:
            continue
        updated[name]=round(0.8*old.get(name,0)+final['correct'],4)
    return dict(sorted(updated.items(),key=lambda item:-item[1])[:32])


def cycle(seed):
    STATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (STATE/'loop.lock').open('a') as lock,sqlite3.connect(STATE/'cycles.sqlite3') as db:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        prev=state(db)
        old=prev.get('library',{})
        fixed=check_fixed()
        if fixed['regressions']:return dict(status='REGRESSION',fixed=fixed)
        trial=learn(seed,120,prior=tuple(old))
        selected=decide(old,trial)
        # Challenge each selected program against the frozen ordinary controls.
        quarantine={}
        for kind,v in generated(8164,600):
            if kind=='hidden_change':continue
            for name,p in proposals(selected,v[:12]).items():
                if p!=v[12:]:
                    quarantine[name]=dict(prefix=v[:12],prediction=p,actual=v[12:])
                    del selected[name]
        from li_mpfr import recompute,S
        backend,intervals=recompute()
        li=investigate(intervals,S,backend)
        report=dict(version=VERSION,status='PASS',seed=seed,fixed=fixed,trial=trial,
                    library=selected,previous=digest(prev),quarantine=quarantine,
                    retired=sorted(set(old)-set(selected)),li=li)
        key=digest(report)
        db.execute('INSERT INTO cycles(stamp,digest,payload) VALUES (?,?,?)',(int(time.time()),key,json.dumps(report)))
        return dict(status='PASS',seed=seed,fixed=fixed,active=len(selected),retired=report['retired'],
                    quarantined=len(quarantine),li_pass=sum(t['all_windows']['status']=='PASS' for t in li['trials']),
                    report=key)


def run(args):
    if type(args)!=dict:raise ValueError('object required')
    if set(args) in ({'values'},{'latest'}):
        with sqlite3.connect((STATE/'cycles.sqlite3').resolve().as_uri()+'?mode=ro',uri=True) as db:
            saved=state(db)
        if not saved:raise ValueError('no completed cycle')
        if 'latest' in args:return saved
        v=args['values']
        extra=proposals(saved['library'],v)
        base=synthesize(v)
        return dict(status='INCONCLUSIVE',baseline=base,unverified_library=extra,
                    disagreement=len({tuple(x) for x in list(extra.values())+[base['prediction']] if x})>1)
    if set(args)-{'seed','seconds'}:raise ValueError('unknown option')
    seed=args.get('seed',secrets.randbits(53))
    limit=args.get('seconds',300)
    if type(seed)!=int or not 0<=seed<2**63 or type(limit)!=int or not 1<=limit<=900:
        raise ValueError('invalid budget or seed')
    try:
        child=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'worker',str(seed)],
                               start_new_session=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        out,err=child.communicate(timeout=limit)
        if child.returncode:return dict(status='INVALID_RUN',reason=err[-300:])
        return json.loads(out)
    except subprocess.TimeoutExpired:
        try:os.killpg(child.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        child.communicate()
        return dict(status='INCONCLUSIVE',reason='TIMEOUT',seed=seed)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='worker':
        print(json.dumps(cycle(int(sys.argv[2]))))
    else:
        try:
            if len(sys.argv)>2:raise ValueError('expected one JSON object')
            result=run(json.loads(sys.argv[1]) if len(sys.argv)==2 else {})
        except (OSError,sqlite3.Error,ValueError,TypeError) as e:
            result=dict(status='INVALID_RUN',reason=str(e))
        print(json.dumps(result))
        sys.exit(int(result['status'] in ('REGRESSION','INVALID_RUN') or result.get('reason')=='TIMEOUT'))
