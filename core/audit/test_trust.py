from leancert_check import audit, trust
assert audit('t',"'t' does not depend on any axioms")==[]
line="'t' depends on axioms: [propext, Quot.sound]"
assert audit('t',line)==['Quot.sound','propext']
for out in ['',line+line,line+' sorryAx',line.replace('propext','Lean.ofReduceBool'),line.replace('propext','unknown'),line.replace("'t'","'other'")]:
    assert audit('t',out) is None
assert trust()['verification']=='UNVERIFIED'
assert trust([])['verification']=='LOCAL_KERNEL'
print('10 trust checks passed')

import leancert_check as lc
from unittest.mock import patch,MagicMock
import subprocess
from pathlib import Path
import tempfile
with tempfile.TemporaryDirectory() as tmp, patch.object(lc,'LC',Path(tmp)):
    tactic=lc.LC/'.lake/build/lib/lean/LeanCert/Tactic.olean'
    tactic.parent.mkdir(parents=True)
    tactic.touch()
    with patch.object(lc,'digest',return_value='test'),patch.object(lc.sp,'check_output',return_value=lc.REV):
        assert lc.check('log2')['reason']=='MATHLIB_MISSING'
        proc=MagicMock()
        proc.communicate.side_effect=[subprocess.TimeoutExpired('lean',260),('','')]
        with patch.object(lc,'metadata',return_value={}),patch.object(lc.sp,'Popen',return_value=proc),patch.object(lc.os,'killpg'):
            r=lc.check('log2')
            assert (r['status'],r['reason'],r['trust']['verification'])==('INCONCLUSIVE','TIMEOUT','UNVERIFIED')
assert audit('t',line+'\nother depends on axioms: [sorryAx]') is None
print('Missing Mathlib, simulated timeout and hidden sorryAx checks passed')
from artifacts import canonical,sha
assert canonical({'b':1,'a':'س'})=='{"a":"س","b":1}'.encode()
assert sha(canonical({'a':2}))!=sha(canonical({'a':1}))
with patch.object(Path,'is_file',return_value=True),patch.object(lc,'metadata',return_value={'threads':'1'}),patch.object(lc,'checked',return_value=dict(statement='x < 2')):
    report=lc.check('log2')
    fp=report.pop('fingerprint')
    assert fp==sha(canonical(report))
    report['statement']='x ≤ 2'
    assert fp!=sha(canonical(report))
    report['statement']='x < 2'
    report['environment']['threads']='2'
    assert fp!=sha(canonical(report))
print('Canonical form, edited statement and settings checks passed')
