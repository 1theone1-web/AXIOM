import knot as k
from fractions import Fraction as F
from math import sin,pi,prod
import cmath
for n in range(1,5):
    assert k.jones(2,[1],n)['coefficients']=={0:1}
    assert k.jones(2,[-1],n)['coefficients']=={0:1}
assert k.jones(2,[1]*3,2)['coefficients']=={1:1,3:1,4:-1}
for n in (2,3):
    p=k.jones(3,[1,-2]*2,n)['coefficients']
    q=cmath.exp(2j*pi/n)
    assert abs(sum(c*q**i for i,c in p.items())-sum(prod(4*sin(pi*j/n)**2 for j in range(1,h+1)) for h in range(n)))<1e-10
assert k.jones(3,[1,-2]*2,4)['status']=='INCONCLUSIVE'
try:k.jones(2,[1,1],2)
except ValueError:pass
else:raise AssertionError
v=k.volume(['4_1']*20+['cable_space'])
a,b=map(F,v['bounds'])
assert a<F('40.59766425638615')<b
assert k.tail(5,2,'1/100')['from_N']==23
assert k.scan([40,2]*3,1)['hits'][0]['mod']==2
assert not k.scan([1]*6,0)['hits']
assert k.symbolic(['(x-1)*y=x*y-y'])['status']=='PROVED'
print('PASS',v)
