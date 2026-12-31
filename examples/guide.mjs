import {fileURLToPath} from 'node:url';
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {mkdtempSync,readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const child=spawn(process.argv[2]??fileURLToPath(new URL('../core/target/debug/axiom-core',import.meta.url)),process.argv.slice(3),{cwd:mkdtempSync('/tmp/axiom-'),stdio:['pipe','pipe','inherit']});
const lines=createInterface({input:child.stdout})[Symbol.asyncIterator]();
let id=0;
function send(method,params,request=true){child.stdin.write(JSON.stringify({jsonrpc:'2.0',method,params,...request?{id:++id}:{}})+'\n')}
async function rpc(method,params){send(method,params);let r=JSON.parse((await lines.next()).value);assert.equal(r.id,id);assert(!r.error,JSON.stringify(r));return r.result}
async function call(name,args){let r=await rpc('tools/call',{name,arguments:args});assert(!r.isError,JSON.stringify(r));return JSON.parse(r.content[0].text)}
try{
await rpc('initialize',{protocolVersion:'2025-06-18',capabilities:{},clientInfo:{name:'axiom-discovery',version:'1'}});
send('notifications/initialized',{},false);
const tools=(await rpc('tools/list',{})).tools;
assert.equal(new Set(tools.map(t=>t.name)).size,28);
const guide=readFileSync(new URL('../llms.txt',import.meta.url),'utf8');
const cases=[...guide.matchAll(/^## (\w+)\nUse: .*\nLimit: .*\nInput: `(.+)`\nOutput: `(.+)`/gm)]
 .map(([,name,input,output])=>({name,args:JSON.parse(input),want:JSON.parse(output)}));
assert.deepEqual(cases.map(c=>c.name).sort(),tools.map(t=>t.name).sort());
const results={},failures=[],skips=[];
const optional=new Set(['prove_identity','replay_certificate','leancert_check','scientific_engine','audit_li','verify_li','verify_li_mpfr']);
const full=process.env.AXIOM_FULL==='1';
cases.sort((a,b)=>Number(a.name.startsWith('replay_'))-Number(b.name.startsWith('replay_')));
for(const {name,args,want} of cases){
 if(!full&&(optional.has(name)||(name==='interval_verify'&&!results.health_check?.arb_probe?.arb))){skips.push(name);continue}
 try{
  if(name==='replay_certificate')args.certificate=JSON.stringify(results.prove_identity);
  if(name==='replay_run')args.certificate=JSON.stringify(results.run_experiment.evidence);
  if(name==='replay_lab')args.certificate=JSON.stringify(results.quantity);
  if(name.startsWith('verify_li'))args.query=results.audit_li.path.split('/').pop();
  if(name==='su2_gevp')args.query=results.su2_signal.raw_sha256;
  const r=await call(name,args);
  results[name]=r;
  if(name==='health_check'){
   assert.ok(r.available>=3);
   assert.equal(r.status,r.available===8?'OK':'DEGRADED');
  }else for(const [k,v] of Object.entries(want))assert.deepEqual(r[k],v);
  if(name==='leancert_check')assert.equal(r.trust.verification,'LOCAL_KERNEL');
  if(name.startsWith('su2_'))assert.equal(r.execution,'OK');
  console.log('PASS',name);
 }catch(e){failures.push(name);console.error('FAIL',name,e.message.slice(0,180))}
}
console.log(JSON.stringify({passed:28-failures.length-skips.length,failures,skips}));
if(failures.length)process.exitCode=1;
}finally{child.stdin.end();child.kill()}
