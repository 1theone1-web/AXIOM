"""Generate four additional independent paired chains for the finite-volume check."""
from pathlib import Path
import sys,hashlib,json,tempfile,subprocess as sp
from su2 import base,keys
import numpy as np
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/'grid.cpp'
    src.write_text((base/'su2.cpp').read_text().split('int main(',1)[0]+(base/'ape.cpp').read_text())
    exe=tmp+'/grid'
    sp.run(['g++','-std=c++17','-O3',str(src),'-o',exe],check=True)
    for L,T,seed,hot in [(4,8,63189,0),(6,12,63191,0),(4,12,63192,0),(6,12,63193,1)]:
        if '--extended' in sys.argv and seed<63192:continue
        args=[L,T,2.3,seed,1200,512,24,hot]
        raw=sp.check_output([exe,*map(str,args)],timeout=300)
        data=np.loadtxt(raw.splitlines())
        assert data.shape==(512,9+12*T) and np.isfinite(data).all()
        sha=hashlib.sha256(raw).hexdigest()
        out=base/'runs-signal'/sha
        out.mkdir(exist_ok=True)
        (out/'measurements.txt').write_bytes(raw)
        (out/'report.json').write_text(json.dumps(dict(parameters=args,raw_sha256=sha,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest())))
        print(L,sha,flush=True)
