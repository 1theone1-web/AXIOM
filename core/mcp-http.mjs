import http from 'node:http';
import {spawn} from 'node:child_process';
import {randomUUID} from 'node:crypto';
import {createInterface} from 'node:readline';
import {mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('.',import.meta.url)),sessions=new Map();
mkdirSync(root+'runs',{recursive:true,mode:0o700});
function open(){
 const key=randomUUID(),child=spawn(root+'target/'+(process.env.AXIOM_BUILD_PROFILE==='release'?'release':'debug')+'/axiom-core',[],{cwd:root+'runs',detached:true,stdio:['pipe','pipe','inherit']});
 const pending=new Map();
 let timer,closed=false;
 function idle(){
  clearTimeout(timer);
  if(!closed&&!pending.size)timer=setTimeout(session.close,60000);
 }
 const session={key,pending,close(){
  if(closed)return;
  closed=true;clearTimeout(timer);
  sessions.delete(key);child.stdin.end();if(child.pid)try{process.kill(-child.pid,'SIGTERM')}catch(e){if(e.code!=='ESRCH')throw e}
  for(const f of [...pending.values()])f(null);
 },send(msg){
  clearTimeout(timer);
  if(!('id' in msg)){child.stdin.write(JSON.stringify(msg)+'\n');idle();return}
  return new Promise(resolve=>{
   const longCheck=["leancert_check","replay_lab"].includes(msg.params?.name);
   const timer=setTimeout(()=>{
    if(longCheck){
     const proof=msg.params.name==='leancert_check';
     let replay=false;
     if(!proof)try{replay=JSON.parse(msg.params.arguments.certificate)?.replay?.tool==='leancert_check'}catch{}
     const status={status:'INCONCLUSIVE',reason:proof||replay?'PROOF_TIMEOUT':'REPLAY_TIMEOUT',
       stage:'HTTP',execution_completed:false,retry_automatically:false,verification:'UNVERIFIED'};
     pending.get(msg.id)?.({jsonrpc:'2.0',id:msg.id,result:{content:[{type:'text',text:JSON.stringify(status)}]}});
    }
    session.close();
   },longCheck?290000:240000);
   pending.set(msg.id,v=>{clearTimeout(timer);pending.delete(msg.id);idle();resolve(v)});
   child.stdin.write(JSON.stringify(msg)+'\n');
  });
 }};
 child.once('error',session.close);child.once('exit',session.close);child.stdin.on('error',session.close);
 createInterface({input:child.stdout}).on('line',line=>{
  try{const msg=JSON.parse(line);pending.get(msg.id)?.(msg)}catch{session.close()}
 });
 sessions.set(key,session);return session
}

const server=http.createServer(async(req,res)=>{
 const finish=(status,v)=>{res.writeHead(status,{'content-type':'application/json','cache-control':'no-store'});res.end(v?JSON.stringify(v):'')};
 if(req.headers.host!=='127.0.0.1:38472'||req.headers.origin)return finish(403);
 if(req.url==='/health'&&req.method==='GET')return finish(200,{service:'axiom-mcp',cores:sessions.size,active:[...sessions.values()].reduce((a,s)=>a+s.pending.size,0),idle_seconds:60});
 if(req.url!=='/mcp')return finish(404);
 let s=sessions.get(req.headers['mcp-session-id']);
 if(req.method==='DELETE'){if(!s)return finish(404);if(s.pending.size)return finish(409);s.close();return finish(204)}
 if(req.method!=='POST'){res.setHeader('Allow','POST, DELETE');return finish(405)}
 if(!req.headers['content-type']?.startsWith('application/json'))return finish(415);
 let msg;
 try{let text='';req.setEncoding('utf8');for await(const chunk of req){text+=chunk;if(text.length>65536)return finish(413)}msg=JSON.parse(text)}catch{return finish(400)}
 if(msg?.jsonrpc!=='2.0'||typeof msg.method!=='string'||('id' in msg&&!['number','string'].includes(typeof msg.id)))return finish(400);
 if(msg.method==='initialize'){
  if(!('id' in msg))return finish(400);
  if(sessions.size>=12)return finish(503);
  s=open();res.setHeader('Mcp-Session-Id',s.key)
 }
 if(!s)return finish(404);
 if(s.pending.size>=2||s.pending.has(msg.id))return finish(429);
 if(msg.method==='ping')return finish(200,{jsonrpc:'2.0',id:msg.id,result:{}});
 const reply=await s.send(msg);
 if(!('id' in msg))return finish(202);
 if(msg.method==='initialize'&&!reply?.result)s.close();
 finish(reply?200:502,reply)
});
server.listen(38472,'127.0.0.1');
process.on('SIGTERM',()=>{server.close();for(const s of sessions.values())s.close()});
