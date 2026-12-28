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
assert.equal((await call('verify_li',{query:'../'})).status,'INVALID_ID');
const result=await call('verify_li',{query:process.argv[2]});
console.log(result);
const independent=await call("verify_li_mpfr",{query:process.argv[2]});
console.log(independent);
assert.equal(independent.status,"CONTAINED");
assert.equal(independent.contained,100);
assert.equal(result.status,'VERIFIED');
const cert=await call("leancert_check",{query:process.argv[2]});
assert.equal(cert.status,"PROVED");
assert.equal(cert.count,100);
assert.equal((await call("replay_lab",{certificate:JSON.stringify(cert)})).status,"EXACT_MATCH");
} finally {child.kill()}
