import sqlite3
from discover import research
db=sqlite3.connect(':memory:')
fib=[0,1,1,2,3,5,8,13,21,34,55,89]
for seq,target in [(fib,144),([x**3 for x in range(12)],1728),([2,3,5]*4,2),([2**x for x in range(12)],4096)]:
    r=research(seq,db)
    assert r['status']=='CANDIDATE' and r['next_prediction']==target
failed=research(fib[:-1]+[90],db)
assert failed['reason']=='HOLDOUT_REFUTED' and failed['status']=='INCONCLUSIVE'
assert failed['attempts'][-1]['witness']==dict(index=11,predicted=89,actual=90)
assert failed['reused']==len(failed['attempts'])-1
assert failed['model']==research(fib,db)['model']
assert research(fib,db,1)['reason']=='BUDGET_EXHAUSTED'
assert research([2,3,5,7,11,13,17,19,23,29,31,37],db)['reason']=='SEARCH_EXHAUSTED'
for bad in [[],[True]*12,[1.2]*12,[1]*257,[10**41]*12]:
    try:research(bad,db)
    except ValueError:continue
    raise AssertionError
print('PASS four families, held-out contradiction, memory, budget, exhaustion, invalid inputs')

from discover import compare
prefix=[1,2,4,8,16]
base=compare(prefix,db)
assert base['first_disagreement']==dict(index=5,choices=[31,32])
assert base['reason']=='AMBIGUOUS'
for actual in (31,32,33):
    r=compare(prefix,db,[actual])
    assert r['forecast_digest']==base['forecast_digest']
    assert r['reason']==('ALL_REFUTED' if actual==33 else 'FINITE_MATCH')
assert compare(prefix,db,[32,63])['reason']=='ALL_REFUTED'
assert compare(fib,db)['reason']=='AWAITING_TEST'
assert compare(fib,db,[144,233])['status']=='CANDIDATE'
assert compare(fib,db,[144,234])['status']=='INCONCLUSIVE'
for bad in [[True], [1]*33, ['32']]:
    try:compare(prefix,db,bad)
    except ValueError:continue
    raise AssertionError
print('PASS ambiguity, frozen forecasts, fresh observations, rejection and validation')
