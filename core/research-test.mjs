import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {mkdtempSync,readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const child=spawn(process.cwd()+'/target/debug/axiom-core',[],{cwd:mkdtempSync('/tmp/axiom-'),stdio:['pipe','pipe','inherit']});
const lines=createInterface({input:child.stdout})[Symbol.asyncIterator]();
let id=0;
function send(method,params,request=true){child.stdin.write(JSON.stringify({jsonrpc:'2.0',method,params,...request?{id:++id}:{}})+'\n')}
async function rpc(method,params){send(method,params);let r=JSON.parse((await lines.next()).value);assert.equal(r.id,id);assert(!r.error,JSON.stringify(r));return r.result}
async function call(name,args){let r=await rpc('tools/call',{name,arguments:args});assert(!r.isError,JSON.stringify(r));return JSON.parse(r.content[0].text)}
try{
await rpc('initialize',{protocolVersion:'2025-06-18',capabilities:{},clientInfo:{name:'test',version:'1'}});
send('notifications/initialized',{},false);
let list=(await rpc('tools/list',{})).tools;console.log(list.map(t=>t.name));assert.equal(list.length,28);
const scan={model:'fall',x:9.81,y:2,delta_x:.1,delta_y:.1};
const s=await call('sensitivity_scan',scan);
assert.equal(s.ranking[0].axis,'y');
assert.ok(Math.abs(s.ranking[0].derivative+9.81)<1e-7);
assert.equal((await call('sensitivity_scan',{...scan,delta_y:0})).status,'INVALID_RUN');
const eq={model:'equilibrium',x:1,y:2,delta_x:.01,delta_y:.01};
for (let [tolerance,status] of [[.1,'STABLE_ON_GRID'],[.001,'SENSITIVE_ON_GRID'],[0,'INCONCLUSIVE']]){
 const r=await call('robustness_check',{...eq,tolerance});
 assert.equal(r.status,status);assert.equal(r.rows.length,9);
}
assert.equal((await call('robustness_check',{...scan,tolerance:2})).status,'STABLE_ON_GRID');
const graph={kind:'line',x:[1,2],series:[[3,4]],labels:['test'],x_label:'s',y_label:'m'};
for(let kind of ['line','scatter','heatmap'])assert.equal((await call('plot_spec',{...graph,kind})).status,'EXPORTED');
assert.equal((await call('plot_spec',{...graph,x:[1]})).status,'INVALID_RUN');
assert.equal((await call('replay_lab',{certificate:JSON.stringify(s)})).status,'MATCH');
const h=await call('health_check',{});
console.log(JSON.stringify(h));
assert.equal(h.workers.length,8);assert.ok(h.arb_probe);
assert.ok(h.workers.find(w=>w.engine==='bullet').status==='OK');
console.log('research passed')
}finally{child.kill()}
