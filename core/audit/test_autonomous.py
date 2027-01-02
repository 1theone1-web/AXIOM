import sqlite3,tempfile
from unittest.mock import patch
from pathlib import Path
import autonomous as a
assert a.regression('exact','abstain') and a.regression('abstain','wrong')
assert not a.regression('abstain','exact') and not a.regression('wrong','wrong')
score=dict(correct=3,wrong=0)
trial=dict(gate={'ok':score,'bad':score},final={'ok':score,'bad':dict(score,wrong=1)})
assert a.decide({'ok':5,'old':8},trial)=={'ok':7}
assert a.proposals(['(x*z)'],[2,1,2,6,24,120,720,5040,40320,362880,3628800,39916800])['(x*z)'][0]==479001600
with tempfile.TemporaryDirectory() as t:
    a.STATE=Path(t)
    with patch.object(a,'check_fixed',return_value={'regressions':[8]}):
        assert a.cycle(3)['status']=='REGRESSION'
    with sqlite3.connect(a.STATE/'cycles.sqlite3') as db:
        assert not a.state(db)
        db.execute("INSERT INTO cycles(digest,payload) VALUES ('bad','{}')")
        try:a.state(db)
        except ValueError:pass
        else:raise AssertionError
print('PASS regression veto, reuse, quarantine, no promotion and tamper detection')
