"""Pure archived chart reads; no broker, runtime checkpoints, DB or settings.

Original cTrader M5 bytes are preserved. Higher buckets require every observed
M5 constituent. This is an explicitly uncertified historical display, never an
execution authority and never a substitute live price stream.
"""
import hashlib,json,pathlib,zipfile,threading
from functools import wraps
from datetime import datetime,timezone,timedelta
from functools import lru_cache
from fastapi import APIRouter,HTTPException,Query

ROOT=pathlib.Path(__file__).resolve().parents[1]/'research_data'
router=APIRouter()
_CHART_SLOT=threading.BoundedSemaphore(1)
def serialized(fn):
    @wraps(fn)
    def call(*args,**kwargs):
        if not _CHART_SLOT.acquire(blocking=False):raise HTTPException(429,'RESEARCH_CHART_BUSY')
        try:return fn(*args,**kwargs)
        finally:_CHART_SLOT.release()
    return call
def epoch(s):return int(datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())
def stamp(t):return datetime.fromtimestamp(t,timezone.utc).isoformat().replace('+00:00','Z')
@lru_cache(maxsize=1)
def manifest():
    m=json.loads((ROOT/'manifest.json').read_bytes())
    if hashlib.sha256((ROOT/'ctrader-original.data').read_bytes()).hexdigest()!=m['archiveSha256']:raise RuntimeError('RESEARCH_ARCHIVE_HASH_MISMATCH')
    return m

def metadata():
    m=manifest()
    return {'operating_mode':'research-only','dataset_id':m['datasetId'],'certification':m['certification'],'source':'ctrader_original_archive','read_only':True,'closed_only':True,'live_data':False,'strategy_authority':False,'affects_strategy':False,'calendar_verified':False}

def candles(symbol,timeframe,end=None,days=62):
    if symbol not in {'EURUSD','XAUUSD'}or timeframe not in {'5m','15m','1h'}:raise HTTPException(422,'Supported symbols EURUSD/XAUUSD; timeframes 5m/15m/1h')
    m=manifest();available=sorted(x['path']for x in m['files']if x['path'].startswith(symbol+'/'))
    # Default is explicitly the end of this archive, not today's live period.
    archive_end=epoch(available[-1].split('/')[1][:-5]+'-01T00:00:00Z')
    dt=datetime.fromtimestamp(archive_end,timezone.utc);archive_end=int((dt.replace(day=28)+timedelta(days=4)).replace(day=1).timestamp())
    stop=min(epoch(end)if end else archive_end,archive_end);start=stop-days*86400;minutes={'5m':5,'15m':15,'1h':60}[timeframe];step=minutes*60;rows={}
    with zipfile.ZipFile(ROOT/'ctrader-original.data')as z:
        for item in m['files']:
            if not item['path'].startswith(symbol+'/'):continue
            month=epoch(item['path'].split('/')[1][:-5]+'-01T00:00:00Z')
            if month>=stop or month+32*86400<start:continue
            b=z.read(item['path'])
            if hashlib.sha256(b).hexdigest()!=item['sha256']:raise RuntimeError('RESEARCH_MONTH_HASH_MISMATCH')
            for bar in json.loads(b)['candles']:
                t=epoch(bar['timestamp'])
                if start<=t and t+300<=stop:
                    if t in rows:raise RuntimeError('RESEARCH_ARCHIVE_DUPLICATE')
                    rows[t]=bar
    result=[];incomplete=0
    for t in sorted({t//step*step for t in rows}):
        bars=[rows.get(t+i*300)for i in range(minutes//5)]
        if t<start or t+step>stop or not all(bars):incomplete+=1;continue
        result.append({'timestamp':stamp(t),'open':bars[0]['open'],'high':max(b['high']for b in bars),'low':min(b['low']for b in bars),'close':bars[-1]['close'],'volume':sum(b.get('volume',0)or 0 for b in bars)})
    return result,{'requested_start_utc':stamp(start),'end_utc':stamp(stop),'incomplete_buckets_excluded':incomplete}

@router.get('/chart/live-ticks')
@serialized
def no_live_ticks():
    return {**metadata(),'ok':True,'live_prices':{},'live_price_health':'DISABLED_RESEARCH_ONLY','live_price_stale_symbols':['EURUSD','XAUUSD'],'live_price_last_update':None,'reason':'No live broker stream is started in research-only mode'}

@router.get('/chart/candles-history')
@serialized
def history(symbol:str=Query(...),timeframe:str=Query(...),days:int=Query(62,ge=1,le=62),end:str|None=None):
    try:rows,window=candles(symbol.upper(),timeframe,end,days)
    except ValueError:raise HTTPException(422,'Invalid UTC end timestamp')
    return {**metadata(),**window,'symbol':symbol.upper(),'timeframe':timeframe,'count':len(rows),'candles':rows,'default_window':'ARCHIVE_END'if end is None else 'EXPLICIT_END'}

@router.get('/chart/smc-structure')
@serialized
def structure(symbol:str='EURUSD',timeframe:str='15m',limit:int=Query(250,ge=10,le=500),end:str|None=None):
    rows,window=candles(symbol.upper(),timeframe,end)
    if not rows:raise HTTPException(404,'No archived closed candles in requested window')
    import pandas as pd
    from indicators.smc import analyze_structure
    frame=pd.DataFrame([{k.title():b[k]for k in ['open','high','low','close']}for b in rows],index=pd.to_datetime([b['timestamp']for b in rows],utc=True))
    # Same pure SMC analyzer; no execution lifecycle/cache authority claimed.
    result=analyze_structure(frame.tail(250),timeframe=timeframe,point_size=0.0001 if symbol.upper()=='EURUSD'else 0.1)
    result['events']=(result.get('events')or [])[-limit:]
    return {**result,**metadata(),**window,'symbol':symbol.upper(),'timeframe':timeframe,'closed_candle_count':min(250,len(rows)),'source':'research_archived_smc_analysis','display_data_source':'ctrader_original_archive','observation_only':True,'display_limit':limit,'display_closed_candles_available':True}
