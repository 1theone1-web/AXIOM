from unified import unified,judge
from unittest.mock import patch
r=judge([1,2,4,8,16])
assert r['min_delta']==10 and r['reason']=='AMBIGUOUS' and r['prediction'] is None
r=judge([1,3,5,6,8,10,12,13,15,17,19,20])
assert r['min_delta']==62 and r['reason']=='AMBIGUOUS'
assert r['audit_rivals'][0]['classification']=='OVERFIT_RIVAL'
assert r['critic']['floor_family']['bounds'][-1]==[25,26]
r=judge([3,7,15,31,63,127,255])
assert r['prediction']==[511,1023,2047] and r['evidence_sources']==1
assert len(r['assumption_clusters'][0]['rules'])==2
assert r['min_delta']==38
with patch('discovery_proof.verify') as verify:
    assert unified(values=[x*x for x in range(12)])['status']=='INCONCLUSIVE'
    verify.assert_not_called()
try:unified(values=[1]*12,initial=0,delta=[1])
except ValueError:pass
else:raise AssertionError
print('PASS threshold, overfit, floor veto, clustering, sample isolation')
import json,os,subprocess,sys,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as t:
    out=json.loads(subprocess.check_output([sys.executable,str(Path(__file__).with_name('discover.py')),
        '{"mode":"unified","values":[1,2,4,8,16]}'],env=dict(os.environ,XDG_STATE_HOME=t)))
    assert out['policy']=='sequence-v7' and out['reason']=='AMBIGUOUS'
print('PASS CLI routing')
