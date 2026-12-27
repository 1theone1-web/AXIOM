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
const fs=await import('node:fs');
const root='audit/runs-signal/';
const keys=fs.readdirSync(root).filter(k=>{
 const doc=JSON.parse(readFileSync(root+k+'/report.json'));
 return doc.parameters || doc.replay?.arguments.beta===2.3;
}).sort();
const results=[];
for(const query of keys){
 const r=await call('su2_gevp',{query});
 assert.equal(r.execution,'OK');assert.equal(r.status,'INCONCLUSIVE');
 assert.equal(r.m2_over_m0,null);
 console.log(r.parameters.seed,Object.values(r.channels).map(c=>[c.common_pairs,Object.values(c.trials).filter(v=>v.pairs.length).length]));
 results.push(r);
}
for(const altered of [false,true]){
 const r=results[0];
 const certificate=JSON.stringify(altered?{...r,status:'PROVED'}:r);
 assert.equal((await call('replay_lab',{certificate})).status,altered?'MISMATCH':'MATCH');
}
for(const query of ['../','0'.repeat(64)])assert.equal((await call('su2_gevp',{query})).status,'INVALID_RUN');
fs.mkdirSync('runs',{recursive:true});
fs.writeFileSync('runs/gevp.json',JSON.stringify(results,null,2));
console.log('GEVP MCP checks passed',results.length);
}finally{child.stdin.end();child.kill()}
