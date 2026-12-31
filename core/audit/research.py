"""Bounded local probes and finite experiments for AXIOM."""
import json, math, os, resource, signal, subprocess as sp, sys, time
from decimal import Decimal as D, getcontext
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import doctor
getcontext().prec=60

def probe(name):
    start=time.monotonic()
    status,detail=doctor.probe(ROOT,name)
    peak=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return dict(engine=name,status=status,detail=detail,wall_ms=round(1000*(time.monotonic()-start),2),
                peak_kib=peak or None)

def health():
    rows=[]
    for name in doctor.CASES:
        try:
            rows.append(json.loads(sp.check_output([sys.executable,__file__,'probe',name])))
        except (ValueError,sp.SubprocessError,OSError):
            rows.append(dict(engine=name,status='FAILED'))
    n=sum(r['status']=='OK' for r in rows)
    deps=doctor.dependencies(ROOT)
    ready=n==len(rows) and all(v['status']=='OK' for v in deps.values())
    return dict(status='OK' if ready else 'DEGRADED',available=n,workers=rows,python_dependencies=deps,
                scope='Linux child peak RSS per isolated Doctor probe, not simultaneous total or current RSS.')

def plot(kind,x,series,labels,x_label,y_label):
    if (kind not in ('line','scatter','heatmap') or not 1<=len(x)<=2048
        or not 1<=len(series)==len(labels)<=64 or len(series)*len(x)>4096
        or any(len(r)!=len(x) for r in series)
        or any(not s.strip() or len(s)>100 for s in [*labels,x_label,y_label])):
        raise ValueError('shape or labels')
    return dict(status='EXPORTED',schema='axiom.plot.v1',kind=kind,x=x,x_label=x_label,y_label=y_label,
                series=[dict(label=k,values=v) for k,v in zip(labels,series)],scope='Visualization only')

def worker(request):
    p=sp.Popen(['prlimit','--core=0','--as=1073741824','--',str(doctor.worker_path(ROOT)),'--worker'],
               cwd=ROOT,stdin=sp.PIPE,stdout=sp.PIPE,start_new_session=True,text=True)
    try:
        out,_=p.communicate(json.dumps(request),timeout=12)
    except sp.TimeoutExpired:
        try: os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError: pass
        p.wait()
        raise ValueError('worker timeout')
    r=json.loads(out)
    if p.returncode or r.get('status')!='OK': raise ValueError(request['engine']+' unavailable')
    return r['value']

def scan(robust,model,x,y,delta_x,delta_y,tolerance=None):
    dx,dy=delta_x,delta_y
    xs,ys=[x-dx,x,x+dx],[y-dy,y,y+dy]
    fall=model=='fall'
    if model not in ('fall','equilibrium') or not (xs[0]<x<xs[2] and ys[0]<y<ys[2]):
        raise ValueError('model or steps')
    if not ((0<=xs[0] and xs[2]<=100 and .001<=ys[0] and ys[2]<=60) if fall else
            (1e-12<=xs[0] and xs[2]<=1e9 and 1e-12<=ys[0] and ys[2]<=1e12)):
        raise ValueError('grid out of bounds')
    if robust and (tolerance is None or tolerance<0): raise ValueError('absolute tolerance required')
    rows=[]
    def evaluate(a,b):
        u,v=D.from_float(a),D.from_float(b)
        ref=-u*v if fall else u*v/(1+v)
        approx=a/(1+b)*b
        coarse,z=worker(dict(engine="bullet",g=a,t=b)) if fall else (approx,approx)
        error=float(abs(D.from_float(z)-ref))
        if not all(map(math.isfinite,[coarse,z,error])): raise ValueError('nonfinite')
        rows.append(dict(x=a,y=b,value=z,reference=float(ref),error=error,step_delta=abs(z-coarse)))
        return z
    base=evaluate(x,y)
    result=dict(rows=rows,unit='m/s' if fall else 'mol',baseline=base,
                reference='60-digit decimal analytic model',engine='Bullet' if fall else 'ideal_AB',
                scope='Finite samples only. No guarantee between points or empirical validation.')
    ranking=[]
    for axis,l,h,d in [('x',(xs[0],y),(xs[2],y),dx),('y',(x,ys[0]),(x,ys[2]),dy)]:
        low,high=evaluate(*l),evaluate(*h)
        ranking.append(dict(axis=axis,derivative=(high-low)/(2*d),impact=max(abs(low-base),abs(high-base))))
    if robust:
        for a in xs[::2]:
            for b in ys[::2]: evaluate(a,b)
        drift=max(abs(r['value']-base) for r in rows)
        numerical=max(max(r['error'],r['step_delta']) for r in rows)
        cross=dict(status='NOT_APPLICABLE')
        if fall and x==9.81 and y<=10 and abs(round(y*1000)-y*1000)<1e-9:
            try:
                other=worker(dict(engine='mujoco',n=round(y*1000)))
                if not math.isfinite(other): raise ValueError('nonfinite')
                gap=abs(other-base)
                numerical=max(numerical,gap)
                cross=dict(status='MATCH' if gap<=tolerance else 'DISAGREEMENT',
                           engine='MuJoCo',scope='baseline only',value=other,delta=gap)
            except (ValueError,OSError,KeyError,TypeError):
                cross=dict(status='UNAVAILABLE',engine='MuJoCo')
        result.update(cross_check=cross,max_drift=drift,max_numerical_delta=numerical,
                      status='INCONCLUSIVE' if numerical>tolerance else
                      'STABLE_ON_GRID' if drift<=tolerance else 'SENSITIVE_ON_GRID')
    else:
        if any(max(r['error'],r['step_delta'])>1e-4*(1+abs(r['reference'])) for r in rows):
            return dict(status='INCONCLUSIVE',reason='numerical disagreement',**result)
        result.update(status='COMPUTED',ranking=sorted(ranking,key=lambda r:-r['impact']))
    return result

def run(tool,args):
    if tool=='health_check': return health()
    if tool=='plot_spec': result=plot(**args)
    else: result=scan(tool=='robustness_check',**args)
    result['replay']=dict(schema='axiom.lab.v1',tool=tool,arguments=args)
    return result

if __name__=='__main__':
    tool,arg=sys.argv[1:]
    try:
        result=probe(arg) if tool=='probe' else run(tool,json.loads(arg))
        print(json.dumps(result,allow_nan=False))
    except (ValueError,OSError,KeyError,TypeError,ArithmeticError,sp.SubprocessError) as e:
        print(json.dumps(dict(status='INVALID_RUN',reason=str(e)[:120])))
