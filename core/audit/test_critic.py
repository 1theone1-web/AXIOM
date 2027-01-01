from critic import critique, floor_family, digits
from math import gcd
u=critique([1,3,5,6,8,10,12,13,15,17,19,20])
assert u['reason']=='AMBIGUOUS' and u['prediction'] is None
assert u['floor_family']['bounds']==[[22,22],[24,24],[25,26]]
assert floor_family([1,2,3,4,5],1)['bounds']==[[6,7]]
assert floor_family([1,4],1) is None
for i in range(12):
    v=[3**j for j in range(12)]
    v[i]+=1
    assert any(a['index']==i and a['expected']==3**i for a in critique(v)['anomalies'])
assert critique([1,2,6,20,70,252,924])['prediction']==[3432,12870,48620]
assert critique([3,6,9,12,15,18,21,25,28,31])['reason']=='FRAGILE'
for fn,k in [(digits,10),(gcd,12)]:
    x=critique([fn(i,k) for i in range(1,36)])
    assert x['prediction']==[fn(i,k) for i in range(36,39)]
assert critique([1,2,4,8,16])['reason']=='AMBIGUOUS'
print('PASS bounds, perturbations, interpolation, instability, digits, gcd')
