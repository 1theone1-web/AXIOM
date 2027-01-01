"""Bounded integer forecasting. No fixture IDs or external lookups."""
from fractions import Fraction as F
from math import comb
import hashlib,json


def solve(rows):
    a=[list(map(F,r)) for r in rows]
    n=len(a)
    for j in range(n):
        k=next((i for i in range(j,n) if a[i][j]),None)
        if k is None:
            return
        a[j],a[k]=a[k],a[j]
        a[j]=[x/a[j][j] for x in a[j]]
        for i in range(n):
            if i!=j:
                a[i]=[x-a[i][j]*y for x,y in zip(a[i],a[j])]
    return [row[-1] for row in a]


def simple(v):
    for degree in range(min(5,len(v)-2)):
        r=v
        c=[]
        for _ in range(degree+1):
            c.append(r[0])
            r=[b-a for a,b in zip(r,r[1:])]
        if not any(r):
            return ['poly',*c]
    if len(v)>=5 and v[1]!=v[0]:
        a=F(v[2]-v[1],v[1]-v[0])
        b=v[1]-a*v[0]
        if a.denominator==1 and all(x*a+b==y for x,y in zip(v,v[1:])):
            return ['affine',int(a),int(b)]


def step(rule,v):
    i=len(v)
    if rule[0]=='poly':
        return sum(x*comb(i,j) for j,x in enumerate(rule[1:]))
    if rule[0]=='affine':
        return rule[1]*v[-1]+rule[2]
    if rule[0]=='lanes':
        p=len(rule)-1
        return step(rule[1+i%p],v[i%p::p])
    if rule[0]=='delta':
        return v[-1]+rule[1+(i-1)%(len(rule)-1)]
    if rule[0]=='rec':
        return sum(x*y for x,y in zip(rule[1:],reversed(v)))
    a,b,c=map(F,rule[1:])
    if not i+c:
        raise ArithmeticError
    return (a*i+b)*v[-1]/(i+c)


def options(v):
    n=len(v)
    s=simple(v)
    if s:
        yield s, n
    # Preserve V2's competing degree-four interpolant on short prefixes.
    if n in (5,6):
        c=solve([[comb(i,j) for j in range(5)]+[v[i]] for i in range(5)])
        if c[-1]:
            yield ['poly',*map(int,c)],5
    for p in range(2,min(6,(n-1)//3)+1):
        yield ['delta',*[v[i+1]-v[i] for i in range(p)]],p+1
    for k in range(1,min(6,(n-2)//2)+1):
        c=solve([v[i-k:i][::-1]+[v[i]] for i in range(k,2*k)])
        if c and c[-1] and all(x.denominator==1 and abs(x)<=1000 for x in c):
            yield ['rec',*map(int,c)],k
    if n>=6:
        c=solve([[i*v[i-1],v[i-1],-v[i],i*v[i]] for i in range(1,4)])
        if c:
            yield ['ratio',*map(str,c)],1
    for p in range(2,min(4,n//3)+1):
        lanes=[simple(v[j::p]) for j in range(p)]
        if all(lanes):
            yield ['lanes',*lanes],n


def anomaly(v):
    hits={}
    for d in range(min(4,len(v)-4)):
        for skip in range(d+2):
            c=solve([[comb(i,j) for j in range(d+1)]+[v[i]] for i in range(d+2) if i!=skip])
            if not c or (d and not c[-1]) or any(x.denominator!=1 for x in c):
                continue
            rule=['poly',*map(int,c)]
            bad=[i for i,x in enumerate(v) if step(rule,v[:i])!=x]
            if len(bad)==1:
                i=bad[0]
                hits[tuple(rule)]=dict(index=i,actual=v[i],expected=step(rule,v[:i]),rule=rule)
    return list(hits.values())


def bits(rule):
    if isinstance(rule,list):
        return 4+sum(map(bits,rule[1:]))
    if isinstance(rule,str):
        return sum(bits(int(x)) for x in rule.split('/'))+1
    return 2+2*abs(rule).bit_length()


def adaptive(values,horizon=3):
    v=values
    if (type(v)!=list or not 5<=len(v)<=128 or type(horizon)!=int or not 1<=horizon<=16
        or any(type(x)!=int or abs(x)>10**40 for x in v)):
        raise ValueError('expected 5..128 integers and horizon 1..16')
    valid=[]
    rejected=[]
    for rule,start in options(v):
        try:
            bad=next((i for i in range(start,len(v)) if step(rule,v[:i])!=v[i]),None)
            if bad is not None:
                rejected.append([rule[0],bad])
                continue
            path=v.copy()
            for _ in range(horizon):
                y=F(step(rule,path))
                if y.denominator!=1 or abs(y)>10**120:
                    raise ArithmeticError
                path.append(int(y))
            seeds={'rec':len(rule)-1,'delta':1,'affine':1,'ratio':1}.get(rule[0],0)
            cost=bits(rule)+sum(map(bits,v[:seeds]))
            if rule[0]=='lanes':
                cost+=sum(bits(v[i]) for i,r in enumerate(rule[1:]) if r[0]=='affine')
            valid.append(dict(rule=rule,cost=cost,prediction=path[len(v):]))
        except ArithmeticError:
            rejected.append([rule[0],'domain'])
    valid.sort(key=lambda x:x['cost'])
    paths={tuple(r['prediction']) for r in valid}
    outliers=anomaly(v) if not valid else []
    reason=('AMBIGUOUS' if len(paths)>1 else 'AWAITING_TEST' if valid else
            'POSSIBLE_OUTLIER' if outliers else 'NO_FIT')
    payload=dict(policy='sequence-v4',values=v,horizon=horizon,forecasts=valid)
    return dict(**payload,status='INCONCLUSIVE',reason=reason,anomalies=outliers,
                rejected=rejected,forecast_digest=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest())
