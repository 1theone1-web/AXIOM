"""Finite local research jobs. No executable input or automatic code changes."""
import hashlib
import json
import random
import sqlite3
import sys
from fractions import Fraction as F
from pathlib import Path


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def evidence(block,start,power,order):
    # Scale intervals by exact positive denominators and propagate differences.
    rows=[(F(a,n**power),F(b,n**power)) for n,(a,b) in enumerate(block,start)]
    for _ in range(order):
        rows=[(c-b,d-a) for (a,b),(c,d) in zip(rows,rows[1:])]
    return rows


def test(rows,start,sign):
    for i,(a,b) in enumerate(rows,start):
        if (a if sign==1 else -b)<=0:
            return dict(status='REFUTED' if (b if sign==1 else -a)<=0 else 'INCONCLUSIVE',index=i)
    return dict(status='PASS',windows=len(rows))


def investigate(values,scale,backend):
    if len(values)!=100 or any(a>b for a,b in values):
        raise ValueError('invalid enclosures')
    candidates=[]
    failures=[]
    for order in range(1,7):
        for power in range(4):
            r=evidence(values[:40],1,power,order)
            sign=1 if r[0][0]>0 else -1
            rule=dict(order=order,power=power,sign=sign)
            train=test(r,1,sign)
            if train['status']!='PASS':
                failures.append(dict(rule=rule,phase='train',**train))
                continue
            gate=test(evidence(values[40:70],41,power,order),41,sign)
            if gate['status']=='PASS':
                candidates.append(rule)
            else:
                failures.append(dict(rule=rule,phase='validation',**gate))
    frozen=digest(candidates)
    trials=[]
    for rule in candidates:
        p,k,s=rule['power'],rule['order'],rule['sign']
        final=test(evidence(values[70:],71,p,k),71,s)
        # Check all windows too, including the two partition boundaries.
        rows=evidence(values,1,p,k)
        result=test(rows,1,s)
        if result['status']=='PASS':
            margin=min((a if s==1 else -b) for a,b in rows)/scale
            result['min_lower_margin']=str(margin)
        trials.append(dict(rule=rule,final=final,all_windows=result))
    return dict(status='FINITE_AUDIT',policy='li-difference-v1',split=[40,30,30],
                scope='sign * forward_difference^order(lambda_n/n^power) > 0, n=1..100-order only',
                backend=backend,scale=str(scale),intervals=values,interval_digest=digest(values),
                attempted=24,failures=failures,selection_digest=frozen,trials=trials)


def generated(seed,count):
    rng=random.Random(seed)
    for j in range(count):
        a,b,c=[rng.randint(1,11) for _ in range(3)]
        kind=j%6
        if kind==0:
            v=[a*i*i+b*i+c for i in range(15)]
        elif kind==1:
            v=[a,b]
            while len(v)<15:
                v.append(v[-1]+v[-2])
        elif kind==2:
            v=[a]
            for i in range(1,15):
                v.append(v[-1]*(i+b))
        elif kind==3:
            v=[rng.randrange(-999,1000) for i in range(15)]
        elif kind==4:
            v=[a*i+b for i in range(15)]
            v[-1]+=1
        else:
            v=[(i+a)**6 for i in range(15)]
        yield ('quadratic','additive','product','noise','hidden_change','sixth_power')[kind],v


def benchmark(seed,count):
    from synthesis import synthesize
    if type(seed)!=int or type(count)!=int or not 6<=count<=3000:
        raise ValueError('invalid benchmark parameters')
    rows=[]
    totals={}
    for kind,seq in generated(seed,count):
        result=synthesize(seq[:12])
        row=dict(kind=kind,inputs=seq[:12],actual=seq[12:])
        for name,model in [('v7',result['baseline']),('v8',result)]:
            guess=model['prediction']
            verdict='abstain' if guess is None else 'exact' if guess==seq[12:] else 'wrong'
            row[name]=dict(prediction=guess,verdict=verdict,reason=model['reason'])
            stats=totals.setdefault(name,dict(abstain=0,exact=0,wrong=0))
            stats[verdict]+=1
        rows.append(row)
    return dict(status='BENCHMARK',seed=seed,count=count,totals=totals,rows=rows,
                scope='Designed synthetic regression. Never use as blind accuracy.')


def job(args):
    if args['task']=='li':
        from li_mpfr import recompute,S
        version,values=recompute()
        return investigate(values,S,version)
    if args['task']=='bench':
        return benchmark(args['seed'],args['count'])
    raise ValueError('unknown task')


def expanded(rows,trial):
    """Direct binomial sum over a second set of interval endpoints."""
    from math import comb
    rule=trial['rule']
    d,p,s=rule['order'],rule['power'],rule['sign']
    for i in range(100-d):
        a=b=F(0)
        for j in range(d+1):
            lo,hi=rows[i+j]
            weight=F(s*(-1)**(d-j)*comb(d,j),(i+j+1)**p)
            x,y=lo*weight,hi*weight
            a+=min(x,y)
            b+=max(x,y)
        if a<=0:
            return dict(status='REFUTED' if b<=0 else 'INCONCLUSIVE',index=i+1,
                        signed_lower=str(a),signed_upper=str(b))
    return dict(status='PASS',windows=100-d)


def crosscheck(result,run):
    from li_mpfr import compare
    if not isinstance(run,str) or len(run)!=64 or any(x not in '0123456789abcdef' for x in run):
        raise ValueError('run')
    raw=(Path(__file__).parent/'runs'/run/'report.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=run:
        raise ValueError('digest')
    data=json.loads(raw)['rows']
    if any(x['status']!='CONTAINED' for x in compare(data,result['intervals'])):
        raise ValueError('interval containment')
    rows=[(F(x['lower']),F(x['upper'])) for x in data]
    for t in result['trials']:
        t['expanded']=expanded(rows,t)
    result['arb_run']=run
    result['second_intervals']=[[str(x),str(y)] for x,y in rows]
    result['agreement']=all(all(t['expanded'].get(k)==v for k,v in t['all_windows'].items()
                                 if k in ('index','status','windows')) for t in result['trials'])
    if not result['agreement']:
        result['status']='INCONCLUSIVE'


def learn(seed,count,prior=()):
    # Mine exact V8 expression trees, never parse stored text as Python.
    from synthesis import synthesize,grammar,formula,evaluate,LIMIT
    catalog={formula(t):t for t in grammar()}
    rng=random.Random(seed)
    mined={}
    seen=set()
    def generate():
        v=[rng.randrange(1,201),rng.randrange(1,201)]
        a,b=rng.randrange(1,5),rng.randrange(1,5)
        family=rng.randrange(5)
        for i in range(2,15):
            x,y=v[-1],v[-2]
            v.append((x*i,x*i+y,x+y*i,x*(i+a),a*i+b)[family])
        return v
    def sample():
        for _ in range(1000):
            v=generate()
            prefix=tuple(v[:12])
            if prefix not in seen:
                seen.add(prefix)
                return v
        raise ValueError("sample space exhausted")
    for _ in range(count):
        v=sample()
        report=synthesize(v[:12])
        rule=report.get('plan',{}).get('base',{}).get('rule',[])
        if rule and rule[0]=='expression' and report['prediction']==v[12:]:
            mined.setdefault(rule[1],set()).add(tuple(v[:2]))
    def score(t,block):
        correct=wrong=0
        for seq in block:
            path=seq[:2]
            try:
                for i in range(2,15):
                    y=evaluate(t,i,path[-1],path[-2])
                    if abs(y)>LIMIT or (i<12 and seq[i]!=y):break
                    path.append(y)
            except ArithmeticError:
                continue
            if len(path)==15:
                if path==seq:correct+=1
                else:wrong+=1
        return dict(correct=correct,wrong=wrong,abstain=len(block)-correct-wrong)
    validation=[sample() for _ in range(count)]
    gate={k:score(catalog[k],validation) for k in mined if len(mined[k])>=2}
    for name in prior:
        if name in catalog:gate[name]=score(catalog[name],validation)
    accepted=sorted(k for k,s in gate.items() if s['correct']>=2 and not s['wrong'])
    commitment=digest(accepted)
    final=[sample() for _ in range(count)]
    return dict(status='LIBRARY_TRIAL',seed=seed,per_split=count,gate=gate,
                frozen=commitment,library=accepted,final={k:score(catalog[k],final) for k in accepted},
                scope='Synthetic same-family transfer only. Per-rule scores overlap. No production promotion.')


def library_probe(args):
    import os
    from synthesis import grammar,formula,evaluate,LIMIT
    key=args['id']
    if not isinstance(key,str) or len(key)!=64 or any(c not in '0123456789abcdef' for c in key):
        raise ValueError('report id')
    folder=Path(os.getenv('XDG_STATE_HOME') or Path.home()/'.local/state')/'axiom'
    with sqlite3.connect((folder/'research.sqlite3').resolve().as_uri()+'?mode=ro',uri=True) as db:
        row=db.execute('SELECT data FROM reports WHERE id=?',(key,)).fetchone()
    if not row or digest(json.loads(row[0]))!=key:
        raise ValueError('missing or changed report')
    report=json.loads(row[0])
    if 'values' not in args:
        return report
    v=args['values']
    if (report['status']!='LIBRARY_TRIAL' or type(v)!=list or not 12<=len(v)<=128 or
            any(type(x)!=int or abs(x)>LIMIT for x in v)):
        raise ValueError('library and 12..128 integers required')
    catalog={formula(t):t for t in grammar()}
    proposals={}
    for name in report['library']:
        t=catalog[name]
        path=v[:2]
        try:
            for i in range(2,len(v)+3):
                y=evaluate(t,i,path[-1],path[-2])
                if abs(y)>LIMIT or (i<len(v) and y!=v[i]):break
                path.append(y)
        except ArithmeticError:
            continue
        if len(path)==len(v)+3:proposals[name]=path[-3:]
    return dict(status='INCONCLUSIVE',reason='UNVERIFIED_PROPOSALS' if proposals else 'NO_FIT',
                proposals=proposals,library_id=key)

def execute(args):
    import time,subprocess as sp,os,signal
    if isinstance(args,dict) and set(args) in ({'id'},{'id','values'}):
        return library_probe(args)
    if not isinstance(args,dict) or args.get('task') not in ('bench','li','learn'):
        raise ValueError('task')
    timeout=args.get('seconds',120)
    if type(timeout)!=int or not 1<=timeout<=600:
        raise ValueError('seconds')
    task=args['task']
    options=dict(task=task,seconds=timeout)
    if task!='li':
        count=args.get('count',60)
        seed=args.get('seed',random.SystemRandom().getrandbits(53))
        if type(count)!=int or not 6<=count<=3000 or type(seed)!=int or abs(seed)>=2**63:
            raise ValueError('count/seed')
        options.update(count=count,seed=seed)
    elif 'arb_run' in args:
        options['arb_run']=args['arb_run']
    if set(args)-set(options):raise ValueError('unknown option')
    start=time.monotonic()
    child=sp.Popen([sys.executable,str(Path(__file__).resolve()),'worker',json.dumps(options)],
                   stdout=sp.PIPE,stderr=sp.PIPE,start_new_session=True)
    try:
        raw,err=child.communicate(timeout=timeout)
        if child.returncode:
            return dict(status='INVALID_RUN',reason=err.decode(errors='replace').splitlines()[-1][:180] if err else 'worker',replay=options)
    except sp.TimeoutExpired:
        try:os.killpg(child.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        child.communicate()
        return dict(status='INCONCLUSIVE',reason='TIMEOUT',replay=options)
    result=json.loads(raw)
    result['replay']=options
    key=digest(result)
    folder=Path(os.getenv('XDG_STATE_HOME') or Path.home()/'.local/state')/'axiom'
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    with sqlite3.connect(folder/'research.sqlite3') as db:
        db.execute('CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, data TEXT)')
        db.execute('INSERT OR IGNORE INTO reports VALUES (?,?)',(key,json.dumps(result)))
    return dict(result,report_digest=key,elapsed=round(time.monotonic()-start,3))


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='worker':
        args=json.loads(sys.argv[2])
        r=learn(args['seed'],args['count']) if args['task']=='learn' else job(args)
        if 'arb_run' in args:crosscheck(r,args['arb_run'])
        print(json.dumps(r))
    else:
        try:
            if len(sys.argv)!=2:raise ValueError('expected one JSON argument')
            result=execute(json.loads(sys.argv[1]))
        except (ValueError,TypeError,OSError,sqlite3.Error) as exc:
            result=dict(status='INVALID_RUN',reason=str(exc)[:180])
        print(json.dumps(result))
        sys.exit(1 if result['status'] in ('INVALID_RUN','INCONCLUSIVE') else 0)
