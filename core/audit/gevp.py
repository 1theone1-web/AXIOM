"""Fixed-vector variational analysis on paired, periodic SU(2) data."""
from pathlib import Path
import hashlib,json,re,sys
import numpy as np
from su2 import base,keys

def project(c,t0):
    # Whitening solves C(t0+1)v = lambda C(t0)v without forming an inverse.
    d,u=np.linalg.eigh(c[t0])
    if d[0]<=0 or d[0]<=1e-8*d[-1]:
        raise ValueError('singular_metric')
    w=u/np.sqrt(d)
    lam,q=np.linalg.eigh(w.T@c[t0+1]@w)
    if lam[-1]<=0 or lam[-1]-lam[0]<1e-8*lam[-1]:
        raise ValueError('unresolved_mode')
    v=w@q[:,-1]
    return v,np.einsum('i,tij,j->t',v,c,v),lam

def jkerr(x):
    return np.sqrt((len(x)-1)/len(x)*np.sum((x-x.mean(axis=0))**2,axis=0))

def window(matrices,t0):
    try:
        modes=[project(m,t0) for m in matrices]
    except ValueError as exc:
        return dict(reason=str(exc),pairs=[])
    v,central,lam=modes[0]
    curves=np.array([x[1] for x in modes])
    se=jkerr(curves[1:])
    metric=matrices[0][t0]
    overlap=min(abs(v@metric@u)/np.sqrt(u@metric@u) for u,_,_ in modes[1:])
    masses={}
    # Omit the contact term, avoid the diagonalisation time as a mass centre.
    for t in range(t0+2,len(central)-1):
        if overlap<.9 or np.any(central[t-1:t+2]<=3*se[t-1:t+2]) or np.any(curves[:,t-1:t+2]<=0):
            continue
        ratio=(curves[:,t-1]+curves[:,t+1])/(2*curves[:,t])
        if min(ratio)>1:
            masses[t]=np.arccosh(ratio)
    pairs=[]
    for t,m in masses.items():
        if t+1 in masses:
            diff=m-masses[t+1]
            if abs(diff[0])<=2*jkerr(diff[1:])+1e-12:
                pairs.append(t)
    return dict(pairs=pairs,min_overlap=overlap,eigenvalues=lam.tolist(),
                projected=central.tolist(),se=se.tolist(),
                am={str(t):[m[0],jkerr(m[1:])] for t,m in masses.items()})

def channel(x):
    n,T,k,_=x.shape
    means=x.mean(axis=1)
    # Precompute per-configuration products, re-centre on each delete-block sample.
    products=np.array([np.einsum('ntki,ntkj->nij',x,np.roll(x,-t,axis=1))/(k*T)
                       for t in range(T//2+1)]).transpose(1,0,2,3)
    def matrix(mask):
        mu=means[mask].mean(axis=0)
        c=products[mask].mean(axis=0)-mu.T@mu/k
        return (c+c.transpose(0,2,1))/2
    central=matrix(slice(None))
    trials={}
    for b in (4,8,16):
        if n%b:continue
        group=np.arange(n)//(n//b)
        mats=[central]+[matrix(group!=j) for j in range(b)]
        for t0 in (0,1):
            trials[f'b{b}_t{t0}']=window(mats,t0)
    common=set.intersection(*(set(v['pairs']) for v in trials.values()))
    return dict(time_extent_supports_both_pair_tests=T>=10,correlation=central.tolist(),trials=trials,common_pairs=sorted(common))

def read(key,folder):
    if not re.fullmatch('[a-f0-9]{64}|followup',key):
        raise ValueError('invalid_id')
    path=folder/key
    raw=(path/'measurements.txt').read_bytes()
    doc=json.loads((path/'report.json').read_text())
    sha=hashlib.sha256(raw).hexdigest()
    if sha!=doc['raw_sha256'] or key not in (sha,'followup'):
        raise ValueError('digest_mismatch')
    p=dict(zip(keys,doc['parameters'],strict=True)) if 'parameters' in doc else doc['replay']['arguments']
    n,T=p['samples'],p['time']
    data=np.loadtxt(raw.splitlines())
    if T not in (8,12) or n<32 or n%8 or data.shape!=(n,9+12*T) or not np.isfinite(data).all():
        raise ValueError('invalid_shape')
    x=np.stack([data[:,5:5+6*T],data[:,9+6*T:]],axis=-1).reshape(n,T,6,2)
    return p,sha,x

def run(key):
    p,sha,x=read(key,base/'runs-signal')
    channels={name:channel(x[:,:,a:b]) for name,a,b in [('A1++',0,1),('E++',1,3),('T2++',3,6)]}
    return dict(execution='OK',status='INCONCLUSIVE',parameters=p,raw_sha256=sha,
                method='GEVP raw + APE4, fixed leading vector',channels=channels,
                analysis_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                numpy=np.__version__,physical_volume_matched=False,continuum_limit=False,
                m0_over_sqrt_sigma=None,m2_over_m0=None,E_T2_splitting=None,
                summary_ar='تشخيص على شبكة محدودة. لا يثبت فجوة كتلة أو نسباً في حد الاستمرار.',
                replay=dict(tool='su2_gevp',arguments=dict(query=key),schema='axiom.lab.v1'))

if __name__=='__main__':
    try:
        print(json.dumps(run(sys.argv[1]),allow_nan=False,ensure_ascii=False))
    except (ValueError,KeyError,OSError,TypeError,np.linalg.LinAlgError,ArithmeticError) as e:
        print(json.dumps(dict(status='INVALID_RUN',reason=type(e).__name__)))
