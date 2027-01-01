"""V4.5: exact competitor checks, rolling backtests and bounded single edits."""
from fractions import Fraction as F
from math import ceil, floor, gcd
import hashlib
import json
from adaptive import adaptive


def floor_family(v,h):
    # All alpha satisfying v[i-1] = floor(i*alpha), no guessed irrational.
    lo=max(F(y,i) for i,y in enumerate(v,1))
    hi=min(F(y+1,i) for i,y in enumerate(v,1))
    if lo>=hi:
        return None
    return dict(interval=[str(lo),str(hi)],bounds=[
        [floor(i*lo),ceil(i*hi)-1] for i in range(len(v)+1,len(v)+h+1)])


def digits(i,b):
    total=0
    while i:
        i,r=divmod(i,b)
        total+=r
    return total


def rivals(v,h):
    n=len(v)
    if n<8:
        return
    for k in range(2,33):
        for start in (0,1):
            for name,f in [('digits',digits),('gcd',gcd)]:
                if name=='digits' and n+start<=k+1:
                    continue
                if all(y==f(i,k) for i,y in enumerate(v,start)):
                    yield dict(rule=[name,k,start],prediction=[
                        f(i,k) for i in range(n+start,n+start+h)])


def repairs(v):
    # Test geometric ratios and small order-two coefficients.
    # Always regenerate the entire path from corrected seeds.
    if len(v)<8:
        return []
    rules={('rec',a,b) for a in range(-3,4) for b in range(-3,4) if b}
    for i in range(1,min(7,len(v))):
        if v[i-1] and v[i]%v[i-1]==0:
            rules.add(('rec',v[i]//v[i-1]))
    hits={}
    for rule in sorted(rules,key=lambda r:(len(r),r)):
        k=len(rule)-1
        if not rule[-1]:
            continue
        for edit in range(-1,k):
            path=v[:k]
            if edit>=0:
                # First recurrence equation involving the bad seed.
                a=rule[k-edit]
                if not a:
                    continue
                residual=v[k]-sum(x*y for x,y in zip(rule[1:],path[::-1]))
                if residual%a or residual==0:
                    continue
                path[edit]+=residual//a
            bad=[] if edit<0 else [edit]
            for i in range(k,len(v)):
                y=sum(rule[j]*path[-j] for j in range(1,k+1))
                if y!=v[i]:
                    bad.append(i)
                if len(bad)>1 or abs(y)>10**80:
                    break
                path.append(y)
            if len(path)==len(v) and len(bad)==1:
                i=bad[0]
                hits.setdefault((i,path[i]),dict(index=i,actual=v[i],expected=path[i],rule=rule))
    return list(hits.values())


def critique(values,horizon=3):
    v,h=values,horizon
    base=adaptive(v,h)
    paths={tuple(x['prediction']) for x in base['forecasts']}
    extra=list(rivals(v,h))
    paths.update(tuple(x['prediction']) for x in extra)
    family=floor_family(v,h)
    if family and all(a==b for a,b in family['bounds']):
        paths.add(tuple(a for a,b in family['bounds']))
    uncertain=bool(family and any(a!=b for a,b in family['bounds']))
    checks=[]
    for cut in range(1,min(3,len(v)-5)+1):
        earlier=adaptive(v[:-cut],cut)
        # An interpolant with as many parameters as data has no validation point.
        guesses={tuple(x['prediction']) for x in earlier['forecasts']
                 if not (x['rule'][0]=='poly' and len(x['rule'])-1>=len(v)-cut)}
        if not guesses and earlier['forecasts']:
            checks.append(dict(removed=cut,result='UNVALIDATED_INTERPOLATION'))
            continue
        result='NO_FIT' if not guesses else 'MISS' if tuple(v[-cut:]) not in guesses else (
            'MATCH' if len(guesses)==1 else 'MULTIPLE')
        checks.append(dict(removed=cut,result=result))
    anomalies=base['anomalies'][:]
    if not paths and not family and not anomalies:
        anomalies=repairs(v)
    reason=('AMBIGUOUS' if uncertain or len(paths)>1 else
            'FRAGILE' if paths and any(x['result']=='MISS' for x in checks) else
            'AWAITING_TEST' if paths else 'POSSIBLE_OUTLIER' if anomalies else 'NO_FIT')
    out=dict(policy='sequence-v4.5',status='INCONCLUSIVE',reason=reason,
             replay=dict(mode='critic',values=v,horizon=h),
             prediction=list(next(iter(paths))) if reason=='AWAITING_TEST' else None,
             original=base,competitors=extra,floor_family=family,backtests=checks,
             anomalies=anomalies,confidence=None)
    out['digest']=hashlib.sha256(json.dumps(out,sort_keys=True).encode()).hexdigest()
    return out
