"""Run with python3 audit/test_li_mpfr.py [audit_li ID]."""
from li_mpfr import BASE, F, S, compare, recompute, bernoulli, json, sys
from decimal import Decimal, localcontext

version,values=recompute()
assert len(values)==100 and all(0<a<b for a,b in values)
assert bernoulli()[4]==F(-1,30)
assert F('0.023095708966121033814310247906494')<F(values[0][0],S)
assert F(values[0][1],S)<F('0.023095708966121033814310247906496')
if len(sys.argv)>1:
    rows=json.loads((BASE/'runs'/sys.argv[1]/'report.json').read_text())['rows']
else:
    rows=[dict(n=i,lower='0',upper='200') for i in range(1,101)]
assert all(v['status']=='CONTAINED' for v in compare(rows,values))
with localcontext() as ctx:
    ctx.prec=150
    a,b=values[0]
    x=Decimal(a)/Decimal(S)
    shift=Decimal('1e-30')
    assert float(x)==float(x+shift)
    rows[0].update(lower=str(x+shift),upper=str(x+2*shift))
    assert compare(rows,values)[0]['status']=='CONFLICT'
    mid=Decimal(a+b)/Decimal(2*S)
    rows[0].update(lower=str(mid),upper='1')
    assert compare(rows,values)[0]['status']=='INCONCLUSIVE'
    rows[0].update(lower='2',upper='1')
    try:
        compare(rows,values)
    except ValueError:
        pass
    else:
        raise AssertionError('reversed interval accepted')
print('MPFR checks passed including 1e-30 displacement, partial overlap and invalid bounds')
