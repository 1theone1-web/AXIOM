from copy import deepcopy
from unittest.mock import patch
import json
from pathlib import Path
import leancert_check as lc
import external_review as ext
from artifacts import sha, canonical

def run():
    ref=ext.load(Path(__file__).resolve().parents[2]/'experiments/lean-v2/log2.json')
    def compare(change,expected):
        local=deepcopy(ref)
        change(local)
        local['fingerprints']=lc.fingerprints(local)
        with patch.object(lc,'check',return_value=local):
            r=lc.replay(canonical(ref).decode())
        assert r['status']==expected,r
        return r
    exact=compare(lambda r:r['execution'].update(elapsed_ms=8),'EXACT_MATCH')
    assert exact['execution_completed'] and not exact['comparisons']['measurements_identical']
    cross=compare(lambda r:r['environment'].update(arch='x86_64'),'CROSS_PLATFORM_REVERIFIED')
    assert cross['comparisons']['semantic'] and not cross['comparisons']['platform']
    compare(lambda r:r['environment'].update(threads='7'),'SETTINGS_DIFF')
    compare(lambda r:r['environment'].update(lean='different'),'ENVIRONMENT_DIFF')
    compare(lambda r:r.update(statement='another claim'),'SEMANTIC_MISMATCH')
    compare(lambda r:r.update(lean_source='another source'),'PROOF_SOURCE_DIFF')
    compare(lambda r:r['trust'].update(verification='UNVERIFIED'),'INCONCLUSIVE')
    compare(lambda r:r.update(status='INCONCLUSIVE',reason='PROOF_TIMEOUT'),'INCONCLUSIVE')
    def prove(q):
        lc.LAST_LOG=ref['axiom_check']
        return ref
    with patch.object(lc,'check',side_effect=prove):
        bundle=ext.export(ref,'test fixture')
    with patch.object(lc,'check',side_effect=AssertionError):
        outcome=ext.inspect(ref,bundle)
        assert outcome['status']=='REPORTED_EXTERNAL' and outcome['verification']=='UNVERIFIED'
        for k in ['lean_output','reviewer','schema','reference_sha256','bundle_sha256']:
            bad=deepcopy(bundle)
            bad[k]+='x'
            try: ext.inspect(ref,bad)
            except ValueError: continue
            raise AssertionError(k)
    print('V3 replay classifications and untrusted evidence tests passed')
if __name__=='__main__': run()
