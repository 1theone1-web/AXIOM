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
const runs=[];
const input={space:4,time:8,beta:2.3,seed:42,warmup:320,samples:192,stride:3,hot:false};
for(const bad of [{space:5},{time:0},{beta:-1},{samples:33},{stride:0},{warmup:401}]){
 assert.equal((await call('su2_signal',{...input,...bad})).status,'INVALID_RUN');
}
for(const space of [4,6])for(const hot of [false,true]){
 const p={...input,space,hot,time:space*2,seed:42+space+Number(hot)};
 const r=await call('su2_signal',p);
 assert.equal(r.execution,'OK');assert.equal(r.status,'INCONCLUSIVE');
 assert.equal(r.m2_over_m0,null);assert.equal(r.checks.length,7);
 assert.ok(r.acceptance>0&&r.acceptance<1);
 for(const c of Object.values(r.ape.channels))assert.equal(c.connected.length,space+1);
 console.log(space,hot,r.raw.loops['1x1'],r.raw.plaquette_se,r.acceptance);
 const old=JSON.parse(readFileSync('runs/su2-pilot.json'))[runs.length];assert.deepEqual(r.raw.loops,old.loops);for(const key of Object.keys(old.channels))assert.deepEqual(r.raw.channels[key].connected,old.channels[key].connected);
 runs.push(r);
}
for(const altered of [false,true]){
 const certificate=JSON.stringify(altered?{...runs[0],acceptance:0}:runs[0]);
 assert.equal((await call('replay_lab',{certificate})).status,altered?'MISMATCH':'MATCH');
}
const zero=await call('su2_signal',{...input,beta:0,hot:true});
assert.equal(zero.acceptance,1);assert.ok(Math.abs(zero.raw.loops['1x1'])<0.03);
const fs=await import('node:fs');
fs.writeFileSync('runs/su2-signal.json',JSON.stringify(runs,null,2));
console.log('SU2 signal tests passed');
}finally{child.stdin.end();child.kill()}
