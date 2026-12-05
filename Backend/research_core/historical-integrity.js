/* Historical integrity contract v2. No broker, live state, clock or network access. */
((root)=>{
 'use strict';
 const STEP=300000;
 const time=value=>{if(typeof value==='number')return value;if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.000)?Z$/.test(value))return NaN;const t=Date.parse(value);return Number.isFinite(t)&&new Date(t).toISOString().slice(0,19)===value.slice(0,19)?t:NaN;};
 function parseUTCDate(value){const t=Date.parse(value+'T00:00:00Z');if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value)||!Number.isFinite(t)||new Date(t).toISOString().slice(0,10)!==value)throw Error('Invalid research date');return t;}
 function validate(rows){
  if(!Array.isArray(rows))throw Error('Candles must be an array');
  let previous=-Infinity;
  return Array.from(rows,(b,i)=>{if(!b||typeof b!=='object')throw Error('Invalid candle row at '+i);const t=time(b.timestamp);if(typeof b.timestamp!=='string'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.000)?Z$/.test(b.timestamp)||!Number.isFinite(t)||new Date(t).toISOString().slice(0,19)!==b.timestamp.slice(0,19))throw Error('Invalid candle timestamp at '+i);const v=['open','high','low','close'].map(k=>b[k]);
   if(!Number.isFinite(t)||t%STEP||t<=previous)throw Error('Invalid timestamp, duplicate or order at '+i);
   if(!v.every(x=>typeof x==='number'&&Number.isFinite(x)&&x>0)||b.high<Math.max(b.open,b.close,b.low)||b.low>Math.min(b.open,b.close))throw Error('Invalid OHLC at '+i);
   previous=t;return {...b,t};
  });
 }
 function aggregate(rows,minutes,cutoff=Infinity){
  if(!Number.isInteger(minutes)||minutes<5||minutes%5)throw Error('Invalid timeframe');
  const a=validate(rows),by=new Map(a.map((b,i)=>[b.t,{...b,sourceIndex:i}])),duration=minutes*60000,starts=[...new Set(a.map(b=>Math.floor(b.t/duration)*duration))],out=[];
  for(const t of starts){if(t+duration>cutoff)continue;const bars=[];for(let j=0;j<minutes/5;j++){const b=by.get(t+j*STEP);if(!b)break;bars.push(b);}if(bars.length!==minutes/5)continue;
   out.push({timestamp:new Date(t).toISOString(),availableAt:t+duration,open:bars[0].open,high:Math.max(...bars.map(b=>b.high)),low:Math.min(...bars.map(b=>b.low)),close:bars.at(-1).close,sourceIndex:bars.at(-1).sourceIndex});
  }return out;
 }
 function createCalendar(spec){
  const verified=spec?.verified===true;
  if(verified&&(!spec.id||!spec.source||!spec.evidence))throw Error('Verified calendar requires id, source and evidence');
  const begin=time(spec?.coverageStart),end=time(spec?.coverageEnd),sessions=(spec?.sessions||[]).map(s=>({...s,open:time(s.open),close:time(s.close),intervals:(s.intervals||[]).map(([a,b])=>[time(a),time(b)])})).sort((a,b)=>a.open-b.open);
  if(verified&&(!Number.isFinite(begin)||!Number.isFinite(end)||begin>=end||begin%STEP||end%STEP))throw Error('Invalid calendar coverage');
  const ids=new Set();let last=-Infinity;
  for(const s of sessions){if(!s.id||ids.has(s.id)||!Number.isFinite(s.open)||!Number.isFinite(s.close)||s.open%STEP||s.close%STEP||s.open>=s.close||s.open<last||s.open<begin||s.close>end||!s.intervals.length)throw Error('Invalid calendar session');ids.add(s.id);last=s.close;let prev=s.open;
   for(const [a,b] of s.intervals){if(!Number.isFinite(a)||!Number.isFinite(b)||a%STEP||b%STEP||a<prev||a>=b||b>s.close)throw Error('Invalid calendar interval');prev=b;}
  }
  const intervals=sessions.flatMap(s=>s.intervals);
  function status(t){if(!verified||t<begin||t>=end)return 'UNKNOWN';return intervals.some(([a,b])=>t>=a&&t<b)?'OPEN':'CLOSED';}
  function classifyInterval(from,to,observed){let missing=0,unknown=0,closed=0;
   if(to<=from)return {classification:'CONTIGUOUS',missingSlots:0};
   if(!verified)return {classification:'UNVERIFIED_GAP',missingSlots:null,calendarId:spec?.id||null};
   for(let t=from;t<to;t+=STEP){if(observed?.has(t))continue;const s=status(t);if(s==='UNKNOWN')unknown++;else if(s==='OPEN')missing++;else closed++;}
   return {classification:unknown?'UNVERIFIED_GAP':missing?'UNEXPECTED_MISSING':'SCHEDULED_CLOSURE',missingSlots:missing,unknownSlots:unknown,closedSlots:closed,calendarId:spec.id,evidence:spec.evidence};
  }
  const caches=new WeakMap();
  function previousTradingSession(at,rows){const current=sessions.find(s=>at>s.open&&at<=s.close)||sessions.find(s=>at===s.open);let previous=null;const bound=current?current.open:at;
   for(const s of sessions)if(s.close<=bound)previous=s;else break;
   if(!verified||!previous)return {complete:false,reason:verified?'NO_PREVIOUS_SESSION':'UNVERIFIED_CALENDAR'};
   let cache=caches.get(rows);if(!cache){cache={by:new Map(validate(rows).map(b=>[b.t,b])),summaries:new Map()};caches.set(rows,cache);}
   if(cache.summaries.has(previous.id))return {...cache.summaries.get(previous.id)};
   let expected=0,missing=0;const found=[];for(const [a,b]of previous.intervals)for(let t=a;t<b;t+=STEP){expected++;const candle=cache.by.get(t);if(candle)found.push(candle);else missing++;}
   const result={id:previous.id,complete:missing===0&&found.length>0,reason:missing?'MISSING_SESSION_CANDLES':null,count:found.length,expectedSlots:expected,missingSlots:missing,high:found.length?Math.max(...found.map(b=>b.high)):null,low:found.length?Math.min(...found.map(b=>b.low)):null,availableAt:previous.close,calendarId:spec.id};cache.summaries.set(previous.id,result);return {...result};
  }
  return {id:spec?.id||null,source:spec?.source||null,verified,status,classifyInterval,classifyGap:(previous,next)=>classifyInterval(previous+STEP,next),previousTradingSession};
 }
 function series(rows,minutes,calendar,cutoff){
  const a=aggregate(rows,minutes,cutoff),observed=new Set(rows.map(b=>time(b.timestamp)));let ema=0,atr=0,run=0;return a.map((b,i)=>{const p=a[i-1],gap=p&&time(b.timestamp)!==p.availableAt,continuity=gap?calendar.classifyInterval(p.availableAt,time(b.timestamp),observed).classification:'CONTIGUOUS',keep=!!p&&(!gap||continuity==='SCHEDULED_CLOSURE');
   run=keep?run+1:1;const tr=keep?Math.max(b.high-b.low,Math.abs(b.high-p.close),Math.abs(b.low-p.close)):b.high-b.low,priorATR=atr;
   atr=keep?atr+(tr-atr)/14:tr;ema=keep?ema+(b.close-ema)*2/21:b.close;
   return {...b,run,ema,atr,priorATR:keep?priorATR:0,continuity};
  });
 }
 root.NathauxHistoricalIntegrity={version:2,STEP,parseUTCDate,validate,aggregate,createCalendar,series,atrDefinition:'TR14: first-TR seed, alpha=1/14; prior close carried across verified closures',averageRangeName:'Mean high-low range (not ATR)'};
 if(typeof module==='object'&&module.exports)module.exports=root.NathauxHistoricalIntegrity;
})(typeof window!=='undefined'?window:typeof self!=='undefined'?self:globalThis);
