"""Validate all guide inputs against the running MCP server (requires jsonschema)."""
import json,re,subprocess,sys
from pathlib import Path
import jsonschema
doc=(Path(__file__).resolve().parents[1]/'llms.txt').read_text()
cases=re.findall(r'^## (\w+)\nUse: [^\n]+\nLimit: [^\n]+\nInput: `(.+)`\nOutput: `(.+)`',doc,re.M)
def request(method,params,i=None):
    return json.dumps(dict(jsonrpc='2.0',method=method,params=params,**({'id':i} if i else {})))
lines=[request('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='guide',version='1')),1),request('notifications/initialized',{}),request('tools/list',{},2)]
with subprocess.Popen(sys.argv[1:],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
    for line in lines:
        p.stdin.write(line+'\n')
        p.stdin.flush()
        if 'initialized' not in line:
            reply=json.loads(p.stdout.readline())
    schemas={t['name']:t['inputSchema'] for t in reply['result']['tools']}
    p.stdin.close()
assert len(cases)==len(schemas)==28
assert {k for k,_,_ in cases}==set(schemas)
for name,args,result in cases:
    jsonschema.validate(json.loads(args),schemas[name])
    assert isinstance(json.loads(result),dict)
print('28 tool names, inputs and JSON output fragments checked')
