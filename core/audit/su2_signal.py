"""Paired spatial APE measurements, keeping the pilot generator unchanged."""
import hashlib,json,sys,tempfile,subprocess as sp
from pathlib import Path
import numpy as np
from su2 import base,keys,analyze


def autocorrelation(series):
    x=series-series.mean()
    norm=x@x
    if norm<=0:
        return None
    tau=0.5
    # Initial positive sequence, truncated at one quarter of chain length.
    for i in range(1,len(x)//4,2):
        pair=(x[:-i]@x[i:]+x[:-i-1]@x[i+1:])/norm
        if pair<=0:
            break
        tau+=pair
    return dict(tau_samples=tau,ess=len(x)/(2*tau),block_ge_5tau=bool(len(x)/8>=5*tau))


def diagnostics(data):
    out=analyze(data)
    ops=data[:,5:].reshape(len(data),-1,6)
    out['autocorrelation']=dict(plaquette=autocorrelation(data[:,1]),
                               scalar=autocorrelation(ops[:,:,0].mean(axis=1)))
    for c in out['channels'].values():
        c['snr_t1']=c['connected'][1]/c['se'][1] if c['se'][1]>0 else None
        pts=c['effective_am_from_t1']
        # Never use the contact term at t=0 as evidence of a plateau.
        c['candidate_pairs']=[i+1 for i in range(1,len(pts)-1)
            if pts[i] and pts[i+1] and abs(pts[i]['value']-pts[i+1]['value'])
            <=pts[i]['se']+pts[i+1]['se']]
    return out


def paired(data,t):
    raw=data[:,:5+6*t]
    ape=np.column_stack([data[:,0],data[:,5+6*t:]])
    plain,filtered=map(diagnostics,[raw,ape])
    return dict(raw=plain,ape=filtered,acceptance=plain['acceptance'])

def run(p):
    l,t,b,seed,w,n,s,hot=[p[k] for k in keys]
    if (any(type(i)!=int for i in (l,t,seed,w,n,s)) or type(hot)!=bool or
        l not in (4,6) or t not in (8,12) or not 0<=b<=3 or not 0<=seed<2**32 or
        not 0<=w<=400 or not 32<=n<=256 or n%8 or not 1<=s<=4):
        return dict(status='INVALID_RUN',reason='parameters outside pilot limits')
    source=base/'su2.cpp'
    files=[source,base/'ape.cpp',base/'su2.py',Path(__file__)]
    version=hashlib.sha256(b''.join(f.read_bytes() for f in files)).hexdigest()
    definition=source.read_text().split('int main(',1)[0]
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(tmp)/'paired.cpp'
        source.write_text(definition+files[1].read_text())
        binary=tmp+'/grid'
        sp.run(['g++','-std=c++17','-O3',str(source),'-o',binary],check=True,timeout=40)
        raw=sp.check_output([binary,*map(str,[l,t,b,seed,w,n,s,int(hot)])],timeout=100)
    data=np.loadtxt(raw.splitlines())
    if data.shape!=(n,9+12*t) or not np.isfinite(data).all():
        raise ValueError
    report=paired(data,t)
    digest=hashlib.sha256(raw).hexdigest()
    report.update(status='INCONCLUSIVE',execution='OK',raw_sha256=digest,source_sha256=version,
        numpy=np.__version__,compiler=sp.check_output(['g++','-dumpfullversion'],text=True).strip(),
        checks=['periodic_neighbors','cold_loops','local_action','gauge_invariance','unit_norm','ape_covariance','time_links_unchanged'],
        method='Wilson SU(2), periodic, Metropolis, clover B, spatial APE alpha=0.5 x4, 8-block jackknife',
        physical_volume_matched=False,continuum_limit=False,
        m0_over_sqrt_sigma=None,m2_over_m0=None,E_T2_splitting=None,
        summary_ar='قياسات شبكة محدودة. لا تثبت فجوة كتلة فيزيائية. حلقة كروتز الصغيرة لا تكفي لقياس شد الوتر.',
        next_ar='افحص الارتباط الذاتي وثبات الكتلة عبر الزمن وحجم الشبكة قبل مقارنة النسب.',
        replay=dict(tool='su2_signal',arguments=p,schema='axiom.lab.v1'))
    folder=base/'runs-signal'/digest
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
