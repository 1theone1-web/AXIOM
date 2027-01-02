"""Independent exact arithmetic. No imports from discovery, Lean or the critic."""
from math import comb
import hashlib
import json


def require(ok):
    if not ok:
        raise ValueError('invalid challenge domain')


def integers(v, smallest, largest):
    require(type(v) is list and smallest <= len(v) <= largest and
            all(type(x) is int and abs(x)<=10**40 for x in v))


def polynomial(coeff,n):
    return sum(x*comb(n,i) for i,x in enumerate(coeff))


def from_samples(values,prediction,observed=None):
    integers(values,5,128)
    integers(prediction,1,16)
    if observed is not None:
        integers(observed,1,len(prediction))
    n=len(values)
    # Interpolate all provided points, then make exactly the next point disagree.
    row=values[:]
    c=[]
    while row:
        c.append(row[0])
        row=[y-x for x,y in zip(row,row[1:])]
    if polynomial(c,n)==prediction[0]:
        c.append(1)
    while c[-1]==0 and len(c)>1:
        c.pop()
    y=polynomial(c,n)
    if y==prediction[0] or any(polynomial(c,i)!=x for i,x in enumerate(values)):
        raise ArithmeticError('rival verification failed')
    report=dict(status='INCONCLUSIVE',reason='NON_UNIQUE',checked=0,
                rival=dict(basis='binomial(n,k)',coefficients=c,index=n,value=y,
                           degree=len(c)-1,scope='non-uniqueness only, no plausibility ranking'))
    if observed is not None:
        report['reason']='FINITE_MATCH'
        for j,x in enumerate(observed):
            report['checked']+=1
            if prediction[j]!=x:
                report.update(status='REFUTED',reason='OBSERVATION_MISMATCH',
                              witness=dict(index=n+j,predicted=prediction[j],actual=x))
                break
    return report


def from_definition(initial,delta,rule,multiplier=1,budget=64):
    integers([initial,multiplier],2,2)
    integers(delta,1,4)
    require(abs(initial)<=1000 and abs(multiplier)<=10 and max(map(abs,delta))<=1000)
    require(type(budget) is int and 1<=budget<=256 and type(rule) is list and len(rule)>1)
    kind=rule[0]
    coeff=rule[1:]
    require(kind in ('poly','rec'))
    integers(coeff,1,5 if kind=='poly' else 1)
    require(kind!='rec' or abs(coeff[0])<=1000)
    for n in range(budget):
        predicted=polynomial(coeff,n) if kind=='poly' else initial*coeff[0]**n
        # Unroll the source as a weighted sum instead of stepping it forward.
        actual=initial*multiplier**n
        for j in range(n):
            offset=0
            for c in reversed(delta):
                offset=offset*j+c
            actual+=multiplier**(n-1-j)*offset
        if predicted!=actual:
            # Cross-check this witness by direct recurrence.
            x=initial
            for i in range(n):
                x=multiplier*x+sum(c*i**k for k,c in enumerate(delta))
            if x!=actual:
                raise ArithmeticError('source mismatch')
            return dict(status='REFUTED',reason='DEFINITION_MISMATCH',checked=n+1,
                        witness=dict(index=n,predicted=predicted,actual=actual))
    return dict(status='INCONCLUSIVE',reason='NO_COUNTEREXAMPLE_IN_BUDGET',checked=budget)


def challenge(**args):
    if 'values' in args:
        result=from_samples(**args)
        scope='Supplied observations only. Their provenance is not checked.'
    else:
        result=from_definition(**args)
        scope='Exact integer recurrence, indices starting at zero.'
    result.update(policy='sequence-v6',scope=scope,replay=dict(mode='challenge',**args))
    result['digest']=hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()
    return result
