"""Real subprocess contracts with a tiny trusted fixture registry; no DB/network."""
import hashlib
import json
import shutil
import threading
from pathlib import Path
import pytest

NODE = shutil.which('node') or '/Applications/ChatGPT.app/Contents/Resources/cua_node/bin/node'

@pytest.fixture
def runner(tmp_path, monkeypatch):
    from services import research_runner as service
    root = tmp_path / 'core'
    root.mkdir()
    bootstrap = Path(service.__file__).parents[1] / 'research_core' / 'runner.cjs'
    shutil.copyfile(bootstrap, root / 'runner.cjs')
    sources = {name: "module.exports={};" for name in service.SOURCE_FILES}
    sources['research-strategies.js'] = '''exports.runRequest=async request=>{
      if(request.config.wait) await new Promise(r=>setTimeout(r,request.config.wait));
      if(request.config.flood) return {value:'x'.repeat(request.config.flood)};
      if(request.config.fail) throw Error('fixture failure');
      return {strategyId:request.strategyId,value:request.candles[0].close,quantity:request.config.quantity};
    };'''
    sources['research-controlled.js'] = "module.exports=require('./research-strategies.js');"
    manifest = dict(sourceCommit='fixture-not-production', files={})
    for name, text in sources.items():
        (root / name).write_text(text)
        manifest['files'][name] = hashlib.sha256(text.encode()).hexdigest()
    (root / 'manifest.json').write_text(json.dumps(manifest))
    monkeypatch.setattr(service, 'CORE_DIR', root)
    monkeypatch.setattr(service, 'NODE_BINARY', NODE)
    return service


def request(**config):
    return dict(strategyId='fixture/v1', config=config, candles=[dict(timestamp='2025-07-01T00:00:00Z', open=100, high=102, low=99, close=101)])


def test_actual_node_registry_result_and_resource_evidence(runner):
    output = runner.run_research(request(quantity=2))
    assert output['result'] == dict(strategyId='fixture/v1',value=101,quantity=2)
    assert output['runner']['sourceCommit'] == 'fixture-not-production'
    assert output['runner']['wallTimeMs'] > 0
    assert output['runner']['sampledPeakRSSBytes'] > 0
    assert output['runner']['heapLimitMiB'] == runner.NODE_HEAP_MIB


def test_hash_mismatch_rejected_before_spawn(runner, monkeypatch):
    (runner.CORE_DIR / 'research-execution.js').write_text('tampered')
    monkeypatch.setattr(runner.subprocess, 'Popen', lambda *a, **k: pytest.fail('must not spawn'))
    with pytest.raises(runner.ResearchRunnerError,match='SOURCE_INTEGRITY'):
        runner.run_research(request())


@pytest.mark.parametrize('change', [dict(strategyId='../code.js'),dict(candles=[]),dict(code='evil'),dict(config=[]),dict(candles=[dict(timestamp='2025-02-30T00:00:00Z',open=1,high=2,low=.5,close=1)])])
def test_invalid_request_rejected_before_spawn(runner,monkeypatch,change):
    value=request();value.update(change)
    monkeypatch.setattr(runner.subprocess,'Popen',lambda *a,**k:pytest.fail('must not spawn'))
    with pytest.raises(runner.ResearchRunnerError):runner.run_research(value)


def test_byte_candle_caps_reject_before_spawn(runner, monkeypatch):
    monkeypatch.setattr(runner,'MAX_REQUEST_BYTES',300)
    monkeypatch.setattr(runner.subprocess,'Popen',lambda *a,**k:pytest.fail('must not spawn'))
    with pytest.raises(runner.ResearchRunnerError,match='REQUEST_TOO_LARGE'):runner.run_research(request(padding='x'*301))
    monkeypatch.setattr(runner,'MAX_REQUEST_BYTES',10000)
    monkeypatch.setattr(runner,'MAX_CANDLES',1)
    value=request();value['candles']*=2
    with pytest.raises(runner.ResearchRunnerError,match='CANDLE_LIMIT'):runner.run_research(value)


def test_timeout_kills_child_and_releases_slot(runner,monkeypatch):
    monkeypatch.setattr(runner,'TIMEOUT_SECONDS',.15)
    with pytest.raises(runner.ResearchRunnerError,match='TIMEOUT'):runner.run_research(request(wait=2000))
    monkeypatch.setattr(runner,'TIMEOUT_SECONDS',2)
    assert runner.run_research(request())['result']['value']==101


def test_output_cap_kills_child(runner,monkeypatch):
    monkeypatch.setattr(runner,'MAX_OUTPUT_BYTES',1024)
    with pytest.raises(runner.ResearchRunnerError,match='OUTPUT_LIMIT'):runner.run_research(request(flood=10000))


def test_single_concurrency_immediate_busy(runner,monkeypatch):
    started=threading.Event()
    original=runner._invoke
    def invoke(*a,**k):started.set();return original(*a,**k)
    monkeypatch.setattr(runner,'_invoke',invoke)
    errors=[]
    def background():
        try:runner.run_research(request(wait=500))
        except Exception as exc:errors.append(exc)
    thread=threading.Thread(target=background);thread.start();assert started.wait(2)
    try:
        with pytest.raises(runner.ResearchRunnerError,match='BUSY'):runner.run_research(request())
    finally:thread.join(3)
    assert not errors


def test_failed_registry_does_not_leak_slot(runner):
    with pytest.raises(runner.ResearchRunnerError,match='EXECUTION_FAILED'):runner.run_research(request(fail=True))
    assert runner.run_research(request())['result']['value']==101


def test_sampled_resident_memory_guard_kills_actual_node(runner,monkeypatch):
    monkeypatch.setattr(runner,'MAX_SAMPLED_RSS_BYTES',1)
    with pytest.raises(runner.ResearchRunnerError,match='MEMORY_LIMIT'):
        runner.run_research(request(wait=500))


def test_exact_candle_cap_is_admitted(runner,monkeypatch):
    monkeypatch.setattr(runner,'MAX_CANDLES',2)
    value=request();value['candles'].append({**value['candles'][0],'timestamp':'2025-07-01T00:05:00Z'})
    result=runner.run_research(value)
    assert result['runner']['candleCount']==2


def test_missing_manifest_fails_closed(runner):
    (runner.CORE_DIR/'manifest.json').unlink()
    with pytest.raises(runner.ResearchRunnerError,match='SOURCE_INTEGRITY'):
        runner.run_research(request())


def test_registry_rejection_explains_unsupported_contract(runner):
    with pytest.raises(runner.ResearchRunnerError,match='fixture failure'):
        runner.run_research(request(fail=True))

def test_deployed_free_plan_budget_is_conservative():
    from services import research_runner as r
    assert r.MAX_CANDLES <= 8000
    assert r.MAX_REQUEST_BYTES <= 3 * 1024 * 1024
    assert r.NODE_HEAP_MIB <= 64
    assert r.MAX_SAMPLED_RSS_BYTES <= 128 * 1024 * 1024

def test_raw_core_result_hash_is_reported_without_recalculating_values(runner):
    output=runner.run_research(request(quantity=2))
    expected=hashlib.sha256(json.dumps(output['result'],separators=(',',':')).encode()).hexdigest()
    assert output['runner']['resultSha256']==expected
