/* Pure research execution. No network, database, broker, clock, or strategy conditions. */
(function(root){
'use strict';
const VERSION='research-execution/4-exact-boundaries',STEP=300000,clone=x=>JSON.parse(JSON.stringify(x));
const R=root.NathauxResearchRational||(typeof require==='function'?require('./research-rational.js'):null);if(!R)throw Error('Research rational arithmetic module required');
function finite(x){return typeof x==='number'&&Number.isFinite(x);}
function candle(raw){
 if(!raw||typeof raw.timestamp!=='string'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.000)?Z$/.test(raw.timestamp))throw Error('Invalid candle timestamp');
 const t=Date.parse(raw.timestamp);if(!Number.isFinite(t)||t%STEP||new Date(t).toISOString().slice(0,19)!==raw.timestamp.slice(0,19))throw Error('Invalid candle timestamp');
 if(!['open','high','low','close'].every(k=>finite(raw[k])&&raw[k]>0)||raw.high<Math.max(raw.open,raw.close,raw.low)||raw.low>Math.min(raw.open,raw.close))throw Error('Invalid OHLC');
 return {...raw,t};
}
function resolveBar(p,raw,openingOnly=false){const b=candle(raw);if(p.side*(b.open-p.stop)<=0)return {price:b.open,time:b.t,reason:'OPENING_STOP',precision:'EXACT_OPEN'};if(p.target!==null&&p.side*(b.open-p.target)>=0)return {price:p.target,time:b.t,reason:'OPENING_TARGET',precision:'EXACT_OPEN'};if(openingOnly)return null;const sl=p.side===1?b.low<=p.stop:b.high>=p.stop,tp=p.target!==null&&(p.side===1?b.high>=p.target:b.low<=p.target);return sl||tp?{price:sl?p.stop:p.target,time:b.t+STEP,reason:sl&&tp?'AMBIGUOUS_STOP_FIRST':sl?'STOP':'TARGET',precision:'M5_CLOSE_OBSERVATION_BOUND'}:null;}
function create(options){
 const c={initialBalance:10000,riskFraction:.005,cost:0,terminalPolicy:'MARK_OPEN',...options};
 if(!finite(c.from)||!finite(c.to)||c.to<=c.from||!finite(c.initialBalance)||c.initialBalance<=0||!finite(c.riskFraction)||c.riskFraction<=0||c.riskFraction>.05||!finite(c.cost)||c.cost<0||!['MARK_OPEN','LIQUIDATE'].includes(c.terminalPolicy))throw Error('Invalid execution configuration');
 if(c.maxDailyLossFraction!==undefined&&(!finite(c.maxDailyLossFraction)||c.maxDailyLossFraction<=0||c.maxDailyLossFraction>1))throw Error('Invalid daily loss fraction');
 for(const k of ['quantityStep','minQuantity'])if(c[k]!==undefined&&(!finite(c[k])||c[k]<=0))throw Error('Invalid quantity constraint');
 let cash=c.initialBalance,position=null,pending=null,last=null,halted=false,uncertain=false,done=false,closedPeak=cash,closedDD=0,closedDDPct=0,markedPeak=cash,markedDD=0,markedDDPct=0,marked=cash;
 let exactCash=R.of(c.initialBalance),positionMath=null,exactDayStartCash=exactCash;
 let dailyDay=null,dailyStartCash=cash,dailyHalted=false;
 const trades=[],equity=[],rejected=[],events=[],ids=new Set();
 function sampleClosed(){if(c.maxDailyLossFraction&&dailyStartCash>0&&R.number(R.div(R.sub(exactDayStartCash,exactCash),exactDayStartCash))>=c.maxDailyLossFraction-1e-12)dailyHalted=true;closedPeak=Math.max(closedPeak,cash);closedDD=Math.max(closedDD,closedPeak-cash);closedDDPct=Math.max(closedDDPct,100*(closedPeak-cash)/closedPeak);}
 function mark(price,time){if(uncertain)return;marked=position?R.number(R.add(exactCash,R.sub(R.mul(R.mul(position.side,R.sub(price,positionMath.entry)),positionMath.quantity),positionMath.fee))):cash;if(!finite(marked))throw Error('Nonfinite marked equity overflow');markedPeak=Math.max(markedPeak,marked);markedDD=Math.max(markedDD,markedPeak-marked);markedDDPct=Math.max(markedDDPct,100*(markedPeak-marked)/markedPeak);equity.push({time,closed:cash,marked});}
 function close(price,time,reason,precision,exactPrice=null){
  const p=position,exactGross=R.mul(R.mul(p.side,R.sub(exactPrice||price,positionMath.entry)),positionMath.quantity),exactNet=R.sub(R.sub(exactGross,positionMath.fee),positionMath.fee),grossPnl=R.number(exactGross),netPnl=R.number(exactNet),risk=positionMath.risk;
  exactCash=R.add(exactCash,R.sub(exactGross,positionMath.fee));cash=R.number(exactCash);sampleClosed();
  const row={...p,exitPrice:price,exitTime:time,reason,timePrecision:precision,grossPnl,netPnl,grossR:R.number(R.div(exactGross,risk)),netR:R.number(R.div(exactNet,risk)),r:R.number(R.div(exactNet,risk))};trades.push(row);events.push({type:'EXIT',time,id:p.id,reason});position=null;positionMath=null;if(cash<=0)halted=true;
 }
 function quarantine(time,reason,precision='FIRST_OBSERVED_GAP'){
  if(position){trades.push({...position,exitPrice:null,exitTime:time,reason,timePrecision:precision,grossPnl:null,netPnl:null,grossR:null,netR:null,r:null});position=null;positionMath=null;uncertain=true;halted=true;}
  if(pending){rejected.push({id:pending.id,time,reason});pending=null;}
 }
 function validateIntent(a,at){
  if(!a||typeof a.id!=='string'||!a.id||ids.has(a.id))throw Error('Invalid or duplicate intent id');
  if(typeof a.strategyId!=='string'||!a.strategyId||(c.strategyId&&a.strategyId!==c.strategyId))throw Error('Strategy identity mismatch');
  if(!finite(a.availableAt)||a.availableAt!==at||a.signalTime!==undefined&&a.signalTime!==a.availableAt||![1,-1].includes(a.side))throw Error('Intent must be available at this closed candle');
  const distance=a.stopDistance!==undefined;
  if(distance?(!finite(a.stopDistance)||a.stopDistance<=0||a.stop!==undefined):(!finite(a.stop)||a.stop<=0))throw Error('Intent needs one valid stop definition');
  if(a.target===null){if(a.rr!==undefined)throw Error('Time-only target conflicts with RR');}
  else if(a.rr!==undefined){if(!finite(a.rr)||a.rr<=0||a.target!==undefined)throw Error('Invalid target/RR');}
  else if(!finite(a.target)||a.target<=0)throw Error('Intent needs target or RR');
  if(a.horizonBars!==undefined&&(!Number.isInteger(a.horizonBars)||a.horizonBars<1))throw Error('Invalid horizon');
  if(a.entryType!==undefined&&!['MARKET','LIMIT'].includes(a.entryType))throw Error('Unsupported entry type');
  if(a.entryType==='LIMIT'&&(!finite(a.limitPrice)||a.limitPrice<=0||!finite(a.expiresAt)||a.expiresAt<=a.availableAt))throw Error('Limit needs price and expiry');
  for(const k of ['minRiskDistance','maxRiskDistance','minRiskToCost'])if(a[k]!==undefined&&(!finite(a[k])||a[k]<0))throw Error('Invalid risk constraint');
  if(a.minRiskDistance!==undefined&&a.maxRiskDistance!==undefined&&a.minRiskDistance>a.maxRiskDistance)throw Error('Invalid risk interval');
  if(a.entryUtcWindow!==undefined){const w=a.entryUtcWindow;if(!w||!finite(w.startHour)||!finite(w.endHour)||w.startHour<0||w.endHour>24||w.startHour>=w.endHour)throw Error('Invalid entry UTC window');}
  if(a.management!==undefined||a.partialExits!==undefined)throw Error('Unsupported management instructions');
  return clone(a);
 }
 function enqueue(intents,at){
  if(!Array.isArray(intents))throw Error('Intents must be array');
  const seen=new Set(),valid=intents.map(a=>{const v=validateIntent(a,at);if(seen.has(v.id))throw Error('Duplicate intent id');seen.add(v.id);return v;});
  for(const a of valid){ids.add(a.id);if(at<c.from||at>=c.to||halted||dailyHalted||position||pending){rejected.push({id:a.id,time:at,reason:halted?'HALTED':dailyHalted?'DAILY_LOSS_LIMIT':position||pending?'POSITION_BUSY':'OUTSIDE_PERIOD'});continue;}pending=a;events.push({type:'SIGNAL',id:a.id,time:at});}
 }
 function fill(b){
  if(!pending||b.t<pending.availableAt||b.t>=c.to)return false;
  const a=pending,isLimit=a.entryType==='LIMIT';
  if(isLimit&&b.t>=a.expiresAt){rejected.push({id:a.id,time:b.t,reason:'EXPIRED'});pending=null;return false;}
  if(a.entryUtcWindow){const hour=new Date(b.t).getUTCHours()+new Date(b.t).getUTCMinutes()/60;if(hour<a.entryUtcWindow.startHour||hour>=a.entryUtcWindow.endHour){rejected.push({id:a.id,time:b.t,reason:'ENTRY_SESSION'});pending=null;return false;}}
  let price=b.open,unknownLimit=false;
  if(isLimit){const marketable=a.side===1?b.open<=a.limitPrice:b.open>=a.limitPrice;
   if(!marketable){const touched=a.side===1?b.low<=a.limitPrice:b.high>=a.limitPrice;if(!touched)return false;price=a.limitPrice;unknownLimit=true;}
  }
  const exactEntry=R.of(price),exactStop=a.stopDistance!==undefined?R.sub(exactEntry,R.mul(a.side,a.stopDistance)):R.of(a.stop),exactDistance=R.mul(a.side,R.sub(exactEntry,exactStop)),exactTarget=a.target===null?null:a.rr!==undefined?R.add(exactEntry,R.mul(R.sub(exactEntry,exactStop),a.rr)):R.of(a.target),stop=R.number(exactStop),distance=R.number(exactDistance),target=exactTarget===null?null:R.number(exactTarget);
  if(!(R.compare(exactDistance,0)>0&&R.compare(exactStop,0)>0)||exactTarget!==null&&(R.compare(R.mul(a.side,R.sub(exactTarget,exactEntry)),0)<=0||R.compare(exactTarget,0)<=0)){rejected.push({id:a.id,time:b.t,reason:'INVALID_FILL_LEVELS'});pending=null;return false;}
  if(a.minRiskDistance!==undefined&&R.compare(exactDistance,R.sub(a.minRiskDistance,1e-12))<0||a.maxRiskDistance!==undefined&&R.compare(exactDistance,R.add(a.maxRiskDistance,1e-12))>0||a.minRiskToCost!==undefined&&R.compare(exactDistance,R.mul(c.cost,a.minRiskToCost))<=0){rejected.push({id:a.id,time:b.t,reason:'RISK_CONSTRAINT'});pending=null;return false;}
  let exactQuantity=R.div(R.mul(exactCash,c.riskFraction),exactDistance);
  if(c.quantityStep)exactQuantity=R.mul(R.floor(R.div(exactQuantity,c.quantityStep)),c.quantityStep);
  const quantity=R.number(exactQuantity);
  if(R.compare(exactQuantity,0)<=0||c.minQuantity&&R.compare(exactQuantity,c.minQuantity)<0){rejected.push({id:a.id,time:b.t,reason:'MIN_QUANTITY'});pending=null;return false;}
  const exactFee=R.div(R.mul(exactQuantity,c.cost),2),fee=R.number(exactFee);exactCash=R.sub(exactCash,exactFee);cash=R.number(exactCash);sampleClosed();
  positionMath={entry:exactEntry,stop:exactStop,target:exactTarget,quantity:exactQuantity,fee:exactFee,risk:R.mul(exactQuantity,exactDistance)};
  position={...a,entry:price,entryTime:b.t,stop,target,quantity,initialRiskCash:R.number(positionMath.risk),risk:distance,entryFee:fee,exitFee:fee,barsHeld:0,engineRevision:VERSION};pending=null;events.push({type:'ENTRY',id:a.id,time:b.t,price});
  if(unknownLimit){quarantine(b.t+STEP,'LIMIT_FILL_SEQUENCE_UNKNOWN');return false;}return true;
 }
 function exactHit(raw,openingOnly=false){const b=candle(raw),p=position,m=positionMath,s=p.side;let level=null,reason=null,time=b.t,precision='EXACT_OPEN';
  if(R.compare(R.mul(s,R.sub(b.open,m.stop)),0)<=0)return {price:b.open,exactPrice:R.of(b.open),time,reason:'OPENING_STOP',precision};
  if(m.target!==null&&R.compare(R.mul(s,R.sub(b.open,m.target)),0)>=0)return {price:R.number(m.target),exactPrice:m.target,time,reason:'OPENING_TARGET',precision};
  if(openingOnly)return null;const sl=s===1?R.compare(b.low,m.stop)<=0:R.compare(b.high,m.stop)>=0,tp=m.target!==null&&(s===1?R.compare(b.high,m.target)>=0:R.compare(b.low,m.target)<=0);
  if(!sl&&!tp)return null;level=sl?m.stop:m.target;return {price:R.number(level),exactPrice:level,time:b.t+STEP,reason:sl&&tp?'AMBIGUOUS_STOP_FIRST':sl?'STOP':'TARGET',precision:'M5_CLOSE_OBSERVATION_BOUND'};
 }
 function coverageComplete(){if(!last)return false;if(last.t+STEP>=c.to)return true;try{return c.classifyGap?.(last.t,c.to)?.classification==='SCHEDULED_CLOSURE';}catch(_){return false;}}
 function view(){return clone({position,pending,halted,entryHalted:dailyHalted,lastTrade:trades.at(-1)||null,certified:!uncertain});}
 function advance(raw,intents=[]){
  if(done)throw Error('Execution already finished');const b=candle(raw);if(last&&b.t<=last.t)throw Error('Nonchronological candle');
  // Validate array before any accounting mutation; callbacks run at close by design.
  if(typeof intents!=='function'){if(!Array.isArray(intents))throw Error('Invalid intents');const seen=new Set();for(const a of intents){validateIntent(a,b.t+STEP);if(seen.has(a.id))throw Error('Duplicate intent id');seen.add(a.id);}}
  if(b.t+STEP>c.to)return view();
  if(last&&b.t!==last.t+STEP){let kind='UNVERIFIED_GAP';try{const g=c.classifyGap?.(last.t,b.t);if(['SCHEDULED_CLOSURE','UNEXPECTED_MISSING','UNVERIFIED_GAP'].includes(g?.classification))kind=g.classification;}catch(_){}events.push({type:'GAP',time:b.t,classification:kind});if(kind!=='SCHEDULED_CLOSURE')quarantine(b.t,kind);}
  last=b;const day=Math.floor(b.t/86400000);if(day!==dailyDay){dailyDay=day;dailyStartCash=cash;exactDayStartCash=exactCash;dailyHalted=false;}
  if(position){const hit=exactHit(b,true);if(hit)close(hit.price,hit.time,hit.reason,hit.precision,hit.exactPrice);}
  if(!halted&&!dailyHalted&&!position)fill(b);
  if(position){const p=position,hit=exactHit(b);p.barsHeld++;
   if(hit)close(hit.price,hit.time,hit.reason,hit.precision,hit.exactPrice);
   else if(p.horizonBars&&p.barsHeld>=p.horizonBars)close(b.close,b.t+STEP,'TIMEOUT','EXACT_CLOSED_BAR');
  }
  mark(b.close,b.t+STEP);const next=typeof intents==='function'?intents(view()):intents;enqueue(next||[],b.t+STEP);return view();
 }
 function snapshot(){const closedEquity=uncertain?null:cash,markedEquity=uncertain?null:marked;return clone({engineRevision:VERSION,strategyId:c.strategyId||null,position,pending,halted,entryHalted:dailyHalted,certified:!uncertain&&coverageComplete(),coverageComplete:coverageComplete(),trades,equity,rejected,events,metrics:{closedEquity,markedEquity,knownPrefixCash:cash,closedDrawdown:uncertain?null:closedDD,closedDrawdownPct:uncertain?null:closedDDPct,markedDrawdown:uncertain?null:markedDD,markedDrawdownPct:uncertain?null:markedDDPct,markedSampling:'M5_CLOSED_CLOSES_WITH_EXIT_COST',netProfit:uncertain?null:cash-c.initialBalance},metadata:{from:c.from,to:c.to,initialBalance:c.initialBalance,riskFraction:c.riskFraction,roundTripCostPrice:c.cost,maxDailyLossFraction:c.maxDailyLossFraction??null,terminalPolicy:c.terminalPolicy,ambiguityPolicy:'STOP_FIRST',unknownGapPolicy:'QUARANTINE_AND_HALT',engineRevision:VERSION}});}
 function finish(){if(!done){if(position&&c.terminalPolicy==='LIQUIDATE'&&last){if(!coverageComplete())quarantine(last.t+STEP,'UNVERIFIED_ENDING_EXPOSURE','FIRST_UNOBSERVED_ENDING_SLOT');else{close(last.close,last.t+STEP,'TERMINAL_LIQUIDATION','EXACT_CLOSED_BAR');mark(last.close,last.t+STEP);}}done=true;}return snapshot();}
 return {advance,snapshot,finish};
}
function run(request){
 if(!request||!Array.isArray(request.candles))throw Error('Candles must be array');let prev=-Infinity;for(const b of request.candles){const a=candle(b);if(a.t<=prev)throw Error('Nonchronological candles');prev=a.t;}
 const by=new Map();let prior=-Infinity;for(const a of request.intents||[]){if(!finite(a.availableAt)||a.availableAt<prior)throw Error('Nonchronological intents');prior=a.availableAt;if(!by.has(a.availableAt))by.set(a.availableAt,[]);by.get(a.availableAt).push(a);}
 const e=create(request);for(const b of request.candles){const at=Date.parse(b.timestamp)+STEP;e.advance(b,request.onClose||by.get(at)||[]);by.delete(at);}
 if(by.size)throw Error('Intent has no closed signal candle');return e.finish();
}
const api={version:VERSION,STEP,resolveBar,create,run};root.NathauxResearchExecution=api;if(typeof module==='object'&&module.exports)module.exports=api;
})(typeof globalThis!=='undefined'?globalThis:this);
