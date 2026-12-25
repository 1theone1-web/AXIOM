const url='http://127.0.0.1:38472/mcp';
let id=0;
const headers={'Content-Type':'application/json',Accept:'application/json, text/event-stream'};
async function rpc(method,params={},notice=false){
 const r=await fetch(url,{method:'POST',headers,body:JSON.stringify({jsonrpc:'2.0',method,params,...notice?{}:{id:++id}})});
 if(!r.ok)throw Error('HTTP '+r.status);
 if(notice)return;
 if(method==='initialize')headers['Mcp-Session-Id']=r.headers.get('mcp-session-id');
 const reply=await r.json();if(reply.error)throw Error(JSON.stringify(reply.error));return reply.result
}
try{
 await rpc('initialize',{protocolVersion:'2025-06-18',clientInfo:{name:'axiom-skill',version:'1'},capabilities:{}});
 await rpc('notifications/initialized',{},true);
 const [tool='list',args='{}']=process.argv.slice(2);
 if(tool==='list')console.log((await rpc('tools/list')).tools.map(x=>x.name).join('\n'));
 else for(const [name,input] of tool==='batch'?JSON.parse(args):[[tool,JSON.parse(args)]]){
 const result=await rpc('tools/call',{name,arguments:input});console.log(result.content[0].text);if(result.isError)process.exitCode=1;
 }
}finally{if(headers['Mcp-Session-Id'])await fetch(url,{method:'DELETE',headers})}
