import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {mkdtempSync,readFileSync,readdirSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const work=mkdtempSync('/tmp/bench-');const child=spawn(process.cwd()+'/target/debug/axiom-core',[],{cwd:work,stdio:['pipe','pipe','inherit']});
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
for(let i=0;i<6;i++){
 await call("run_experiment",{world_id,time_s:1});
 await call("verify_equation",{left:[1,0,-3,0,1],right:[1,0,-3,0,1,0]});
 for(let [engine,n] of [['symengine',30],['mujoco',1000],['rdkit',6],['cantera',300],['lean',0]]){
 let v=await call('scientific_engine',{engine,n});assert.equal(v.status,'OK')
 }}
let records=readFileSync(work+'/'+readdirSync(work)[0]+'/workers.jsonl','utf8').trim().split('\n').map(x=>JSON.parse(x));
assert.equal(records.length,48);assert(records.every(x=>x.status==='OK'));
writeFileSync('measurements.json',JSON.stringify(records,null,2));
let csv='engine,first_ms,median_next_5_ms,max_peak_MiB,median_cpu_ms,median_cpu_percent\n';
for(let name of new Set(records.map(x=>x.engine))){
 let all=records.filter(x=>x.engine===name).map(x=>x.metrics);
 const median=k=>all.slice(1).map(x=>x[k]).sort((a,b)=>a-b)[2];
 csv+=name+','+[all[0].wall_ms,median('wall_ms'),Math.max(...all.map(x=>x.peak_kib))/1024,median('cpu_ms'),median('cpu_percent')].map(x=>x.toFixed(2)).join(',')+'\n';
}
console.log(csv);writeFileSync('benchmark.csv',csv);
}finally{child.stdin.end();child.kill()}
