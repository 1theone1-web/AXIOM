from mpmath import mp as m
import cabling as c
m.dps=95
def j(t,b):
    p=v=1
    for i in range(1,b):
        p*=2*(m.cos(t*b)-m.cos(t*i))
        v+=p
    return v
for b in (2,7,10):
    t=2*m.pi/7
    slope=m.diff(lambda x:j(x,b),t)
    assert abs(slope-c.jet(7,b,*c.trig(m,7)[1:])[1])<1e-65
for w in (2,3):
    for N in (5,6):
        t=2*m.pi/N+m.mpf('1e-40')
        z=0
        for a in range(1-N,N,2):
            n=1+w*a
            z+=m.exp(1j*t*a*(w*a+2)/4)*m.sin(n*t/2)*j(t,abs(n))**2
        v=2*m.pi/N*m.log(abs(z/m.sin(N*t/2)))
        assert abs(v-c.rate(m,N,2,w))<1e-28
r=c.subsequences(20,41)
assert r['status']=='CANDIDATE' and r['hits'][0]['lower']==0
assert len(r['values'])==22
assert c.check(lambda ctx:[ctx.dps])['status']=='INCONCLUSIVE'
print('PASS derivative, direct perturbed quotient, parity, precision guard')
assert c.subsequences(20,25,tolerance='1000')['status']=='INCONCLUSIVE'
for bad in [(1,9),(20,21),(20,61)]:
    try:c.subsequences(*bad)
    except ValueError:pass
    else:raise AssertionError(bad)
print('PASS high threshold and invalid windows')
