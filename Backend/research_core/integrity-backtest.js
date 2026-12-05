/* V22 integrity-2: existing signal rules, explicit session/availability/execution corrections.
   Legacy V22 remains in indicator-backtest-worker.js. No parameter search is performed. */
((root)=>{
 'use strict';
 const H=root.NathauxHistoricalIntegrity||(typeof require==='function'?require('./historical-integrity.js'):null),STEP=300000,UNIT=.0001;
 function buildSignals(data){
  const raw=H.validate(data.candles),calendar=H.createCalendar(data.calendar),signals=[],coverage=[];
  if(calendar.verified&&data.dataset&&calendar.source!==data.dataset.source)throw Error('Calendar/data source mismatch');
  const diagnostics={calendarVerified:calendar.verified,calendarId:calendar.id,previousSessionBlocked:0,gaps:{SCHEDULED_CLOSURE:0,UNEXPECTED_MISSING:0,UNVERIFIED_GAP:0},atrDefinition:H.atrDefinition,H1:'Coverage/indicator diagnostics only; legacy V22 defines no H1 signal rule'};
  for(let i=1;i<raw.length;i++)if(raw[i].t!==raw[i-1].t+STEP)diagnostics.gaps[calendar.classifyGap(raw[i-1].t,raw[i].t).classification]++;
  for(const minutes of [5,15,60]){
   const a=H.series(data.candles,minutes,calendar,data.end),tf=minutes===60?'H1':'M'+minutes;let longest=0,runs=0;
   for(let i=0;i<a.length;i++){
    const b=a[i];longest=Math.max(longest,b.run);if(b.run===50)runs++;
    if(minutes===60||b.run<50||b.priorATR<=0||b.availableAt<data.start||b.availableAt>=data.end)continue;
    const hour=new Date(b.availableAt).getUTCHours(),session=hour<7?'00–07':hour<13?'07–13':hour<21?'13–21':'21–24';
    const add=(engine,side,struct,horizon)=>signals.push({engine,side,struct,horizon,session,i:b.sourceIndex,t:b.availableAt,signalTime:b.availableAt,availableAt:b.availableAt,signalCandleTime:Date.parse(b.timestamp)});
    const prev=calendar.previousTradingSession(b.availableAt,data.candles);
    if(!prev.complete)diagnostics.previousSessionBlocked++;
    if(prev.complete&&b.low<prev.low&&b.close>prev.low&&(minutes===5||session==='07–13'))add(minutes===5?'A M5 low rejection':'A M15 low rejection',1,b.low,minutes===5?40:30);
    if(minutes===15){const delta=b.close-b.ema;if(Math.abs(delta)>=2*b.priorATR&&session==='07–13')add('B M15 EMA reversion',-Math.sign(delta),delta>0?b.high:b.low,120);
     const last=a.slice(i-12,i),hi=Math.max(...last.map(x=>x.high)),lo=Math.min(...last.map(x=>x.low));if(session==='07–13'&&hi-lo<=3*b.priorATR&&b.close>hi)add('C M15 compression fade',-1,b.high,60);
    }
   }coverage.push({tf,count:a.length,longest,runs});
  }signals.sort((a,b)=>a.i-b.i);return {signals,coverage,diagnostics};
 }
 function metrics(trades,risk,from,to){let eq=1,peak=1,dd=0,g=0,l=0,gg=0,gl=0,w=0,n=0,quarantined=0;
  for(const t of trades){if(t.r===null){quarantined++;continue;}n++;g+=Math.max(0,t.r);l+=Math.max(0,-t.r);gg+=Math.max(0,t.grossR);gl+=Math.max(0,-t.grossR);w+=t.r>0;eq*=Math.max(0,1+risk*t.r);peak=Math.max(peak,eq);dd=Math.max(dd,1-eq/peak);}
  return {n,quarantined,annual:n/((to-from)/31557600000),gross:gl?gg/gl:gg?Infinity:0,pf:l?g/l:g?Infinity:0,ret:100*(eq-1),dd:100*dd,win:n?100*w/n:0};
 }
 function simulate(data){
  const raw=H.validate(data.candles),calendar=H.createCalendar(data.calendar),{from,to,cost,risk}=data;
  if(!(Number.isFinite(from)&&Number.isFinite(to)&&to>from&&Number.isFinite(cost)&&cost>=0&&Number.isFinite(risk)&&risk>0&&risk<=.05))throw Error('Invalid period, cost or fractional risk');
  const exitMode=data.exit||'2',stopMode=data.stop||'10';
  if(exitMode!=='Time only'&&![1,1.5,2,3].includes(Number(exitMode)))throw Error('Unsupported V22 exit');
  if(stopMode!=='Structural +2p'&&![10,15,20].includes(Number(stopMode)))throw Error('Unsupported V22 stop');
  const trades=[];let busy=-1;
  for(const s of data.signals){if(s.engine!==data.engine||data.session!=='All'&&s.session!==data.session||s.t<from||s.t>=to||s.i<=busy)continue;
   const i=s.i+1;if(i>=raw.length||raw[i].t!==s.t||raw[i].t>=to)continue;
   const entry=raw[i].open,stop=stopMode==='Structural +2p'?s.struct-s.side*2*UNIT:entry-s.side*Number(stopMode)*UNIT,distance=s.side*(entry-stop);
   if(distance<5*UNIT-1e-12||distance>40*UNIT+1e-12||distance<=cost)continue;
   const target=exitMode==='Time only'?null:entry+s.side*distance*Number(exitMode);
   let exitPrice=entry,exitTime=raw[i].t,reason='period-end',quarantined=false;
   for(let k=i;k<raw.length&&k<i+s.horizon;k++){
    const b=raw[k];if(b.t+STEP>to)break;busy=k;
    if(k>i&&b.t!==raw[k-1].t+STEP){const classification=calendar.classifyGap(raw[k-1].t,b.t).classification;if(classification!=='SCHEDULED_CLOSURE'){reason=classification;quarantined=true;exitPrice=null;exitTime=b.t;break;}}
    exitTime=b.t;
    if(s.side*(b.open-stop)<=0){exitPrice=b.open;reason='opening-stop';break;}
    if(target!==null&&s.side*(b.open-target)>=0){exitPrice=target;reason='opening-target';break;}
    const sl=s.side===1?b.low<=stop:b.high>=stop,tp=target!==null&&(s.side===1?b.high>=target:b.low<=target);
    if(sl||tp){exitPrice=sl?stop:target;exitTime=b.t+STEP;reason=sl&&tp?'ambiguous-stop-first':sl?'stop':'target';break;}
    exitPrice=b.close;exitTime=b.t+STEP;reason=k===i+s.horizon-1?'timeout':'period-end';
   }
   // No second signal may open in an execution candle, including an incomplete final candle.
   busy=Math.max(busy,i);const grossR=quarantined?null:s.side*(exitPrice-entry)/distance;
   trades.push({engine:s.engine,signalTime:s.t,signalIndex:s.i,entryIndex:i,entryTime:raw[i].t,side:s.side,entry,stop,target,risk:distance,exitPrice,exitTime,reason,grossR,r:quarantined?null:grossR-cost/distance,cost,ambiguityPolicy:'stop-first',executionModel:'NEXT_M5_OPEN',exitTimePrecision:reason.startsWith('opening-')?'EXACT_OPEN':reason==='UNVERIFIED_GAP'||reason==='UNEXPECTED_MISSING'?'FIRST_OBSERVED_GAP':reason==='period-end'||reason==='timeout'?'EXACT_CLOSED_BAR':'M5_CLOSE_OBSERVATION_BOUND',quarantined});
  }return {trades,metrics:metrics(trades,risk,from,to)};
 }
 function runV22(data){
  if(data.symbol&&data.symbol!=='EURUSD')throw Error('V22 integrity rules support EURUSD only');
  if(!(data.start<data.split&&data.split<data.end))throw Error('Split outside period');
  const built=buildSignals(data),rows=[],ledgers=[];
  // Four already-existing engines, one fixed original configuration each; never rank or optimize.
  for(const engine of ['A M5 low rejection','A M15 low rejection','B M15 EMA reversion','C M15 compression fade']){
   const session=engine==='A M5 low rejection'?'All':'07–13',stop=data.configuration?.stop||'10',exit=data.configuration?.exit||'2',common={...data,signals:built.signals,engine,session,stop,exit};
   const train=simulate({...common,from:data.start,to:data.split}),research=simulate({...common,from:data.split,to:data.end});
   rows.push({engine,session,stop,exit,a:train.metrics,b:research.metrics,pass:false});if(data.includeLedgers)ledgers.push({engine,session,stop,exit,train,research});
  }
  return {integrityVersion:2,strategyVersion:'V22/integrity-2',rows,coverage:built.coverage,diagnostics:built.diagnostics,dataset:data.dataset||null,runMetadata:{start:data.start,split:data.split,end:data.end,cost:data.cost,riskFraction:data.risk,codeRevision:data.codeRevision||null,engineRevision:'V22/integrity-2',calendarId:built.diagnostics.calendarId,executionModel:'NEXT_M5_OPEN',ambiguityPolicy:'stop-first',terminalPolicy:'LAST_CLOSED_IN_RANGE',unknownGapPolicy:'QUARANTINE',atrDefinition:H.atrDefinition},...(data.includeLedgers?{signals:built.signals,ledgers}:{}),certification:built.diagnostics.calendarVerified?'PARTIAL':'PARTIAL — calendar unverified',selection:'fixed existing configurations; no parameter search or independent holdout certification'};
 }
 root.NathauxIntegrityBacktest={buildSignals,simulate,runV22};
 if(typeof module==='object'&&module.exports)module.exports=root.NathauxIntegrityBacktest;
})(typeof window!=='undefined'?window:typeof self!=='undefined'?self:globalThis);
