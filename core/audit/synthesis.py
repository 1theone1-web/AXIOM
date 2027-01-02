"""V8 bounded search. No user expressions or model-dependent execution."""
import ast
from math import isqrt
from functools import lru_cache
import poly
from adaptive import bits
from unified import judge, interpolate, extend, digest, MARGIN

LIMIT=10**40
MAX_COST=112
BUDGET=18000


def apply(op,a,b):
    if op=='+': return a+b
    if op=='-': return a-b
    if op=='*': return a*b
    if b and a%b==0: return a//b
    raise ArithmeticError


def evaluate(t,n,x,y):
    if isinstance(t,str):
        return {'x':x,'y':y,'z':n,'1':1,'2':2}[t]
    op,a,b=t
    return apply(op,evaluate(a,n,x,y),evaluate(b,n,x,y))


def formula(t):
    if isinstance(t,str): return t
    return '('+formula(t[1])+t[0]+formula(t[2])+')'


def canonical(t):
    text=formula(t)
    if '/' in text:
        return text
    poly.budget=10000
    return tuple(sorted((k,v) for k,v in poly.parse(ast.parse(text,mode='eval').body).items() if v))


@lru_cache(maxsize=1)
def grammar():
    leaves=['x','y','z','1','2']
    terms=leaves[:]
    for depth in (1,2):
        previous=terms[:]
        for i,a in enumerate(previous):
            for j,b in enumerate(previous):
                if depth==2 and i<5 and j<5:continue
                for op in '+-*/':
                    if op in '+*' and j<i:continue
                    if op=='/' and b=='1':continue
                    terms.append((op,a,b))
    return sorted(terms,key=lambda t:len(formula(t)))[:BUDGET]


def programs(v,stats):
    seen={}
    for tree in grammar():
        stats['attempted']+=1
        try:
            if any(evaluate(tree,i,v[i-1],v[i-2])!=v[i] for i in range(2,len(v))):
                continue
            key=canonical(tree)
            if key in seen:
                stats['algebraic_duplicates']+=1
                continue
            text=formula(tree)
            seen[key]=text
            seq=v.copy()
            for _ in range(5):
                val=evaluate(tree,len(seq),seq[-1],seq[-2])
                if abs(val)>LIMIT: raise ArithmeticError
                seq.append(val)
            nodes=1+2*text.count('(')
            yield dict(rule=['expression',text],cost=8+3*nodes+bits(v[0])+bits(v[1]),path=seq[-5:])
        except ArithmeticError:
            continue


def infer(a,h=5):
    if len(a)<5 or any(abs(x)>LIMIT for x in a):return
    r=judge(a,h)
    if r['prediction'] is not None and r['base'] is not None:
        return r['base']


def transforms(v):
    for kind in ('diff','ratio','sqrt','log2'):
        if kind=='diff':
            a=[y-x for x,y in zip(v,v[1:])]
        elif kind=='ratio':
            if any(not x or y%x for x,y in zip(v,v[1:])): continue
            a=[y//x for x,y in zip(v,v[1:])]
        elif kind=='sqrt':
            if any(x<0 or isqrt(x)**2!=x for x in v):continue
            a=list(map(isqrt,v))
        else:
            if any(x<=0 or x&(x-1) for x in v):continue
            a=[x.bit_length()-1 for x in v]
        m=infer(a)
        if not m:continue
        path=[]
        prev=v[-1]
        for x in m['prediction']:
            if kind=='diff':prev+=x
            elif kind=='ratio':prev*=x
            elif kind=='sqrt' and x>=0:prev=x*x
            elif kind=='log2' and 0<=x<=132:prev=1<<x
            else:break
            if abs(prev)>LIMIT: break
            path.append(prev)
        if len(path)==5:
            cost=8+m['cost']+(bits(v[0]) if kind in ('diff','ratio') else 0)
            yield dict(rule=[kind,m['rule']],cost=cost,path=path)
    for p in (2,3):
        lanes=[infer(v[j::p],5) for j in range(p)]
        if all(lanes):
            path=[lanes[(len(v)+i)%p]['prediction'][i//p] for i in range(5)]
            yield dict(rule=['split',*[m['rule'] for m in lanes]],
                       cost=8+bits(p)+sum(m['cost'] for m in lanes),path=path)


def search(v):
    stats=dict(attempted=0,algebraic_duplicates=0)
    candidates=[m for m in (*transforms(v),*programs(v,stats))
                if m['cost']<=MAX_COST and all(abs(x)<=LIMIT for x in m['path'])]
    candidates.sort(key=lambda m:(m['cost'],str(m['rule'])))
    if not candidates:return dict(stats=stats,reason='NO_FIT')
    base=candidates[0]
    rival=interpolate(v,base['path'][0])
    alternatives=[m for m in candidates if m['path']!=base['path']]
    alternatives.append(dict(rule=rival,cost=bits(rival),path=extend(rival,v)[:5]))
    nearest=min(alternatives,key=lambda m:m['cost'])
    gap=nearest['cost']-base['cost']
    return dict(stats=stats,base=base,nearest=nearest,delta_cost=gap,
                reason='AMBIGUOUS' if gap<=MARGIN else 'FROZEN')


def synthesize(values):
    if (type(values)!=list or not 5<=len(values)<=128 or
        any(type(x)!=int or abs(x)>LIMIT for x in values)):
        raise ValueError("expected 5..128 bounded integers")
    # Prepare the fallback before even selecting the full-prefix route.
    plan=search(values[:-2]) if len(values)>=8 else None
    commitment=digest(plan) if plan else None
    baseline=judge(values)
    out=dict(policy='sequence-v8',status='INCONCLUSIVE',reason=baseline['reason'],
             prediction=baseline['prediction'],baseline=baseline,confidence=None,
             replay=dict(mode='synthesize',values=values))
    out["plan_digest"]=commitment
    if out["reason"]=="NO_FIT" and plan:
        out.update(plan=plan,reason=plan['reason'])
        if plan['reason']=='FROZEN':
            path=plan['base']['path']
            out['checks']=[dict(predicted=x,actual=y) for x,y in zip(path,values[-2:])]
            if path[:2]==values[-2:]:
                out.update(reason='AWAITING_TEST',prediction=path[2:])
            else:
                out.update(reason='CONFIRMATION_FAILED')
    out['digest']=digest(out)
    return out
