'use strict';
// Trusted immutable bootstrap. No dynamic code, caller-selected modules or paths.
let input='';
process.stdin.setEncoding('utf8');
process.stdin.on('data',chunk=>{input+=chunk;if(Buffer.byteLength(input)>1*1024*1024){process.exitCode=2;process.stdin.destroy();}});
process.stdin.on('end',async()=>{
 try {
  const request=JSON.parse(input);
  globalThis.self=globalThis;globalThis.window=globalThis;
  // Browser globals are retained for unchanged legacy signal extraction dependencies.
  require('./research-rational.js');require('./research-execution.js');require('./historical-integrity.js');
  require('./manual-replay-indicator.js');require('./integrity-backtest.js');
  require('./research-strategies.js');const registry=require('./research-controlled.js');
  if(typeof registry.runRequest!=='function')throw Error('Canonical registry export missing');
  const result=await Promise.resolve(registry.runRequest(request));
  process.stdout.write(JSON.stringify(result));
 }catch(error){process.stdout.write(JSON.stringify({error:{code:'RESEARCH_CORE_REJECTED',message:String(error?.message||'Invalid research request').slice(0,240)}}));process.exitCode=2;}
});
