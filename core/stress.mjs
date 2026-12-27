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
const tests=[];
function check(name,pass,actual){
 tests.push({name,pass:!!pass});
 if(!pass)console.error(name,JSON.stringify(actual).slice(0,320));
}
async function replay(name,r){
 const e=r.evidence;
 check(name+' evidence', r.evidence_saved===true&&e?.payload?.value===r.value&&e?.kind && (e.kind==='FORMAL_PROOF')===(name==='lean'),r);
 if(!e)return;
 const run=async cert=>call('replay_run',{certificate:JSON.stringify(cert)});
 const result=await run(e);
 check(name+' replay',result.status==='MATCH',result);
 const changed=await run({...e,payload:{...e.payload,value:'altered'}});
 check(name+' altered',changed.status==='MISMATCH',changed);
}
for(const [engine,min,max] of [['mujoco',1,10000],['cantera',300,3000],['symengine',1,40],['rdkit',1,118],['lean',0,0]]){
 for(const n of new Set([0,min,max,max+1])){
  const r=await call('scientific_engine',{engine,n});
  const valid=n>=min&&n<=max;
  check(engine+' '+n,r.status===(valid?'OK':'INVALID_RUN')&&(valid||!r.evidence),r);
  if(n===min)await replay(engine,r);
 }
}
for(const engine of ['unknown','bullet','lean_identity'])check(engine,(await call('scientific_engine',{engine,n:0})).status==='INVALID_RUN');
for(const g of [-1,0,9.81,100,101]){
 const w=await call('create_world',{gravity_m_s2:g});
 if(g<0||g>100){check('invalid gravity '+g,w.status==='INVALID_RUN');continue}
 for(const time_s of [0,.001,2,60,61]){
  const r=await call('run_experiment',{world_id:w.world_id,time_s});
  check('fall '+g+' '+time_s,time_s<=0||time_s>60?r.status==='INVALID_RUN':Math.abs(r.value+g*time_s)<1e-4*(1+g*time_s),r);
  if(time_s===2)await replay('fall '+g,r);
 }
}
for(const k_eq of [0,1e-12,3,1e12,1e13]){
 const r=await call('equilibrium',{total_mol:4,k_eq});
 if(k_eq>0&&k_eq<=1e12)await replay('equilibrium '+k_eq,r);
 else check('invalid equilibrium '+k_eq,r.status==='INVALID_RUN');
}
for(const query of ['(x+y)^2=x^2+2*x*y+y^2','x*y=0','x^32=x^16*x^16']){
 const a=await call('prove_identity',{query});
 check(query,a.status===(query==='x*y=0'?'REFUTED':'PROVED')&&a.lean===false,a);
 for(const altered of [false,true]){
  const r=await call('replay_certificate',{certificate:JSON.stringify(altered?{...a,formal:'0=1'}:a)});
  check(query+' replay '+altered,r.verified===!altered,r);
 }
}
const failures=tests.filter(x=>!x.pass);
console.log(tests.length,'checks',failures.length,'failed');
const fs=await import('node:fs');
fs.mkdirSync('runs',{recursive:true});
fs.writeFileSync('runs/stress.json',JSON.stringify({date:new Date(),tests,failures},null,2));
if(failures.length)process.exitCode=1;
}finally{child.stdin.end();child.kill()}
