from gevp import *
from tempfile import TemporaryDirectory
T=12
t=np.arange(7)
m=np.array([.63,1.27])
f=np.exp(-t[:,None]*m)+np.exp(-(T-t[:,None])*m)
a=np.array([[1.,.4],[.7,1.3]])
c=np.array([a@np.diag(row)@a.T for row in f])
for t0 in (0,1):
    for transform in (np.eye(2),np.array([[2.,1.],[.3,.8]])):
        ct=transform@c@transform.T
        w=window([ct]*9,t0)
        assert w['pairs']
        assert all(abs(v[0]-m[0])<1e-10 for v in w['am'].values())
assert window([np.ones_like(c)]*9,0)['reason']=='singular_metric'
assert window([-c]*9,0)['reason']=='singular_metric'
assert window([c[:5]]*9,1)['pairs']==[]
with TemporaryDirectory() as folder:
    p=Path(folder)/'followup'
    p.mkdir()
    (p/'report.json').write_text('{"raw_sha256":"bad"}')
    (p/'measurements.txt').write_text('altered')
    try: read('followup',Path(folder))
    except ValueError as exc: assert str(exc)=='digest_mismatch'
    else:raise AssertionError
print('GEVP synthetic mass, change of basis, invalid metrics, short time and tamper checks passed')
