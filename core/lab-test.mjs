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
const reports=[];
async function test(name,tool,input,expected){
 const report=await call(tool,input);
 for(const [key,value] of Object.entries(expected))assert.deepEqual(report[key],value,name+' '+key);
 if(report.status!=='INVALID_RUN'){
  for(const altered of [false,true]){
   const certificate=JSON.stringify(altered?{...report,status:'changed'}:report);
   const r=await call('replay_lab',{certificate});
   assert.equal(r.status,altered?'MISMATCH':'MATCH',name+' replay');
  }
 }
 reports.push({name,report});
 return report;
}
const audit=(name,identities,status)=>test(name,'audit_identities',{identities},{status});
await audit('هويتان من أمثلة ماسلانكا',['x^4-4*x^2+2=(x^2-2)^2-2','-x^5+5*x^3-5*x=-x*(x^4-5*x^2+5)'],'PROVED');
const mixed=await audit('خطأ مقصود وصيغة غير مدعومة',['(x+y)^2=x^2+y^2','x^33=x','x*y=y*x'],'REFUTED');
assert.equal(mixed.rows[0].left,'4');assert.equal(mixed.rows[0].right,'2');assert.equal(mixed.counts.UNSUPPORTED,1);
await audit('منع تعميم النجاح',['x=x','1/x=1'],'INCONCLUSIVE');
await audit('هوية متعددة المتغيرات',['(x-y)*(x+y)=x^2-y^2','س*ص=ص*س'],'PROVED');
await audit('قائمة فارغة',[],'INVALID_RUN');
await audit('رفض نص تنفيذي',['x=x; sorry'],'INCONCLUSIVE');
const series=(name,values,extra,expected)=>test(name,'analyze_convergence',{steps:[1,.5,.25,.125],values,tolerance:.01,...extra},expected);
await series('تقلص من الرتبة الثانية',[4,3.25,3.0625,3.015625],{target:3},{trend:'CONTRACTING',observed_order:2,richardson_estimate:3,status:'INCONCLUSIVE',target_at_finest:'OUTSIDE'});
await series('استقرار بعيد عن الهدف',[4,4,4,4],{target:3},{trend:'FLAT',status:'OBSERVED',target_at_finest:'OUTSIDE'});
await series('تذبذب',[1,-.5,.25,-.125],{},{trend:'OSCILLATING',richardson_estimate:null});
await series('تباعد',[1,2,4,8],{},{trend:'GROWING',status:'INCONCLUSIVE'});
await series('فواصل واسعة',[1,1,1,1],{errors:[.05,.05,.05,.05],target:1},{status:'INCONCLUSIVE',target_at_finest:'UNCERTAIN'});
await series('تغير نسبة التنقيح',[4,3.25,3.0625,3.015625],{steps:[1,.5,.2,.1]},{richardson_estimate:null});
await series('ثبات ضمن السماحية',[1.004,1.002,1.001,1.0005],{target:1},{target_at_finest:'WITHIN',stable_last_four:true});
for(const extra of [{steps:[1,1,.5,.1]},{steps:[1,.5,.2,0]},{errors:[0,0,0,-1]},{errors:[0]},{tolerance:0}]){
 await series('رفض مدخل غير صالح',[1,1,1,1],extra,{status:'INVALID_RUN'});
}
const fs=await import('node:fs');fs.mkdirSync('runs',{recursive:true});
fs.writeFileSync('runs/lab-tests.json',JSON.stringify(reports,null,2));
console.log(reports.length,'lab cases passed');
}finally{child.stdin.end();child.kill()}
