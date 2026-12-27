"""Finite-volume SU(2) diagnostics. Never infer a continuum mass gap."""
import hashlib,json,sys,tempfile,subprocess as sp
from pathlib import Path
import numpy as np

base=Path(__file__).resolve().parent
keys=['space','time','beta','seed','warmup','samples','stride','hot']

def stats(data):
    loops=data[:,1:5].mean(axis=0)
    op=data[:,5:].reshape(len(data),-1,6)
    op=op-op.mean(axis=(0,1))
    corr=np.array([(op*np.roll(op,-k,axis=1)).mean(axis=(0,1))
                   for k in range(op.shape[1]//2+1)])
    return np.r_[loops,corr[:,0],corr[:,1:3].mean(axis=1),corr[:,3:].mean(axis=1)]

def analyze(data):
    n=len(data)
    center=stats(data)
    blocks=np.arange(n)//(n//8)
    jk=np.array([stats(data[blocks!=i]) for i in range(8)])
    def error(values):
        return np.sqrt(7/8*((values-values.mean(axis=0))**2).sum(axis=0))
    se=error(jk)
    def chi(w):
        return -np.log(w[0]*w[3]/(w[1]*w[2])) if min(w)>0 else np.nan
    proxy=chi(center[:4])
    reps=np.array([chi(r[:4]) for r in jk])
    result=dict(acceptance=data[:,0].mean(),loops=dict(zip(['1x1','2x1','1x2','2x2'],center[:4])),
                plaquette_se=se[0],half_means=[v[:,1].mean() for v in np.split(data,2)],
                creutz_2x2=None,channels={})
    if np.isfinite(proxy) and np.isfinite(reps).all():
        result['creutz_2x2']=dict(value=proxy,se=error(reps))
    for name,c,s,rep in zip(['A1++','E++','T2++'],center[4:].reshape(3,-1),
                             se[4:].reshape(3,-1),jk[:,4:].reshape(8,3,-1).transpose(1,0,2)):
        points=[]
        for k in range(1,len(c)-1):
            m=None
            if np.all(c[k-1:k+2]>3*s[k-1:k+2]) and np.all(rep[:,k-1:k+2]>0):
                vals=np.vstack((c,rep))
                ratio=(vals[:,k-1]+vals[:,k+1])/(2*vals[:,k])
                if min(ratio)>1:
                    masses=np.arccosh(ratio)
                    m=dict(value=masses[0],se=error(masses[1:]))
            points.append(m)
        result['channels'][name]=dict(connected=c.tolist(),se=s.tolist(),effective_am_from_t1=points)
    return result

def run(p):
    l,t,b,seed,w,n,s,hot=[p[k] for k in keys]
    if (any(type(i)!=int for i in (l,t,seed,w,n,s)) or type(hot)!=bool or
        l not in (4,6) or t not in (8,12) or not 0<=b<=3 or not 0<=seed<2**32 or
        not 0<=w<=400 or not 32<=n<=256 or n%8 or not 1<=s<=4):
        return dict(status='INVALID_RUN',reason='parameters outside pilot limits')
    source=base/'su2.cpp'
    version=hashlib.sha256(source.read_bytes()+Path(__file__).read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        binary=tmp+'/grid'
        sp.run(['g++','-std=c++17','-O3',str(source),'-o',binary],check=True,timeout=40)
        raw=sp.check_output([binary,*map(str,[l,t,b,seed,w,n,s,int(hot)])],timeout=100)
    data=np.loadtxt(raw.splitlines())
    if data.shape!=(n,5+6*t) or not np.isfinite(data).all():
        raise ValueError
    report=analyze(data)
    digest=hashlib.sha256(raw).hexdigest()
    report.update(status='INCONCLUSIVE',execution='OK',raw_sha256=digest,source_sha256=version,
        numpy=np.__version__,compiler=sp.check_output(['g++','-dumpfullversion'],text=True).strip(),
        checks=['periodic_neighbors','cold_loops','local_action','gauge_invariance','unit_norm'],
        method='Wilson SU(2), periodic, Metropolis, clover B, 8-block jackknife',
        physical_volume_matched=False,continuum_limit=False,
        m0_over_sqrt_sigma=None,m2_over_m0=None,E_T2_splitting=None,
        summary_ar='قياسات شبكة محدودة. لا تثبت فجوة كتلة فيزيائية. حلقة كروتز الصغيرة لا تكفي لقياس شد الوتر.',
        next_ar='افحص الارتباط الذاتي وثبات الكتلة عبر الزمن وحجم الشبكة قبل مقارنة النسب.',
        replay=dict(tool='su2_lattice',arguments=p,schema='axiom.lab.v1'))
    folder=base/'runs-su2'/digest
    folder.mkdir(parents=True,exist_ok=True)
    encoded=json.dumps(report,ensure_ascii=False,allow_nan=False,sort_keys=True)
    for name,content in [('measurements.txt',raw),('report.json',encoded.encode())]:
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
            f.write(content)
        Path(f.name).replace(folder/name)
    return report

if __name__=='__main__':
    try:
        print(json.dumps(run(json.loads(sys.argv[1])),allow_nan=False,ensure_ascii=False))
    except (OSError,sp.SubprocessError,ValueError,KeyError,ArithmeticError) as exc:
        print(json.dumps(dict(status='INVALID_RUN',reason=type(exc).__name__)))
