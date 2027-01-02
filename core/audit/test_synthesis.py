import math
from synthesis import synthesize,canonical,grammar,transforms,MARGIN
assert MARGIN==10 and len(grammar())==18000
assert canonical(('*','z',('+','x','y')))==canonical(('+',('*','z','x'),('*','y','z')))
assert canonical(('/','x','x'))!=canonical('1')
v=[math.factorial(i) for i in range(12)]
a=synthesize(v)
assert a['prediction']==[math.factorial(i) for i in range(12,15)]
assert a['plan']['stats']['algebraic_duplicates']>0
for idx in (-1,-2):
    bad=v.copy()
    bad[idx]+=1
    b=synthesize(bad)
    assert b['plan_digest']==a['plan_digest']
    assert b['prediction'] is None and b['reason']=='CONFIRMATION_FAILED'
assert synthesize([i**6 for i in range(12)])['prediction']==[i**6 for i in range(12,15)]
assert synthesize([1,2,4,8,16])['reason']=='AMBIGUOUS'
assert synthesize([1,3,5,6,8,10,12,13,15,17,19,20])['reason']=='AMBIGUOUS'
assert any(t['rule'][0]=='log2' for t in transforms([2**(i*i) for i in range(7)]))
assert any(t['rule'][0]=='split' for t in transforms([x for i in range(8) for x in (2**i,i*i)]))
for bad in [[1]*129,[1,2,3,4,True],[1,2,3,4,'x']]:
    try:synthesize(bad)
    except ValueError:continue
    raise AssertionError
print('PASS DSL canonicalization, controls, transforms, frozen plan, V7 vetoes and input checks')
