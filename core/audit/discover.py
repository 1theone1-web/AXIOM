"""Deterministic exact-integer sequence discovery. No generated code."""
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3
import sys
from fractions import Fraction

VERSION = 'sequence-v1'


def candidates(train):
    # Newton forward differences at index zero, then periodic and recursive models.
    row = train
    coeffs = []
    for degree in range(min(5, len(train)-2)):
        coeffs.append(row[0])
        if degree == 0 or row[0]:
            yield ['newton', *coeffs]
        row = [b-a for a,b in zip(row,row[1:])]
    for p in range(2, min(6,len(train)//2)+1):
        yield ['period', *train[:p]]
    if train[1] != train[0]:
        a = Fraction(train[2]-train[1], train[1]-train[0])
        if a.denominator == 1:
            yield ['affine', int(a), train[1]-int(a)*train[0]]
    # Enumerate small integer second-order recurrences by increasing complexity.
    for norm in range(1,7):
        for a in range(-3,4):
            for b in range(-3,4):
                if abs(a)+abs(b)==norm and b:
                    yield ['recurrence', a, b]


def predict(model, seq):
    kind,*c = model
    i = len(seq)
    if kind == 'newton':
        return sum(x*math.comb(i,k) for k,x in enumerate(c))
    if kind == 'period':
        return c[i%len(c)]
    if kind == 'affine':
        return c[0]*seq[-1]+c[1]
    return c[0]*seq[-1]+c[1]*seq[-2]


def challenge(model, seq, start, end):
    for i in range(start,end):
        y = predict(model,seq[:i])
        if y != seq[i]:
            return dict(index=i, predicted=y, actual=seq[i])


def research(values, db, budget=64):
    if (not isinstance(values,list) or not 12<=len(values)<=256 or
        any(type(x)!=int or abs(x)>10**40 for x in values) or
        type(budget)!=int or not 1<=budget<=64):
        raise ValueError('12..256 integers of magnitude <= 10^40 and budget 1..64 required')
    n=len(values)
    k,m=n//2,3*n//4
    key=hashlib.sha256(json.dumps([VERSION,values[:m]]).encode()).hexdigest()
    db.execute('CREATE TABLE IF NOT EXISTS failures (study TEXT, model TEXT, idx INTEGER, PRIMARY KEY(study,model))')
    db.execute('CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, report TEXT)')
    report=dict(policy=VERSION, split=[k,m-k,n-m], budget=budget, attempts=[], reused=0,
                status='INCONCLUSIVE',reason='SEARCH_EXHAUSTED', holdout_used=False,
                replay=dict(values=values,budget=budget),scope='finite exact integer samples only')
    for model in candidates(values[:k]):
        if len(report['attempts'])>=budget:
            report['reason']='BUDGET_EXHAUSTED'
            break
        code=json.dumps(model)
        old=db.execute('SELECT idx FROM failures WHERE study=? AND model=?',(key,code)).fetchone()
        start={'affine':1,'recurrence':2}.get(model[0],0)
        witness=None
        if old and type(old[0])==int and start<=old[0]<m:
            witness=challenge(model,values,old[0],old[0]+1)
            if witness:
                report['reused']+=1
        if not witness:
            witness=challenge(model,values,start,m)
        if witness:
            db.execute('INSERT OR REPLACE INTO failures VALUES (?,?,?)',(key,code,witness['index']))
            stage='train' if witness['index']<k else 'validation'
            report['attempts'].append(dict(model=model,stage=stage,witness=witness))
            continue
        # Freeze the first survivor before opening the final block, even on failure.
        report['holdout_used']=True
        report['model']=model
        witness=challenge(model,values,m,n)
        report['attempts'].append(dict(model=model,stage='holdout',witness=witness))
        if witness:
            report.update(reason='HOLDOUT_REFUTED')
        else:
            report.update(status='CANDIDATE',reason='FINITE_MATCH',next_prediction=predict(model,values))
        break
    row=db.execute('INSERT INTO history(report) VALUES (?)',(json.dumps(report),))
    report['run_id']=row.lastrowid
    return report


def compare(values, db, holdout=None, horizon=12):
    """Commit all forecasts using only the prefix before scoring fresh observations."""
    if holdout is None:
        holdout=[]
    if (type(values)!=list or type(holdout)!=list or not 5<=len(values)<=256
            or type(horizon)!=int or not 1<=horizon<=32 or len(holdout)>horizon
            or any(type(x)!=int or abs(x)>10**40 for x in values+holdout)):
        raise ValueError('expected 5..256 integers and up to horizon fresh terms (1..32)')
    n=len(values)
    pool=list(candidates(values))
    # Include the five-point interpolant as an explicit overfitting challenge.
    if n in (5,6):
        row=values
        coeff=[]
        for _ in range(5):
            coeff.append(row[0])
            row=[b-a for a,b in zip(row,row[1:])]
        if coeff[-1]:
            pool.append(['newton',*coeff])
    groups={}
    rejected=[]
    for model in pool:
        start={'affine':1,'recurrence':2}.get(model[0],0)
        witness=challenge(model,values,start,n)
        if witness:
            rejected.append(dict(model=model,witness=witness))
            continue
        path=values.copy()
        for _ in range(horizon):
            path.append(predict(model,path))
        groups.setdefault(tuple(path[n:]),[]).append(model)
    forecasts=[dict(prediction=list(path),models=models) for path,models in groups.items()]
    digest=hashlib.sha256(json.dumps([values,horizon,forecasts]).encode()).hexdigest()
    split=None
    for offset in range(horizon):
        choices=sorted({path[offset] for path in groups})
        if len(choices)>1:
            split=dict(index=n+offset,choices=choices)
            break
    matches=[]
    for i,group in enumerate(forecasts):
        for j,actual in enumerate(holdout):
            predicted=group['prediction'][j]
            if predicted!=actual:
                group['witness']=dict(index=n+j,predicted=predicted,actual=actual)
                break
        else:
            matches.append(i)
    reason=('NO_FIT' if not forecasts else 'ALL_REFUTED' if not matches else
            'AMBIGUOUS' if len(matches)>1 else 'AWAITING_TEST' if not holdout else 'FINITE_MATCH')
    args=dict(mode='compare',values=values,horizon=horizon,holdout=holdout)
    report=dict(policy='sequence-v2',status='CANDIDATE' if reason=='FINITE_MATCH' else 'INCONCLUSIVE',
                reason=reason,forecast_digest=digest,first_disagreement=split,
                forecasts=forecasts,matching_groups=matches,rejected=rejected,replay=args,
                scope='Finite forecast groups only. A match does not identify a unique law.')
    db.execute('CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, report TEXT)')
    report['run_id']=db.execute('INSERT INTO history(report) VALUES (?)',(json.dumps(report),)).lastrowid
    return report


def measure(source, index):
    # Zero-based indices. These deterministic fixtures do not see any candidate.
    if source == 'circle':
        # Add one region per chord segment. Every four vertices give one crossing.
        return 1 + sum(j for j in range(index+1)) + sum(
            math.comb(j, 3) for j in range(index+1))
    if source == 'subsets':
        return sum(math.comb(index, j) for j in range(index+1))
    if source == 'tilings':
        return sum(math.comb(index-j, j) for j in range(index//2+1))
    if source == 'primes':
        remaining=index+1
        for x in range(2, 1000):
            if all(x % j for j in range(2, math.isqrt(x)+1)):
                remaining-=1
                if not remaining:
                    return x
    raise ValueError('unknown source')


def plan(paths, active, unused):
    # Minimize the largest surviving group, then expected survivors under uniform weights.
    def score(j):
        sizes={}
        for i in active:
            y=paths[i][j]
            sizes[y]=sizes.get(y,0)+1
        return max(sizes.values()),sum(x*x for x in sizes.values()),j
    return min(unused,key=score)


def auto(source, db, prefix=5, horizon=12, budget=3):
    if (source not in ('circle','subsets','tilings','primes') or
        type(prefix)!=int or not 5<=prefix<=32 or
        type(horizon)!=int or not 2<=horizon<=32 or
        type(budget)!=int or not 1<=budget<=horizon):
        raise ValueError('check source, prefix 5..32, horizon 2..32 and budget 1..horizon')
    seed=[measure(source,i) for i in range(prefix)]
    frozen=compare(seed,db,horizon=horizon)
    paths=[g['prediction'] for g in frozen['forecasts']]
    active=list(range(len(paths)))
    unused=set(range(horizon-1))
    steps=[]
    reason='NO_FIT' if not paths else 'BUDGET_EXHAUSTED'
    while active and len(steps)<budget:
        final=len(active)==1 and bool(steps)
        if not final and not unused:
            reason='AMBIGUOUS' if len(active)>1 else 'BUDGET_EXHAUSTED'
            break
        j=horizon-1 if final else plan(paths,active,unused)
        if not final:
            if len(active)>1 and len({paths[i][j] for i in active})==1:
                reason='AMBIGUOUS'
                break
            unused.remove(j)
        predictions={str(i):paths[i][j] for i in active}
        actual=measure(source,prefix+j)
        active=[i for i in active if paths[i][j]==actual]
        steps.append(dict(stage='confirmation' if final else 'probe',index=prefix+j,
                          predictions=predictions,actual=actual,survivors=active))
        if not active:
            reason='ALL_REFUTED'
        elif final:
            reason='CONFIRMED_ON_PROBES'
            break
    args=dict(mode='auto',source=source,prefix=prefix,horizon=horizon,budget=budget)
    report=dict(policy='sequence-v3',status='CANDIDATE' if reason=='CONFIRMED_ON_PROBES' else 'INCONCLUSIVE',
                reason=reason,seed=seed,forecast_run=frozen['run_id'],forecast_digest=frozen['forecast_digest'],
                steps=steps,remaining=active,used=len(steps),replay=args,
                scope='Selected indices only. Fixed computational fixtures, no general proof.')
    if reason=='CONFIRMED_ON_PROBES':
        report['models']=frozen['forecasts'][active[0]]['models']
    row=db.execute('INSERT INTO history(report) VALUES (?)',(json.dumps(report),))
    report['run_id']=row.lastrowid
    return report


def main():
    if len(sys.argv)!=2 or len(sys.argv[1])>20000:
        raise ValueError('expected one JSON object')
    args=json.loads(sys.argv[1])
    if not isinstance(args,dict):
        raise ValueError('object required')
    folder=Path(os.getenv('XDG_STATE_HOME') or Path.home()/'.local/state')/'axiom'
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    with sqlite3.connect(folder/'discovery.sqlite3') as db:
        if set(args)=={'run_id'} and type(args['run_id'])==int:
            row=db.execute('SELECT report FROM history WHERE id=?',(args['run_id'],)).fetchone()
            if not row:
                raise ValueError('unknown run')
            return dict(json.loads(row[0]),run_id=args['run_id'],retrieved=True)
        if args.get('mode') in ('adaptive','critic','prove','challenge','unified','synthesize'):
            from adaptive import adaptive
            from critic import critique
            engine=critique if args['mode']=='critic' else adaptive
            if args['mode']=='synthesize':
                from synthesis import synthesize
                engine=synthesize
            if args['mode']=='unified':
                from unified import unified
                engine=unified
            if args['mode']=='challenge':
                from adversary import challenge
                engine=challenge
            if args['mode']=='prove':
                from discovery_proof import prove
                engine=prove
            del args['mode']
            report=engine(**args)
            db.execute('CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, report TEXT)')
            report['run_id']=db.execute('INSERT INTO history(report) VALUES (?)',(json.dumps(report),)).lastrowid
            return report
        if args.get('mode')=='auto':
            del args['mode']
            return auto(db=db,**args)
        if args.get('mode')=='compare':
            del args['mode']
            return compare(db=db,**args)
        return research(db=db,**args)


if __name__=='__main__':
    try:
        print(json.dumps(main()))
    except (ValueError,TypeError,OverflowError,RecursionError) as exc:
        print(json.dumps(dict(status='INVALID_RUN',reason=str(exc)[:160])))
        sys.exit(1)
    except (OSError,sqlite3.Error):
        print(json.dumps(dict(status='INCONCLUSIVE',reason='MEMORY_UNAVAILABLE')))
        sys.exit(2)
