import os,tempfile
from autolab import execute,evidence,expanded,test,digest
v=[(i*i,i*i) for i in range(1,101)]
assert test(evidence(v,1,0,2),1,1)=={'status':'PASS','windows':98}
assert expanded(v,{'rule':dict(power=0,order=2,sign=-1)})['index']==1
assert test([(-1,1)],1,1)['status']=='INCONCLUSIVE'
with tempfile.TemporaryDirectory() as t:
    os.environ['XDG_STATE_HOME']=t
    a=execute(dict(task='bench',count=6,seed=0))
    assert a['report_digest']==digest(execute(dict(id=a['report_digest'])))
    assert a['report_digest']==execute(a['replay'])['report_digest']
    assert execute(dict(task='bench',count=3000,seconds=1))['reason']=='TIMEOUT'
print('PASS intervals, retrieval, deterministic replay and timeout')
