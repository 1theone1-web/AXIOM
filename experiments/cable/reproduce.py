"""Run from any directory with Python 3.11+ and mpmath 1.3.0."""
import json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
expected=json.loads((here/'scan.json').read_text())
cmd=[sys.executable,str(here.parents[1]/'core/audit/knot.py'),'cable_scan',
     json.dumps(dict(first=20,last=41,w=2,d=20,tolerance='1'))]
actual=json.loads(subprocess.check_output(cmd))
if actual!=expected or actual['status']!='CANDIDATE':
    sys.exit('MISMATCH check mpmath version and scan.json')
for r,rows in actual['by_residue'].items():
    v=[float(x) for _,x in rows]
    print(r,len(v),min(v),max(v))
print('MATCH | 22 samples | CANDIDATE | finite evidence only')
