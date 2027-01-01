"""Bounded knot experiments. Laurent exponent convention q=A^-4."""
from collections import defaultdict
from fractions import Fraction as F
import json,math,re,sys
import lab

def require(ok):
    if not ok: raise ValueError("invalid domain")

def integer(x,a,b):
    require(type(x)==int and a<=x<=b)
    return x

def add(out,p,k,c):
    for i,v in p.items():
        out[i+k]+=c*v
        if not out[i+k]: del out[i+k]

def loop(p):
    z=defaultdict(int)
    for k in (-2,2): add(z,p,k,-1)
    return z

def bracket(width,word):
    if not width:return {0:1}
    states={tuple(range(width,2*width))+tuple(range(width)):{0:1}}
    for i,s in word:
        new=defaultdict(lambda:defaultdict(int))
        for t,p in states.items():
            add(new[t],p,s,1)
            u=list(t)
            a,b=u[i],u[i+1]
            if a==i+1:p=loop(p)
            else:u[a],u[b],u[i],u[i+1]=b,a,i+1,i
            add(new[tuple(u)],p,-s,1)
        states=new
    out=defaultdict(int)
    for t,p in states.items():
        seen=set()
        for i in range(2*width):
            if i in seen:continue
            p=loop(p)
            while i not in seen:
                seen.update((i,t[i]))
                i=(t[i]+width)%(2*width)
        add(out,p,0,1)
    return out

def jones(strands,braid,N):
    b=integer(strands,1,8)
    n=integer(N,1,16)-1
    require(isinstance(braid,list) and len(braid)<=128)
    perm=list(range(b))
    for x in braid:
        require(integer(x,1-b,b-1)!=0)
        i=abs(x)-1
        perm[i],perm[i+1]=perm[i+1],perm[i]
    j=0
    for k in range(b):
        j=perm[j]
        if not j:break
    require(k==b-1)
    if b*n>8 or len(braid)*n*n>128:return dict(status='INCONCLUSIVE',reason='STATE_BUDGET')
    w=sum(1 if x>0 else -1 for x in braid)
    p=defaultdict(int)
    for h in range(n//2+1):
        r=n-2*h
        word=[((abs(x)-1)*r+a+c,1 if x>0 else -1) for x in braid for a in range(r) for c in reversed(range(r))]
        add(p,bracket(b*r,word),-w*n*(n+2),(-1)**(h+n+w*n%2)*math.comb(n-h,h))
    q={}
    while p:
        i=min(p)
        if i+4*n>max(p) or (i+2*n)%4:raise ArithmeticError()
        v=p[i]
        q[-(i+2*n)//4]=v
        add(p,{4*k:1 for k in range(n+1)},i,-v)
    return dict(status='COMPUTED',variable='q=A^-4',coefficients=q)

def volume(pieces):
    require(isinstance(pieces,list) and 1<=len(pieces)<=128)
    if not all(x in ('4_1','3_1','unknot','cable_space') for x in pieces):
        return dict(status='UNSUPPORTED',reason='unknown JSJ piece')
    # 2 Cl2(pi/3), grouped positive blocks. Each difference bounded by step-6 difference, telescoping twice.
    scale=10**16
    a=0
    for k in range(6000):
        for j,s in [(1,1),(2,1),(4,-1),(5,-1)]:
            a+=s*scale//(6*k+j)**2
    m=pieces.count('4_1')
    root=math.isqrt(3*scale**2)
    lo=m*root*a//scale
    hi=(m*(root+1)*(a+24000+(2*scale+36000**2-1)//36000**2)+scale-1)//scale
    return dict(status='BOUNDED',bounds=[str(F(x,scale)) for x in (lo,hi)],approx=m*math.sqrt(3)*a/scale,
                assumption='supplied decomposition and regular tetrahedron formula')

def rat(x):
    require(type(x) in (str,int) and len(str(x))<=60 and re.fullmatch(r'-?[0-9]+(?:/[0-9]+)?',str(x)))
    return F(x)

def tail(C,p,epsilon,start=1):
    c,e=rat(C),rat(epsilon)
    require(c>=0 and e>0)
    integer(p,1,32)
    a=b=integer(start,1,10**12)
    while c>e*b**p:b*=2
    while a<b:
        mid=(a+b)//2
        if c<=e*mid**p:b=mid
        else:a=mid+1
    return dict(status='CONDITIONAL',from_N=a,error_at_N=str(c/a**p),assumption='absolute error <= C/N^p for all N >= start')

def scan(values,tolerance,first=1,max_mod=6):
    require(isinstance(values,list) and 6<=len(values)<=4096)
    integer(first,1,10**12)
    integer(max_mod,2,32)
    t=rat(tolerance)
    require(t>=0)
    v=list(map(rat,values))
    hits=[]
    for d in range(2,min(max_mod,len(v)//3)+1):
        groups=[v[(r-first)%d::d] for r in range(d)]
        i=min(range(d),key=lambda j:max(groups[j]))
        j=max(range(d),key=lambda j:min(groups[j]))
        gap=min(groups[j])-max(groups[i])
        if gap>t:hits.append(dict(mod=d,lower=i,upper=j,gap=str(gap)))
    return dict(status='CANDIDATE' if hits else 'INCONCLUSIVE',hits=hits,scope='finite samples only')

def symbolic(identities):
    require(isinstance(identities,list) and all(type(x)==str for x in identities))
    return lab.audit_identities(identities)

tools=dict(colored_jones=jones,knot_volume=volume,tail_bound=tail,symbolic_check=symbolic,counterexample_scan=scan)
if __name__=='__main__':
    import cabling
    tools.update(morton_cable=cabling.morton,jones_derivative=cabling.derivative,cable_scan=cabling.subsequences)
    try:
        _,name,data=sys.argv
        require(len(data)<=65536)
        args=json.loads(data)
        result=tools[name](**args)
        result['replay']=dict(tool=name,arguments=args)
        print(json.dumps(result,ensure_ascii=False))
    except (KeyError,ValueError,TypeError,ArithmeticError,RecursionError):
        print('{"status":"INVALID_RUN"}')
        sys.exit(1)
