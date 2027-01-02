"""Frozen before Round 3. Forecast classes count paths, never independent votes."""
from fractions import Fraction
from math import gcd
import hashlib
import json
from adaptive import bits, step
from adversary import polynomial
from critic import critique, digits

MARGIN=10
WINDOW=20


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def extend(rule,values):
    v=values.copy()
    for _ in range(WINDOW):
        try:
            if rule[0] in ('digits','gcd'):
                fn=digits if rule[0]=='digits' else gcd
                y=fn(len(v)+rule[2],rule[1])
            else:
                y=Fraction(step(rule,v))
            if y.denominator!=1 or abs(y)>10**240:
                return None
            v.append(int(y))
        except ArithmeticError:
            return None
    return v[len(values):]


def interpolate(v,next_term):
    row=v[:]
    coeff=[]
    while row:
        coeff.append(row[0])
        row=[b-a for a,b in zip(row,row[1:])]
    if polynomial(coeff,len(v))==next_term:
        coeff.append(1)
    while len(coeff)>1 and not coeff[-1]:
        coeff.pop()
    return ['poly',*coeff]


def judge(values,horizon=3):
    c=critique(values,horizon)
    pool=list(c['original']['forecasts'])
    for item in c['competitors']:
        pool.append(dict(item,cost=bits(item['rule'])))
    pool.sort(key=lambda x:(x['cost'],str(x['rule'])))
    base=pool[0] if pool else None
    audit=[]
    classes={}
    if base:
        extra=interpolate(values,base['prediction'][0])
        if not any(m['rule']==extra for m in pool):
            path=extend(extra,values)
            pool.append(dict(rule=extra,cost=bits(extra),prediction=path[:horizon]))
        for item in pool:
            path=extend(item['rule'],values)
            key=tuple(path) if path is not None else ('unresolved',)
            classes.setdefault(key,[]).append(item['rule'])
            if item['prediction']!=base['prediction']:
                gap=item['cost']-base['cost']
                audit.append(dict(item,delta_cost=gap,classification=(
                    'PLAUSIBLE_RIVAL' if gap<=MARGIN else 'OVERFIT_RIVAL')))
    audit.sort(key=lambda x:x['delta_cost'])
    floor=c['floor_family']
    reason=c['reason']
    prediction=c['prediction']
    if base:
        prediction=base['prediction']
        if (audit and audit[0]['delta_cost']<=MARGIN) or (floor and any(
                lo!=hi or lo!=y for (lo,hi),y in zip(floor['bounds'],prediction))):
            reason='AMBIGUOUS'
        elif any(t['result']=='MISS' for t in c['backtests']):
            reason='FRAGILE'
        else:
            reason='AWAITING_TEST'
        if reason!='AWAITING_TEST':
            prediction=None
    out=dict(policy='sequence-v6.5',status='INCONCLUSIVE',reason=reason,
             prediction=prediction,confidence=None,base=base,threshold=MARGIN,
             min_delta=audit[0]['delta_cost'] if audit else None,audit_rivals=audit,
             assumption_clusters=[dict(rules=rules,window=WINDOW if key[0]!='unresolved' else None)
                                  for key,rules in classes.items()],
             evidence_sources=1,critic=c,scope='Single prefix. Agreement is finite only.')
    out['digest']=digest(out)
    return out


def unified(values=None,horizon=3,**definition):
    if values is not None:
        if definition:
            raise ValueError('supply either samples or a recurrence')
        result=judge(values,horizon)
        return dict(policy='sequence-v7',decision=result,status=result['status'],
                    reason=result['reason'],prediction=result['prediction'],
                    replay=dict(mode='unified',values=values,horizon=horizon))
    if horizon!=3 or set(definition)-{'initial','delta','multiplier'}:
        raise ValueError('invalid definition options')
    from discovery_proof import prove
    return prove(**definition,unified_mode=True)
