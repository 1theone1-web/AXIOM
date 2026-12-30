import {fileURLToPath} from 'node:url';
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {mkdtempSync,readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const child=spawn(process.argv[2]??fileURLToPath(new URL('../core/target/debug/axiom-core',import.meta.url)),process.argv.slice(3),{cwd:mkdtempSync('/tmp/axiom-'),stdio:['pipe','pipe','inherit']});
const lines=createInterface({input:child.stdout})[Symbol.asyncIterator]();
let id=0;
function send(method,params,request=true){child.stdin.write(JSON.stringify({jsonrpc:'2.0',method,params,...request?{id:++id}:{}})+'\n')}
async function rpc(method,params){send(method,params);let r=JSON.parse((await lines.next()).value);assert.equal(r.id,id);assert(!r.error,JSON.stringify(r));return r.result}
async function call(name,args){let r=await rpc('tools/call',{name,arguments:args});assert(!r.isError,JSON.stringify(r));return JSON.parse(r.content[0].text)}
try{
await rpc('initialize',{protocolVersion:'2025-06-18',capabilities:{},clientInfo:{name:'axiom-discovery',version:'1'}});
send('notifications/initialized',{},false);
const tools=(await rpc('tools/list',{})).tools;
assert.equal(new Set(tools.map(t=>t.name)).size,28);
const health=await call('health_check',{});
console.log('health',health.status,health.available,'workers');
assert.ok(health.workers.find(w=>w.engine==='bullet'&&w.status==='OK'));
const probe=await call("sensitivity_scan",{model:"fall",x:9.81,y:2,delta_x:.1,delta_y:.1});
assert.equal(probe.status,"COMPUTED");assert.ok(Math.abs(probe.baseline+19.62)<1e-5);console.log("Bullet scan",probe.baseline);
for(const c of JSON.parse(readFileSync(new URL('cases.json',import.meta.url)))){
 if(c.requires==='full'&&process.env.AXIOM_FULL!=='1')continue;
 if(c.requires==='arb'&&!health.arb_probe?.arb)continue;
 const r=await call(c.tool,c.arguments);
 assert.equal(r.status,c.status,JSON.stringify(r));
 if(c.value!==undefined)assert.equal(r.value,c.value);
 if(c.requires==='arb')assert.deepEqual(r.arb.bounds,[1,4]);
 if(c.requires==='full')assert.equal(r.trust.verification,'LOCAL_KERNEL');
 const replay=await call('replay_lab',{certificate:JSON.stringify(r)});
 assert.equal(replay.status,c.requires==='full'?'EXACT_MATCH':'MATCH');
 console.log(c.tool,r.status,replay.status);
}
}finally{child.stdin.end();child.kill()}
