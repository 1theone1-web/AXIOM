"""Generate or check a deterministic manifest of Lean runtime and library artifacts."""
import hashlib,json,sys,os,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'extensions/lean-artifacts.json'
def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(data):
    return hashlib.sha256(data).hexdigest()
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()
def build():
    rt=ROOT/'runtime/lean-native'
    if not rt.is_dir(): rt=ROOT/'runtime/lean-4.37.1-linux_aarch64'
    lc=ROOT/'extensions/leancert'
    files={}
    for base in [rt/'bin',rt/'lib',lc/'.lake/build/lib',*(lc/'.lake/packages').glob('*/.lake/build/lib')]:
        for directory,_,names in os.walk(base):
            for name in names:
                if base==rt/'bin' or '.olean' in name or '.so' in name or name.endswith(('.ir','.dll','.dylib')):
                    p=Path(directory)/name
                    files[p.relative_to(ROOT).as_posix()]=digest(p)
    if not any('Mathlib/Init.olean' in k for k in files) or not any('LeanCert/Tactic.olean' in k for k in files):
        raise SystemExit('incomplete build')
    return canonical(files)
if __name__=='__main__':
    data=build()
    print(len(json.loads(data)),sha(data),flush=True)
    if sys.argv[1:]==['--record']:
        with tempfile.NamedTemporaryFile(dir=DEST.parent,delete=False) as f:
            f.write(data)
        os.replace(f.name,DEST)
    elif data!=DEST.read_bytes():
        raise SystemExit('artifact mismatch')
