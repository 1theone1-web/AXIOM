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
const check=(op,a,b)=>call('interval_verify',{op,a,b});
const cases=[
 ['sqr',[-1,1],undefined,[0,1]],
 ['sqr',[1,2],undefined,[1,4]],
 ['sqrt',[0,4],undefined,[0,2]],
 ['add',[-1,2],[3,4],[2,6]],
 ['sub',[-1,2],[3,4],[-5,-1]],
 ['mul',[-1,1],[-1,1],[-1,1]],
 ['div',[1,1],[3,3],[1/3,0.33333333333333337]],
 ['div',[1,2],[-2,-1],[-2,-0.5]],
 ['div',[Number.MIN_VALUE,Number.MIN_VALUE],[2,2],[0,Number.MIN_VALUE]]
];
for(const [op,a,b,expected] of cases){
 const r=await check(op,a,b);
 assert.equal(r.status,'MATCH',JSON.stringify(r));
 assert.ok(r.maryada.bounds.every((v,i)=>v===expected[i]));
 assert.ok(r.arb.bounds.every((v,i)=>v===expected[i]));
}
const whole=await check('div',[1,2],[-1,1]);
assert.equal(whole.status,'INCONCLUSIVE');
assert.equal(whole.maryada.kind,'ENTIRE');
assert.deepEqual(whole.maryada.bounds,['-inf','+inf']);
assert.equal((await check('div',[1,2],[0,0])).maryada.kind,'EMPTY');
assert.equal((await check('sqrt',[-1,4])).reason,'PARTIAL_DOMAIN');
assert.equal((await check('sqrt',[-2,-1])).maryada.kind,'EMPTY');
assert.equal((await check('add',[Number.MAX_VALUE,Number.MAX_VALUE],[1,1])).reason,'BINARY64_OVERFLOW');
for(const args of [['add',[1,2]],['sqrt',[1,2],[1,2]],['sqr',[2,1]],['unknown',[1,2],[1,2]]]){
 assert.equal((await check(...args)).status,'INVALID_RUN');
}
const cert=await check('sqr',[-2,4]);
for(const altered of [false,true]){
 const certificate=JSON.stringify(altered?{...cert,status:'PROVED'}:cert);
 assert.equal((await call('replay_lab',{certificate})).status,altered?'MISMATCH':'MATCH');
}
console.log('20 interval cases passed');
}finally{child.stdin.end();child.kill()}
