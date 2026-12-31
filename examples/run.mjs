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
const health=await call('health_check',{});
let passed=0,failed=0,skipped=0;
async function test(name,check){
 try{await check();passed++;console.error('PASS',name)}
 catch(e){failed++;console.error('FAIL',name,e.message.slice(0,300))}
}
for(const name of ['bullet','ginac','z3']){
 await test(name,()=>assert.ok(health.workers.some(w=>w.engine===name&&w.status==='OK')));
}
for(const name of ['ucon','numpy']){
 await test(name,()=>assert.equal(health.python_dependencies?.[name]?.status,'OK',name+' unavailable. Check doctor and README prerequisites.'));
}
await test('Bullet scan',async()=>{
 const probe=await call('sensitivity_scan',{model:'fall',x:9.81,y:2,delta_x:.1,delta_y:.1});
 assert.equal(probe.status,'COMPUTED');assert.ok(Math.abs(probe.baseline+19.62)<1e-5);
});
for(const c of JSON.parse(readFileSync(new URL('cases.json',import.meta.url)))){
 if((c.requires==='full'&&process.env.AXIOM_FULL!=='1')||(c.requires==='arb'&&!health.arb_probe?.arb&&process.env.AXIOM_FULL!=='1')){
   skipped++;console.error('SKIP',c.tool);continue;
 }
 await test(c.tool+' '+c.status,async()=>{
  const r=await call(c.tool,c.arguments);
  assert.equal(r.status,c.status,JSON.stringify(r));
  if(c.value!==undefined)assert.equal(r.value,c.value);
  if(c.requires==='arb')assert.deepEqual(r.arb.bounds,[1,4]);
  if(c.requires==='full')assert.equal(r.trust.verification,'LOCAL_KERNEL');
  const replay=await call('replay_lab',{certificate:JSON.stringify(r)});
  assert.equal(replay.status,c.requires==='full'?'EXACT_MATCH':'MATCH');
 });
}
console.error(JSON.stringify({passed,failed,skipped}));
if(failed){process.exitCode=1;console.log('AXIOM CORE FAILED')}
else console.log('AXIOM CORE OK | tools=28 | workers=3/3 | units=OK | replay=OK');
}finally{child.stdin.end();child.kill()}
