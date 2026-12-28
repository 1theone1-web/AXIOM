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
const q=(op,a,b)=>call('quantity',{op,a,b});
const d=(equation,bindings)=>call('check_dimensions',{equation,bindings});
assert.equal((await q('div','100 m','10 s')).value,10);
assert.equal((await q('parse','1.234 ± 0.005 m')).uncertainty,.005);
assert.equal((await q('convert','1.234 ± 0.005 m','cm')).uncertainty,.5);
assert.equal((await q('constant','G')).uncertainty,1.5e-15);
assert.equal((await q('add','1 m','10 cm')).value,1.1);
assert.equal((await q('sub','1 m','1 s')).status,'DIMENSION_MISMATCH');
assert.equal((await q('convert','1 kg','s')).status,'DIMENSION_MISMATCH');
assert.equal((await q('div','1 m','0 s')).status,'INVALID_RUN');
assert.equal((await q('parse','100 unknownunit')).status,'INVALID_RUN');
const args={F:'N',m:'kg',a:'m/s^2'};
const good=await d('F=m*a',args);
assert.equal(good.status,'DIMENSIONALLY_CONSISTENT');
assert.equal((await d('F=m+a',args)).status,'DIMENSION_MISMATCH');
assert.equal((await d('F=2*m*a',args)).status,'DIMENSIONALLY_CONSISTENT');
assert.equal((await d('E=m*c^2',{E:'J',m:'kg',c:'m/s'})).status,'DIMENSIONALLY_CONSISTENT');
assert.equal((await d('F=eval(m)',args)).status,'INVALID_RUN');
assert.equal((await d('F=z',args)).status,'INVALID_RUN');
for(const altered of [true,false]){
 const certificate=JSON.stringify(altered?{...good,status:'PROVED'}:good);
 assert.equal((await call('replay_lab',{certificate})).status,altered?'MISMATCH':'MATCH');
}
assert.equal((await call('leancert_check',{query:'sorry'})).status,'INVALID_RUN');
const ext={status:"PROVED",trust:{verification:"LOCAL_KERNEL"},replay:{schema:"axiom.lab.v1",tool:"leancert_check",arguments:{query:"0".repeat(64)}}};
const imported=await call("replay_lab",{certificate:JSON.stringify(ext)});
assert.equal(imported.verification,"UNVERIFIED");assert.equal(imported.status,"INVALID_CERTIFICATE");
console.log('18 unit and guard checks passed');
}finally{child.stdin.end();child.kill()}
