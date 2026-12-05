"""Offline release checks; synthetic authentication only inside this process."""
import os,json,asyncio,contextlib,io,hashlib
from pathlib import Path
os.environ['DATABASE_URL']='sqlite:///:memory:'
os.environ['PYTHON_DOTENV_DISABLED']='1'

async def request(app,path,method='GET',body=b'',headers=()):
    from urllib.parse import urlsplit
    u=urlsplit(path);messages=[];delivered=False
    async def receive():
        nonlocal delivered
        if not delivered:
            delivered=True;return {'type':'http.request','body':body,'more_body':False}
        await asyncio.sleep(3600)
    async def send(message):messages.append(message)
    scope={'type':'http','asgi':{'version':'3.0','spec_version':'2.4'},'http_version':'1.1','method':method,'scheme':'https','path':u.path,'raw_path':u.path.encode(),'query_string':u.query.encode(),'root_path':'','headers':list(headers),'server':('verification.test',443),'client':('127.0.0.1',1)}
    await app(scope,receive,send)
    start=next(m for m in messages if m['type']=='http.response.start')
    return start['status'],dict(start['headers']),b''.join(m.get('body',b'')for m in messages if m['type']=='http.response.body')

async def check():
    import closed_market_bootstrap
    app=closed_market_bootstrap.create_app()
    checks=[]
    for path,code in [('/chart/live-ticks','RECOVERY_TOKEN_MISSING'),('/chart/smc-structure?symbol=EURUSD&timeframe=5m&limit=50','CHECKPOINT_PRODUCER_NOT_ADMITTED')]:
        status,headers,body=await request(app,path,headers=[(b'origin',b'https://www.nathauxfx.com')])
        assert status==503,(status,body)
        assert json.loads(body)['recovery_code']==code
        assert headers[b'access-control-allow-origin']==b'https://www.nathauxfx.com'
        checks.append({'path':path,'status':status,'code':code,'cors':'PASS'})
    from services import customer_forex_guard as guard
    from owner_identity import canonical_strategy_owner,legacy_owner_actor
    sessions={};original=guard._persisted_owner_session_valid
    try:
        guard._persisted_owner_session_valid=lambda token:token=='synthetic-release-token'
        assert guard.validate_owner_session('synthetic-release-token',sessions)
        assert canonical_strategy_owner(sessions['synthetic-release-token'])==canonical_strategy_owner(legacy_owner_actor())
        assert not guard.validate_owner_session('synthetic-invalid',{})
    finally:guard._persisted_owner_session_valid=original
    import api
    api.SESSIONS['synthetic-release-token']=sessions['synthetic-release-token']
    start=1751328000000
    values=[[10,11,9,10],[10,10.5,8,9],[8,9,5,7],[8,9.5,8,9],[9,10,9,9.5],[6,7,4,6.5],[7,8,6,7.5],[10,10.5,9,9.2],[9,11,8.9,10.6],[12,29,11,28]]
    from datetime import datetime,timezone
    q={'strategyId':'V1','symbol':'EURUSD','candles':[dict(timestamp=datetime.fromtimestamp((start+i*300000)/1000,timezone.utc).isoformat().replace('+00:00','Z'),open=v[0],high=v[1],low=v[2],close=v[3])for i,v in enumerate(values)],'config':dict(from_=start)}
    q['config']={'from':start,'to':start+86400000,'initialBalance':10000,'riskFraction':.01,'cost':0}
    status,_,body=await request(app,'/research/run','POST',json.dumps(q).encode(),[(b'content-type',b'application/json'),(b'authorization',b'Bearer synthetic-release-token')])
    assert status==200,(status,body)
    d=json.loads(body);trade=d['result']['trades'][0]
    assert (trade['entry'],trade['stop'],trade['target'],trade['exitPrice'],trade['netR'])==(12,4,28,28,2)
    assert d['result']['metrics']['closedEquity']==10200
    from services.research_runner import verify_sources
    assert d['runner']['sourceHashes']==verify_sources()['files']
    status,_,_=await request(app,'/research/run','POST',b'{}',[(b'content-type',b'application/json')]);assert status==401
    return {'status':'PASS','chartChecks':checks,'ownerIdentityRestore':'PASS_SERVER_OWNED_AUTHORITY_NO_NEW_IDENTITY','authenticatedSyntheticFixture':{'status':200,'entry':12,'stop':4,'exit':28,'netR':2,'equity':10200},'unauthenticatedStatus':status,'canonicalSourceManifest':verify_sources(),'scope':'Offline synthetic durable lookup; no credentials, productionDB, broker/network access or startup/lifespan execution.'}
with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
    result=asyncio.run(check())
print(json.dumps(result,sort_keys=True))
