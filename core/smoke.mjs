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
let list=(await rpc('tools/list',{})).tools;console.log(list.map(t=>t.name));assert.equal(list.length,10);
let {world_id}=await call('create_world',{gravity_m_s2:9.81});
let r=await call('run_experiment',{world_id,time_s:2});console.log(r);assert(Math.abs(r.value+19.62)<0.001);
assert.equal((await call("run_experiment",{world_id,time_s:2})).run_id,r.run_id);
let ref={run_id:r.run_id};assert.deepEqual(await call('observe_state',ref),r);
assert.equal((await call('run_experiment',{world_id,time_s:-1})).status,'INVALID_RUN');
assert.equal((await call('equilibrium',{total_mol:4,k_eq:3})).value,3);
for(let [right,expected] of [[[1,2,0],true],[[2,2],false]])assert.equal((await call('verify_equation',{left:[1,2],right})).identity,expected);
let test={...ref,predictions:[0,1],tolerance:1};
assert.equal((await call('test_hypothesis',test)).state,'ModelMismatch');
assert.equal((await call('test_hypothesis',test)).status,'INVALID_RUN');
let saved=await call('save_discovery',ref);assert.equal(JSON.parse(readFileSync(saved.path)).status,'candidate');
for (const [engine,n] of [["symengine",4],["lean",0],["mujoco",100],["cantera",300],["rdkit",6]]) {const v=await call("scientific_engine",{engine,n});console.log(engine,v.value,v.elapsed_ms);assert.equal(v.status,"OK");}
let bayes=await call("test_hypothesis",{run_id:1,predictions:[3,4],sigma:1,tolerance:0.1});assert(Math.abs(bayes.posterior[0]-0.62245933)<1e-6);
const fall=await call("scientific_engine",{engine:"mujoco",n:100});assert.equal(fall.run_id,2);const query={run_id:fall.run_id,predictions:[-0.981,0],sigma:0.2,tolerance:0.01};assert((await call("test_hypothesis",query)).posterior[0]>0.99);assert.equal((await call("test_hypothesis",query)).status,"INVALID_RUN");
console.log('MCP smoke passed');
}finally{child.stdin.end();child.kill()}
