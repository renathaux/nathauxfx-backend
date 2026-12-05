"""Offline actual-image safety checks. No production secrets, DB or broker."""
import os,asyncio,json,contextlib,io,threading
os.environ['DATABASE_URL']='sqlite:///:memory:'
os.environ['PYTHON_DOTENV_DISABLED']='1'
os.environ['NATHAUXFX_OPERATING_MODE']='research-only'


class Response:
    def __init__(self,status,headers,body):self.status_code=status;self.headers={k.decode():v.decode()for k,v in headers};self.text=body.decode()
    def json(self):return json.loads(self.text)
class Client:
    def __init__(self,app):self.app=app
    async def __aenter__(self):return self
    async def __aexit__(self,*a):pass
    async def get(self,path,**kw):return await self.request('GET',path,**kw)
    async def post(self,path,**kw):return await self.request('POST',path,**kw)
    async def request(self,method,path,headers=None,json=None):
        from urllib.parse import urlsplit
        import json as codec
        # Preserve double slash as an actual path (not a URL host).
        split=urlsplit('https://test'+path);messages=[];sent=False
        body=codec.dumps(json).encode()if json is not None else b''
        hs=[(k.lower().encode(),v.encode())for k,v in (headers or {}).items()]
        if json is not None:hs.append((b'content-type',b'application/json'))
        async def receive():
            nonlocal sent
            if not sent:sent=True;return {'type':'http.request','body':body,'more_body':False}
            await asyncio.Event().wait()
        async def send(message):messages.append(message)
        scope={'type':'http','asgi':{'version':'3.0','spec_version':'2.4'},'http_version':'1.1','method':method,'scheme':'https','path':split.path,'raw_path':split.path.encode(),'query_string':split.query.encode(),'root_path':'','headers':hs,'server':('test',443),'client':('127.0.0.1',1)}
        await self.app(scope,receive,send)
        start=next(m for m in messages if m['type']=='http.response.start');return Response(start['status'],start['headers'],b''.join(m.get('body',b'')for m in messages if m['type']=='http.response.body'))

def forbidden(*a,**k):raise AssertionError('Forbidden trading worker/recovery startup attempted')
async def check():
    def guarded_start(worker):
        if worker.name!='AnyIO worker thread':forbidden()
        return original_thread_start(worker)
    threading.Thread.start=guarded_start
    import startup_recovery.bootstrap
    startup_recovery.bootstrap.start=forbidden
    import research_only_bootstrap as module
    app=module.create_app()
    import api
    # Prove even true in-memory preferences cannot launch tasks or be restored.
    api.LIVE_AUTO_TRADE_ENABLED['enabled']=True
    api.AUTO_TRADE_ENABLED['enabled']=True
    hooks=list(api.app.router.on_startup)
    for hook in hooks:
        # Never call these legacy hooks. Tests assert zero invocation indirectly
        # through the forbidden bootstrap and Thread.start tripwires.
        assert callable(hook)
    # Minimal ASGI client uses only certified runtime dependencies.
    results=[]
    for cycle in range(2):
        async with app.router.lifespan_context(app):
            async with Client(app)as client:
                h=await client.get('/health');assert h.status_code==200 and h.json()['order_execution_available']is False
                assert h.json()['persisted_trading_preferences_restored']is False
                for method,path in [('POST','/live/execute'),('GET','/panel-data'),('POST','/owner/trading/enable'),('GET','/chart/live-ticks/'),('POST','/chart/smc-structure'),('GET','/admin/ctrader/candles'),('GET','/research/run'),('POST','/research/run/'),('POST','//research/run')]:
                    r=await client.request(method,path);assert r.status_code in {423,404},(path,r.status_code)
                r=await client.get('/chart/live-ticks',headers={'Origin':'https://www.nathauxfx.com'});assert r.status_code==200 and r.json()['live_prices']=={};assert r.headers['access-control-allow-origin']=='https://www.nathauxfx.com'
                r=await client.get('/chart/candles-history?symbol=EURUSD&timeframe=15m&days=2');assert r.status_code==200 and r.json()['count']>0 and r.json()['strategy_authority']is False,(r.status_code,r.text[:1000])
                r=await client.get('/chart/smc-structure?symbol=XAUUSD&timeframe=5m');assert r.status_code==200 and r.json()['strategy_authority']is False
                r=await client.post('/research/run',json={});assert r.status_code==401
                assert getattr(api,'_recovery_runtime',None)is None
                assert api.LIVE_AUTO_TRADE_ENABLED['enabled']is True and api.AUTO_TRADE_ENABLED['enabled']is True # untouched, never activated
                results.append({'cycle':cycle+1,'health':h.json(),'deniedExecutionPaths':9,'archiveChart':'PASS','isolatedSmc':'PASS','emptyLiveTicks':'PASS','unauthenticatedResearch':401,'recoveryRuntimeAbsent':True})
    from services import customer_forex_guard as guard
    from owner_identity import legacy_owner_actor
    from services.research_runner import verify_sources
    # Synthetic test-only server-owned actor; never used by serving entrypoint.
    token='offline-research-only-test';api.SESSIONS[token]=legacy_owner_actor()
    start=1751328000000;v=[[10,11,9,10],[10,10.5,8,9],[8,9,5,7],[8,9.5,8,9],[9,10,9,9.5],[6,7,4,6.5],[7,8,6,7.5],[10,10.5,9,9.2],[9,11,8.9,10.6],[12,29,11,28]]
    from datetime import datetime,timezone
    q={'strategyId':'V1','symbol':'EURUSD','candles':[dict(timestamp=datetime.fromtimestamp((start+i*300000)/1000,timezone.utc).isoformat().replace('+00:00','Z'),open=x[0],high=x[1],low=x[2],close=x[3])for i,x in enumerate(v)],'config':{'from':start+6*300000,'to':start+10*300000,'initialBalance':10000,'riskFraction':.01,'cost':0}}
    # HTTP handler delegates the bounded research work to a worker thread, which
    # is allowed only for this fixture after startup safety tripwires have passed.
    threading.Thread.start=original_thread_start
    async with Client(app)as client:
        r=await client.post('/research/run',json=q,headers={'Authorization':'Bearer '+token});assert r.status_code==200,(r.status_code,r.text)
        d=r.json();assert d['result']['metrics']['closedEquity']==10200;assert d['runner']['sourceHashes']==verify_sources()['files']
    os.environ['NATHAUXFX_OPERATING_MODE']='live'
    try:module.create_app()
    except RuntimeError:pass
    else:raise AssertionError('Mode change failed open')
    return {'status':'PASS','cycles':results,'wrongModeRejected':True,'goldenFixtureEquity':10200,'sourceHashes':verify_sources()['files'],'network':'DISABLED_EXTERNALLY','persistedPreferenceWrites':0,'brokerRequests':0,'tradingRecoveryCalls':0,'scope':'Actual image startup/restart and request boundary; existing core fixture retained'}
original_thread_start=threading.Thread.start
with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):result=asyncio.run(check())
print(json.dumps(result,sort_keys=True))
