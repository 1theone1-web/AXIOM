"""Independent finite Li containment test. Only integer, rational and MPFR arithmetic."""
from fractions import Fraction as F
from math import comb, factorial
from pathlib import Path
import hashlib,json,re,subprocess as sp,sys,tempfile

BASE=Path(__file__).resolve().parent
BITS=640
S=1<<BITS
N,M,K=128,48,100
ZERO=(0,0)
ONE=(S,S)


def add(a,b):
    return a[0]+b[0],a[1]+b[1]


def scale(a,n,d=1):
    if d<=0:
        raise ValueError('denominator')
    x,y=a if n>=0 else a[::-1]
    return x*n//d,-((-y*n)//d)


def mul(a,b):
    products=[x*y for x in a for y in b]
    return min(products)//S,-((-max(products))//S)


def constants():
    with tempfile.TemporaryDirectory() as tmp:
        binary=tmp+'/constants'
        sp.run(['gcc',str(BASE/'mpfr_constants.c'),'-lmpfr','-lgmp','-o',binary],
               check=True,timeout=30)
        lines=sp.check_output([binary],text=True,timeout=30).splitlines()
    data=[tuple(map(int,row.split())) for row in lines[1:]]
    if len(data)!=229 or any(len(v)!=2 or not 0<=v[1]-v[0]<=2 for v in data):
        raise ValueError('constants')
    return lines[0],data


def bernoulli():
    numbers=[F(1)]
    for n in range(1,2*M+1):
        numbers.append(-sum(comb(n+1,j)*b for j,b in enumerate(numbers))/(n+1))
    return numbers


def exponential(log_n):
    terms=[ONE]
    for j in range(1,K+1):
        terms.append(scale(mul(terms[-1],log_n),-1,j))
    return terms


def regularized_zeta(c):
    # Coefficients of t*zeta(1+t), with Euler-Maclaurin tail at N.
    coeff=exponential(c[N+1])
    for n in range(1,N):
        for j,x in enumerate(exponential(c[n+1])[:K]):
            coeff[j+1]=add(coeff[j+1],scale(x,1,n))
    correction=[F(1,2*N)]+[F(0)]*(K-1)
    poly=[1]
    B=bernoulli()
    for j in range(1,2*M):
        # Rising factorial (1+t)...(j+t), exact integer coefficients.
        poly=[j*x+y for x,y in zip(poly+[0],[0]+poly)]
        if j%2:
            weight=B[j+1]/(factorial(j+1)*N**(j+1))
            for i,v in enumerate(poly):
                correction[i]+=v*weight
    exp=exponential(c[N+1])
    # Scale after convolution: tiny rational factors must not be rounded first.
    for i,q in enumerate(correction):
        for j in range(K-i):
            coeff[1+i+j]=add(coeff[1+i+j],scale(exp[j],q.numerator,q.denominator))
    # On |t|=1 use |(1+t)_(2M)| <= (2M+1)! and 2*pi > 6.
    # Cauchy's coefficient inequality bounds every omitted coefficient.
    bound=F(4*factorial(2*M+1),6**(2*M)*(2*M-1)*N**(2*M-1))
    radius=scale(ONE,bound.numerator,bound.denominator)[1]
    return [ONE]+[add(v,(-radius,radius)) for v in coeff[1:]]


def recompute():
    version,c=constants()
    z=regularized_zeta(c)
    # d[k] = k*[t^k] log(t*zeta(1+t)), via z' = z*(log z)'.
    d=[ZERO]
    xi=[ZERO]
    for k in range(1,K+1):
        term=scale(z[k],k)
        for j in range(1,k):
            term=add(term,scale(mul(d[j],z[k-j]),-1))
        d.append(term)
        # Add log(1+t), log Gamma((1+t)/2) and -(t/2)log(pi).
        v=add(term,scale(ONE,(-1)**(k+1)))
        if k==1:
            v=add(v,scale(add(c[0],c[1]),-1,2))
            v=add(v,scale(c[3],-1))
        else:
            v=add(v,scale(c[128+k],(-1)**k*((1<<k)-1),1<<k))
        xi.append(v)
    values=[]
    for n in range(1,K+1):
        v=ZERO
        for k in range(1,n+1):
            v=add(v,scale(xi[k],comb(n,k)))
        values.append(v)
    return version,values


def decimal(s):
    if not isinstance(s,str) or not re.fullmatch(r'-?[0-9]{1,6}(?:\.[0-9]{1,256})?(?:[eE][+-]?[0-9]{1,3})?',s):
        raise ValueError('decimal')
    return F(s)


def compare(rows,values):
    if len(rows)!=K or len(values)!=K:
        raise ValueError('count')
    results=[]
    for i,(row,(a,b)) in enumerate(zip(rows,values),1):
        lo,hi=decimal(row['lower']),decimal(row['upper'])
        if row['n']!=i or lo>hi or a>b:
            raise ValueError('bounds')
        if hi<F(a,S) or lo>F(b,S):
            status='CONFLICT'
        elif lo<=F(a,S) and F(b,S)<=hi:
            status='CONTAINED'
        else:
            status='INCONCLUSIVE'
        results.append(dict(n=i,status=status,lower_units=str(a),upper_units=str(b)))
    return results


def verify(key,root=BASE/'runs'):
    if not re.fullmatch('[0-9a-f]{64}',key):
        raise ValueError('id')
    with (root/key/'report.json').open('rb') as f:
        raw=f.read(100001)
    if len(raw)>100000 or hashlib.sha256(raw).hexdigest()!=key:
        raise ValueError('digest')
    rows=json.loads(raw)['rows']
    version,values=recompute()
    result=compare(rows,values)
    bad=[v['n'] for v in result if v['status']=='CONFLICT']
    unknown=[v['n'] for v in result if v['status']=='INCONCLUSIVE']
    report=dict(run=key,mpfr=version,bits=BITS,unit='2^-640',N=N,M=M,rows=result)
    with tempfile.NamedTemporaryFile(dir=root/key,delete=False) as f:
        f.write(json.dumps(report).encode())
    Path(f.name).replace(root/key/'mpfr.json')
    return dict(status='CONFLICT' if bad else 'INCONCLUSIVE' if unknown else 'CONTAINED',
                contained=K-len(bad)-len(unknown),conflicts=bad,uncertain=unknown,
                positive=sum(a>0 for a,b in values),run=key,mpfr=version,bits=BITS,
                summary_ar='الفحص يخص احتواء القيم المحسوبة ضمن الحدود المنشورة في التقرير. لا يثبت أن عرضها أمثل ولا يثبت فرضية ريمان.')


if __name__=='__main__':
    try:
        print(json.dumps(verify(sys.argv[1]),ensure_ascii=False))
    except (OSError,ValueError,TypeError,KeyError,IndexError,sp.SubprocessError) as e:
        print(json.dumps(dict(status='INVALID_RUN',reason=type(e).__name__)))
