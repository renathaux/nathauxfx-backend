"""Offline container release fixtures. Synthetic candles are not historical data."""
import json, math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from services.research_runner import run_research, verify_sources, MAX_CANDLES
start=datetime(2025,7,1,tzinfo=timezone.utc)
def bar(i,o,h,l,c):return {'timestamp':(start+timedelta(minutes=5*i)).isoformat().replace('+00:00','Z'),'open':o,'high':h,'low':l,'close':c}
values=[[10,11,9,10],[10,10.5,8,9],[8,9,5,7],[8,9.5,8,9],[9,10,9,9.5],[6,7,4,6.5],[7,8,6,7.5],[10,10.5,9,9.2],[9,11,8.9,10.6],[12,29,11,28]]
q={'strategyId':'V1','symbol':'EURUSD','candles':[bar(i,*v) for i,v in enumerate(values)],'config':{'from':int(start.timestamp()*1000),'to':int((start+timedelta(days=1)).timestamp()*1000),'initialBalance':10000,'riskFraction':.01,'cost':0}}
r=run_research(q);t=r['result']['trades'][0]
assert (t['entry'],t['stop'],t['target'],t['exitPrice'],t['netR'])==(12,4,28,28,2),t
assert r['result']['metrics']['closedEquity']==10200,r['result']['metrics']
rows=[]
for i in range(MAX_CANDLES):
 o=1.1+math.sin(i/17)*.002;c=1.1+math.sin((i+1)/17)*.002
 rows.append(bar(i,o,max(o,c)+.0002,min(o,c)-.0002,c))
q={'strategyId':'V22','symbol':'EURUSD','candles':rows,'config':{'from':int(start.timestamp()*1000),'to':int((start+timedelta(days=40)).timestamp()*1000),'configuration':{'engine':'B M15 EMA reversion','session':'07–13','stop':'10','exit':'2'}}}
r=run_research(q)
assert r['runner']['candleCount']==MAX_CANDLES
assert r['runner']['sampledPeakRSSBytes']<=128*1024*1024
checks={'status':'PASS','golden':{'entry':12,'stop':4,'exit':28,'netR':2,'closedEquity':10200},'largestAdmittedRequest':r['runner'],'manifest':verify_sources()}

fixture_path=Path(__file__).with_name('bridge-parity.json')
if not fixture_path.exists():fixture_path=Path(__file__).resolve().parents[1]/'tests/fixtures/research-bridge-parity.json'
assert fixture_path.exists(),'Canonical fixture is required'
if fixture_path.exists():
 fixture=json.loads(fixture_path.read_text())
 for strategy,digest in fixture['expected'].items():
  request={**fixture['request'],'strategyId':strategy}
  actual=run_research(request)
  assert actual['runner']['resultSha256']==digest, strategy+' canonical result differs on Linux'
 checks.update(crossRuntimeParity='PASS',strategies=len(fixture['expected']),fixtureSource=fixture['source'])
print(json.dumps(checks,sort_keys=True))
