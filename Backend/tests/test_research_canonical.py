"""Exact canonical-source subprocess parity; no account, history store, or database."""
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil
import subprocess
import pytest
from services import research_runner as service
NODE=shutil.which('node') or '/Applications/ChatGPT.app/Contents/Resources/cua_node/bin/node'
CORE=service.CORE_DIR

def fixture_rows(count):
    # Explicit synthetic test fixture; never imported as historical research data.
    start=datetime(2025,7,1,tzinfo=timezone.utc)
    rows=[]
    for i in range(count):
        op=1.1+math.sin(i/17)*.002
        close=1.1+math.sin((i+1)/17)*.002
        rows.append(dict(timestamp=(start+timedelta(minutes=5*i)).isoformat().replace('+00:00','Z'),open=op,high=max(op,close)+.0002,low=min(op,close)-.0002,close=close))
    return rows

def request(strategy):
    rows=fixture_rows(1000)
    return {'strategyId':strategy,'symbol':'EURUSD','candles':rows,'config':{'from':1751328000000,'to':1751928000000,'initialBalance':10000,'riskFraction':.005,'cost':.0001}}

@pytest.mark.parametrize('strategy',['V1','V2','V3','V4','V5','V6','V7','V9','V12','V14','V15','V16',*['V16.'+str(n) for n in range(1,10)],'V17','V17.1','V17.2','V17.3','V18','V19','V20','V22'])
def test_backend_calls_exact_same_canonical_registry(strategy,monkeypatch):
    monkeypatch.setattr(service,'NODE_BINARY',NODE)
    q=request(strategy)
    direct=subprocess.run([NODE,'-e',"let s='';process.stdin.on('data',x=>s+=x);process.stdin.on('end',()=>process.stdout.write(JSON.stringify(require(process.argv[1]).runRequest(JSON.parse(s)))));",str(CORE/'research-strategies.js')],input=json.dumps(q),capture_output=True,text=True,check=True)
    actual=service.run_research(q)
    assert actual['result']==json.loads(direct.stdout)
    assert actual['runner']['sourceHashes']==service.verify_sources()['files']
    assert actual['runner']['sampledPeakRSSBytes']<=service.MAX_SAMPLED_RSS_BYTES


def test_maximum_admitted_v22_request_has_resource_evidence(monkeypatch,tmp_path):
    monkeypatch.setattr(service,'NODE_BINARY',NODE)
    rows=fixture_rows(service.MAX_CANDLES)
    q={'strategyId':'V22','symbol':'EURUSD','candles':rows[:service.MAX_CANDLES],'config':{'from':1748736000000,'to':1754006400000,'configuration':{'engine':'B M15 EMA reversion','session':'07–13','stop':'10','exit':'2'}}}
    result=service.run_research(q)
    assert result['runner']['candleCount']==service.MAX_CANDLES
    assert result['runner']['sampledPeakRSSBytes']>0
    evidence=tmp_path/'backend-synthetic-max-request-resources.json'
    evidence.write_text(json.dumps(result['runner'],indent=2)+'\n')
