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
const prove=query=>call('prove_identity',{query});
const replay=v=>call('replay_certificate',{certificate:JSON.stringify(v)});
const cert=await prove("أثبت أن (س+١)² يساوي س²+٢س+١");
console.log(cert);assert.equal(cert.status,"PROVED");
const fs=await import("node:fs");fs.writeFileSync("identity.json",JSON.stringify(cert,null,2));fs.writeFileSync("identity.lean",cert.lean_source);
assert.equal((await replay(cert)).verified,true);
assert.equal((await replay({...cert,lean_source:"sorry"})).verified,false);
const bad=await prove("Prove (x+1)^2=x^2+1");console.log(bad);assert.equal(bad.status,"REFUTED");assert.equal(bad.counterexample.x,1);assert.equal((await replay(bad)).verified,true);
assert.equal((await prove("prove x=x; sorry")).status,"UNSUPPORTED");
assert.equal((await prove("prove (x-2)^3=x^3-6x^2+12x-8")).status,"PROVED");
console.log("Proof tests passed")
}finally{child.stdin.end();child.kill()}
