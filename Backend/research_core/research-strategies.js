/* Fixed original strategy adapters. Execution, orders, costs and equity belong to research-execution. */
(function(root,factory){
 const common=typeof module==='object'&&module.exports;
 const api=factory(common?require('./research-execution.js'):root.NathauxResearchExecution,
   common?require('./historical-integrity.js'):root.NathauxHistoricalIntegrity,
   common?require('./integrity-backtest.js'):root.NathauxIntegrityBacktest);
 if(common)module.exports=api;else root.NathauxResearchStrategies=api;
})(typeof globalThis!=='undefined'?globalThis:this,function(E,H,V22){
 'use strict';
 const STEP=300000,VERSION='research-strategies/1';
 const registry=[{"id":"V1","legacyDispatch":"create","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Fixed original signals with chronological core occupancy; execution timing correction disclosed","sourcePath":"Frontend/manual-replay/manual-replay-indicator.js","sourceSha256":"70ab095cf44298f086a2f91dba6cdc24325e5ce87120218649f7401b9ed0fafe","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"create"},{"id":"V2","legacyDispatch":"create","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Fixed original signals with chronological core occupancy; execution timing correction disclosed","sourcePath":"Frontend/manual-replay/manual-replay-indicator.js","sourceSha256":"70ab095cf44298f086a2f91dba6cdc24325e5ce87120218649f7401b9ed0fafe","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"create"},{"id":"V3","legacyDispatch":"optimize","classification":"SEARCH_OR_RANKING","status":"SUPPORTED_FIXED","reason":"One explicit original day-trading candidate using the original indicator signal family; optimizer/search/ranking never run","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"optimize"},{"id":"V4","legacyDispatch":"v4","classification":"SEARCH_OR_RANKING","status":"SUPPORTED_FIXED","reason":"Explicit original fixed candidate only; chronological core occupancy; no original search or ranking migrated","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v4"},{"id":"V5","legacyDispatch":"v5","classification":"SEARCH_OR_RANKING","status":"SUPPORTED_FIXED","reason":"Explicit original fixed candidate only; chronological core occupancy; no original search or ranking migrated","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v5"},{"id":"V6","legacyDispatch":"v6","classification":"SEARCH_OR_RANKING","status":"SUPPORTED_FIXED","reason":"Explicit original fixed candidate only; chronological core occupancy; no original search or ranking migrated","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v6"},{"id":"V7","legacyDispatch":"v7","classification":"SEARCH_OR_RANKING","status":"SUPPORTED_FIXED","reason":"Explicit original fixed candidate only; chronological core occupancy; no original search or ranking migrated","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v7"},{"id":"V8","legacyDispatch":"v8","classification":"STATISTICAL_OBSERVATIONS","status":"UNAVAILABLE","reason":"Descriptive overlapping observations are not executable positions","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"NOT_MIGRATED","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v8"},{"id":"V9","legacyDispatch":"v9","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Original fixed signal/feature conditions, one explicit configuration; search/ranking never run","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v9"},{"id":"V10","legacyDispatch":"v9","classification":"ANALYSIS_REPORT","status":"UNAVAILABLE","reason":"Original report reuses V9 entries/counterfactuals; separate report adapter not migrated","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"NOT_MIGRATED","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v9"},{"id":"V11","legacyDispatch":"v9","classification":"ANALYSIS_REPORT","status":"UNAVAILABLE","reason":"Original report reuses V9 entries/counterfactuals; separate report adapter not migrated","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"NOT_MIGRATED","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v9"},{"id":"V12","legacyDispatch":"v12","classification":"SEARCH_OR_RANKING","status":"SUPPORTED_FIXED","reason":"Original fixed signal/feature conditions, one explicit configuration; search/ranking never run","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v12"},{"id":"V13","legacyDispatch":"v13","classification":"STATISTICAL_OBSERVATIONS","status":"UNAVAILABLE","reason":"Descriptive overlapping observations are not executable positions","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"NOT_MIGRATED","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v13"},{"id":"V14","legacyDispatch":"v14","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Explicit original fixed configuration; next-open execution correction; no original ranking","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v14"},{"id":"V15","legacyDispatch":"v15","classification":"SEARCH_OR_RANKING","status":"SUPPORTED_FIXED","reason":"Explicit original unprotected market-entry candidates only; limit/protection modes remain unavailable; no optimization","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v15"},{"id":"V16","legacyDispatch":"v16","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Original fixed signal rules; market entries and Original/Wide Original only; unsupported partial management rejected","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v16"},{"id":"V17","legacyDispatch":"v17","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Original fixed signal rules; market entries and Original/Wide Original only; unsupported partial management rejected","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v17"},{"id":"V18","legacyDispatch":"adaptiveN","classification":"OUTCOME_DEPENDENT_EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Original adaptive N detector receives actual core outcomes; common2% daily closed-loss halt; no legacy future outcomes","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"adaptiveN"},{"id":"V19","legacyDispatch":"n19","classification":"EXECUTABLE_WITH_DIAGNOSTIC","status":"SUPPORTED_FIXED","reason":"Original N breakout signals and explicit buffer/timeframe; pullback and descriptive recovery remain legacy","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"n19"},{"id":"V20","legacyDispatch":"n20","classification":"OUTCOME_DEPENDENT_EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Causal failed-N barrier observations use shared resolver; next-open/retest fixed candidates; descriptive race report remains legacy","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"n20"},{"id":"V21","legacyDispatch":"n21","classification":"STATISTICAL_OBSERVATIONS","status":"UNAVAILABLE","reason":"Descriptive overlapping observations are not executable positions","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"NOT_MIGRATED","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"n21"},{"id":"V22","legacyDispatch":"n22","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Four original engines selected explicitly one fixed configuration per run; no ranking","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"n22"},{"id":"V8.1","legacyDispatch":"v8","classification":"STATISTICAL_OBSERVATIONS","status":"UNAVAILABLE","reason":"Descriptive overlapping observations are not executable positions","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"NOT_MIGRATED","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v8"},{"id":"V13.1","legacyDispatch":"v13","classification":"STATISTICAL_OBSERVATIONS","status":"UNAVAILABLE","reason":"Descriptive overlapping observations are not executable positions","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"NOT_MIGRATED","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v13"},{"id":"V16.1","legacyDispatch":"v161","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Only original first market-entry profile; all other original settings explicitly unavailable in corrected mode","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v161"},{"id":"V16.2","legacyDispatch":"v162","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Only original first market-entry profile; all other original settings explicitly unavailable in corrected mode","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v162"},{"id":"V16.3","legacyDispatch":"v163","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Only original first market-entry profile; all other original settings explicitly unavailable in corrected mode","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v163"},{"id":"V16.4","legacyDispatch":"v164","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Only original first market-entry profile; all other original settings explicitly unavailable in corrected mode","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v164"},{"id":"V16.5","legacyDispatch":"v165","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Only original first market-entry profile; all other original settings explicitly unavailable in corrected mode","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v165"},{"id":"V16.6","legacyDispatch":"v166","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Only original first market-entry profile; all other original settings explicitly unavailable in corrected mode","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v166"},{"id":"V16.7","legacyDispatch":"v167","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Only original first market-entry profile; all other original settings explicitly unavailable in corrected mode","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v167"},{"id":"V16.8","legacyDispatch":"v168","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Only original first market-entry profile; all other original settings explicitly unavailable in corrected mode","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v168"},{"id":"V16.9","legacyDispatch":"v169","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Only original first market-entry profile; all other original settings explicitly unavailable in corrected mode","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v169"},{"id":"V17.1","legacyDispatch":"v171","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Original fixed signal rules; market entries and Original/Wide Original only; unsupported partial management rejected","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v171"},{"id":"V17.2","legacyDispatch":"v172","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Original fixed signal rules; market entries and Original/Wide Original only; unsupported partial management rejected","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v172"},{"id":"V17.3","legacyDispatch":"v173","classification":"EXECUTABLE","status":"SUPPORTED_FIXED","reason":"Original fixed signal rules; market entries and Original/Wide Original only; unsupported partial management rejected","sourcePath":"Frontend/manual-replay/indicator-backtest-worker.js","sourceSha256":"806effe4b117b01d557b5fc25a13ec93db0bf905fcd1446af7963c70f5393969","ledgerCertification":"PENDING_PHASE3_VERIFICATION","sourceCommit":"abb2af4b959e7f5baf19895047a538449d37010f","sourceHashScope":"ENTIRE_FILE_AT_SOURCE_COMMIT","sourceFunction":"v173"}];
 const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 function unknownKeys(object,allowed,label){for(const key of Object.keys(object||{}))if(!allowed.includes(key))throw Error('Unknown '+label+' configuration: '+key);}
 function number(value,name,min,max){if(typeof value!=='number'||!Number.isFinite(value)||value<min||value>max)throw Error('Invalid '+name);return value;}
 function validateSettings(id,input={}){
  if(!input||typeof input!=='object'||Array.isArray(input))throw Error('Invalid strategy configuration');
  const settings={...input};
  if(id==='V1'||id==='V2'){
   unknownKeys(settings,['rr','pivotBars','setupWindow','confirmation','structure','major','retest','session','minGap'],id);
   const c={rr:2,pivotBars:2,setupWindow:4,confirmation:'engulfing',structure:false,major:false,retest:false,session:false,minGap:0,...settings};
   number(c.rr,'rr',.5,100);for(const key of ['pivotBars','setupWindow']){number(c[key],key,1,10000);if(!Number.isInteger(c[key]))throw Error('Invalid '+key);}
   number(c.minGap,'minGap',0,Number.MAX_VALUE);for(const key of ['structure','major','retest','session'])if(typeof c[key]!=='boolean')throw Error('Invalid '+key);
   if(!['engulfing','directional','retest'].includes(c.confirmation))throw Error('Unsupported confirmation');return c;
  }
  if(id==='V22'){
   unknownKeys(settings,['engine','session','stop','exit'],id);
   const c={engine:'A M5 low rejection',stop:'10',exit:'2',...settings};
   if(!['A M5 low rejection','A M15 low rejection','B M15 EMA reversion','C M15 compression fade'].includes(c.engine))throw Error('Unsupported V22 engine');
   c.session=c.session|| (c.engine==='A M5 low rejection'?'All':'07–13');
   if(!(c.engine==='A M5 low rejection'?['All','00–07','07–13']:['07–13']).includes(c.session))throw Error('Unsupported original V22 session');
   if(!['10','15','20','Structural +2p'].includes(c.stop)||!['1','1.5','2','3','Time only'].includes(c.exit))throw Error('Unsupported original V22 fixed configuration');return c;
  }
  if(['V4','V5','V6','V7'].includes(id)){
   const defaults={V4:{engine:'range',lookback:12,session:false,rr:2},V5:{engine:'wick range',rr:2,lookback:24,flat:.5,costRatio:3,wick:true},V6:{rr:1.5,confirmation:'engulfing',structure:true,wick:true,engine:'dynamic range'},V7:{engine:'range',side:'both',rr:1.5,minSL:5,maxCost:.1,bias:false}};
   unknownKeys(settings,Object.keys(defaults[id]),id);const c={...defaults[id],...settings};
   const inSet=(key,values)=>{if(!values.includes(c[key]))throw Error('Unsupported original '+id+' '+key);};
   if(id==='V4'){inSet('engine',['range','continuation']);inSet('lookback',[12,24,48]);inSet('session',[true,false]);inSet('rr',[2]);}
   if(id==='V5'){inSet('engine',['wick range']);inSet('rr',[2]);inSet('lookback',[24,48,96]);inSet('flat',[.5,1,2]);inSet('costRatio',[3,6]);inSet('wick',[true,false]);}
   if(id==='V6'){inSet('engine',['dynamic range']);inSet('rr',[1.5,2,3]);inSet('confirmation',['engulfing','break','sweep']);inSet('structure',[true,false]);inSet('wick',[true,false]);}
   if(id==='V7'){inSet('engine',['range','trend']);inSet('side',['both','buy','sell']);inSet('rr',[1.5,2,3]);inSet('minSL',[5,8,10,12,15]);inSet('maxCost',[.1,.15,.2]);if(settings.bias!==undefined&&settings.bias!==(c.engine==='trend'))throw Error('Original V7 bias derives from engine');c.bias=c.engine==='trend';}
   return c;
  }
  if(id==='V14'||id==='V15'){
   const defaults=id==='V14'?{tf:'M5',side:'BUY',confirmation:'engulf',rr:1}:{tf:'M5',side:'BUY',confirmation:'edge',entryMode:'market',stopMode:'structure',protect:false,biasTF:15,rr:1.5};
   unknownKeys(settings,Object.keys(defaults),id);const c={...defaults,...settings};
   const check=(key,values)=>{if(!values.includes(c[key]))throw Error('Unsupported original '+id+' '+key);};check('side',['BUY','SELL']);
   if(id==='V14'){check('tf',['M5','M15']);check('confirmation',['engulf','rejection','break']);check('rr',[1,1.5,2]);}
   else{check('tf',['M5']);check('confirmation',['edge','engulf']);check('entryMode',['market']);check('stopMode',['structure','volatility']);check('protect',[false]);check('biasTF',[15,30]);check('rr',[1.5]);}return c;
  }
  if(['V16','V17','V17.1','V17.2','V17.3'].includes(id)){
   const c={tf:id==='V16'?'M5':id==='V17'?'H1':id==='V17.1'?'M30':'M5',engine:id==='V17.1'?'Boundary':['V17.2','V17.3'].includes(id)?'Internal':'Range',structure:id==='V17.1'?'Strict':'Early',location:'Sweep',confirmation:'rejection',management:'Original',...(id==='V17.3'?{parentTF:'M15'}:{}),...(['V17.2','V17.3'].includes(id)?{direction:'ALL'}:{}),...settings};
   const allowed=id==='V16'?['tf']:['tf','engine','structure','location','confirmation','management',...(id==='V17.3'?['parentTF']:[]),...(['V17.2','V17.3'].includes(id)?['direction']:[])];unknownKeys(settings,allowed,id);
   if(id==='V16'){if(!['M5','M15'].includes(c.tf))throw Error('Unsupported V16 timeframe');return {tf:c.tf};}
   const check=(k,a)=>{if(!a.includes(c[k]))throw Error('Unsupported original '+id+' '+k);};
   check('tf',id==='V17'?['H1']:id==='V17.1'?['M30','H1']:id==='V17.2'?['M5','M15']:['M5']);check('engine',id==='V17.1'?['Boundary','Wick']:['V17.2','V17.3'].includes(id)?['Internal','External']:['Range','Continuation','Combined']);if(['V17.2','V17.3'].includes(id))check('direction',['ALL','BUY','SELL']);check('structure',id==='V17.1'?['Strict']:['Early','Strict']);check('location',['Sweep','Edge retest']);check('confirmation',['V17.1','V17.2'].includes(id)?['rejection','engulfing','CHoCH']:id==='V17.3'?['rejection','engulfing']:['rejection','engulfing','break']);check('management',['Original','Wide Original']);if(id==='V17.3')check('parentTF',['M15','M30','H1']);return c;
  }
  if(id==='V9'){unknownKeys(settings,['event','confirmation','minRR'],id);const c={event:'both',confirmation:'engulfing',minRR:1.5,...settings};if(!['both','sweep','break'].includes(c.event)||!['engulfing','break'].includes(c.confirmation)||![1.5,2,3].includes(c.minRR))throw Error('Unsupported original V9 configuration');return c;}
  if(id==='V12'){unknownKeys(settings,['engine','rr','mult'],id);const c={engine:'Trend pullback',rr:1.5,mult:1,...settings};if(!['Trend pullback','London breakout','Asian range reversal','Volatility expansion','Mean reversion','Momentum continuation','Failed breakout reversal','Liquidity sweep'].includes(c.engine)||![1.5,2,3].includes(c.rr)||![1,2].includes(c.mult))throw Error('Unsupported original V12 configuration');return c;}
  if(id==='V19'){unknownKeys(settings,['tf','buffer','entryMode'],id);const c={tf:'M5',buffer:0,entryMode:'Breakout',...settings};if(!['M5','M15'].includes(c.tf)||![0,3,5,7,10].includes(c.buffer)||c.entryMode!=='Breakout')throw Error('Unsupported original V19 fixed candidate');return c;}
  if(id==='V18'){unknownKeys(settings,['bufferPips'],id);if(settings.bufferPips!==undefined&&settings.bufferPips!==7)throw Error('Original V18 buffer is7pips');return {bufferPips:7};}
  if(id==='V20'){unknownKeys(settings,['buffer','distance','entryMode','session'],id);const c={buffer:7,distance:5,entryMode:'Next open',session:'All',...settings};if(![7,10,15].includes(c.buffer)||![5,10,15,20].includes(c.distance)||!['Next open','Retest close'].includes(c.entryMode)||!['All','00–07','07–13','13–21','21–24'].includes(c.session))throw Error('Unsupported original V20 configuration');return c;}
  if(id==='V3'){unknownKeys(settings,['rr','setupWindow','confirmation','retest','session','gapUnits'],id);const c={rr:2,setupWindow:4,confirmation:'engulfing',retest:false,session:false,gapUnits:0,...settings};if(c.rr!==2||![4,8,12,24].includes(c.setupWindow)||!['engulfing','directional','retest'].includes(c.confirmation)||typeof c.retest!=='boolean'||typeof c.session!=='boolean'||![0,.5,1,1.5,2,3].includes(c.gapUnits))throw Error('Unsupported original V3 candidate');return c;}
  if(/^V16\.[1-9]$/.test(id)){unknownKeys(settings,['profile'],id);if(settings.profile!==undefined&&settings.profile!=='ORIGINAL_FIRST_MARKET')throw Error('Unsupported original fixed market profile');return {profile:'ORIGINAL_FIRST_MARKET'};}
  throw Error('Unsupported strategy adapter '+id);
 }
 const engulf=(p,b,side)=>side===1?p.close<p.open&&b.close>b.open&&b.open<=p.close&&b.close>=p.open:p.close>p.open&&b.close<b.open&&b.open>=p.close&&b.close<=p.open;
 function v1Detector(id,c,context={}){
  let bars=[],setup=null,swingHigh=null,swingLow=null,m15=[],bucket=[],bias=0,high=null,low=null,segment=0,serial=0;
  const calendar=H.createCalendar(context.calendar),from=context.from??-Infinity,to=context.to??Infinity,startIndex=context.signalStartIndex??0;
  function onClose(raw,execution={}){
   const b={...raw,t:typeof raw.timestamp==='number'?raw.timestamp:Date.parse(raw.timestamp)},i=bars.length,p=bars[i-1],out=[];
   if(p&&b.t-p.t!==STEP){bucket=[];setup=null;if(calendar.classifyGap(p.t,b.t).classification!=='SCHEDULED_CLOSURE'){swingHigh=null;swingLow=null;m15=[];bias=0;high=null;low=null;segment=i;}}
   bars.push(b);
   const key=Math.floor(b.t/(3*STEP))*3*STEP;
   if(bucket.length&&Math.floor(bucket[0].t/(3*STEP))*3*STEP!==key)bucket=[];bucket.push(b);
   if(b.t===key+2*STEP){if(bucket.length===3&&bucket[0].t===key&&bucket[1].t===key+STEP){const q={high:Math.max(...bucket.map(x=>x.high)),low:Math.min(...bucket.map(x=>x.low)),close:b.close};if(high!==null&&q.close>high)bias=1;else if(low!==null&&q.close<low)bias=-1;m15.push(q);if(m15.length>5)m15.shift();if(m15.length===5){const center=m15[2],others=m15.filter((_,j)=>j!==2);if(others.every(x=>center.high>x.high))high=center.high;if(others.every(x=>center.low<x.low))low=center.low;}}bucket=[];}
   const right=c.major?5:c.pivotBars,pi=i-right;
   if(pi>=segment+right){const q=bars[pi],around=[...bars.slice(pi-right,pi),...bars.slice(pi+1,pi+right+1)];if(around.every(x=>q.high>x.high))swingHigh={price:q.high,index:pi};if(around.every(x=>q.low<x.low))swingLow={price:q.low,index:pi};}
   if(i<startIndex||b.t+STEP<from||b.t+STEP>=to||execution.halted)return out;
   if(setup){const s=setup;if(s.fvg&&i>s.fvgIndex&&b.low<=s.fvg.high&&b.high>=s.fvg.low)s.retested=true;s.extreme=s.side===1?Math.min(s.extreme,b.low):Math.max(s.extreme,b.high);
    if(i-s.sweepIndex>c.setupWindow)setup=null;
    else if(s.fvgIndex==null&&i>s.sweepIndex&&i>=segment+2){const two=bars[i-2],found=s.side===1?b.low>two.high:b.high<two.low;if(found){s.fvgIndex=i;s.fvg=s.side===1?{low:two.high,high:b.low}:{low:b.high,high:two.low};}}
    else if(s.fvgIndex!=null&&i>s.fvgIndex&&p&&i-s.fvgIndex<=c.setupWindow){
     const confirms=c.confirmation==='retest'?s.retested&&(s.side===1?b.close>s.fvg.high:b.close<s.fvg.low):c.confirmation==='directional'?(s.side===1?b.close>b.open&&b.close>p.high:b.close<b.open&&b.close<p.low):engulf(p,b,s.side);
     if(confirms){const hour=new Date(b.t+STEP).getUTCHours(),permitted=(!c.structure||bias===s.side)&&(!c.session||hour>=7&&hour<21)&&(!c.retest||s.retested)&&(!c.minGap||s.fvg.high-s.fvg.low>=c.minGap);
      if(Math.abs(b.close-s.extreme)>0&&permitted)out.push({id:id+':'+(++serial),strategyId:id,signalIndex:i,signalCandleTime:b.t,signalTime:b.t+STEP,availableAt:b.t+STEP,side:s.side,stop:s.extreme,rr:c.rr,entryType:'MARKET',referencePrice:b.close,sweepPrice:s.sweepPrice,fvg:{...s.fvg},structure:bias});setup=null;
     }
    }
   }
   if(!setup&&!execution.position&&!execution.pending&&!out.length&&p){if(swingLow&&i>swingLow.index&&b.low<swingLow.price&&b.close>swingLow.price)setup={side:1,sweepIndex:i,sweepPrice:swingLow.price,extreme:b.low,fvgIndex:null};else if(swingHigh&&i>swingHigh.index&&b.high>swingHigh.price&&b.close<swingHigh.price)setup={side:-1,sweepIndex:i,sweepPrice:swingHigh.price,extreme:b.high,fvgIndex:null};}
   return out;
  }
  return {onClose};
 }
 function candidateDetector(id,c,context={}){
  let bars=[],features=[],serial=0,ema=0,prevEma=0,slow=0,atr=0,sh=null,sl=null,bias=0,setup=null,bucket=null,fast15=null,slow15=null,segment=0;
  const from=context.from??-Infinity,to=context.to??Infinity,startIndex=context.signalStartIndex??0,begin=(id==='V4'||id==='V5')?Math.max(0,startIndex-200):0,cost=context.cost??0,unit=context.symbol==='XAUUSD'?.1:.0001,calendar=H.createCalendar(context.calendar);
  function untouched(i,n,side,target,a){for(let j=i-n;j<i-1;j++){const w=bars[j];if(!w)continue;const tip=side===1?w.high:w.low,body=side===1?Math.max(w.open,w.close):Math.min(w.open,w.close);if(Math.abs(tip-body)<a*.3||(side===1?tip<target:tip>target))continue;let filled=false;for(let k=j+1;k<=i;k++)if(side===1?bars[k].high>=tip:bars[k].low<=tip){filled=true;break;}if(!filled)return true;}return false;}
  function onClose(raw,execution={}){
   const b={...raw,t:Date.parse(raw.timestamp)},i=bars.length,p=bars[i-1],out=[];
   if(p&&b.t-p.t!==STEP&&calendar.classifyGap(p.t,b.t).classification!=='SCHEDULED_CLOSURE'){segment=i;ema=slow=atr=0;sh=sl=null;bias=0;setup=null;bucket=null;fast15=slow15=null;}
   bars.push(b);if(i<begin)return out;
   prevEma=ema;
   if(id==='V4')ema=i===Math.max(begin,segment)?b.close:ema+(b.close-ema)*2/51;
   if(id==='V5'){ema=ema?ema+(b.close-ema)*2/21:b.close;slow=slow?slow+(b.close-slow)*2/81:b.close;}
   const tr=p&&i>segment?Math.max(b.high-b.low,Math.abs(b.high-p.close),Math.abs(b.low-p.close)):b.high-b.low;
   atr=i===segment?tr:atr+(tr-atr)/14;
   if(id==='V6'){
    if(i>=segment+4){const q=bars[i-2],others=[bars[i-4],bars[i-3],p,b];if(others.every(x=>q.high>x.high))sh=q.high;if(others.every(x=>q.low<x.low))sl=q.low;}
    if(sh!==null&&b.close>sh&&p.close<=sh)bias=1;else if(sl!==null&&b.close<sl&&p.close>=sl)bias=-1;
    features.push({atr,bias});
   }
   if(id==='V7'){
    const k=Math.floor(b.t/(3*STEP));if(!bucket||bucket.k!==k){if(bucket&&bucket.n===3&&bucket.k===k-1){fast15=fast15===null?bucket.close:fast15+(bucket.close-fast15)*2/21;slow15=slow15===null?bucket.close:slow15+(bucket.close-slow15)*2/51;}bucket={k,n:0,close:b.close};}bucket.n++;bucket.close=b.close;
    features.push(i<segment+50?null:{atr});bias=fast15===null?0:fast15>slow15?1:fast15<slow15?-1:0;
   }
   if(execution.position||execution.pending||execution.halted||i<startIndex||b.t<from||b.t+STEP>=to||!p)return out;
   const hour=new Date(b.t+STEP).getUTCHours();let side=0,stop=0,target=null,a=0;
   if(id==='V4'){
    if(i<Math.max(begin,segment)+50)return out;if(c.session&&(hour<7||hour>=21)){setup=null;return out;}
    const hist=bars.slice(i-c.lookback,i),hi=Math.max(...hist.map(x=>x.high)),lo=Math.min(...hist.map(x=>x.low)),width=hi-lo;a=hist.reduce((s,x)=>s+x.high-x.low,0)/hist.length;if(!(a>0))return out;
    if(c.engine==='range'&&Math.abs(ema-prevEma)<a*.08&&width>a*3){if(b.low<=lo+width*.15&&b.close>b.open&&b.close>lo){side=1;stop=Math.min(b.low,lo)-a*.2;}else if(b.high>=hi-width*.15&&b.close<b.open&&b.close<hi){side=-1;stop=Math.max(b.high,hi)+a*.2;}}
    if(c.engine==='continuation'){
     if(setup&&i-setup.i>12)setup=null;
     if(setup&&i>setup.i){if(setup.side===1&&b.low<=setup.level&&b.close>setup.level&&b.close>b.open&&b.close>ema){side=1;stop=b.low-a*.2;}else if(setup.side===-1&&b.high>=setup.level&&b.close<setup.level&&b.close<b.open&&b.close<ema){side=-1;stop=b.high+a*.2;}}
     if(!side&&b.close>hi&&b.close>ema&&ema>prevEma)setup={side:1,level:hi,i};else if(!side&&b.close<lo&&b.close<ema&&ema<prevEma)setup={side:-1,level:lo,i};
    }
    if(!side)return out;const risk=Math.abs(b.close-stop);if(risk<a*.5||risk>a*4)return out;setup=null;
   }else if(id==='V5'){
    if(i<Math.max(segment+c.lookback+2,startIndex)||hour<7||hour>=21)return out;const hist=bars.slice(i-c.lookback,i-1),hi=Math.max(...hist.map(x=>x.high)),lo=Math.min(...hist.map(x=>x.low)),width=hi-lo;a=hist.reduce((s,x)=>s+x.high-x.low,0)/hist.length;
    if(!(a>0&&width>=a*4&&Math.abs(ema-slow)<=a*c.flat)||p.close<lo||p.close>hi||b.close<lo||b.close>hi)return out;
    const buy=engulf(p,b,1)&&Math.min(p.low,b.low)<=lo+width*.2,sell=engulf(p,b,-1)&&Math.max(p.high,b.high)>=hi-width*.2;side=buy?1:sell?-1:0;if(!side)return out;
    stop=side===1?Math.min(p.low,b.low)-a*.15:Math.max(p.high,b.high)+a*.15;const risk=Math.abs(b.close-stop);target=b.close+side*2*risk;
    if(risk<Math.max(a*.5,cost*c.costRatio)||risk>a*4||(side===1?target>hi:target<lo)||c.wick&&!untouched(i,c.lookback,side,target,a))return out;
   }else{
    if(i<Math.max(startIndex,segment+100)||hour<7||hour>=21||!(atr>0))return out;a=atr;
    const prior=features[i-50]?.atr,n=a/prior>1.25?24:48,hist=bars.slice(i-n,i-1),hi=Math.max(...hist.map(x=>x.high)),lo=Math.min(...hist.map(x=>x.low)),width=hi-lo;
    if(id==='V6'){
     if(width<3*a||width>12*a||b.close<lo||b.close>hi)return out;
     const bull=c.confirmation==='engulfing'?engulf(p,b,1):c.confirmation==='break'?b.close>p.high&&b.close>b.open:b.low<lo&&b.close>lo&&b.close>b.open;
     const bear=c.confirmation==='engulfing'?engulf(p,b,-1):c.confirmation==='break'?b.close<p.low&&b.close<b.open:b.high>hi&&b.close<hi&&b.close<b.open;
     if(bull&&Math.min(b.low,p.low)<=lo+width*.25&&(!c.structure||bias!==-1))side=1;else if(bear&&Math.max(b.high,p.high)>=hi-width*.25&&(!c.structure||bias!==1))side=-1;if(!side)return out;
     stop=side===1?Math.min(b.low,p.low)-a*.15:Math.max(b.high,p.high)+a*.15;const risk=Math.abs(b.close-stop);target=b.close+side*c.rr*risk;
     if(risk<Math.max(a*.5,cost*3)||risk>4*a||(side===1?target>hi:target<lo)||c.wick&&!untouched(i,n,side,target,a))return out;
    }else{
     const bull=b.close>p.high&&b.close>b.open,bear=b.close<p.low&&b.close<b.open;
     const range=width>=3*a&&width<=12*a&&b.close>=lo&&b.close<=hi?(bull&&Math.min(b.low,p.low)<=lo+width*.25?1:bear&&Math.max(b.high,p.high)>=hi-width*.25?-1:0):0;
     const trend=bias===1&&bull&&Math.min(b.low,p.low)<=fast15+a*.5&&b.close>fast15?1:bias===-1&&bear&&Math.max(b.high,p.high)>=fast15-a*.5&&b.close<fast15?-1:0;
     side=c.engine==='range'?range:trend;if(!side||c.side!=='both'&&c.side!==(side===1?'buy':'sell')||c.bias&&side!==bias)return out;
     stop=side===1?Math.min(b.low,p.low)-a*.15:Math.max(b.high,p.high)+a*.15;const risk=Math.abs(b.close-stop);target=b.close+side*c.rr*risk;
     if(risk<Math.max(c.minSL*unit,cost/c.maxCost)||risk>a*6||c.engine==='range'&&(side===1?target>hi:target<lo))return out;
    }
   }
   out.push({id:id+':'+(++serial),strategyId:id,signalIndex:i,signalCandleTime:b.t,signalTime:b.t+STEP,availableAt:b.t+STEP,side,stop,rr:c.rr,entryType:'MARKET',referencePrice:b.close});return out;
  }
  return {onClose};
 }
 function v18Detector(id,c,context={}){
  const bars=[],piv=[],used=new Set(),calendar=H.createCalendar(context.calendar);let mode='Trend',failed=null,range=null,serial=0,seenExit=null;
  function onClose(raw,execution={}){
   const q={t:Date.parse(raw.timestamp),o:raw.open,h:raw.high,l:raw.low,c:raw.close},i=bars.length,p=bars[i-1],t=q.t+STEP,out=[],buffer=.0007;bars.push(q);
   // Outcomes are emitted by the core only after the observed execution candle.
   const closed=execution.lastTrade;
   if(closed&&closed.id!==seenExit){seenExit=closed.id;const stop=['STOP','OPENING_STOP','AMBIGUOUS_STOP_FIRST'].includes(closed.reason),target=['TARGET','OPENING_TARGET'].includes(closed.reason);
    if(target&&closed.mode==='Reversal'){failed=null;mode='Trend';}
    if(stop&&closed.mode!=='Range'){
     if(failed&&failed.side!==closed.side&&q.t-failed.t<=86400000){range={hi:Math.max(failed.hi,closed.hi),lo:Math.min(failed.lo,closed.lo),known:q.t,locked:false};mode='Range pending';}
     else{failed={side:closed.side,t:q.t,hi:closed.hi,lo:closed.lo};mode='Reversal';}
    }
   }
   if(p&&q.t-p.t!==STEP&&calendar.classifyGap(p.t,q.t).classification!=='SCHEDULED_CLOSURE'){piv.length=0;used.clear();failed=null;range=null;mode='Trend';}
   if(i>=4&&q.t-bars[i-4].t===4*STEP){const z=bars[i-2],ns=bars.slice(i-4,i+1),found=[];for(const side of [1,-1]){const price=side===1?z.h:z.l;if(ns.every((x,k)=>k===2||(side===1?x.h<price:x.l>price)))found.push({side,price,i:i-2});}if(found.length===1){const v=found[0],last=piv.at(-1);if(last?.side===v.side){if(v.side*(v.price-last.price)>0)piv[piv.length-1]=v;}else piv.push(v);if(piv.length>12)piv.shift();}}
   if(i<(context.signalStartIndex??0)||q.t<context.from||t>=context.to||execution.halted)return out;
   if(range&&mode==='Range pending'){if(t-range.known>86400000){range=null;failed=null;mode='Trend';}else if(q.t>range.known&&q.c>range.lo&&q.c<range.hi&&range.hi-range.lo>=.0014){range.locked=true;range.known=t;mode='Range';}}
   if(range?.locked&&(q.c>range.hi+buffer||q.c<range.lo-buffer)){range=null;failed=null;mode='Trend';}
   if(execution.position||execution.pending||execution.entryHalted||!p||q.t-p.t!==STEP)return out;
   let side=0,stop,target,hi,lo;
   if(mode==='Range'&&range&&t>range.known){hi=range.hi;lo=range.lo;const width=hi-lo;if(q.l<=lo+.1*width&&q.c>lo&&q.c<lo+.25*width&&q.c>q.o){side=1;stop=lo-buffer;target=hi;}else if(q.h>=hi-.1*width&&q.c<hi&&q.c>hi-.25*width&&q.c<q.o){side=-1;stop=hi+buffer;target=lo;}}
   else if(mode!=='Range pending'&&piv.length>=3){const [a,c,e]=piv.slice(-3);if(a.side===e.side&&c.side===-a.side){const s=-a.side,key=e.i+':'+s;if(!used.has(key)&&s*(e.price-a.price)>0&&s*(q.c-c.price)>0&&s*(p.c-c.price)<=0){used.add(key);if(mode!=='Reversal'||failed&&s===-failed.side){side=s;stop=e.price-s*buffer;target=q.c+s*2*s*(q.c-stop);hi=Math.max(a.price,c.price,e.price,q.h);lo=Math.min(a.price,c.price,e.price,q.l);}}}}
   if(side){const risk=side*(q.c-stop);if(risk>0&&side*(target-q.c)>context.cost)out.push({id:id+':'+(++serial),strategyId:id,signalIndex:i,signalTime:t,availableAt:t,signalCandleTime:q.t,side,stop,...(mode==='Range'?{target}:{rr:2}),referencePrice:q.c,entryType:'MARKET',mode,hi,lo});}
   return out;
  }return {onClose};
 }
 function v20Detector(id,c,context={}){
  const bars=[],piv=[],used=new Set(),calendar=H.createCalendar(context.calendar),watches=[];let probe=null,serial=0,seenExit=null,lastActualExit=-1;
  const session=t=>{const h=new Date(t).getUTCHours();return h<7?'00–07':h<13?'07–13':h<21?'13–21':'21–24';};
  function onClose(raw,execution={}){
   const b={t:Date.parse(raw.timestamp),o:raw.open,h:raw.high,l:raw.low,c:raw.close},i=bars.length,p=bars[i-1],at=b.t+STEP,out=[];bars.push(b);
   if(execution.lastTrade&&execution.lastTrade.id!==seenExit){seenExit=execution.lastTrade.id;lastActualExit=i;watches.length=0;}
   const emit=(failure)=>{if(out.length||execution.position||execution.pending||execution.halted||i<=lastActualExit||at<context.from||at>=context.to)return;out.push({id:id+':'+(++serial),strategyId:id,signalIndex:i,signalTime:at,availableAt:at,signalCandleTime:b.t,side:failure.side,stopDistance:c.distance*.0001,rr:1,horizonBars:24,entryType:'MARKET',failureLevel:failure.level,failureIndex:failure.i,...(c.session==='All'?{}:{entryUtcWindow:({'00–07':{startHour:0,endHour:7},'07–13':{startHour:7,endHour:13},'13–21':{startHour:13,endHour:21},'21–24':{startHour:21,endHour:24}})[c.session]})});};
   if(p&&b.t-p.t!==STEP&&calendar.classifyGap(p.t,b.t).classification!=='SCHEDULED_CLOSURE'){probe=null;piv.length=0;used.clear();watches.length=0;}
   let monitored=false,failure=null;
   if(probe){monitored=true;const hit=E.resolveBar(probe,raw);if(hit){if(['STOP','OPENING_STOP'].includes(hit.reason))failure={i,side:-probe.side,level:probe.stop};probe=null;}else if(i-probe.i>=288)probe=null;}
   if(failure&&!execution.position&&!execution.pending&&!execution.halted&&i>lastActualExit){if(c.entryMode==='Next open')emit(failure);else watches.push(failure);}
   if(execution.position||execution.pending)watches.length=0;
   if(c.entryMode==='Retest close')for(let j=0;j<watches.length;){const f=watches[j];if(i-f.i>12){watches.splice(j,1);continue;}if(i>f.i&&(f.side===1?b.l<=f.level:b.h>=f.level)&&f.side*(b.c-f.level)>0&&f.side*(b.c-b.o)>0){emit(f);watches.splice(j,1);if(out.length){watches.length=0;break;}}else j++;}
   if(i<4||b.t-bars[i-4].t!==4*STEP)return out;
   const a=bars.slice(i-4,i+1),v=a[2],found=[];for(const side of [1,-1]){const price=side===1?v.h:v.l;if(a.every((x,k)=>k===2||(side===1?x.h<price:x.l>price)))found.push({side,price,i:i-2});}if(found.length===1){const z=found[0],last=piv.at(-1);if(last?.side===z.side){if(z.side*(z.price-last.price)>0)piv[piv.length-1]=z;}else piv.push(z);if(piv.length>8)piv.shift();}
   if(piv.length<3)return out;const [u,m,z]=piv.slice(-3),side=-u.side,key=z.i+':'+side;if(u.side!==z.side||m.side!==side||used.has(key)||side*(z.price-u.price)<=0||side*(b.c-m.price)<=0||side*(p.c-m.price)>0)return out;used.add(key);
   if(!probe&&!monitored&&b.t>=context.from&&b.t<context.to&&i>=(context.signalStartIndex??0)){const stop=z.price-side*c.buffer*.0001,risk=side*(b.c-stop);if(risk>0)probe={i,side,stop,target:b.c+side*2*risk};}
   return out;
  }return {onClose};
 }
 function createDetector(id,configuration={},context={}){const c=validateSettings(id,configuration);if(id==='V3')return v1Detector(id,{...c,pivotBars:2,structure:false,major:false,minGap:c.gapUnits*(context.symbol==='XAUUSD'?.1:.0001)},context);if(id==='V20')return v20Detector(id,c,context);if(id==='V18')return v18Detector(id,c,context);if(id==='V1'||id==='V2')return v1Detector(id,c,context);if(['V4','V5','V6','V7'].includes(id))return candidateDetector(id,c,context);throw Error('Strategy '+id+' uses independent chronological feature signals');}
 function normalize(request){
  if(!request||typeof request!=='object'||Array.isArray(request))throw Error('Invalid research request');
  unknownKeys(request,['strategyId','candles','config','dataset','calendar','symbol','start','end','risk','cost','initialBalance','signalStartIndex','configuration','rr'],'research request');
  const id=request.strategyId,row=registry.find(x=>x.id===id);if(!row)throw Error('Unknown strategy '+id);if(row.status!=='SUPPORTED_FIXED')throw Error('Strategy '+id+' unavailable: '+row.reason);
  const config={...(request.config||{})};unknownKeys(config,['from','to','initialBalance','riskFraction','cost','terminalPolicy','quantityStep','minQuantity','maxDailyLossFraction','configuration','signalStartIndex','dataset','calendar','engineRevision'], 'execution');
  for(const [a,b] of [['start','from'],['end','to'],['risk','riskFraction'],['cost','cost'],['initialBalance','initialBalance'],['signalStartIndex','signalStartIndex']])if(request[a]!==undefined){if(config[b]!==undefined&&!equal(config[b],request[a]))throw Error('Conflicting '+a+'/'+b);config[b]=request[a];}
  if(request.configuration!==undefined&&config.configuration!==undefined&&!equal(request.configuration,config.configuration))throw Error('Conflicting strategy configuration');
  if(id==='V20'&&request.symbol&&request.symbol!=='EURUSD')throw Error('V20 original rules support EURUSD only');
  if(id==='V18'){if(request.symbol&&request.symbol!=='EURUSD')throw Error('V18 original rules support EURUSD only');if(config.maxDailyLossFraction!==undefined&&config.maxDailyLossFraction!==.02)throw Error('Original V18 daily loss fraction is .02');config.maxDailyLossFraction=.02;}
  const configuration=validateSettings(id,request.configuration??config.configuration??{});delete config.configuration;
  if(request.rr!==undefined){if(configuration.rr!==undefined&&configuration.rr!==request.rr)throw Error('Conflicting rr');configuration.rr=request.rr;validateSettings(id,configuration);}
  const candles=H.validate(request.candles).map(({t,...b})=>b);
  const from=config.from??(candles.length?Date.parse(candles[0].timestamp):0),to=config.to??(candles.length?Date.parse(candles.at(-1).timestamp)+STEP:STEP);
  number(from,'from',0,Number.MAX_SAFE_INTEGER);number(to,'to',0,Number.MAX_SAFE_INTEGER);if(to<=from)throw Error('Invalid evaluation period');
  const signalStartIndex=config.signalStartIndex??0;if(!Number.isInteger(signalStartIndex)||signalStartIndex<0)throw Error('Invalid signalStartIndex');delete config.signalStartIndex;
  const calendar=request.calendar??config.calendar??null,dataset=request.dataset??config.dataset??null;
  return {id,row,configuration,candles,signalStartIndex,calendar,dataset,config:{...config,from,to,initialBalance:config.initialBalance??10000,riskFraction:config.riskFraction??.005,cost:config.cost??0,calendar,dataset}};
 }
 function v22Signals(n){
  if(n.symbol&&n.symbol!=='EURUSD')throw Error('V22 original fixed candidates support EURUSD only');
  const built=V22.buildSignals({candles:n.candles,start:n.config.from,end:n.config.to,calendar:n.calendar,dataset:n.dataset});const c=n.configuration;
  const signals=built.signals.filter(s=>s.engine===c.engine&&(c.session==='All'||s.session===c.session)&&s.i>=n.signalStartIndex).map((s,i)=>({id:'V22:'+i,strategyId:'V22',signalIndex:s.i,signalCandleTime:s.signalCandleTime,signalTime:s.t,availableAt:s.t,side:s.side,entryType:'MARKET',horizonBars:s.horizon,minRiskDistance:.0005,maxRiskDistance:.004,minRiskToCost:1,...(c.stop==='Structural +2p'?{stop:s.struct-s.side*.0002}:{stopDistance:Number(c.stop)*.0001}),...(c.exit==='Time only'?{target:null}:{rr:Number(c.exit)}),engine:s.engine,session:s.session}));return {signals,diagnostics:built.diagnostics,coverage:built.coverage};
 }
 function v14Signals(normalized){
 const configuration=normalized.configuration,data={candles:normalized.candles,signalStartIndex:normalized.signalStartIndex,split:normalized.config.to,cost:normalized.config.cost,symbol:normalized.symbol,biasTF:configuration.biasTF};
 if(!data.candles.length)return {signals:[],diagnostics:{},coverage:[]};
 const intents=[];
 const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),start=raw[data.signalStartIndex].t,unit=data.symbol==='XAUUSD'?.1:.0001;
 for(let i=0;i<raw.length;i++){const q=raw[i];if(!Object.values(q).every(Number.isFinite)||q.h<Math.max(q.o,q.c,q.l)||q.l>Math.min(q.o,q.c)||i&&q.t<=raw[i-1].t)throw Error('Invalid OHLC at '+i);}
 function aggregate(n){const a=[];for(let i=0;i+n<=raw.length;){const q=raw[i],b=raw.slice(i,i+n);if(q.t%(n*300000)===0&&b.every((x,j)=>x.t===q.t+j*300000)){a.push({t:q.t+n*300000,o:q.o,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c,i:i+n-1});i+=n;}else i++;}return a;}
 // Complete buckets only; rolling history spans observed trading bars, not wall-clock hours.
 const h=aggregate(12),z=aggregate(6),bias=[];let hi=null,lo=null,dir=0;
 for(let i=0;i<h.length;i++){const q=h[i];if(i>=4&&h[i].t-h[i-4].t===14400000){const p=h[i-2],a=[h[i-4],h[i-3],h[i-1],q];if(a.every(x=>p.h>x.h))hi=p.h;if(a.every(x=>p.l<x.l))lo=p.l;}if(hi!==null&&q.c>hi)dir=1;if(lo!==null&&q.c<lo)dir=-1;bias.push(dir);}
 const zones=z.map((q,i)=>{if(i<24)return null;const a=z.slice(i-24,i),high=Math.max(...a.map(x=>x.h)),low=Math.min(...a.map(x=>x.l)),atr=a.reduce((s,x)=>s+x.h-x.l,0)/24;return atr>0&&high-low>=4*atr?{high,low,atr}:null;});
 for(const n of [configuration.tf==='M5'?1:3]){const a=aggregate(n),signals=[];let j=-1,k=-1,w=[],last=-1;
 for(let i=1;i<a.length;i++){const q=a[i],p=a[i-1];while(j+1<h.length&&h[j+1].t<=q.t)j++;while(k+1<z.length&&z[k+1].t<=q.t){k++;const b=z[k];if(b.h-Math.max(b.o,b.c)>=unit)w.push({side:1,price:b.h,k});if(Math.min(b.o,b.c)-b.l>=unit)w.push({side:-1,price:b.l,k});}
 // Remove targets touched by any subsequent M5 candle, including between completed M30 buckets.
 for(let m=Math.max(last+1,0);m<=q.i;m++){const b=raw[m];w=w.filter(x=>k-x.k<=72&&(b.t<z[x.k].t||(x.side===1?b.h<x.price:b.l>x.price)));}last=q.i;
 const zone=zones[k],side=bias[j],hour=new Date(q.t).getUTCHours();if(q.t<=start||!zone||!side||hour<7||hour>=21||q.t-p.t!==n*300000||q.t-z[k].t>=1800000)continue;
 const {high,low,atr}=zone,edge=side===1?q.l<=low+.2*(high-low):q.h>=high-.2*(high-low);if(!edge)continue;
 const engulf=side===1?q.c>q.o&&p.c<p.o&&q.o<=p.c&&q.c>=p.o:q.c<q.o&&p.c>p.o&&q.o>=p.c&&q.c<=p.o;
 const rejection=side===1?q.c>q.o&&Math.min(q.o,q.c)-q.l>=Math.abs(q.c-q.o):q.c<q.o&&q.h-Math.max(q.o,q.c)>=Math.abs(q.c-q.o);
 const br=side===1?q.c>p.h:q.c<p.l,stop=side===1?Math.min(low,q.l)-.1*atr:Math.max(high,q.h)+.1*atr,risk=Math.abs(q.c-stop);
 if(risk<5*unit||risk>4*atr)continue;
 const targets=w.filter(x=>x.side===side&&side*(x.price-q.c)>=risk&&side*(x.price-q.c)<=4*risk).map(x=>x.price).sort((x,y)=>side*(x-y));if(!targets.length)continue;
 signals.push({i:q.i,t:q.t,side,entry:q.c,stop,risk,targets,engulf,rejection,break:br});}

 for(const signal of signals){const side=configuration.side==='BUY'?1:-1;if(signal.side!==side)continue;
  if(!signal[configuration.confirmation])continue;const target=signal.targets.find(x=>side*(x-signal.entry)>=configuration.rr*signal.risk);if(target===undefined)continue;
  intents.push({id:'V14:'+intents.length,strategyId:'V14',signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-n*STEP,side,stop:signal.stop,target,horizonBars:48,entryType:'MARKET',referencePrice:signal.entry});
 }
 }
 return {signals:intents,diagnostics:{originalSignalRules:true,selection:"fixed candidate; no search",entryCorrection:"NEXT_M5_OPEN"},coverage:[]};
 }
 function v15Signals(normalized){
 const configuration=normalized.configuration,data={candles:normalized.candles,signalStartIndex:normalized.signalStartIndex,split:normalized.config.to,cost:normalized.config.cost,symbol:normalized.symbol,biasTF:configuration.biasTF};
 if(!data.candles.length)return {signals:[],diagnostics:{},coverage:[]};
 const intents=[];
 const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),start=raw[data.signalStartIndex].t,unit=data.symbol==='XAUUSD'?.1:.0001;
 for(let i=0;i<raw.length;i++){const q=raw[i];if(!Object.values(q).every(Number.isFinite)||q.h<Math.max(q.o,q.c,q.l)||q.l>Math.min(q.o,q.c)||i&&q.t<=raw[i-1].t)throw Error('Invalid OHLC at '+i);}
 function aggregate(n){const a=[];for(let i=0;i+n<=raw.length;){const q=raw[i],b=raw.slice(i,i+n);if(q.t%(n*300000)===0&&b.every((x,j)=>x.t===q.t+j*300000)){a.push({t:q.t+n*300000,o:q.o,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c,i:i+n-1});i+=n;}else i++;}return a;}
 // Complete buckets only; rolling history spans observed trading bars, not wall-clock hours.
 const h=aggregate(data.biasTF===15?3:6),z=aggregate(6),bias=[];let hi=null,lo=null,dir=0;
 for(let i=0;i<h.length;i++){const q=h[i];if(i>=4&&h[i].t-h[i-4].t===4*data.biasTF*60000){const p=h[i-2],a=[h[i-4],h[i-3],h[i-1],q];if(a.every(x=>p.h>x.h))hi=p.h;if(a.every(x=>p.l<x.l))lo=p.l;}if(hi!==null&&q.c>hi)dir=1;if(lo!==null&&q.c<lo)dir=-1;bias.push(dir);}
 const zones=z.map((q,i)=>{if(i<24)return null;const a=z.slice(i-24,i),high=Math.max(...a.map(x=>x.h)),low=Math.min(...a.map(x=>x.l)),atr=a.reduce((s,x)=>s+x.h-x.l,0)/24;return atr>0&&high-low>=4*atr?{high,low,atr}:null;});
 for(const n of [1]){const a=aggregate(n),signals=[];let j=-1,k=-1,w=[],last=-1;
 for(let i=1;i<a.length;i++){const q=a[i],p=a[i-1];while(j+1<h.length&&h[j+1].t<=q.t)j++;while(k+1<z.length&&z[k+1].t<=q.t){k++;const b=z[k];if(b.h-Math.max(b.o,b.c)>=unit)w.push({side:1,price:b.h,k});if(Math.min(b.o,b.c)-b.l>=unit)w.push({side:-1,price:b.l,k});}
 // Remove targets touched by any subsequent M5 candle, including between completed M30 buckets.
 for(let m=Math.max(last+1,0);m<=q.i;m++){const b=raw[m];w=w.filter(x=>k-x.k<=72&&(b.t<z[x.k].t||(x.side===1?b.h<x.price:b.l>x.price)));}last=q.i;
 const zone=zones[k],side=bias[j],hour=new Date(q.t).getUTCHours();if(q.t<=start||!zone||!side||hour<7||hour>=21||q.t-p.t!==n*300000||q.t-z[k].t>=1800000)continue;
 const {high,low,atr}=zone,edge=side===1?q.l<=low+.2*(high-low):q.h>=high-.2*(high-low);if(!edge)continue;
 const engulf=side===1?q.c>q.o&&p.c<p.o&&q.o<=p.c&&q.c>=p.o:q.c<q.o&&p.c>p.o&&q.o>=p.c&&q.c<=p.o;
 const rejection=side===1?q.c>q.o&&Math.min(q.o,q.c)-q.l>=Math.abs(q.c-q.o):q.c<q.o&&q.h-Math.max(q.o,q.c)>=Math.abs(q.c-q.o);
 const br=side===1?q.c>p.h:q.c<p.l,stop=side===1?Math.min(low,q.l)-.1*atr:Math.max(high,q.h)+.1*atr,risk=Math.abs(q.c-stop);
 if(risk<=0)continue;
 const targets=w.filter(x=>x.side===side&&side*(x.price-q.c)>0).map(x=>x.price).sort((x,y)=>side*(x-y));if(!targets.length)continue;
 signals.push({i:q.i,t:q.t,side,entry:q.c,stop,risk,targets,engulf,rejection,break:br,atr,high,low});}

 for(const signal of signals){const side=configuration.side==='BUY'?1:-1;if(signal.side!==side)continue;
  if(configuration.confirmation==='engulf'&&!signal.engulf)continue;const entry=signal.entry,stop=configuration.stopMode==='structure'?signal.stop:entry-side*signal.atr,risk=side*(entry-stop);
  if(risk<Math.max(5*unit,3*data.cost)||risk>4*signal.atr)continue;const target=signal.targets.find(x=>side*(x-entry)>=1.5*risk&&side*(x-entry)<=4*risk);if(target===undefined)continue;
  intents.push({id:'V15:'+intents.length,strategyId:'V15',signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side,...(configuration.stopMode==='structure'?{stop}:{stopDistance:signal.atr}),target,horizonBars:48,entryType:'MARKET',referencePrice:entry});
 }
 }
 return {signals:intents,diagnostics:{originalSignalRules:true,selection:"fixed candidate; no search",entryCorrection:"NEXT_M5_OPEN"},coverage:[]};
 }
 function v16Fixed(normalized){const configuration=normalized.configuration,intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost};

 const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,start=data.start,end=data.end;
 for(let i=0;i<raw.length;i++){const q=raw[i];if(!Object.values(q).every(Number.isFinite)||q.h<Math.max(q.o,q.c,q.l)||q.l>Math.min(q.o,q.c)||i&&q.t<=raw[i-1].t)throw Error('Invalid candle '+i);}
 const rows=[],years=[],diagnostics=[],samples=[];
 for(const n of [configuration.tf==='M15'?3:1]){
 const a=[];for(let i=0;i+n<=raw.length;){const q=raw[i],b=raw.slice(i,i+n);if(q.t%(n*300000)===0&&b.every((x,j)=>x.t===q.t+j*300000)){a.push({t:q.t+n*300000,o:q.o,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c,i:i+n-1});i+=n;}else i++;}
 const signals=[],d={tf:'M'+n*5,bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0};let piv=[],levels=[],states={1:null,'-1':null},last=-1;
 for(let i=0;i<a.length;i++){const q=a[i],p=a[i-1];if(p&&q.t-p.t!==n*300000){states={1:null,'-1':null};piv=[];levels=[];d.gaps++;}
 // Track only levels already known at the start of each raw candle.
 const touched=[];for(let m=last+1;m<=q.i;m++){const b=raw[m];levels=levels.filter(x=>{if(i-x.i>500)return false;if(x.side===1?b.h>=x.price:b.l<=x.price){touched.push(x);return false;}return true;});}last=q.i;
 for(const side of [1,-1]){let s=states[side];if(!s)continue;if(i-s.i>48||(side===1?q.l<=s.origin:q.h>=s.origin)){states[side]=null;continue;}
 if(side===1?q.l<s.extreme:q.h>s.extreme)s.extreme=side===1?q.l:q.h;
 if(touched.some(x=>x.side===-side&&(side===1?x.price<s.break:x.price>s.break)))s.hit=true;
 if(side*(q.c-s.break)>0){states[side]=null;if(q.t<start||q.t>=end)continue;d.breaks++;if(!s.hit||i<=s.i)continue;d.liquidity++;
 const stop=s.extreme-side*unit*.1,risk=side*(q.c-stop);if(!(risk>0))continue;
 const target=levels.filter(x=>x.side===side&&side*(x.price-q.c)>0).sort((x,y)=>side*(x.price-y.price))[0];if(!target){d.noTarget++;continue;}
 signals.push({t:q.t,i:q.i,side,entry:q.c,stop,target:target.price,risk,rr:side*(target.price-q.c)/risk,origin:s.origin,break:s.break});d.signals++;}
 }
 // Confirm a two-left/two-right pivot only after the second right candle closes.
 if(i>=4&&q.t-a[i-4].t===4*n*300000){const b=a[i-2],neighbors=[a[i-4],a[i-3],a[i-1],q];for(const side of [1,-1]){const price=side===1?b.h:b.l;if(!neighbors.every(x=>side===1?x.h<price:x.l>price))continue;const prev=[...piv].reverse().find(x=>x.side===-side);if(prev&&prev.i<i-2&&side*(price-prev.price)>0){const extreme=side===1?Math.min(a[i-1].l,q.l):Math.max(a[i-1].h,q.h);states[side]={i,origin:prev.price,break:price,extreme,hit:false};}piv.push({side,price,i:i-2});if(piv.length>100)piv.shift();if(neighbors.slice(2).every(x=>side===1?x.h<price:x.l>price))levels.push({side,price,i});}}
 if(q.h-Math.max(q.o,q.c)>=unit)levels.push({side:1,price:q.h,i});if(Math.min(q.o,q.c)-q.l>=unit)levels.push({side:-1,price:q.l,i});
 }
for(const signal of signals)intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-n*STEP,side:signal.side,stop:signal.stop,target:signal.target,entryType:'MARKET',referencePrice:signal.entry});}return {signals:intents,diagnostics:{originalSignalRules:true,selection:'FIXED_CONFIGURATION_NO_SEARCH'},coverage:[]};}

 function v17Fixed(normalized){const configuration=normalized.configuration,intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost};

const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,rows=[],years=[],diagnostics=[],samples=[];
for(let i=0;i<raw.length;i++){let b=raw[i];if(!Object.values(b).every(Number.isFinite)||b.h<Math.max(b.o,b.c,b.l)||b.l>Math.min(b.o,b.c)||i&&b.t<=raw[i-1].t)throw Error('Invalid candle '+i);}

for(const n of [12]){
const a=[];for(let i=0;i+n<=raw.length;){const b=raw.slice(i,i+n);if(b[0].t%(n*300000)===0&&b.every((x,k)=>x.t===b[0].t+k*300000)){a.push({t:b[0].t+n*300000,i:i+n-1,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c});i+=n;}else i++;}
const {structure,location,confirmation}=configuration;{
let j=0,piv=[],range=null,pending=null,serial=0,broken=null;const signals=[],d={tf:'M'+n*5+' → M5',bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0,trend:0,range:0};
for(let i=0;i<raw.length;i++){const b=raw[i],p=raw[i-1],t=b.t+300000;if(p&&b.t-p.t!==300000){pending=null;broken=null;d.gaps++;if(b.t-p.t>72*3600000){range=null;piv=[];}}
while(j<a.length&&a[j].i<=i){const k=j++,q=a[k];if(range&&(q.c>range.hi||q.c<range.lo)){broken={...range,side:q.c>range.hi?1:-1,i,phase:0,ext:q.c};range=null;pending=null;piv=[];d.breaks++;}if(k<4)continue;const ns=a.slice(k-4,k+1),v=ns[2];if(ns[4].t-ns[0].t!==4*n*300000)continue;for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((z,m)=>m===2||(side===1?z.h<price:z.l>price))){if(piv.at(-1)?.side===side){if(side*(price-piv.at(-1).price)>0)piv.pop();else continue;}piv.push({side,price,k:k-2});}}
piv=piv.filter(x=>k-x.k<=96);if(range||piv.length<(structure==='Strict'?4:2))continue;const four=piv.slice(structure==='Strict'?-4:-2),hs=four.filter(x=>x.side===1),ls=four.filter(x=>x.side===-1);if(hs.length!==(structure==='Strict'?2:1)||ls.length!==(structure==='Strict'?2:1))continue;const hi=Math.max(...hs.map(x=>x.price)),lo=Math.min(...ls.map(x=>x.price)),w=hi-lo,avg=a.slice(Math.max(0,k-19),k+1).reduce((s,x)=>s+x.h-x.l,0)/Math.min(k+1,20);if(structure==='Strict'&&(Math.abs(hs[0].price-hs[1].price)>.2*w||Math.abs(ls[0].price-ls[1].price)>.2*w))continue;if(w<(structure==='Strict'?3:3)*avg||q.c<=lo||q.c>=hi)continue;range={hi,lo,avg,id:++serial,known:i};d.range++;}
if(broken&&i>broken.i&&p){const z=broken,s=z.side,edge=s===1?z.hi:z.lo,w=z.hi-z.lo;if(i-z.i>288)broken=null;else if(s*(b.c-edge)<-.05*w){range={hi:z.hi,lo:z.lo,avg:z.avg,id:++serial,known:i};broken=null;}else {if(z.phase===0&&s*((s===1?b.l:b.h)-edge)<=.1*w){z.phase=1;z.ext=s===1?b.l:b.h;z.trigger=s===1?p.h:p.l;z.retest=i;}if(z.phase===1){z.ext=s===1?Math.min(z.ext,b.l):Math.max(z.ext,b.h);if(i>z.retest&&s*(b.c-z.trigger)>0&&s*(b.c-b.o)>0){const entry=b.c,stop=z.ext-s*.1*z.avg,risk=s*(entry-stop),target=edge+s*w;if(t>=data.start&&t<data.end&&risk>=Math.max(3*unit,3*data.cost)&&s*(target-entry)>=2*data.cost)signals.push({t,i,side:s,entry,stop,target,risk,rr:s*(target-entry)/risk,origin:z.lo,break:z.hi,rangeChart:true,engine:'Continuation'});broken=null;}}}} 
if(!range||i<=range.known||!p||b.t-p.t!==300000)continue;const {hi,lo,avg}=range,w=hi-lo;if(pending&&(i-pending.i>6||pending.id!==range.id))pending=null;
if((b.l<lo||location==='Edge retest'&&b.l<=lo+.1*w&&p.c>lo+.1*w)&&b.c>lo&&b.c<hi)pending={side:1,ext:b.l,i,id:range.id};else if((b.h>hi||location==='Edge retest'&&b.h>=hi-.1*w&&p.c<hi-.1*w)&&b.c<hi&&b.c>lo)pending={side:-1,ext:b.h,i,id:range.id};
if(!pending)continue;const s=pending.side;pending.ext=s===1?Math.min(pending.ext,b.l):Math.max(pending.ext,b.h);if(b.c<=lo||b.c>=hi){pending=null;continue;}if(s*(b.c-b.o)<=0||confirmation==='engulfing'&&!(s*(p.c-p.o)<0&&s*(b.o-p.c)<=0&&s*(b.c-p.o)>=0)||confirmation==='break'&&(i===pending.i||s*(b.c-(s===1?p.h:p.l))<=0))continue;
const entry=b.c,stop=pending.ext-s*.1*avg,boundary=s===1?hi:lo,target=boundary,risk=s*(entry-stop);pending=null;if(!Number.isFinite(target)||t<data.start||t>=data.end||risk<Math.max(3*unit,3*data.cost)||s*(target-entry)<2*data.cost||s*(entry-(s===1?lo:hi))>.35*w)continue;signals.push({t,i,side:s,entry,stop,target,risk,rr:s*(target-entry)/risk,origin:lo,break:hi,rangeChart:true,chart:[],engine:'Range'});d.signals++;}
for(const signal of signals){if(configuration.engine!=='Combined'&&signal.engine!==configuration.engine)continue;const stop=configuration.management==='Wide Original'?signal.entry-signal.side*signal.risk*1.5:signal.stop;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop,target:signal.target,entryType:'MARKET',referencePrice:signal.entry,engine:signal.engine});} }}return {signals:intents,diagnostics:{originalSignalRules:true,selection:'FIXED_CONFIGURATION_NO_SEARCH'},coverage:[]};}

 function v171Fixed(normalized){const configuration=normalized.configuration,intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost};

const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,rows=[],years=[],diagnostics=[],samples=[];
for(let i=0;i<raw.length;i++){let b=raw[i];if(!Object.values(b).every(Number.isFinite)||b.h<Math.max(b.o,b.c,b.l)||b.l>Math.min(b.o,b.c)||i&&b.t<=raw[i-1].t)throw Error('Invalid candle '+i);}

for(const n of [Number(configuration.tf.slice(1))/5]){
const a=[];for(let i=0;i+n<=raw.length;){const b=raw.slice(i,i+n);if(b[0].t%(n*300000)===0&&b.every((x,k)=>x.t===b[0].t+k*300000)){a.push({t:b[0].t+n*300000,i:i+n-1,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c});i+=n;}else i++;}
const {structure,location,confirmation}=configuration;{
let micro=[],wicks=[],j=0,piv=[],range=null,pending=null,serial=0,broken=null;const signals=[],d={tf:'M'+n*5+' → M5',bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0,trend:0,range:0};
for(let i=0;i<raw.length;i++){const b=raw[i],p=raw[i-1],t=b.t+300000;if(p&&b.t-p.t!==300000){pending=null;broken=null;micro=[];wicks=[];d.gaps++;if(b.t-p.t>72*3600000){range=null;piv=[];}}
while(j<a.length&&a[j].i<=i){const k=j++,q=a[k];if(range&&(q.c>range.hi||q.c<range.lo)){broken={...range,side:q.c>range.hi?1:-1,i,phase:0,ext:q.c};range=null;pending=null;piv=[];d.breaks++;}if(k<4)continue;const ns=a.slice(k-4,k+1),v=ns[2];if(ns[4].t-ns[0].t!==4*n*300000)continue;for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((z,m)=>m===2||(side===1?z.h<price:z.l>price))){if(piv.at(-1)?.side===side){if(side*(price-piv.at(-1).price)>0)piv.pop();else continue;}piv.push({side,price,k:k-2});}}
piv=piv.filter(x=>k-x.k<=96);if(range||piv.length<(structure==='Strict'?4:2))continue;const four=piv.slice(structure==='Strict'?-4:-2),hs=four.filter(x=>x.side===1),ls=four.filter(x=>x.side===-1);if(hs.length!==(structure==='Strict'?2:1)||ls.length!==(structure==='Strict'?2:1))continue;const hi=Math.max(...hs.map(x=>x.price)),lo=Math.min(...ls.map(x=>x.price)),w=hi-lo,avg=a.slice(Math.max(0,k-19),k+1).reduce((s,x)=>s+x.h-x.l,0)/Math.min(k+1,20);if(structure==='Strict'&&(Math.abs(hs[0].price-hs[1].price)>.2*w||Math.abs(ls[0].price-ls[1].price)>.2*w))continue;if(w<(structure==='Strict'?3:3)*avg||q.c<=lo||q.c>=hi)continue;range={hi,lo,avg,id:++serial,known:i};d.range++;}
wicks=wicks.filter(x=>i-x.i<=288&&(x.side===1?b.h<x.price:b.l>x.price));if(i>=4&&raw[i].t-raw[i-4].t===1200000){const v=raw[i-2],ns=raw.slice(i-4,i+1);for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((x,k)=>k===2||(side===1?x.h<price:x.l>price)))micro.push({side,price,i:i-2});}}micro=micro.filter(x=>i-x.i<=96);if(b.h-Math.max(b.o,b.c)>=unit)wicks.push({side:1,price:b.h,i});if(Math.min(b.o,b.c)-b.l>=unit)wicks.push({side:-1,price:b.l,i});
if(!range||i<=range.known||!p||b.t-p.t!==300000)continue;const {hi,lo,avg}=range,w=hi-lo;if(pending&&(i-pending.i>6||pending.id!==range.id))pending=null;
if((b.l<lo||location==='Edge retest'&&b.l<=lo+.1*w&&p.c>lo+.1*w)&&b.c>lo&&b.c<hi)pending={side:1,ext:b.l,i,id:range.id};else if((b.h>hi||location==='Edge retest'&&b.h>=hi-.1*w&&p.c<hi-.1*w)&&b.c<hi&&b.c>lo)pending={side:-1,ext:b.h,i,id:range.id};
if(!pending)continue;const s=pending.side;pending.ext=s===1?Math.min(pending.ext,b.l):Math.max(pending.ext,b.h);if(b.c<=lo||b.c>=hi){pending=null;continue;}if(s*(b.c-b.o)<=0||confirmation==='engulfing'&&!(s*(p.c-p.o)<0&&s*(b.o-p.c)<=0&&s*(b.c-p.o)>=0)||confirmation==='CHoCH'&&(i===pending.i||!micro.some(x=>x.side===s&&x.i<pending.i&&x===micro.filter(y=>y.side===s&&y.i<pending.i).at(-1)&&s*(b.c-x.price)>0&&s*(p.c-x.price)<=0)))continue;
const entry=b.c,stop=pending.ext-s*.1*avg,boundary=s===1?hi:lo,target=boundary,wick=wicks.filter(x=>x.i<i&&x.side===s&&s*(x.price-entry)>=2*data.cost&&s*(boundary-x.price)>=0).sort((a,b)=>s*(a.price-b.price))[0]?.price,risk=s*(entry-stop);pending=null;if(!Number.isFinite(target)||t<data.start||t>=data.end||risk<Math.max(3*unit,3*data.cost)||s*(target-entry)<2*data.cost||s*(entry-(s===1?lo:hi))>.35*w)continue;signals.push({t,i,side:s,entry,stop,target,wick,risk,rr:s*(target-entry)/risk,origin:lo,break:hi,rangeChart:true,chart:[],engine:'Range'});d.signals++;}
for(const signal of signals){if(configuration.engine==='Wick'&&!Number.isFinite(signal.wick))continue;const target=configuration.engine==='Wick'?signal.wick:signal.target;const stop=configuration.management==='Wide Original'?signal.entry-signal.side*signal.risk*1.5:signal.stop;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop,target,entryType:'MARKET',referencePrice:signal.entry,engine:configuration.engine});} }}return {signals:intents,diagnostics:{originalSignalRules:true,selection:'FIXED_CONFIGURATION_NO_SEARCH'},coverage:[]};}

 function v172Fixed(normalized){const configuration=normalized.configuration,intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost};

const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,rows=[],years=[],diagnostics=[],samples=[];
for(let i=0;i<raw.length;i++){let b=raw[i];if(!Object.values(b).every(Number.isFinite)||b.h<Math.max(b.o,b.c,b.l)||b.l>Math.min(b.o,b.c)||i&&b.t<=raw[i-1].t)throw Error('Invalid candle '+i);}

// Causal H1 parent range snapshots, available only after hourly close.
const parents=[],hours=[];let hp=[],parent=null,epoch=0;
for(let i=0;i<raw.length;i++){const b=raw[i];if(i&&b.t-raw[i-1].t>72*3600000){parent=null;hp=[];epoch++;}if((b.t+300000)%3600000===0&&i>=11&&b.t-raw[i-11].t===3300000){const z=raw.slice(i-11,i+1),q={h:Math.max(...z.map(x=>x.h)),l:Math.min(...z.map(x=>x.l)),c:b.c,t:b.t};hours.push(q);if(parent&&(q.c>parent.hi||q.c<parent.lo)){parent=null;hp=[];epoch++;}const k=hours.length-1,ns=hours.slice(-5);if(ns.length===5&&ns[4].t-ns[0].t===14400000){const v=ns[2];for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((x,j)=>j===2||(side===1?x.h<price:x.l>price))){if(hp.at(-1)?.side===side){if(side*(price-hp.at(-1).price)>0)hp.pop();else continue;}hp.push({side,price,k:k-2});}}}hp=hp.filter(x=>k-x.k<=96);if(!parent&&hp.length>=4){const z=hp.slice(-4),hs=z.filter(x=>x.side===1),ls=z.filter(x=>x.side===-1);if(hs.length===2&&ls.length===2){const hi=Math.max(...hs.map(x=>x.price)),lo=Math.min(...ls.map(x=>x.price)),w=hi-lo,avg=hours.slice(-20).reduce((s,x)=>s+x.h-x.l,0)/Math.min(20,hours.length);if(w>=3*avg&&Math.abs(hs[0].price-hs[1].price)<=.2*w&&Math.abs(ls[0].price-ls[1].price)<=.2*w&&q.c>lo&&q.c<hi)parent={hi,lo,id:++epoch};}}}parents.push(parent);}
for(const n of [Number(configuration.tf.slice(1))/5]){
const a=[];for(let i=0;i+n<=raw.length;){const b=raw.slice(i,i+n);if(b[0].t%(n*300000)===0&&b.every((x,k)=>x.t===b[0].t+k*300000)){a.push({t:b[0].t+n*300000,i:i+n-1,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c});i+=n;}else i++;}
const {structure,location,confirmation}=configuration;{
let parentId=null,micro=[],wicks=[],j=0,piv=[],range=null,pending=null,serial=0,broken=null;const signals=[],d={tf:'H1 / M'+n*5+' → M5',bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0,trend:0,range:0};
for(let i=0;i<raw.length;i++){const b=raw[i],p=raw[i-1],t=b.t+300000;if(p&&b.t-p.t!==300000){pending=null;broken=null;micro=[];wicks=[];d.gaps++;if(b.t-p.t>72*3600000){range=null;piv=[];}}
const outer=parents[i];if(parentId!==outer?.id){range=null;pending=null;piv=[];parentId=outer?.id;}while(j<a.length&&a[j].i<=i){const k=j++,q=a[k];if(range&&(q.c>range.hi||q.c<range.lo)){broken={...range,side:q.c>range.hi?1:-1,i,phase:0,ext:q.c};range=null;pending=null;piv=[];d.breaks++;}if(k<4)continue;const ns=a.slice(k-4,k+1),v=ns[2];if(ns[4].t-ns[0].t!==4*n*300000)continue;for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((z,m)=>m===2||(side===1?z.h<price:z.l>price))){if(piv.at(-1)?.side===side){if(side*(price-piv.at(-1).price)>0)piv.pop();else continue;}piv.push({side,price,k:k-2});}}
piv=piv.filter(x=>k-x.k<=96);if(!outer||range||piv.length<(structure==='Strict'?4:2))continue;const four=piv.slice(structure==='Strict'?-4:-2),hs=four.filter(x=>x.side===1),ls=four.filter(x=>x.side===-1);if(hs.length!==(structure==='Strict'?2:1)||ls.length!==(structure==='Strict'?2:1))continue;const hi=Math.max(...hs.map(x=>x.price)),lo=Math.min(...ls.map(x=>x.price)),w=hi-lo,avg=a.slice(Math.max(0,k-19),k+1).reduce((s,x)=>s+x.h-x.l,0)/Math.min(k+1,20);if(structure==='Strict'&&(Math.abs(hs[0].price-hs[1].price)>.2*w||Math.abs(ls[0].price-ls[1].price)>.2*w))continue;if(lo<outer.lo||hi>outer.hi||w>.85*(outer.hi-outer.lo))continue;if(w<(structure==='Strict'?3:3)*avg||q.c<=lo||q.c>=hi)continue;range={hi,lo,avg,id:++serial,known:i};d.range++;}
wicks=wicks.filter(x=>i-x.i<=288&&(x.side===1?b.h<x.price:b.l>x.price));if(i>=4&&raw[i].t-raw[i-4].t===1200000){const v=raw[i-2],ns=raw.slice(i-4,i+1);for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((x,k)=>k===2||(side===1?x.h<price:x.l>price)))micro.push({side,price,i:i-2});}}micro=micro.filter(x=>i-x.i<=96);if(b.h-Math.max(b.o,b.c)>=unit)wicks.push({side:1,price:b.h,i});if(Math.min(b.o,b.c)-b.l>=unit)wicks.push({side:-1,price:b.l,i});
if(!outer||!range||i<=range.known||!p||b.t-p.t!==300000)continue;const {hi,lo,avg}=range,w=hi-lo;if(pending&&(i-pending.i>6||pending.id!==range.id))pending=null;
if((b.l<lo||location==='Edge retest'&&b.l<=lo+.1*w&&p.c>lo+.1*w)&&b.c>lo&&b.c<hi)pending={side:1,ext:b.l,i,id:range.id};else if((b.h>hi||location==='Edge retest'&&b.h>=hi-.1*w&&p.c<hi-.1*w)&&b.c<hi&&b.c>lo)pending={side:-1,ext:b.h,i,id:range.id};
if(!pending)continue;const s=pending.side;pending.ext=s===1?Math.min(pending.ext,b.l):Math.max(pending.ext,b.h);if(b.c<=lo||b.c>=hi){pending=null;continue;}if(s*(b.c-b.o)<=0||confirmation==='engulfing'&&!(s*(p.c-p.o)<0&&s*(b.o-p.c)<=0&&s*(b.c-p.o)>=0)||confirmation==='CHoCH'&&(i===pending.i||!micro.some(x=>x.side===s&&x.i<pending.i&&x===micro.filter(y=>y.side===s&&y.i<pending.i).at(-1)&&s*(b.c-x.price)>0&&s*(p.c-x.price)<=0)))continue;
const entry=b.c,stop=pending.ext-s*.1*avg,boundary=s===1?hi:lo,target=boundary,wick=wicks.filter(x=>x.i<i&&x.side===s&&s*(x.price-entry)>=2*data.cost&&s*(boundary-x.price)>=0).sort((a,b)=>s*(a.price-b.price))[0]?.price,risk=s*(entry-stop);pending=null;if(!Number.isFinite(target)||t<data.start||t>=data.end||risk<Math.max(3*unit,3*data.cost)||s*(target-entry)<2*data.cost||s*(entry-(s===1?lo:hi))>.35*w)continue;signals.push({t,i,side:s,entry,stop,target,wick,external:s===1?outer.hi:outer.lo,risk,rr:s*(target-entry)/risk,origin:lo,break:hi,rangeChart:true,chart:[],engine:'Range'});d.signals++;}
for(const signal of signals){if(configuration.direction!=='ALL'&&signal.side!==(configuration.direction==='BUY'?1:-1))continue;const target=configuration.engine==='External'?signal.external:signal.target;const stop=configuration.management==='Wide Original'?signal.entry-signal.side*signal.risk*1.5:signal.stop;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop,target,entryType:'MARKET',referencePrice:signal.entry,engine:configuration.engine});} }}return {signals:intents,diagnostics:{originalSignalRules:true,selection:'FIXED_CONFIGURATION_NO_SEARCH'},coverage:[]};}

 function v173Fixed(normalized){const configuration=normalized.configuration,intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost};

const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,rows=[],years=[],diagnostics=[],samples=[];
for(let i=0;i<raw.length;i++){let b=raw[i];if(!Object.values(b).every(Number.isFinite)||b.h<Math.max(b.o,b.c,b.l)||b.l>Math.min(b.o,b.c)||i&&b.t<=raw[i-1].t)throw Error('Invalid candle '+i);}

// Causal H1 parent range snapshots, available only after hourly close.
for(const parentN of [Number(configuration.parentTF.slice(1))/5]){const parents=[],hours=[];let hp=[],parent=null,epoch=0;
for(let i=0;i<raw.length;i++){const b=raw[i];if(i&&b.t-raw[i-1].t>72*3600000){parent=null;hp=[];epoch++;}if((b.t+300000)%(parentN*300000)===0&&i>=parentN-1&&b.t-raw[i-parentN+1].t===(parentN-1)*300000){const z=raw.slice(i-parentN+1,i+1),q={h:Math.max(...z.map(x=>x.h)),l:Math.min(...z.map(x=>x.l)),c:b.c,t:b.t};hours.push(q);if(parent&&(q.c>parent.hi||q.c<parent.lo)){parent=null;hp=[];epoch++;}const k=hours.length-1,ns=hours.slice(-5);if(ns.length===5&&ns[4].t-ns[0].t===4*parentN*300000){const v=ns[2];for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((x,j)=>j===2||(side===1?x.h<price:x.l>price))){if(hp.at(-1)?.side===side){if(side*(price-hp.at(-1).price)>0)hp.pop();else continue;}hp.push({side,price,k:k-2});}}}hp=hp.filter(x=>k-x.k<=96);if(!parent&&hp.length>=4){const z=hp.slice(-4),hs=z.filter(x=>x.side===1),ls=z.filter(x=>x.side===-1);if(hs.length===2&&ls.length===2){const hi=Math.max(...hs.map(x=>x.price)),lo=Math.min(...ls.map(x=>x.price)),w=hi-lo,avg=hours.slice(-20).reduce((s,x)=>s+x.h-x.l,0)/Math.min(20,hours.length);if(w>=3*avg&&Math.abs(hs[0].price-hs[1].price)<=.2*w&&Math.abs(ls[0].price-ls[1].price)<=.2*w&&q.c>lo&&q.c<hi)parent={hi,lo,id:++epoch};}}}parents.push(parent);}
for(const n of [1]){
const a=[];for(let i=0;i+n<=raw.length;){const b=raw.slice(i,i+n);if(b[0].t%(n*300000)===0&&b.every((x,k)=>x.t===b[0].t+k*300000)){a.push({t:b[0].t+n*300000,i:i+n-1,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c});i+=n;}else i++;}
const {structure,location,confirmation}=configuration;{
let parentId=null,micro=[],wicks=[],j=0,piv=[],range=null,pending=null,serial=0,broken=null;const signals=[],d={tf:'M'+parentN*5+' / M'+n*5+' → M5',bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0,trend:0,range:0};
for(let i=0;i<raw.length;i++){const b=raw[i],p=raw[i-1],t=b.t+300000;if(p&&b.t-p.t!==300000){pending=null;broken=null;micro=[];wicks=[];d.gaps++;if(b.t-p.t>72*3600000){range=null;piv=[];}}
const outer=parents[i];if(parentId!==outer?.id){range=null;pending=null;piv=[];parentId=outer?.id;}while(j<a.length&&a[j].i<=i){const k=j++,q=a[k];if(range&&(q.c>range.hi||q.c<range.lo)){broken={...range,side:q.c>range.hi?1:-1,i,phase:0,ext:q.c};range=null;pending=null;piv=[];d.breaks++;}if(k<4)continue;const ns=a.slice(k-4,k+1),v=ns[2];if(ns[4].t-ns[0].t!==4*n*300000)continue;for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((z,m)=>m===2||(side===1?z.h<price:z.l>price))){if(piv.at(-1)?.side===side){if(side*(price-piv.at(-1).price)>0)piv.pop();else continue;}piv.push({side,price,k:k-2});}}
piv=piv.filter(x=>k-x.k<=96);if(!outer||range||piv.length<(structure==='Strict'?4:2))continue;const four=piv.slice(structure==='Strict'?-4:-2),hs=four.filter(x=>x.side===1),ls=four.filter(x=>x.side===-1);if(hs.length!==(structure==='Strict'?2:1)||ls.length!==(structure==='Strict'?2:1))continue;const hi=Math.max(...hs.map(x=>x.price)),lo=Math.min(...ls.map(x=>x.price)),w=hi-lo,avg=a.slice(Math.max(0,k-19),k+1).reduce((s,x)=>s+x.h-x.l,0)/Math.min(k+1,20);if(structure==='Strict'&&(Math.abs(hs[0].price-hs[1].price)>.2*w||Math.abs(ls[0].price-ls[1].price)>.2*w))continue;if(lo<outer.lo||hi>outer.hi||w>.85*(outer.hi-outer.lo))continue;if(w<(structure==='Strict'?3:3)*avg||q.c<=lo||q.c>=hi)continue;range={hi,lo,avg,id:++serial,known:i};d.range++;}
wicks=wicks.filter(x=>i-x.i<=288&&(x.side===1?b.h<x.price:b.l>x.price));if(i>=4&&raw[i].t-raw[i-4].t===1200000){const v=raw[i-2],ns=raw.slice(i-4,i+1);for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((x,k)=>k===2||(side===1?x.h<price:x.l>price)))micro.push({side,price,i:i-2});}}micro=micro.filter(x=>i-x.i<=96);if(b.h-Math.max(b.o,b.c)>=unit)wicks.push({side:1,price:b.h,i});if(Math.min(b.o,b.c)-b.l>=unit)wicks.push({side:-1,price:b.l,i});
if(!outer||!range||i<=range.known||!p||b.t-p.t!==300000)continue;const {hi,lo,avg}=range,w=hi-lo;if(pending&&(i-pending.i>6||pending.id!==range.id))pending=null;
if((b.l<lo||location==='Edge retest'&&b.l<=lo+.1*w&&p.c>lo+.1*w)&&b.c>lo&&b.c<hi)pending={side:1,ext:b.l,i,id:range.id};else if((b.h>hi||location==='Edge retest'&&b.h>=hi-.1*w&&p.c<hi-.1*w)&&b.c<hi&&b.c>lo)pending={side:-1,ext:b.h,i,id:range.id};
if(!pending)continue;const s=pending.side;pending.ext=s===1?Math.min(pending.ext,b.l):Math.max(pending.ext,b.h);if(b.c<=lo||b.c>=hi){pending=null;continue;}if(s*(b.c-b.o)<=0||confirmation==='engulfing'&&!(s*(p.c-p.o)<0&&s*(b.o-p.c)<=0&&s*(b.c-p.o)>=0)||confirmation==='CHoCH'&&(i===pending.i||!micro.some(x=>x.side===s&&x.i<pending.i&&x===micro.filter(y=>y.side===s&&y.i<pending.i).at(-1)&&s*(b.c-x.price)>0&&s*(p.c-x.price)<=0)))continue;
const entry=b.c,stop=pending.ext-s*.1*avg,boundary=s===1?hi:lo,target=boundary,wick=wicks.filter(x=>x.i<i&&x.side===s&&s*(x.price-entry)>=2*data.cost&&s*(boundary-x.price)>=0).sort((a,b)=>s*(a.price-b.price))[0]?.price,risk=s*(entry-stop);const pendingExtreme=pending.ext;pending=null;if(!Number.isFinite(target)||t<data.start||t>=data.end||risk<Math.max(3*unit,3*data.cost)||s*(target-entry)<2*data.cost||s*(entry-(s===1?lo:hi))>.35*w)continue;signals.push({t,i,side:s,entry,stop,swingStop:(s===1?Math.min(lo,pendingExtreme):Math.max(hi,pendingExtreme))-s*.1*avg,target,wick,external:s===1?outer.hi:outer.lo,risk,rr:s*(target-entry)/risk,origin:lo,break:hi,rangeChart:true,chart:[],engine:'Range'});d.signals++;}
for(const signal of signals){if(configuration.direction!=='ALL'&&signal.side!==(configuration.direction==='BUY'?1:-1))continue;const target=configuration.engine==='External'?signal.external:signal.target;const stop=configuration.management==='Wide Original'?signal.entry-signal.side*signal.risk*1.5:signal.stop;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop,target,entryType:'MARKET',referencePrice:signal.entry,engine:configuration.engine});} }}}return {signals:intents,diagnostics:{originalSignalRules:true,selection:'FIXED_CONFIGURATION_NO_SEARCH'},coverage:[]};}
 function v9Fixed(normalized){const cfg=normalized.configuration,intents=[],data={candles:normalized.candles,symbol:normalized.symbol,signalStartIndex:normalized.signalStartIndex,cost:normalized.config.cost};
 const bars=data.candles.map(c=>({t:Date.parse(c.timestamp),o:+c.open,h:+c.high,l:+c.low,c:+c.close})),unit=data.symbol==='XAUUSD'?.1:.0001,start=bars[data.signalStartIndex].t;
 const states=[5,15,60].map(m=>({m,step:m*60000,n:m/5,b:null,hist:[],hi:null,lo:null,bias:0,event:null,wicks:[],setup:null}));
 function update(s,b){
 const t=Math.floor(b.t/s.step)*s.step;if(!s.b||s.b.t!==t)s.b={...b,t,n:0,valid:true};const a=s.b;
 if(b.t!==t+a.n*300000)a.valid=false;a.n++;a.h=Math.max(a.h,b.h);a.l=Math.min(a.l,b.l);a.c=b.c;
 if(!a.valid||a.n!==s.n)return;
 const time=t+s.step,h=s.hist,p=h.at(-1);s.wicks=s.wicks.filter(w=>time-w.time<=72*s.step&&(w.side===1?a.h<w.price:a.l>w.price));
 h.push({...a});if(h.length>100)h.shift();
 if(h.length>=5){const q=h.at(-3),neighbors=[h.at(-5),h.at(-4),h.at(-2),h.at(-1)];if(neighbors.every(x=>q.h>x.h))s.hi=q.h;if(neighbors.every(x=>q.l<x.l))s.lo=q.l;}
 let side=0,type='';
 if(s.hi!==null&&a.h>s.hi&&a.c<s.hi){side=-1;type='sweep';}
 else if(s.lo!==null&&a.l<s.lo&&a.c>s.lo){side=1;type='sweep';}
 else if(p&&s.hi!==null&&a.c>s.hi&&p.c<=s.hi){side=1;type='break';}
 else if(p&&s.lo!==null&&a.c<s.lo&&p.c>=s.lo){side=-1;type='break';}
 if(side){s.bias=side;s.event={side,type,time};}
 if(s.m===15&&p){const up=a.c>a.o&&a.l<=p.l&&a.c>p.l,down=a.c<a.o&&a.h>=p.h&&a.c<p.h;if(up||down)s.setup={side:up?1:-1,time,level:up?a.l:a.h};}
 for(const d of [1,-1]){const price=d===1?a.h:a.l,body=d===1?Math.max(a.o,a.c):Math.min(a.o,a.c);if(Math.abs(price-body)>=unit)s.wicks.push({side:d,price,time});}
 }
 const features=[];let atr=0,fast=0,slow=0,plus=0,minus=0,adx=0,atrBase=0;
 for(let i=0;i<bars.length;i++){const b=bars[i],p=bars[i-1]||b;const tr=Math.max(b.h-b.l,Math.abs(b.h-p.c),Math.abs(b.l-p.c));atr=i?atr+(tr-atr)/14:tr;
 const oldFast=fast;fast=i?fast+(b.c-fast)*2/21:b.c;slow=i?slow+(b.c-slow)*2/81:b.c;atrBase=i?atrBase+(atr-atrBase)/100:atr;const up=b.h-p.h,down=p.l-b.l;plus+=( (up>down&&up>0?up:0)-plus)/14;minus+=((down>up&&down>0?down:0)-minus)/14;adx+=((plus+minus?100*Math.abs(plus-minus)/(plus+minus):0)-adx)/14;
 for(const s of states)update(s,b);if(data.v11)for(const s of states)if(s.m!==5)s.wicks=s.wicks.filter(w=>w.time===b.t+300000||(w.side===1?b.h<w.price:b.l>w.price));
 const [m5,m15,h1]=states,time=b.t+300000,side=h1.event?.side||0,setup=m15.setup;
 const valid=side&&time-h1.event.time<=10*3600000&&setup?.side===side&&setup.time>=h1.event.time&&time-setup.time<=3600000;
 const engulf=side===1?b.c>b.o&&p.c<p.o&&b.o<=p.c&&b.c>=p.o:b.c<b.o&&p.c>p.o&&b.o>=p.c&&b.c<=p.o;
 const br=side===1?b.c>b.o&&b.c>p.h:b.c<b.o&&b.c<p.l;
 const swing=side===1?m5.lo:m5.hi;
 const sl=swing===null?null:swing-side*.15*atr;
 const targets=valid?[...m15.wicks,...h1.wicks].filter(w=>w.side===side&&w.time<time&&side*(w.price-b.c)>0).map(w=>w.price).sort((a,b)=>side*(a-b)):[];
 features.push(valid&&sl!==null?{side,sl,atr,engulf,br,targets,type:h1.event.type,regime:Math.abs(fast-slow)<atr?'range':fast>slow?'uptrend':'downtrend',adx, slope:atr?(fast-oldFast)/atr:0,vol:atrBase?atr/atrBase:1,age:(time-h1.event.time)/3600000,displacement:atr?Math.abs(b.c-b.o)/atr:0}:null);
 }

 for(let i=data.signalStartIndex;i<bars.length;i++){const b=bars[i],f=features[i],hour=new Date(b.t+STEP).getUTCHours();if(!f||hour<7||hour>=21||!(cfg.confirmation==='engulfing'?f.engulf:f.br)||(cfg.event!=='both'&&cfg.event!==f.type))continue;const risk=f.side*(b.c-f.sl);if(risk<Math.max(5*unit,5*data.cost)||risk>4*f.atr)continue;const target=f.targets.find(x=>f.side*(x-b.c)>=cfg.minRR*risk&&f.side*(x-b.c)<=4*risk);if(target===undefined)continue;intents.push({id:'V9:'+intents.length,strategyId:'V9',signalIndex:i,signalTime:b.t+STEP,availableAt:b.t+STEP,signalCandleTime:b.t,side:f.side,stop:f.sl,target,referencePrice:b.c,entryType:'MARKET',horizonBars:120});}
 return {signals:intents,diagnostics:{originalSignalRules:true,selection:'FIXED_CONFIGURATION_NO_SEARCH'},coverage:[]};}
 function v12Fixed(normalized){const cfg=normalized.configuration,intents=[],data={candles:normalized.candles,symbol:normalized.symbol,signalStartIndex:normalized.signalStartIndex,cost:normalized.config.cost,risk:normalized.config.riskFraction};
 const b=data.candles.map(c=>({t:Date.parse(c.timestamp),o:+c.open,h:+c.high,l:+c.low,c:+c.close})),start=data.signalStartIndex;
 if(!Number.isFinite(data.cost)||data.cost<0||!(data.risk>0&&data.risk<=.05))throw Error('Invalid cost or risk');
 const unit=data.symbol==='XAUUSD'?.1:.0001, names=['Trend pullback','London breakout','Asian range reversal','Volatility expansion','Mean reversion','Momentum continuation','Failed breakout reversal','Liquidity sweep'];
 const f=[];let fast=0,slow=0,atr=0,base=0,day=-1,ah=-Infinity,al=Infinity,ac=0,contiguous=0,ph=null,pl=null;
 for(let i=0;i<b.length;i++){const q=b[i],p=b[i-1]||q,hour=new Date(q.t+300000).getUTCHours(),d=Math.floor(q.t/86400000),gap=i>0&&q.t!==p.t+300000;
 contiguous=gap?1:contiguous+1;if(gap){ph=null;pl=null;}if(d!==day){day=d;ah=-Infinity;al=Infinity;ac=0;}
 const prevFast=fast,prevAtr=atr;fast=i?fast+(q.c-fast)*2/21:q.c;slow=i?slow+(q.c-slow)*2/81:q.c;const tr=Math.max(q.h-q.l,Math.abs(q.h-p.c),Math.abs(q.l-p.c));atr=i?atr+(tr-atr)/14:tr;base=i?base+(atr-base)/100:atr;
 if(new Date(q.t).getUTCHours()<7){ah=Math.max(ah,q.h);al=Math.min(al,q.l);ac++;}
 if(i>=4&&contiguous>=5){const z=b[i-2],ns=[b[i-4],b[i-3],b[i-1],q];if(ns.every(x=>z.h>x.h))ph=z.h;if(ns.every(x=>z.l<x.l))pl=z.l;}
 const signals=Array(8).fill(0);if(i>=100&&contiguous>=25&&atr>0&&hour>=7&&hour<21){const hist=b.slice(i-24,i),hi=Math.max(...hist.map(x=>x.h)),lo=Math.min(...hist.map(x=>x.l)),mean=hist.reduce((s,x)=>s+x.c,0)/24,sd=Math.sqrt(hist.reduce((s,x)=>s+(x.c-mean)**2,0)/24),dir=q.c>q.o?1:q.c<q.o?-1:0,trend=fast>slow&&fast>prevFast?1:fast<slow&&fast<prevFast?-1:0;
 if(trend===1&&q.l<=fast&&q.c>fast&&dir===1)signals[0]=1;if(trend===-1&&q.h>=fast&&q.c<fast&&dir===-1)signals[0]=-1;
 if(ac>=80&&hour<11){if(p.c<=ah&&q.c>ah)signals[1]=1;if(p.c>=al&&q.c<al)signals[1]=-1;}
 if(ac>=80&&hour<13){if(q.l<al&&q.c>al&&dir===1)signals[2]=1;if(q.h>ah&&q.c<ah&&dir===-1)signals[2]=-1;}
 if(prevAtr<base&&tr>=1.8*prevAtr&&Math.abs(q.c-q.o)>=atr){if(q.c>hi)signals[3]=1;if(q.c<lo)signals[3]=-1;}
 if(sd>0&&Math.abs(fast-slow)<atr){if(p.c<mean-2*sd&&q.c>p.c&&dir===1)signals[4]=1;if(p.c>mean+2*sd&&q.c<p.c&&dir===-1)signals[4]=-1;}
 if(trend===1&&q.c>hi&&dir===1)signals[5]=1;if(trend===-1&&q.c<lo&&dir===-1)signals[5]=-1;
 if(q.h>hi&&q.c<hi&&dir===-1)signals[6]=-1;if(q.l<lo&&q.c>lo&&dir===1)signals[6]=1;
 if(pl!==null&&q.l<pl&&q.c>pl&&dir===1)signals[7]=1;if(ph!==null&&q.h>ph&&q.c<ph&&dir===-1)signals[7]=-1;
 }f.push({signals,atr});
 }

 const engine=names.indexOf(cfg.engine);for(let i=start;i<b.length;i++){const q=b[i],side=f[i].signals[engine],risk=Math.max(cfg.mult*f[i].atr,5*unit,5*data.cost);if(!side||risk>4*f[i].atr)continue;intents.push({id:'V12:'+intents.length,strategyId:'V12',signalIndex:i,signalTime:q.t+STEP,availableAt:q.t+STEP,signalCandleTime:q.t,side,stopDistance:risk,rr:cfg.rr,referencePrice:q.c,entryType:'MARKET',horizonBars:48,engine:cfg.engine});}
 return {signals:intents,diagnostics:{originalSignalRules:true,selection:'FIXED_CONFIGURATION_NO_SEARCH'},coverage:[]};}
 function v19Fixed(normalized){if(normalized.symbol&&normalized.symbol!=='EURUSD')throw Error('V19 original rules support EURUSD only');const configuration=normalized.configuration,step=STEP,unit=.0001,intents=[],raw=normalized.candles.map(x=>({t:Date.parse(x.timestamp),o:x.open,h:x.high,l:x.low,c:x.close}));
for(const n of [configuration.tf==='M15'?3:1]){
const tf='M'+5*n,a=[],signals=[];let piv=[],used=new Set();
for(let i=n-1;i<raw.length;i++){const b=raw[i];if((b.t+step)%(n*step)||b.t-raw[i-n+1].t!==(n-1)*step)continue;const z=raw.slice(i-n+1,i+1),q={t:b.t+step,i,h:Math.max(...z.map(x=>x.h)),l:Math.min(...z.map(x=>x.l)),c:b.c};const p=a.at(-1);if(p&&q.t-p.t!==n*step){piv=[];used.clear();}a.push(q);if(a.length>=5){const ns=a.slice(-5),v=ns[2];if(ns[4].t-ns[0].t===4*n*step){const found=[];for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((x,k)=>k===2||(side===1?x.h<price:x.l>price)))found.push({side,price,i:v.i});}if(found.length===1){const v=found[0],last=piv.at(-1);if(last?.side===v.side){if(v.side*(v.price-last.price)>0)piv[piv.length-1]=v;}else piv.push(v);if(piv.length>8)piv.shift();}}}
if(piv.length<3||!p||q.t-p.t!==n*step)continue;const [u,v,zp]=piv.slice(-3),side=-u.side,key=zp.i+':'+side;if(u.side!==zp.side||v.side!==side||used.has(key)||side*(zp.price-u.price)<=0||side*(q.c-v.price)<=0||side*(p.c-v.price)>0)continue;used.add(key);signals.push({i,t:q.t,side,protected:zp.price,level:v.price,entry:q.c});}
for(const signal of signals){const stop=signal.protected-signal.side*configuration.buffer*unit,risk=signal.side*(signal.entry-stop);if(risk<unit||2*risk<=normalized.config.cost)continue;intents.push({id:'V19:'+intents.length,strategyId:'V19',signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-n*STEP,side:signal.side,stop,rr:2,entryType:'MARKET',horizonBars:288,minRiskDistance:unit,minRiskToCost:.5,referencePrice:signal.entry,buffer:configuration.buffer});}}return {signals:intents,diagnostics:{stopRecovery:'Legacy descriptive recovery report is not an executable reversal strategy',selection:'FIXED_BREAKOUT_NO_SEARCH'},coverage:[]};}
 function v161Fixed(normalized){const intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost,risk:normalized.config.riskFraction};

 const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,start=data.start,end=data.end;
 for(let i=0;i<raw.length;i++){const q=raw[i];if(!Object.values(q).every(Number.isFinite)||q.h<Math.max(q.o,q.c,q.l)||q.l>Math.min(q.o,q.c)||i&&q.t<=raw[i-1].t)throw Error('Invalid candle '+i);}
 const rows=[],years=[],diagnostics=[],samples=[];
 
 for(const n of [1]){
 const a=[];for(let i=0;i+n<=raw.length;){const q=raw[i],b=raw.slice(i,i+n);if(q.t%(n*300000)===0&&b.every((x,j)=>x.t===q.t+j*300000)){a.push({t:q.t+n*300000,o:q.o,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c,i:i+n-1});i+=n;}else i++;}
 const signals=[],d={tf:'M'+n*5,bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0};let piv=[],levels=[],states={1:null,'-1':null},last=-1;
 for(let i=0;i<a.length;i++){const q=a[i],p=a[i-1];if(p&&q.t-p.t!==n*300000){states={1:null,'-1':null};piv=[];levels=[];d.gaps++;}
 // Track only levels already known at the start of each raw candle.
 const touched=[];for(let m=last+1;m<=q.i;m++){const b=raw[m];levels=levels.filter(x=>{if(i-x.i>500)return false;if(x.side===1?b.h>=x.price:b.l<=x.price){touched.push(x);return false;}return true;});}last=q.i;
 for(const side of [1,-1]){let s=states[side];if(!s)continue;if(i-s.i>48||(side===1?q.l<=s.origin:q.h>=s.origin)){states[side]=null;continue;}
 if(side===1?q.l<s.extreme:q.h>s.extreme)s.extreme=side===1?q.l:q.h;
 if(touched.some(x=>x.side===-side&&(side===1?x.price<s.break:x.price>s.break)))s.hit=true;
 if(side*(q.c-s.break)>0){states[side]=null;if(q.t<start||q.t>=end)continue;d.breaks++;if(!s.hit||i<=s.i)continue;d.liquidity++;
 const stop=s.origin-side*unit*.1,risk=side*(q.c-stop);if(!(risk>0))continue;
 const targets=levels.filter(x=>x.side===side&&side*(x.price-q.c)>0).sort((x,y)=>side*(x.price-y.price));if(!targets.length){d.noTarget++;continue;}
 signals.push({t:q.t,i:q.i,side,entry:q.c,stop,targets:targets.map(x=>x.price),risk,origin:s.origin,break:s.break});d.signals++;}
 }
 // Confirm a two-left/two-right pivot only after the second right candle closes.
 if(i>=4&&q.t-a[i-4].t===4*n*300000){const b=a[i-2],neighbors=[a[i-4],a[i-3],a[i-1],q];for(const side of [1,-1]){const price=side===1?b.h:b.l;if(!neighbors.every(x=>side===1?x.h<price:x.l>price))continue;const prev=[...piv].reverse().find(x=>x.side===-side);if(prev&&prev.i<i-2&&side*(price-prev.price)>0){const extreme=side===1?Math.min(a[i-1].l,q.l):Math.max(a[i-1].h,q.h);states[side]={i,origin:prev.price,break:price,extreme,hit:false};}piv.push({side,price,i:i-2});if(piv.length>100)piv.shift();if(neighbors.slice(2).every(x=>side===1?x.h<price:x.l>price))levels.push({side,price,i});}}
 if(q.h-Math.max(q.o,q.c)>=unit)levels.push({side:1,price:q.h,i});if(Math.min(q.o,q.c)-q.l>=unit)levels.push({side:-1,price:q.l,i});
 }
for(const signal of signals){const target=signal.targets.find(p=>signal.side*(p-signal.entry)>=2*data.cost&&signal.side*(p-signal.entry)>0);if(target===undefined)continue;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop:signal.stop,target,referencePrice:signal.entry,entryType:'MARKET'});}}return {signals:intents,diagnostics:{selection:'ORIGINAL_FIRST_MARKET',sourceFunction:'v161',sourceTimeframeMinutes:5,unsupported:'All other parameter, retest, protection and partial configurations remain legacy'},coverage:[]};}

 function v162Fixed(normalized){const intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost,risk:normalized.config.riskFraction};

 const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,start=data.start,end=data.end;
 for(let i=0;i<raw.length;i++){const q=raw[i];if(!Object.values(q).every(Number.isFinite)||q.h<Math.max(q.o,q.c,q.l)||q.l>Math.min(q.o,q.c)||i&&q.t<=raw[i-1].t)throw Error('Invalid candle '+i);}
 const rows=[],years=[],diagnostics=[],samples=[];
 
 for(const n of [1])for(const targetN of [n]){
 const a=[];for(let i=0;i+n<=raw.length;){const q=raw[i],b=raw.slice(i,i+n);if(q.t%(n*300000)===0&&b.every((x,j)=>x.t===q.t+j*300000)){a.push({t:q.t+n*300000,o:q.o,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c,i:i+n-1});i+=n;}else i++;}
 const targetBars=[];for(let j=0;j+targetN<=raw.length;){const b=raw.slice(j,j+targetN);if(b[0].t%(targetN*300000)===0&&b.every((x,k)=>x.t===b[0].t+k*300000)){targetBars.push({h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),i:j+targetN-1,t:b[0].t});j+=targetN;}else j++;}let ti=0,major=[];const signals=[],d={tf:'M'+n*5+' → M'+targetN*5,bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0};let piv=[],levels=[],states={1:null,'-1':null},last=-1;
 for(let i=0;i<a.length;i++){const q=a[i],p=a[i-1];if(p&&q.t-p.t!==n*300000){states={1:null,'-1':null};piv=[];levels=[];d.gaps++;}
 // Track only levels already known at the start of each raw candle.
 const touched=[];for(let m=last+1;m<=q.i;m++){const b=raw[m];major=major.filter(x=>m-x.i<=500*targetN&&(x.side===1?b.h<x.price:b.l>x.price));while(ti<targetBars.length&&targetBars[ti].i<=m){const k=ti++;if(k<4)continue;const v=targetBars[k-2],ns=targetBars.slice(k-4,k+1);if(ns[4].t-ns[0].t!==4*targetN*300000)continue;for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((z,j)=>j===2||(side===1?z.h<price:z.l>price)))major.push({side,price,i:m});}}levels=levels.filter(x=>{if(i-x.i>500)return false;if(x.side===1?b.h>=x.price:b.l<=x.price){touched.push(x);return false;}return true;});}last=q.i;
 for(const side of [1,-1]){let s=states[side];if(!s)continue;if(i-s.i>48||(side===1?q.l<=s.origin:q.h>=s.origin)){states[side]=null;continue;}
 if(side===1?q.l<s.extreme:q.h>s.extreme){s.extreme=side===1?q.l:q.h;s.middleTime=q.t;}
 if(side*(q.c-s.break)<=0&&touched.some(x=>x.side===-side&&x.i<s.pivot&&(side===1?x.price<s.break:x.price>s.break)))s.hit=true;
 if(side*(q.c-s.break)>0){states[side]=null;if(q.t<start||q.t>=end)continue;d.breaks++;if(!s.hit||i<=s.i)continue;d.liquidity++;
 const stop=s.origin-side*unit*.1,risk=side*(q.c-stop);if(!(risk>0))continue;
 const targets=major.filter(x=>x.side===side&&side*(x.price-q.c)>0).sort((x,y)=>side*(x.price-y.price));if(!targets.length){d.noTarget++;continue;}
 signals.push({t:q.t,i:q.i,side,entry:q.c,stop,targets:targets.map(x=>x.price),risk,origin:s.origin,break:s.break,middle:s.extreme,originTime:s.originTime,pivotTime:s.pivotTime,middleTime:s.middleTime,chart:a.slice(Math.max(0,s.originIndex-3),i+1).map(b=>({o:b.o,h:b.h,l:b.l,c:b.c,t:b.t}))});d.signals++;}
 }
 // Confirm a two-left/two-right pivot only after the second right candle closes.
 if(i>=4&&q.t-a[i-4].t===4*n*300000){const b=a[i-2],neighbors=[a[i-4],a[i-3],a[i-1],q];for(const side of [1,-1]){const price=side===1?b.h:b.l;if(!neighbors.every(x=>side===1?x.h<price:x.l>price))continue;const prev=[...piv].reverse().find(x=>x.side===-side);if(prev&&prev.i<i-2&&side*(price-prev.price)>0){const extreme=side===1?Math.min(a[i-1].l,q.l):Math.max(a[i-1].h,q.h);states[side]={i,pivot:i-2,originIndex:prev.i,originTime:a[prev.i].t,pivotTime:b.t,middleTime:(side===1?a[i-1].l<q.l:a[i-1].h>q.h)?a[i-1].t:q.t,origin:prev.price,break:price,extreme,hit:false};}piv.push({side,price,i:i-2});if(piv.length>100)piv.shift();if(neighbors.slice(2).every(x=>side===1?x.h<price:x.l>price))levels.push({side,price,i});}}
 if(q.h-Math.max(q.o,q.c)>=unit)levels.push({side:1,price:q.h,i});if(Math.min(q.o,q.c)-q.l>=unit)levels.push({side:-1,price:q.l,i});
 }
for(const signal of signals){const target=signal.targets.find(p=>signal.side*(p-signal.entry)>=2*data.cost&&signal.side*(p-signal.entry)>0);if(target===undefined)continue;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop:signal.stop,target,referencePrice:signal.entry,entryType:'MARKET'});}}return {signals:intents,diagnostics:{selection:'ORIGINAL_FIRST_MARKET',sourceFunction:'v162',sourceTimeframeMinutes:5,unsupported:'All other parameter, retest, protection and partial configurations remain legacy'},coverage:[]};}

 function v163Fixed(normalized){const intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost,risk:normalized.config.riskFraction};

 const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,start=data.start,end=data.end;
 for(let i=0;i<raw.length;i++){const q=raw[i];if(!Object.values(q).every(Number.isFinite)||q.h<Math.max(q.o,q.c,q.l)||q.l>Math.min(q.o,q.c)||i&&q.t<=raw[i-1].t)throw Error('Invalid candle '+i);}
 const rows=[],years=[],diagnostics=[],samples=[],research=[];
 
 for(const n of [1])for(const targetN of [n]){
 const a=[];for(let i=0;i+n<=raw.length;){const q=raw[i],b=raw.slice(i,i+n);if(q.t%(n*300000)===0&&b.every((x,j)=>x.t===q.t+j*300000)){a.push({t:q.t+n*300000,o:q.o,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c,i:i+n-1});i+=n;}else i++;}
 const targetBars=[];for(let j=0;j+targetN<=raw.length;){const b=raw.slice(j,j+targetN);if(b[0].t%(targetN*300000)===0&&b.every((x,k)=>x.t===b[0].t+k*300000)){targetBars.push({h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),i:j+targetN-1,t:b[0].t});j+=targetN;}else j++;}let ti=0,major=[];const signals=[],d={tf:'M'+n*5+' → M'+targetN*5,bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0};let piv=[],levels=[],states={1:null,'-1':null},last=-1;
 for(let i=0;i<a.length;i++){const q=a[i],p=a[i-1];if(p&&q.t-p.t!==n*300000){states={1:null,'-1':null};piv=[];levels=[];d.gaps++;}
 // Track only levels already known at the start of each raw candle.
 const touched=[];for(let m=last+1;m<=q.i;m++){const b=raw[m];major=major.filter(x=>m-x.i<=500*targetN&&(x.side===1?b.h<x.price:b.l>x.price));while(ti<targetBars.length&&targetBars[ti].i<=m){const k=ti++;if(k<4)continue;const v=targetBars[k-2],ns=targetBars.slice(k-4,k+1);if(ns[4].t-ns[0].t!==4*targetN*300000)continue;for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((z,j)=>j===2||(side===1?z.h<price:z.l>price)))major.push({side,price,i:m});}}levels=levels.filter(x=>{if(i-x.i>500)return false;if(x.side===1?b.h>=x.price:b.l<=x.price){touched.push(x);return false;}return true;});}last=q.i;
 for(const side of [1,-1]){let s=states[side];if(!s)continue;if(i-s.i>48||(side===1?q.l<=s.origin:q.h>=s.origin)){states[side]=null;continue;}
 if(side===1?q.l<s.extreme:q.h>s.extreme){s.extreme=side===1?q.l:q.h;s.middleTime=q.t;}
 if(side*(q.c-s.break)<=0&&touched.some(x=>x.side===-side&&x.i<s.pivot&&(side===1?x.price<s.break:x.price>s.break)))s.hit=true;
 if(side*(q.c-s.break)>0){states[side]=null;if(q.t<start||q.t>=end)continue;d.breaks++;if(!s.hit||i<=s.i)continue;d.liquidity++;
 const stop=s.origin-side*unit*.1,risk=side*(q.c-stop);if(!(risk>0))continue;
 const targets=major.filter(x=>x.side===side&&side*(x.price-q.c)>0).sort((x,y)=>side*(x.price-y.price));if(!targets.length){d.noTarget++;continue;}
 const hist=a.slice(Math.max(0,i-24),i);const span=hist.length?Math.max(...hist.map(b=>b.h))-Math.min(...hist.map(b=>b.l)):0;const travel=hist.reduce((sum,b,k)=>sum+(k?Math.abs(b.c-hist[k-1].c):0),0);const efficiency=hist.length===24&&travel>0?Math.abs(hist.at(-1).c-hist[0].c)/travel:0;const regime=efficiency>=.35?'Trend':efficiency<=.20?'Range':'Mixed';const edge=span>0&&(side===1?q.c>=Math.max(...hist.map(b=>b.h))-.15*span:q.c<=Math.min(...hist.map(b=>b.l))+.15*span);signals.push({regime,edge,t:q.t,i:q.i,side,entry:q.c,stop,targets:targets.map(x=>x.price),risk,origin:s.origin,break:s.break,middle:s.extreme,originTime:s.originTime,pivotTime:s.pivotTime,middleTime:s.middleTime,chart:a.slice(Math.max(0,s.originIndex-3),i+1).map(b=>({o:b.o,h:b.h,l:b.l,c:b.c,t:b.t}))});d.signals++;}
 }
 // Confirm a two-left/two-right pivot only after the second right candle closes.
 if(i>=4&&q.t-a[i-4].t===4*n*300000){const b=a[i-2],neighbors=[a[i-4],a[i-3],a[i-1],q];for(const side of [1,-1]){const price=side===1?b.h:b.l;if(!neighbors.every(x=>side===1?x.h<price:x.l>price))continue;const prev=[...piv].reverse().find(x=>x.side===-side);if(prev&&prev.i<i-2&&side*(price-prev.price)>0){const extreme=side===1?Math.min(a[i-1].l,q.l):Math.max(a[i-1].h,q.h);states[side]={i,pivot:i-2,originIndex:prev.i,originTime:a[prev.i].t,pivotTime:b.t,middleTime:(side===1?a[i-1].l<q.l:a[i-1].h>q.h)?a[i-1].t:q.t,origin:prev.price,break:price,extreme,hit:false};}piv.push({side,price,i:i-2});if(piv.length>100)piv.shift();if(neighbors.slice(2).every(x=>side===1?x.h<price:x.l>price))levels.push({side,price,i});}}
 if(q.h-Math.max(q.o,q.c)>=unit)levels.push({side:1,price:q.h,i});if(Math.min(q.o,q.c)-q.l>=unit)levels.push({side:-1,price:q.l,i});
 }
for(const signal of signals){const target=signal.targets.find(p=>signal.side*(p-signal.entry)>=2*data.cost&&signal.side*(p-signal.entry)>0);if(target===undefined)continue;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop:signal.stop,target,referencePrice:signal.entry,entryType:'MARKET'});}}return {signals:intents,diagnostics:{selection:'ORIGINAL_FIRST_MARKET',sourceFunction:'v163',sourceTimeframeMinutes:5,unsupported:'All other parameter, retest, protection and partial configurations remain legacy'},coverage:[]};}

 function v164Fixed(normalized){const intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost,risk:normalized.config.riskFraction};

 const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,start=data.start,end=data.end;
 for(let i=0;i<raw.length;i++){const q=raw[i];if(!Object.values(q).every(Number.isFinite)||q.h<Math.max(q.o,q.c,q.l)||q.l>Math.min(q.o,q.c)||i&&q.t<=raw[i-1].t)throw Error('Invalid candle '+i);}
 const rows=[],years=[],diagnostics=[],samples=[],research=[];
 
 for(const n of [1])for(const targetN of [n]){
 const a=[];for(let i=0;i+n<=raw.length;){const q=raw[i],b=raw.slice(i,i+n);if(q.t%(n*300000)===0&&b.every((x,j)=>x.t===q.t+j*300000)){a.push({t:q.t+n*300000,o:q.o,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c,i:i+n-1});i+=n;}else i++;}
 const targetBars=[];for(let j=0;j+targetN<=raw.length;){const b=raw.slice(j,j+targetN);if(b[0].t%(targetN*300000)===0&&b.every((x,k)=>x.t===b[0].t+k*300000)){targetBars.push({h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),i:j+targetN-1,t:b[0].t});j+=targetN;}else j++;}let ti=0,major=[];const signals=[],d={tf:'M'+n*5+' → M'+targetN*5,bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0};let rangeSignals=[];let piv=[],levels=[],states={1:null,'-1':null},last=-1;
 for(let i=0;i<a.length;i++){const q=a[i],p=a[i-1];if(p&&q.t-p.t!==n*300000){states={1:null,'-1':null};piv=[];levels=[];d.gaps++;}
 // Track only levels already known at the start of each raw candle.
 const touched=[];for(let m=last+1;m<=q.i;m++){const b=raw[m];major=major.filter(x=>m-x.i<=500*targetN&&(x.side===1?b.h<x.price:b.l>x.price));while(ti<targetBars.length&&targetBars[ti].i<=m){const k=ti++;if(k<4)continue;const v=targetBars[k-2],ns=targetBars.slice(k-4,k+1);if(ns[4].t-ns[0].t!==4*targetN*300000)continue;for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((z,j)=>j===2||(side===1?z.h<price:z.l>price)))major.push({side,price,i:m});}}levels=levels.filter(x=>{if(i-x.i>500)return false;if(x.side===1?b.h>=x.price:b.l<=x.price){touched.push(x);return false;}return true;});}last=q.i;
 for(const side of [1,-1]){let s=states[side];if(!s)continue;if(i-s.i>48||(side===1?q.l<=s.origin:q.h>=s.origin)){states[side]=null;continue;}
 if(side===1?q.l<s.extreme:q.h>s.extreme){s.extreme=side===1?q.l:q.h;s.middleTime=q.t;}
 if(side*(q.c-s.break)<=0&&touched.some(x=>x.side===-side&&x.i<s.pivot&&(side===1?x.price<s.break:x.price>s.break)))s.hit=true;
 if(side*(q.c-s.break)>0){states[side]=null;if(q.t<start||q.t>=end)continue;d.breaks++;if(!s.hit||i<=s.i)continue;d.liquidity++;
 const stop=s.origin-side*unit*.1,risk=side*(q.c-stop);if(!(risk>0))continue;
 const targets=major.filter(x=>x.side===side&&side*(x.price-q.c)>0).sort((x,y)=>side*(x.price-y.price));if(!targets.length){d.noTarget++;continue;}
 const hist=a.slice(Math.max(0,i-24),i);const span=hist.length?Math.max(...hist.map(b=>b.h))-Math.min(...hist.map(b=>b.l)):0;const travel=hist.reduce((sum,b,k)=>sum+(k?Math.abs(b.c-hist[k-1].c):0),0);const efficiency=hist.length===24&&travel>0?Math.abs(hist.at(-1).c-hist[0].c)/travel:0;const regime=efficiency>=.35?'Trend':efficiency<=.20?'Range':'Mixed';const edge=span>0&&(side===1?q.c>=Math.max(...hist.map(b=>b.h))-.15*span:q.c<=Math.min(...hist.map(b=>b.l))+.15*span);signals.push({sourceIndex:i,engine:'Trend',regime,edge,t:q.t,i:q.i,side,entry:q.c,stop,targets:targets.map(x=>x.price),risk,origin:s.origin,break:s.break,middle:s.extreme,originTime:s.originTime,pivotTime:s.pivotTime,middleTime:s.middleTime,chart:a.slice(Math.max(0,s.originIndex-3),i+1).map(b=>({o:b.o,h:b.h,l:b.l,c:b.c,t:b.t}))});d.signals++;}
 }
 // Range reversal: boundaries known before current candle, repeated touches and low directional efficiency.
 if(i>=24&&q.t>=start&&q.t<end&&q.t-a[i-24].t===24*n*300000){
 const h=a.slice(i-24,i),hi=Math.max(...h.map(b=>b.h)),lo=Math.min(...h.map(b=>b.l)),width=hi-lo,avg=h.reduce((s,b)=>s+b.h-b.l,0)/24,travel=h.reduce((s,b,k)=>s+(k?Math.abs(b.c-h[k-1].c):0),0),eff=travel?Math.abs(h.at(-1).c-h[0].c)/travel:0;
 const touches=(side)=>h.filter((b,k)=>k>0&&k<23&&(side===1?b.h>=hi-.15*width&&b.h>=h[k-1].h&&b.h>h[k+1].h:b.l<=lo+.15*width&&b.l<=h[k-1].l&&b.l<h[k+1].l)).length;
 if(eff<=.20&&width>=4*avg&&touches(1)>=2&&touches(-1)>=2){
 for(const side of [1,-1]){const edge=side===1?lo:hi,opp=side===1?hi:lo,wick=side===1?Math.min(q.o,q.c)-q.l:q.h-Math.max(q.o,q.c),body=Math.abs(q.c-q.o);
 const near=side===1?q.l<=lo+.15*width:q.h>=hi-.15*width,inside=q.c>lo&&q.c<hi,dir=side*(q.c-q.o)>0,sweep=side===1?q.l<lo:q.h>hi;
 if(!near||!inside||!dir||!(sweep||wick>=body)||side*(q.c-edge)>.30*width)continue;
 const stop=(side===1?Math.min(lo,q.l):Math.max(hi,q.h))-side*.1*avg,risk=side*(q.c-stop);if(risk<=0||side*(opp-q.c)<2*data.cost)continue;
 rangeSignals.push({engine:'Range',regime:'Range',edge:true,t:q.t,i:q.i,side,entry:q.c,stop,risk,targets:[opp],origin:edge,break:edge,middle:edge,originTime:q.t,pivotTime:q.t,middleTime:q.t,chart:[]});
 }}}
 // Confirm a two-left/two-right pivot only after the second right candle closes.
 if(i>=4&&q.t-a[i-4].t===4*n*300000){const b=a[i-2],neighbors=[a[i-4],a[i-3],a[i-1],q];for(const side of [1,-1]){const price=side===1?b.h:b.l;if(!neighbors.every(x=>side===1?x.h<price:x.l>price))continue;const prev=[...piv].reverse().find(x=>x.side===-side);if(prev&&prev.i<i-2&&side*(price-prev.price)>0){const extreme=side===1?Math.min(a[i-1].l,q.l):Math.max(a[i-1].h,q.h);states[side]={i,pivot:i-2,originIndex:prev.i,originTime:a[prev.i].t,pivotTime:b.t,middleTime:(side===1?a[i-1].l<q.l:a[i-1].h>q.h)?a[i-1].t:q.t,origin:prev.price,break:price,extreme,hit:false};}piv.push({side,price,i:i-2});if(piv.length>100)piv.shift();if(neighbors.slice(2).every(x=>side===1?x.h<price:x.l>price))levels.push({side,price,i});}}
 if(q.h-Math.max(q.o,q.c)>=unit)levels.push({side:1,price:q.h,i});if(Math.min(q.o,q.c)-q.l>=unit)levels.push({side:-1,price:q.l,i});
 }
 
 const trend=signals.filter(s=>s.regime==='Trend'&&(()=>{const i=s.sourceIndex;if(i<24)return false;const h=a.slice(i-24,i);return s.side*(h.at(-1).c-h[0].c)>0;})());
for(const signal of trend){const target=signal.engine==='Range'?signal.targets[0]:signal.targets.find(p=>signal.side*(p-signal.entry)>=2*data.cost&&signal.side*(p-signal.entry)>0);if(target===undefined||signal.side*(target-signal.entry)<2*data.cost)continue;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop:signal.stop,target,referencePrice:signal.entry,entryType:'MARKET'});}}return {signals:intents,diagnostics:{selection:'ORIGINAL_FIRST_MARKET',sourceFunction:'v164',sourceTimeframeMinutes:5,unsupported:'All other parameter, retest, protection and partial configurations remain legacy'},coverage:[]};}

 function v165Fixed(normalized){const intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost,risk:normalized.config.riskFraction};

 const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,start=data.start,end=data.end;
 for(let i=0;i<raw.length;i++){const q=raw[i];if(!Object.values(q).every(Number.isFinite)||q.h<Math.max(q.o,q.c,q.l)||q.l>Math.min(q.o,q.c)||i&&q.t<=raw[i-1].t)throw Error('Invalid candle '+i);}
 const rows=[],years=[],diagnostics=[],samples=[],research=[];
 
 for(const n of [1])for(const lookback of [24]){
 const targetN=n;const a=[];for(let i=0;i+n<=raw.length;){const q=raw[i],b=raw.slice(i,i+n);if(q.t%(n*300000)===0&&b.every((x,j)=>x.t===q.t+j*300000)){a.push({t:q.t+n*300000,o:q.o,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c,i:i+n-1});i+=n;}else i++;}
 const targetBars=[];for(let j=0;j+targetN<=raw.length;){const b=raw.slice(j,j+targetN);if(b[0].t%(targetN*300000)===0&&b.every((x,k)=>x.t===b[0].t+k*300000)){targetBars.push({h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),i:j+targetN-1,t:b[0].t});j+=targetN;}else j++;}let ti=0,major=[];const signals=[],d={tf:'M'+n*5+' / '+lookback+' bars',bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0};let rangeSignals=[];let piv=[],levels=[],states={1:null,'-1':null},last=-1;
 for(let i=0;i<a.length;i++){const q=a[i],p=a[i-1];if(p&&q.t-p.t!==n*300000){states={1:null,'-1':null};piv=[];levels=[];d.gaps++;}
 // Track only levels already known at the start of each raw candle.
 const touched=[];for(let m=last+1;m<=q.i;m++){const b=raw[m];major=major.filter(x=>m-x.i<=500*targetN&&(x.side===1?b.h<x.price:b.l>x.price));while(ti<targetBars.length&&targetBars[ti].i<=m){const k=ti++;if(k<4)continue;const v=targetBars[k-2],ns=targetBars.slice(k-4,k+1);if(ns[4].t-ns[0].t!==4*targetN*300000)continue;for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((z,j)=>j===2||(side===1?z.h<price:z.l>price)))major.push({side,price,i:m});}}levels=levels.filter(x=>{if(i-x.i>500)return false;if(x.side===1?b.h>=x.price:b.l<=x.price){touched.push(x);return false;}return true;});}last=q.i;
 for(const side of [1,-1]){let s=states[side];if(!s)continue;if(i-s.i>48||(side===1?q.l<=s.origin:q.h>=s.origin)){states[side]=null;continue;}
 if(side===1?q.l<s.extreme:q.h>s.extreme){s.extreme=side===1?q.l:q.h;s.middleTime=q.t;}
 if(side*(q.c-s.break)<=0&&touched.some(x=>x.side===-side&&x.i<s.pivot&&(side===1?x.price<s.break:x.price>s.break)))s.hit=true;
 if(side*(q.c-s.break)>0){states[side]=null;if(q.t<start||q.t>=end)continue;d.breaks++;if(!s.hit||i<=s.i)continue;d.liquidity++;
 const stop=s.origin-side*unit*.1,risk=side*(q.c-stop);if(!(risk>0))continue;
 const targets=major.filter(x=>x.side===side&&side*(x.price-q.c)>0).sort((x,y)=>side*(x.price-y.price));if(!targets.length){d.noTarget++;continue;}
 const hist=a.slice(Math.max(0,i-24),i);const span=hist.length?Math.max(...hist.map(b=>b.h))-Math.min(...hist.map(b=>b.l)):0;const travel=hist.reduce((sum,b,k)=>sum+(k?Math.abs(b.c-hist[k-1].c):0),0);const efficiency=hist.length===24&&travel>0?Math.abs(hist.at(-1).c-hist[0].c)/travel:0;const regime=efficiency>=.35?'Trend':efficiency<=.20?'Range':'Mixed';const edge=span>0&&(side===1?q.c>=Math.max(...hist.map(b=>b.h))-.15*span:q.c<=Math.min(...hist.map(b=>b.l))+.15*span);signals.push({sourceIndex:i,engine:'Trend',regime,edge,t:q.t,i:q.i,side,entry:q.c,stop,targets:targets.map(x=>x.price),risk,origin:s.origin,break:s.break,middle:s.extreme,originTime:s.originTime,pivotTime:s.pivotTime,middleTime:s.middleTime,chart:a.slice(Math.max(0,s.originIndex-3),i+1).map(b=>({o:b.o,h:b.h,l:b.l,c:b.c,t:b.t}))});d.signals++;}
 }
 // Range reversal: boundaries known before current candle, repeated touches and low directional efficiency.
 if(i>=lookback&&q.t>=start&&q.t<end&&q.t-a[i-lookback].t===lookback*n*300000){
 const h=a.slice(i-lookback,i),hi=Math.max(...h.map(b=>b.h)),lo=Math.min(...h.map(b=>b.l)),width=hi-lo,avg=h.reduce((s,b)=>s+b.h-b.l,0)/lookback,travel=h.reduce((s,b,k)=>s+(k?Math.abs(b.c-h[k-1].c):0),0),eff=travel?Math.abs(h.at(-1).c-h[0].c)/travel:0;
 const touches=(side)=>h.filter((b,k)=>k>0&&k<lookback-1&&(side===1?b.h>=hi-.15*width&&b.h>=h[k-1].h&&b.h>h[k+1].h:b.l<=lo+.15*width&&b.l<=h[k-1].l&&b.l<h[k+1].l)).length;
 if(eff<=.20&&width>=4*avg&&touches(1)>=2&&touches(-1)>=2){
 for(const side of [1,-1]){const edge=side===1?lo:hi,opp=side===1?hi:lo,wick=side===1?Math.min(q.o,q.c)-q.l:q.h-Math.max(q.o,q.c),body=Math.abs(q.c-q.o);
 const near=side===1?q.l<=lo+.15*width:q.h>=hi-.15*width,inside=q.c>lo&&q.c<hi,dir=side*(q.c-q.o)>0,sweep=side===1?q.l<lo:q.h>hi;
 if(!near||!inside||!dir||!(sweep||wick>=body)||side*(q.c-edge)>.30*width)continue;
 const stop=(side===1?Math.min(lo,q.l):Math.max(hi,q.h))-side*.1*avg,risk=side*(q.c-stop);if(risk<=0||side*(opp-q.c)<2*data.cost)continue;
 rangeSignals.push({engine:'Range',regime:'Range',edge:true,t:q.t,i:q.i,side,entry:q.c,stop,risk,targets:[opp],lo,hi,wickTarget:levels.filter(x=>x.side===side&&side*(x.price-q.c)>=2*data.cost&&side*(opp-x.price)>=0).sort((x,y)=>side*(x.price-y.price))[0]?.price,origin:edge,break:edge,middle:edge,originTime:q.t,pivotTime:q.t,middleTime:q.t,chart:[]});
 }}}
 // Confirm a two-left/two-right pivot only after the second right candle closes.
 if(i>=4&&q.t-a[i-4].t===4*n*300000){const b=a[i-2],neighbors=[a[i-4],a[i-3],a[i-1],q];for(const side of [1,-1]){const price=side===1?b.h:b.l;if(!neighbors.every(x=>side===1?x.h<price:x.l>price))continue;const prev=[...piv].reverse().find(x=>x.side===-side);if(prev&&prev.i<i-2&&side*(price-prev.price)>0){const extreme=side===1?Math.min(a[i-1].l,q.l):Math.max(a[i-1].h,q.h);states[side]={i,pivot:i-2,originIndex:prev.i,originTime:a[prev.i].t,pivotTime:b.t,middleTime:(side===1?a[i-1].l<q.l:a[i-1].h>q.h)?a[i-1].t:q.t,origin:prev.price,break:price,extreme,hit:false};}piv.push({side,price,i:i-2});if(piv.length>100)piv.shift();if(neighbors.slice(2).every(x=>side===1?x.h<price:x.l>price))levels.push({side,price,i});}}
 if(q.h-Math.max(q.o,q.c)>=unit)levels.push({side:1,price:q.h,i});if(Math.min(q.o,q.c)-q.l>=unit)levels.push({side:-1,price:q.l,i});
 }
 
 const trend=signals.filter(s=>s.regime==='Trend'&&(()=>{const i=s.sourceIndex;if(i<24)return false;const h=a.slice(i-24,i);return s.side*(h.at(-1).c-h[0].c)>0;})());
for(const signal of rangeSignals){const target=signal.side===1?signal.lo+(signal.hi-signal.lo)*.25:signal.hi-(signal.hi-signal.lo)*.25;if(signal.side*(target-signal.entry)<2*data.cost)continue;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop:signal.stop,target,referencePrice:signal.entry,entryType:'MARKET'});}}return {signals:intents,diagnostics:{selection:'ORIGINAL_FIRST_MARKET',sourceFunction:'v165',sourceTimeframeMinutes:5,unsupported:'All other parameter, retest, protection and partial configurations remain legacy'},coverage:[]};}

 function v166Fixed(normalized){const intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost,risk:normalized.config.riskFraction};

const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,rows=[],years=[],diagnostics=[],samples=[];
for(let i=0;i<raw.length;i++){let b=raw[i];if(!Object.values(b).every(Number.isFinite)||b.h<Math.max(b.o,b.c,b.l)||b.l>Math.min(b.o,b.c)||i&&b.t<=raw[i-1].t)throw Error('Invalid candle '+i);}

for(const n of [3]){
const a=[];for(let i=0;i+n<=raw.length;){const b=raw.slice(i,i+n);if(b[0].t%(n*300000)===0&&b.every((x,k)=>x.t===b[0].t+k*300000)){a.push({t:b[0].t+n*300000,i:i+n-1,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c});i+=n;}else i++;}
for(const tolerance of [.10])for(const confirmation of ['rejection']){
let j=0,piv=[],range=null,pending=null,serial=0;const signals=[],d={tf:'M'+n*5+' → M5',bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0,trend:0,range:0};
for(let i=0;i<raw.length;i++){const b=raw[i],p=raw[i-1],t=b.t+300000;if(p&&b.t-p.t!==300000){pending=null;d.gaps++;if(b.t-p.t>72*3600000){range=null;piv=[];}}
while(j<a.length&&a[j].i<=i){const k=j++,q=a[k];if(range&&(q.c>range.hi||q.c<range.lo)){range=null;pending=null;d.breaks++;}if(k<4)continue;const ns=a.slice(k-4,k+1),v=ns[2];if(ns[4].t-ns[0].t!==4*n*300000)continue;for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((z,m)=>m===2||(side===1?z.h<price:z.l>price))){if(piv.at(-1)?.side===side){if(side*(price-piv.at(-1).price)>0)piv.pop();else continue;}piv.push({side,price,k:k-2});}}
piv=piv.filter(x=>k-x.k<=96);if(range||piv.length<4)continue;const four=piv.slice(-4),hs=four.filter(x=>x.side===1),ls=four.filter(x=>x.side===-1);if(hs.length!==2||ls.length!==2)continue;const hi=Math.max(...hs.map(x=>x.price)),lo=Math.min(...ls.map(x=>x.price)),w=hi-lo,avg=a.slice(Math.max(0,k-19),k+1).reduce((s,x)=>s+x.h-x.l,0)/Math.min(k+1,20);if(w<3*avg||Math.abs(hs[0].price-hs[1].price)>tolerance*w||Math.abs(ls[0].price-ls[1].price)>tolerance*w||q.c<=lo||q.c>=hi)continue;range={hi,lo,avg,id:++serial,known:i};d.range++;}
if(!range||i<=range.known||!p||b.t-p.t!==300000)continue;const {hi,lo,avg}=range,w=hi-lo;if(pending&&(i-pending.i>6||pending.id!==range.id))pending=null;
if(b.l<lo&&b.c>lo&&b.c<hi)pending={side:1,ext:b.l,i,id:range.id};else if(b.h>hi&&b.c<hi&&b.c>lo)pending={side:-1,ext:b.h,i,id:range.id};
if(!pending)continue;const s=pending.side;pending.ext=s===1?Math.min(pending.ext,b.l):Math.max(pending.ext,b.h);if(b.c<=lo||b.c>=hi){pending=null;continue;}if(s*(b.c-b.o)<=0||confirmation==='break'&&(i===pending.i||s*(b.c-(s===1?p.h:p.l))<=0))continue;
const entry=b.c,stop=pending.ext-s*.1*avg,target=s===1?hi:lo,risk=s*(entry-stop);pending=null;if(t<data.start||t>=data.end||risk<Math.max(3*unit,3*data.cost)||s*(target-entry)<2*data.cost||s*(entry-(s===1?lo:hi))>.35*w)continue;signals.push({t,i,side:s,entry,stop,target,risk,rr:s*(target-entry)/risk,chart:[]});d.signals++;}
for(const signal of signals){const target=signal.target;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop:signal.stop,target,referencePrice:signal.entry,entryType:'MARKET'});}}}return {signals:intents,diagnostics:{selection:'ORIGINAL_FIRST_MARKET',sourceFunction:'v166',sourceTimeframeMinutes:15,unsupported:'All other parameter, retest, protection and partial configurations remain legacy'},coverage:[]};}

 function v167Fixed(normalized){const intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost,risk:normalized.config.riskFraction};

const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,rows=[],years=[],diagnostics=[],samples=[];
for(let i=0;i<raw.length;i++){let b=raw[i];if(!Object.values(b).every(Number.isFinite)||b.h<Math.max(b.o,b.c,b.l)||b.l>Math.min(b.o,b.c)||i&&b.t<=raw[i-1].t)throw Error('Invalid candle '+i);}

for(const n of [1]){
const a=[];for(let i=0;i+n<=raw.length;){const b=raw.slice(i,i+n);if(b[0].t%(n*300000)===0&&b.every((x,k)=>x.t===b[0].t+k*300000)){a.push({t:b[0].t+n*300000,i:i+n-1,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c});i+=n;}else i++;}
for(const targetMode of ['Boundary'])for(const confirmation of ['rejection']){
let wicks=[];let j=0,piv=[],range=null,pending=null,serial=0;const signals=[],d={tf:'M'+n*5+' → M5',bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0,trend:0,range:0};
for(let i=0;i<raw.length;i++){const b=raw[i],p=raw[i-1],t=b.t+300000;if(p&&b.t-p.t!==300000){pending=null;d.gaps++;if(b.t-p.t>72*3600000){range=null;piv=[];}}
wicks=wicks.filter(x=>i-x.i<=288&&(x.side===1?b.h<x.price:b.l>x.price));if(p){if(p.h-Math.max(p.o,p.c)>=unit&&b.h<p.h)wicks.push({side:1,price:p.h,i:i-1});if(Math.min(p.o,p.c)-p.l>=unit&&b.l>p.l)wicks.push({side:-1,price:p.l,i:i-1});}while(j<a.length&&a[j].i<=i){const k=j++,q=a[k];if(range&&(q.c>range.hi||q.c<range.lo)){range=null;pending=null;d.breaks++;}if(k<4)continue;const ns=a.slice(k-4,k+1),v=ns[2];if(ns[4].t-ns[0].t!==4*n*300000)continue;for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((z,m)=>m===2||(side===1?z.h<price:z.l>price))){if(piv.at(-1)?.side===side){if(side*(price-piv.at(-1).price)>0)piv.pop();else continue;}piv.push({side,price,k:k-2});}}
piv=piv.filter(x=>k-x.k<=96);if(range||piv.length<2)continue;const four=piv.slice(-2),hs=four.filter(x=>x.side===1),ls=four.filter(x=>x.side===-1);if(hs.length!==1||ls.length!==1)continue;const hi=Math.max(...hs.map(x=>x.price)),lo=Math.min(...ls.map(x=>x.price)),w=hi-lo,avg=a.slice(Math.max(0,k-19),k+1).reduce((s,x)=>s+x.h-x.l,0)/Math.min(k+1,20);if(w<3*avg||q.c<=lo||q.c>=hi)continue;range={hi,lo,avg,id:++serial,known:i};d.range++;}
if(!range||i<=range.known||!p||b.t-p.t!==300000)continue;const {hi,lo,avg}=range,w=hi-lo;if(pending&&(i-pending.i>6||pending.id!==range.id))pending=null;
if(b.l<lo&&b.c>lo&&b.c<hi)pending={side:1,ext:b.l,i,id:range.id};else if(b.h>hi&&b.c<hi&&b.c>lo)pending={side:-1,ext:b.h,i,id:range.id};
if(!pending)continue;const s=pending.side;pending.ext=s===1?Math.min(pending.ext,b.l):Math.max(pending.ext,b.h);if(b.c<=lo||b.c>=hi){pending=null;continue;}if(s*(b.c-b.o)<=0||confirmation==='engulfing'&&!(s*(p.c-p.o)<0&&s*(b.o-p.c)<=0&&s*(b.c-p.o)>=0)||confirmation==='break'&&(i===pending.i||s*(b.c-(s===1?p.h:p.l))<=0))continue;
const entry=b.c,stop=pending.ext-s*.1*avg,boundary=s===1?hi:lo,target=targetMode==='Boundary'?boundary:wicks.filter(x=>x.side===s&&s*(x.price-entry)>=2*data.cost&&s*(boundary-x.price)>=0).sort((x,y)=>s*(x.price-y.price))[0]?.price,risk=s*(entry-stop);pending=null;if(!Number.isFinite(target)||t<data.start||t>=data.end||risk<Math.max(3*unit,3*data.cost)||s*(target-entry)<2*data.cost||s*(entry-(s===1?lo:hi))>.35*w)continue;signals.push({t,i,side:s,entry,stop,target,risk,rr:s*(target-entry)/risk,origin:lo,break:hi,rangeChart:true,chart:[]});d.signals++;}
for(const signal of signals){const target=signal.target;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop:signal.stop,target,referencePrice:signal.entry,entryType:'MARKET'});}}}return {signals:intents,diagnostics:{selection:'ORIGINAL_FIRST_MARKET',sourceFunction:'v167',sourceTimeframeMinutes:5,unsupported:'All other parameter, retest, protection and partial configurations remain legacy'},coverage:[]};}

 function v168Fixed(normalized){const intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost,risk:normalized.config.riskFraction};

const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,rows=[],years=[],diagnostics=[],samples=[];
for(let i=0;i<raw.length;i++){let b=raw[i];if(!Object.values(b).every(Number.isFinite)||b.h<Math.max(b.o,b.c,b.l)||b.l>Math.min(b.o,b.c)||i&&b.t<=raw[i-1].t)throw Error('Invalid candle '+i);}

for(const n of [1]){
const a=[];for(let i=0;i+n<=raw.length;){const b=raw.slice(i,i+n);if(b[0].t%(n*300000)===0&&b.every((x,k)=>x.t===b[0].t+k*300000)){a.push({t:b[0].t+n*300000,i:i+n-1,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c});i+=n;}else i++;}
for(const structure of ['Early'])for(const confirmation of ['rejection']){
if(structure==='Strict'&&(n!==3&&n!==12||confirmation==='engulfing'))continue;let j=0,piv=[],range=null,pending=null,serial=0;const signals=[],d={tf:'M'+n*5+' → M5',bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0,trend:0,range:0};
for(let i=0;i<raw.length;i++){const b=raw[i],p=raw[i-1],t=b.t+300000;if(p&&b.t-p.t!==300000){pending=null;d.gaps++;if(b.t-p.t>72*3600000){range=null;piv=[];}}
while(j<a.length&&a[j].i<=i){const k=j++,q=a[k];if(range&&(q.c>range.hi||q.c<range.lo)){range=null;pending=null;d.breaks++;}if(k<4)continue;const ns=a.slice(k-4,k+1),v=ns[2];if(ns[4].t-ns[0].t!==4*n*300000)continue;for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((z,m)=>m===2||(side===1?z.h<price:z.l>price))){if(piv.at(-1)?.side===side){if(side*(price-piv.at(-1).price)>0)piv.pop();else continue;}piv.push({side,price,k:k-2});}}
piv=piv.filter(x=>k-x.k<=96);if(range||piv.length<(structure==='Strict'?4:2))continue;const four=piv.slice(structure==='Strict'?-4:-2),hs=four.filter(x=>x.side===1),ls=four.filter(x=>x.side===-1);if(hs.length!==(structure==='Strict'?2:1)||ls.length!==(structure==='Strict'?2:1))continue;const hi=Math.max(...hs.map(x=>x.price)),lo=Math.min(...ls.map(x=>x.price)),w=hi-lo,avg=a.slice(Math.max(0,k-19),k+1).reduce((s,x)=>s+x.h-x.l,0)/Math.min(k+1,20);if(structure==='Strict'&&(n!==3&&n!==12||Math.abs(hs[0].price-hs[1].price)>.2*w||Math.abs(ls[0].price-ls[1].price)>.2*w))continue;if(w<(structure==='Strict'?3:3)*avg||q.c<=lo||q.c>=hi)continue;range={hi,lo,avg,id:++serial,known:i};d.range++;}
if(!range||i<=range.known||!p||b.t-p.t!==300000)continue;const {hi,lo,avg}=range,w=hi-lo;if(pending&&(i-pending.i>6||pending.id!==range.id))pending=null;
if(b.l<lo&&b.c>lo&&b.c<hi)pending={side:1,ext:b.l,i,id:range.id};else if(b.h>hi&&b.c<hi&&b.c>lo)pending={side:-1,ext:b.h,i,id:range.id};
if(!pending)continue;const s=pending.side;pending.ext=s===1?Math.min(pending.ext,b.l):Math.max(pending.ext,b.h);if(b.c<=lo||b.c>=hi){pending=null;continue;}if(s*(b.c-b.o)<=0||confirmation==='engulfing'&&!(s*(p.c-p.o)<0&&s*(b.o-p.c)<=0&&s*(b.c-p.o)>=0)||confirmation==='break'&&(i===pending.i||s*(b.c-(s===1?p.h:p.l))<=0))continue;
const entry=b.c,stop=pending.ext-s*.1*avg,boundary=s===1?hi:lo,target=boundary,risk=s*(entry-stop);pending=null;if(!Number.isFinite(target)||t<data.start||t>=data.end||risk<Math.max(3*unit,3*data.cost)||s*(target-entry)<2*data.cost||s*(entry-(s===1?lo:hi))>.35*w)continue;signals.push({t,i,side:s,entry,stop,target,risk,rr:s*(target-entry)/risk,origin:lo,break:hi,rangeChart:true,chart:[]});d.signals++;}
for(const signal of signals){const target=signal.target;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop:signal.stop,target,referencePrice:signal.entry,entryType:'MARKET'});}}}return {signals:intents,diagnostics:{selection:'ORIGINAL_FIRST_MARKET',sourceFunction:'v168',sourceTimeframeMinutes:5,unsupported:'All other parameter, retest, protection and partial configurations remain legacy'},coverage:[]};}

 function v169Fixed(normalized){const intents=[],data={candles:normalized.candles,symbol:normalized.symbol,start:normalized.config.from,end:normalized.config.to,cost:normalized.config.cost,risk:normalized.config.riskFraction};

const raw=data.candles.map(x=>({t:Date.parse(x.timestamp),o:+x.open,h:+x.high,l:+x.low,c:+x.close})),unit=data.symbol==='XAUUSD'?.1:.0001,rows=[],years=[],diagnostics=[],samples=[];
for(let i=0;i<raw.length;i++){let b=raw[i];if(!Object.values(b).every(Number.isFinite)||b.h<Math.max(b.o,b.c,b.l)||b.l>Math.min(b.o,b.c)||i&&b.t<=raw[i-1].t)throw Error('Invalid candle '+i);}
let riskFraction=data.risk;
for(const n of [12]){
const a=[];for(let i=0;i+n<=raw.length;){const b=raw.slice(i,i+n);if(b[0].t%(n*300000)===0&&b.every((x,k)=>x.t===b[0].t+k*300000)){a.push({t:b[0].t+n*300000,i:i+n-1,h:Math.max(...b.map(x=>x.h)),l:Math.min(...b.map(x=>x.l)),c:b.at(-1).c});i+=n;}else i++;}
for(const structure of ['Early'])for(const location of ['Sweep'])for(const confirmation of ['rejection']){
let j=0,piv=[],range=null,pending=null,serial=0;const signals=[],d={tf:'M'+n*5+' → M5',bars:a.length,breaks:0,liquidity:0,noTarget:0,signals:0,gaps:0,trend:0,range:0};
for(let i=0;i<raw.length;i++){const b=raw[i],p=raw[i-1],t=b.t+300000;if(p&&b.t-p.t!==300000){pending=null;d.gaps++;if(b.t-p.t>72*3600000){range=null;piv=[];}}
while(j<a.length&&a[j].i<=i){const k=j++,q=a[k];if(range&&(q.c>range.hi||q.c<range.lo)){range=null;pending=null;piv=[];d.breaks++;}if(k<4)continue;const ns=a.slice(k-4,k+1),v=ns[2];if(ns[4].t-ns[0].t!==4*n*300000)continue;for(const side of [1,-1]){const price=side===1?v.h:v.l;if(ns.every((z,m)=>m===2||(side===1?z.h<price:z.l>price))){if(piv.at(-1)?.side===side){if(side*(price-piv.at(-1).price)>0)piv.pop();else continue;}piv.push({side,price,k:k-2});}}
piv=piv.filter(x=>k-x.k<=96);if(range||piv.length<(structure==='Strict'?4:2))continue;const four=piv.slice(structure==='Strict'?-4:-2),hs=four.filter(x=>x.side===1),ls=four.filter(x=>x.side===-1);if(hs.length!==(structure==='Strict'?2:1)||ls.length!==(structure==='Strict'?2:1))continue;const hi=Math.max(...hs.map(x=>x.price)),lo=Math.min(...ls.map(x=>x.price)),w=hi-lo,avg=a.slice(Math.max(0,k-19),k+1).reduce((s,x)=>s+x.h-x.l,0)/Math.min(k+1,20);if(structure==='Strict'&&(Math.abs(hs[0].price-hs[1].price)>.2*w||Math.abs(ls[0].price-ls[1].price)>.2*w))continue;if(w<(structure==='Strict'?3:3)*avg||q.c<=lo||q.c>=hi)continue;range={hi,lo,avg,id:++serial,known:i};d.range++;}
if(!range||i<=range.known||!p||b.t-p.t!==300000)continue;const {hi,lo,avg}=range,w=hi-lo;if(pending&&(i-pending.i>6||pending.id!==range.id))pending=null;
if((b.l<lo||location==='Edge retest'&&b.l<=lo+.1*w&&p.c>lo+.1*w)&&b.c>lo&&b.c<hi)pending={side:1,ext:b.l,i,id:range.id};else if((b.h>hi||location==='Edge retest'&&b.h>=hi-.1*w&&p.c<hi-.1*w)&&b.c<hi&&b.c>lo)pending={side:-1,ext:b.h,i,id:range.id};
if(!pending)continue;const s=pending.side;pending.ext=s===1?Math.min(pending.ext,b.l):Math.max(pending.ext,b.h);if(b.c<=lo||b.c>=hi){pending=null;continue;}if(s*(b.c-b.o)<=0||confirmation==='engulfing'&&!(s*(p.c-p.o)<0&&s*(b.o-p.c)<=0&&s*(b.c-p.o)>=0)||confirmation==='break'&&(i===pending.i||s*(b.c-(s===1?p.h:p.l))<=0))continue;
const entry=b.c,stop=pending.ext-s*.1*avg,boundary=s===1?hi:lo,target=boundary,risk=s*(entry-stop);pending=null;if(!Number.isFinite(target)||t<data.start||t>=data.end||risk<Math.max(3*unit,3*data.cost)||s*(target-entry)<2*data.cost||s*(entry-(s===1?lo:hi))>.35*w)continue;signals.push({t,i,side:s,entry,stop,target,risk,rr:s*(target-entry)/risk,origin:lo,break:hi,rangeChart:true,chart:[]});d.signals++;}
for(const signal of signals){const target=signal.target;intents.push({id:normalized.id+':'+intents.length,strategyId:normalized.id,signalIndex:signal.i,signalTime:signal.t,availableAt:signal.t,signalCandleTime:signal.t-STEP,side:signal.side,stop:signal.stop,target,referencePrice:signal.entry,entryType:'MARKET'});}}}return {signals:intents,diagnostics:{selection:'ORIGINAL_FIRST_MARKET',sourceFunction:'v169',sourceTimeframeMinutes:60,unsupported:'All other parameter, retest, protection and partial configurations remain legacy'},coverage:[]};}
 function createRunner(request){
  const n=normalize(request);n.symbol=request.symbol;const calendar=H.createCalendar(n.calendar);if(calendar.verified&&n.dataset&&calendar.source!==n.dataset.source)throw Error('Calendar/data source mismatch');const engine=E.create({...n.config,classifyGap:calendar.classifyGap}),signals=[];let built=null;
  if(n.id==='V22')built=v22Signals(n);if(n.id==='V14')built=v14Signals(n);if(n.id==='V15')built=v15Signals(n);
  if(n.id==='V16')built=v16Fixed(n);
  if(n.id==='V17')built=v17Fixed(n);
  if(n.id==='V17.1')built=v171Fixed(n);
  if(n.id==='V17.2')built=v172Fixed(n);
  if(n.id==='V17.3')built=v173Fixed(n);
  if(n.id==='V9')built=v9Fixed(n);if(n.id==='V12')built=v12Fixed(n);
  if(n.id==='V19')built=v19Fixed(n);
  if(n.id==='V16.1')built=v161Fixed(n);
  if(n.id==='V16.2')built=v162Fixed(n);
  if(n.id==='V16.3')built=v163Fixed(n);
  if(n.id==='V16.4')built=v164Fixed(n);
  if(n.id==='V16.5')built=v165Fixed(n);
  if(n.id==='V16.6')built=v166Fixed(n);
  if(n.id==='V16.7')built=v167Fixed(n);
  if(n.id==='V16.8')built=v168Fixed(n);
  if(n.id==='V16.9')built=v169Fixed(n);
  const byTime=new Map();if(built)for(const s of built.signals){if(s.availableAt<n.config.from||s.availableAt>=n.config.to||s.signalIndex<n.signalStartIndex)continue;if(!byTime.has(s.availableAt))byTime.set(s.availableAt,[]);byTime.get(s.availableAt).push(s);}
  const detector=built?null:createDetector(n.id,n.configuration,{...n.config,calendar:n.calendar,signalStartIndex:n.signalStartIndex,symbol:n.symbol});
  const decorate=result=>({...result,engineVersion:E.version,adapterVersion:VERSION,strategyId:n.id,configuration:{...n.configuration},signals:signals.map(s=>({...s})),diagnostics:built?.diagnostics||{},coverage:built?.coverage||[],dataset:n.dataset,migration:{status:n.row.status,certification:'SCOPED_FIXED_CONFIGURATION',sourceSha256:n.row.sourceSha256,selection:'FIXED_FIRST_ORIGINAL_CONFIGURATION_NO_SEARCH',entryCorrection:'Next observed M5 open at or after signal close; legacy signal-close price is not an attainable-fill guarantee'}});
  function advance(b){return engine.advance(b,snapshot=>{const intents=detector?detector.onClose(b,snapshot):(byTime.get(Date.parse(b.timestamp)+STEP)||[]);signals.push(...intents);return intents;});}
  return {advance,snapshot:()=>decorate(engine.snapshot()),finish:()=>decorate(engine.finish())};
 }
 function runRequest(request){
  const runner=createRunner(request),to=request.config?.to??request.end??Infinity;
  for(const b of request.candles){if(Date.parse(b.timestamp)+STEP>to)break;runner.advance(b);}return runner.finish();
 }
 return {version:VERSION,registry,defaultConfiguration:id=>validateSettings(id,{}),createDetector,createRunner,runRequest};
});
