"""Hang arXiv:2611.09063 equations 3 and 7. C(1,w) of d figure-eights."""
from fractions import Fraction
from knot import integer, require, scan

def trig(m,N):
    h=m.pi/N
    return h,[2*m.cos(2*j*h) for j in range(N)],[-2*m.sin(2*j*h) for j in range(N)]

def jet(N,b,c,s):
    # J_b and d/dtheta at theta=2pi/N. Never divide by a vanishing factor.
    r=b%N
    P=J=1
    D=T=0
    for i in range(1,b):
        v=c[r]-c[i%N] if (b-i)%N and (b+i)%N else 0
        D,P=D*v+P*(b*s[r]-i*s[i%N]),P*v
        J+=P
        T+=D
        if D==P==0:break
    return J,T

def rate(m,N,d,w):
    h,c,s=trig(m,N)
    z=0
    for a in range(1-N,N,2):
        n=1+w*a
        J,T=jet(N,abs(n),c,s)
        # Drop the common unit phase before taking the removable limit.
        u=m.mpf(a)*(w*a+2)/4
        y=m.sin(n*h) if n%N else 0
        z+=m.exp(2j*h*u)*((n*m.cos(n*h)/2+1j*u*y)*J**d+y*d*J**(d-1)*T)
    if not z:raise ArithmeticError
    return 2*h*m.log(abs(2*z/N))

def check(fn):
    # Agreement is a numerical diagnostic only.
    try:
        from mpmath import mp
    except ImportError:
        return dict(status='INCONCLUSIVE',reason='MPMATH_MISSING')
    m=mp.clone()
    rows=[]
    try:
        for m.dps in (70,115):
            rows.append(fn(m))
    except ArithmeticError:
        return dict(status='INCONCLUSIVE',reason='NUMERICAL_FAILURE')
    if any(not m.isfinite(x) or not m.isfinite(y) or abs(x-y)>m.mpf('1e-18')*max(1,abs(y))
           for x,y in zip(*rows)):
        return dict(status='INCONCLUSIVE',reason='PRECISION_DISAGREEMENT')
    return dict(status='COMPUTED',digits=[70,115],mpmath=__import__("mpmath").__version__,rigorous=False,values=[m.nstr(x,18) for x in rows[1]])

def derivative(N,color):
    integer(N,2,128)
    integer(color,1,384)
    return dict(fields=['J','dJ_dtheta'],**check(lambda m:jet(N,color,*trig(m,N)[1:])))

def morton(N,d=20,w=2):
    integer(N,2,128)
    integer(d,1,64)
    integer(w,2,3)
    return dict(fields=['2pi/N log abs J'],**check(lambda m:[rate(m,N,d,w)]))

def subsequences(first,last,d=20,w=2,tolerance='1'):
    integer(first,2,128)
    integer(last,first,128)
    integer(d,1,64)
    integer(w,2,3)
    require(3*w<=last-first+1<=40)
    ns=range(first,last+1)
    result=check(lambda m:[rate(m,n,d,w) for n in ns])
    if result['status']!='COMPUTED':return result
    vals=result['values']
    groups={r:[[n,x] for n,x in zip(ns,vals) if n%w==r] for r in range(w)}
    outcome=scan([str(Fraction(x)) for x in vals],tolerance,first,w)
    result.update(outcome,by_residue=groups,modulus=w)
    return result
