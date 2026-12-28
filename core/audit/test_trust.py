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
            assert (r['status'],r['reason'],r['trust']['verification'])==('INCONCLUSIVE','PROOF_TIMEOUT','UNVERIFIED')
assert audit('t',line+'\nother depends on axioms: [sorryAx]') is None
print('Missing Mathlib, simulated timeout and hidden sorryAx checks passed')
from artifacts import canonical,sha
assert canonical({'b':1,'a':'س'})=='{"a":"س","b":1}'.encode()
assert sha(canonical({'a':2}))!=sha(canonical({'a':1}))
with patch.object(Path,'is_file',return_value=True),patch.object(lc,'metadata',return_value={'threads':'1'}),patch.object(lc,'checked',return_value=dict(statement='x < 2')):
    report=lc.check('log2')
    fp=report['fingerprints']
    report['statement']='x ≤ 2'
    assert fp['semantic']!=lc.fingerprints(report)['semantic']
    report['statement']='x < 2'
    report['environment']['threads']='2'
    assert fp['execution']!=lc.fingerprints(report)['execution']
    report['environment']['arch']='x86_64'
    other=lc.fingerprints(report)
    assert fp['semantic']==other['semantic'] and fp['platform']!=other['platform']
    report['environment']['threads']='1'
    report['environment'].pop('arch')
    report['execution']['elapsed_ms']+=1
    assert fp['execution']!=lc.fingerprints(report)['execution']
assert lc.replay('{"schema":"a","schema":"b"}')['status']=='INVALID_CERTIFICATE'
assert lc.replay('{"schema":"axiom.lean.v1"}')['status']=='INVALID_CERTIFICATE'
with patch.object(Path,'is_file',return_value=True),patch.object(lc,'metadata',side_effect=[{'digest':'a'},{'digest':'b'}]),patch.object(lc,'checked',return_value={'status':'PROVED'}):
    assert lc.check('log2')['reason']=='ENVIRONMENT_CHANGED'
with patch.object(lc,'metadata',side_effect=OSError(28,'No space left')):
    assert lc.check('0'*64)['status']=='INCONCLUSIVE'
print('Fingerprint isolation, duplicate, stale, drift and simulated storage errors passed')

# Exercise file content and symlink drift on a disposable installation.
import json
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    repo=root/'extensions/leancert'
    lib=repo/'.lake/build/lib/lean/LeanCert/Tactic.olean'
    init=repo/'.lake/packages/mathlib/.lake/build/lib/lean/Mathlib/Init.olean'
    binary=root/'runtime/lean-native/bin/lean'
    paths=[lib,init,binary,binary.parent/'lake',repo/'lake-manifest.json',root/'audit/artifacts.py',root/'audit/check.py',root/'runtime/lean']
    for f in paths:
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(b'example')
    (root/'extensions/lean-artifacts.json').write_text(json.dumps({str(p.relative_to(root)):lc.digest(p) for p in paths}))
    def replace_link(q):
        lib.unlink()
        lib.symlink_to(init)
        return dict(status='PROVED')
    with patch.object(lc,'CORE',root),patch.object(lc,'LC',repo),patch.object(lc,'__file__',str(paths[-2])),patch.object(lc.sp,'check_output',return_value='Lean'),patch.object(lc,'revision',side_effect=lambda p:lc.REV if p==repo else lc.MATH_REV),patch.object(lc,'checked',side_effect=replace_link):
        assert lc.check('log2')['reason']=='ENVIRONMENT_CHANGED'
        init.write_bytes(b'ex')
        assert lc.check('log2')['reason']=='ARTIFACT_MISMATCH'
print('Symlink swap and truncated olean fixture passed')
