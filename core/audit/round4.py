"""Usage python3 round4.py cases.json > frozen.json. Input maps neutral IDs to integer prefixes."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
def sha(b):
    return hashlib.sha256(b).hexdigest()
def unique(pairs):
    if len(dict(pairs))!=len(pairs):
        raise ValueError('duplicate identifier')
    return dict(pairs)
raw=Path(sys.argv[1]).read_bytes()
cases=json.loads(raw,object_pairs_hook=unique)
if not isinstance(cases,dict) or not 1<=len(cases)<=100:
    raise ValueError('expected 1..100 cases')
results={}
for key,v in sorted(cases.items()):
    if not isinstance(v,list):
        raise ValueError('expected prefix')
    with tempfile.TemporaryDirectory() as t:
        result=json.loads(subprocess.check_output([sys.executable,'-E','-s',str(root/'discover.py'),
             json.dumps(dict(mode='synthesize',values=v))],env=dict(os.environ,HOME=t,XDG_STATE_HOME=t)))
        if result['policy']!='sequence-v8' or result['run_id']!=1:
            raise RuntimeError('isolation or dispatch failed')
        results[key]=result
files=['adaptive.py','adversary.py','critic.py','discover.py','unified.py','round4.py','poly.py','synthesis.py']
print(json.dumps(dict(inputs=sha(raw),sources={k:sha((root/k).read_bytes()) for k in files},results=results),sort_keys=True))
