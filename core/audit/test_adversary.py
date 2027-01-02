import json
from adversary import challenge
from critic import critique
from math import comb

def check(**args):
    r=challenge(**args)
    assert json.loads(json.dumps(r))==r
    assert r['status']!='PROVED'
    return r


for v in ([1,2,4,8,16], [0]*7, [i*i for i in range(50)]):
    for y in (0,1,32,2500):
        r=check(values=v,prediction=[y])
        c=r['rival']['coefficients']
        assert [sum(a*comb(i,j) for j,a in enumerate(c)) for i in range(len(v))]==v
        assert r['rival']['value']!=y and r['status']=='INCONCLUSIVE'
prefix=[1,3,5,6,8,10,12,13,15,17,19,20]
args=dict(values=prefix,prediction=[22,24,26])
assert check(**args,observed=[22,24])['reason']=='FINITE_MATCH'
assert check(**args,observed=[22,24,25])['witness']==dict(index=14,predicted=26,actual=25)
for initial,delta,m in [(0,[1,2],1),(0,[1,1],1),(0,[1,3,3],1),(1,[0],2)]:
    v=[initial]
    for i in range(11):
        v.append(v[-1]*m+sum(c*i**j for j,c in enumerate(delta)))
    rule=critique(v)['original']['forecasts'][0]['rule']
    opts=dict(initial=initial,delta=delta,multiplier=m,rule=rule)
    assert check(**opts)['checked']==64
    rule[-1]+=1
    assert check(**opts)['status']=='REFUTED'
assert check(initial=0,delta=[1,2],rule=['poly',0,1,3],budget=2)['status']=='INCONCLUSIVE'
for kwargs in [dict(**args,observed=[True]),dict(initial=0,delta=[1],rule=['eval',1]),dict(initial=0,delta=[1],rule=['rec',1],budget=257)]:
    try:challenge(**kwargs)
    except ValueError:continue
    raise AssertionError
print('PASS rivals, mismatch, partial evidence, 4 inferred formulas, mutations, bounds')
