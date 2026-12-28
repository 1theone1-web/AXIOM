"""Run only on an idle, fully provisioned local core. Uses a separate HTTP port."""
import subprocess as sp,tempfile,json,os,fcntl,http.client,time,signal
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def children():
    return {s for s in sp.check_output(['ps','-eo','pid,args'],text=True).splitlines()
            if ('Check.lean' in s or 'leancert_check.py log2' in s) and 'sh -c' not in s}
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    (d/'target').symlink_to(root/'target')
    code=(root/'mcp-http.mjs').read_text().replace('38472','39483').replace('290000','35000')
    (d/'server.mjs').write_text(code)
    server=sp.Popen(['node','server.mjs'],cwd=d)
    try:
        time.sleep(1)
        assert server.poll() is None
        h={'Content-Type':'application/json'}
        def call(i,method,params):
            c=http.client.HTTPConnection('127.0.0.1',39483,timeout=55)
            c.request('POST','/mcp',json.dumps(dict(jsonrpc='2.0',id=i,method=method,params=params)),h)
            r=c.getresponse()
            data=r.read()
            return r,data
        r,_=call(1,'initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='test',version='1')))
        h['Mcp-Session-Id']=r.getheader('Mcp-Session-Id')
        c=http.client.HTTPConnection('127.0.0.1',39483)
        c.request('POST','/mcp',json.dumps(dict(jsonrpc='2.0',method='notifications/initialized',params={})),h)
        assert c.getresponse().status==202
        import concurrent.futures as cf
        initial=children()
        with cf.ThreadPoolExecutor(1) as ex:
            job=ex.submit(call,2,'tools/call',dict(name='leancert_check',arguments=dict(query='log2')))
            time.sleep(28)
            active=children()-initial
            print('active',len(active),flush=True)
            r,data=job.result()
        time.sleep(2)
        print('HTTP',r.status,data[:100],'remaining',children()-initial,flush=True)
        assert active and r.status==200 and not (children()-initial)
        result=json.loads(json.loads(data)['result']['content'][0]['text'])
        assert result['status']=='INCONCLUSIVE' and result['reason']=='PROOF_TIMEOUT'
        assert not result['execution_completed'] and not result['retry_automatically']
        with (root/'audit/.lean-proof.lock').open('a') as f:
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert not list((d/'runs').rglob('*.lean'))
        print('Lock released, no partial session proof')
    finally:
        server.terminate()
        server.wait(timeout=10)
