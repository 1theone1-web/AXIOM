"""Fixed independent follow-up, outside the interactive pilot limits."""
from su2_signal import base,paired,np,sp,tempfile,hashlib,json
from pathlib import Path
args=[4,8,2.3,99471,1200,512,24,1]
folder=base/'runs-signal'/'followup'
folder.mkdir(exist_ok=True,parents=True)
with tempfile.TemporaryDirectory() as temp:
    src=Path(temp)/'test.cpp'
    src.write_text((base/'su2.cpp').read_text().split('int main(',1)[0]+(base/'ape.cpp').read_text())
    exe=temp+'/grid'
    sp.run(['g++','-std=c++17','-O3',str(src),'-o',exe],check=True)
    raw=sp.check_output([exe,*map(str,args)],timeout=180)
    x=np.loadtxt(raw.splitlines())
    if x.shape!=(512,105) or not np.isfinite(x).all():raise ValueError
    result=paired(x,8)
    result.update(parameters=args,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                  raw_sha256=hashlib.sha256(raw).hexdigest(),status='INCONCLUSIVE')
    (folder/'measurements.txt').write_bytes(raw)
    (folder/'report.json').write_text(json.dumps(result,allow_nan=False,indent=2))
    for k in ['raw','ape']:
        v=result[k]
        print(k,v['autocorrelation']['scalar'],[(round(c['snr_t1'],2),c['candidate_pairs']) for c in v['channels'].values()])
