import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {mkdtempSync,readFileSync,readdirSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const work=mkdtempSync('/tmp/bench-');const child=spawn(process.cwd()+'/target/debug/axiom-core',[],{cwd:work,env:{...process.env,PATH:work+":"+process.env.PATH},stdio:['pipe','pipe','inherit']});
const lines=createInterface({input:child.stdout})[Symbol.asyncIterator]();
let id=0;
function send(method,params,request=true){child.stdin.write(JSON.stringify({jsonrpc:'2.0',method,params,...request?{id:++id}:{}})+'\n')}
async function rpc(method,params){send(method,params);let r=JSON.parse((await lines.next()).value);assert.equal(r.id,id);assert(!r.error,JSON.stringify(r));return r.result}
async function call(name,args){let r=await rpc('tools/call',{name,arguments:args});assert(!r.isError,JSON.stringify(r));return JSON.parse(r.content[0].text)}
try{
await rpc('initialize',{protocolVersion:'2025-06-18',capabilities:{},clientInfo:{name:'test',version:'1'}});
send('notifications/initialized',{},false);
let list=(await rpc('tools/list',{})).tools;console.log(list.map(t=>t.name));assert.equal(list.length,10);
const stub=work+'/z3';
const q={left:[1],right:[1]};
for(const body of ['kill -SEGV $$','exec sleep 24']){
 writeFileSync(stub,'#!/bin/sh\ncat >/dev/null\n'+body+'\n',{mode:0o700});
 assert.equal((await call('verify_equation',q)).status,'INVALID_RUN');
 assert.equal((await call('scientific_engine',{engine:'rdkit',n:6})).status,'OK');
}
const log=readFileSync(work+'/'+readdirSync(work).find(x=>x.startsWith('axiom-'))+'/workers.jsonl','utf8').trim().split('\n').map(x=>JSON.parse(x)).filter(x=>x.engine==='z3');
console.log(log);assert.equal(log[0].native_signal,11);assert.equal(log[1].metrics.timed_out,true);
}finally{child.stdin.end();child.kill()}
