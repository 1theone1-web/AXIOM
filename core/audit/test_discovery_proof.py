from discovery_proof import prove, verify, render
from unittest.mock import patch
import subprocess
for args in [(0,[1,2]),(0,[1,1]),(0,[1,3,3]),(1,[0],2)]:
    r=prove(*args)
    print(args,r['status'],r.get('diagnostic',r['reason']),flush=True)
    assert r['status']=='PROVED' and r['trust']['verification']=='LOCAL_KERNEL'
bad=render(0,1,[1,2],['poly',0,1,3])
assert verify(bad)['reason']=='PROOF_UNVERIFIED'
with patch('discovery_proof.verify',side_effect=subprocess.TimeoutExpired('lean',60)):
    assert prove(0,[1,2])['reason']=='PROOF_TIMEOUT'
for x in (True,'sorry',1001):
    try:prove(0,[x])
    except ValueError:continue
    raise AssertionError
print('PASS false candidate, timeout, invalid inputs')
with patch('discovery_proof.critique',return_value=dict(reason='AWAITING_TEST',digest='fixture',
        prediction=[0],original=dict(forecasts=[dict(rule=['poly',0,1,3])]))), patch('discovery_proof.verify') as lean:
    bad=prove(0,[1,2])
    assert bad['status']=='REFUTED' and bad['witness']['index']==2
    lean.assert_not_called()
print('PASS preflight rejected mutation before Lean')
