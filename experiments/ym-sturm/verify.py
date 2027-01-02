import json,hashlib,os,subprocess,sys
from pathlib import Path
from search import bracket
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'core/audit'))
from leancert_check import audit,trust
a,b=bracket(0)
c,d=bracket(1)
path=here/'Gap.lean'
raw=path.read_bytes()
for p,k in zip((a,b,c,d),(0,1,1,2)):
    assert f'stable (run {f"({p})" if p<0 else p} (8+m)) {k}' in raw.decode()
lean=os.path.abspath(sys.argv[1])
env=dict(PATH='/usr/bin:/bin',LEAN_NUM_THREADS='1')
version=subprocess.check_output([lean,'--version'],text=True,env=env,timeout=10)
r=subprocess.run([lean,str(path)],capture_output=True,text=True,timeout=60,env=env)
deps=audit('gapCounts',r.stdout)
if r.returncode or deps is None or path.read_bytes()!=raw:
    raise SystemExit('UNVERIFIED')
print(json.dumps(dict(theorem='gapCounts',scope='integer sign counts only, t=1, N>=8',
    status='PROVED',trust=trust(deps),version=version.strip(),sha256=hashlib.sha256(raw).hexdigest(),
    external_spectral_argument=dict(gap_numerators=[c-b,d-a],denominator=10**12)),indent=2))
