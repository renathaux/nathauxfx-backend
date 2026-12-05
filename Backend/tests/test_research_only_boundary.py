import importlib.util,pathlib,asyncio
import pytest
p=pathlib.Path(__file__).parents[1]/'research_only_bootstrap.py';spec=importlib.util.spec_from_file_location('research_only_bootstrap',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def test_boundary_rejects_lifespan_before_legacy_startup():
 called=[]
 async def app(*a):called.append(1)
 async def receive():return {}
 async def send(x):pass
 with pytest.raises(RuntimeError,match='lifespan'):asyncio.run(m.ResearchBoundary(app)({'type':'lifespan'},receive,send))
 assert called==[]
def test_all_unlisted_execution_paths_and_websockets_denied():
 called=[];messages=[]
 async def app(*a):called.append(1)
 async def receive():return {}
 async def send(x):messages.append(x)
 for method,path in [('POST','/live/execute'),('GET','/panel-data'),('POST','/research/run/'),('GET','/admin/ctrader/candles')]:
  asyncio.run(m.ResearchBoundary(app)({'type':'http','method':method,'path':path},receive,send));assert messages[-2]['status']==423
 asyncio.run(m.ResearchBoundary(app)({'type':'websocket'},receive,send));assert messages[-1]['code']==1008;assert called==[]
def test_authentication_transport_passed_without_modification():
 seen=[]
 async def app(scope,*a):seen.append(scope)
 async def receive():return {}
 async def send(x):pass
 scope={'type':'http','method':'POST','path':'/research/run','headers':[(b'authorization',b'Bearer test-only')]}
 asyncio.run(m.ResearchBoundary(app)(scope,receive,send));assert seen==[scope]and seen[0]is scope
