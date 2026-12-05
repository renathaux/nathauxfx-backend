"""Offline actual image comparison to independently authored signal/account ledgers."""
import pathlib,json,hashlib
from services.research_runner import run_research,verify_sources,MAX_SAMPLED_RSS_BYTES
p=pathlib.Path(__file__).with_name('controlled-research-known-answers.json')
if not p.exists():p=pathlib.Path(__file__).resolve().parents[1]/'tests/fixtures/controlled-research-known-answers.json'
rows=[]
def equal(a,b,path=''):
 if isinstance(a,(int,float))and not isinstance(a,bool)and isinstance(b,(int,float))and not isinstance(b,bool):assert abs(a-b)<=1e-8+1e-10*max(abs(a),abs(b)),path
 elif isinstance(a,dict):
  for k,v in a.items():equal(v,b[k],path+'.'+k)
 elif isinstance(a,list):
  assert len(a)==len(b),path
  for i,(x,y)in enumerate(zip(a,b)):equal(x,y,path+str(i))
 else:assert a==b,(path,a,b)
def semantic(result):
 ids={};counts={}
 for s in result['signals']:
  k=(s['strategyId'],s['availableAt'],s['side']);n=counts.get(k,0);counts[k]=n+1;ids[s['id']]='|'.join(map(str,(*k,n)))
 out={k:result[k]for k in ['trades','rejected','metrics','equity','events','certified','halted','entryHalted','position','pending','signals']}
 out['signals']=[{k:(ids[v]if k=='id'else v)for k,v in s.items()if k not in ['dependencyStatus','dependencyReasons','dependencyPolicy','observedThrough']}for s in out['signals']]
 out['trades']=[{k:(ids.get(v,v)if k=='id'else v)for k,v in t.items()if k!='engineRevision'}for t in out['trades']]
 out['events']=[{**e,**({'id':ids.get(e['id'],e['id'])}if'id'in e else{})}for e in out['events']]
 for field in ['position','pending']:
  if out[field]:out[field]={k:(ids.get(v,v)if k=='id'else v)for k,v in out[field].items()if k!='engineRevision'}
 return out
for c in json.loads(p.read_text()):
 r=run_research(c['request']);actual=semantic(r['result']);actual['equity']=[e for e in actual['equity']if e['time']>=c['request']['config']['from']];equal(c['reference'],actual);assert actual['metrics']['closedEquity']==c['expectedEquity'];assert r['runner']['sampledPeakRSSBytes']<=MAX_SAMPLED_RSS_BYTES;assert r['result']['engineRevision']=='research-execution/4-exact-boundaries';assert r['result']['controlledResearch']['historicalPerformanceCertification']=='WITHHELD';rows.append({'case':c['name'],'pass':True,'runner':r['runner'],'result':r['result']})
print(json.dumps({'pass':True,'independentKnownAnswers':rows,'sourceManifest':verify_sources(),'productionAuthority':'NONE','network':'DISABLED_EXTERNALLY'},sort_keys=True))
