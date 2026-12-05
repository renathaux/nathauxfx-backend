# Isolated unified historical research runner

`POST /research/run` forwards the canonical JavaScript registry's `runRequest`
result without Python numerical calculations. Request:

```json
{"strategyId":"V1","symbol":"EURUSD","candles":[{"timestamp":"2025-07-01T00:00:00Z","open":1.1,"high":1.1002,"low":1.0998,"close":1.1}],"config":{"from":1751328000000,"to":1751328300000,"initialBalance":10000,"riskFraction":0.005,"cost":0.0001,"configuration":{"rr":2}}}
```

Only `strategyId`, `symbol`, `candles`, `config`, `dataset` and `calendar` are
accepted at the top level. No caller-supplied code, executable or module path.
Strategy/configuration support is enforced by the same canonical JS registry.
The endpoint authenticates with existing owner Bearer/customer-session+CSRF
rules and additionally requires admin. Authentication may use existing session
storage; the route/runner never fetches account state, history or Neon candles.
No live strategy, broker decoder or execution code is modified.

## Admission and resource bounds

- One child at a time **per backend process**, immediate HTTP409 when busy.
- 1MiB raw HTTP body; streaming body cap before parse; 4,000 candles max.
- Canonical ISO UTC/grid/order/OHLC validation before spawn; config32KiB max;
  nesting depth16; nonfinite JSON rejected.
- Node old-space heap64MiB; timeout30seconds; stdout8MiB/stderr16KiB.
- Sampled child resident memory guard128MiB. Samples use Linux `/proc` or fixed
  `/bin/ps` on macOS; wall time and peak observed RSS are returned as evidence.
- This **is not** a strict OS whole-process memory ceiling. Transient RSS peaks
  between samples can exceed the guard; the V8 heap flag does not cap whole RSS.
  Python request/result memory and baseline server RSS are additional. Deployment
  must retain a suitable host/container memory ceiling and validate actual
  representative requests before raising any cap.
- Timeout/output/RSS failures kill/reap the child's process group and release
  its slot. Child environment is scrubbed; subprocess uses no shell. Child stdout
  is bounded and parsed as one JSON object. JS rejection exposes a bounded
  stack-free contract message; stderr/tracebacks are not returned to clients.

Responses have `{result,runner}`. `result` is the canonical registry object;
`runner` records source commit/hashes, bytes/candle count, wall time, heap and
sampled RSS bounds. Resource metadata is distinct from the numerical result.

## Source release integrity

Frontend is canonical. After canonical JS files are committed, run:

```sh
python Backend/scripts/vendor_research_core.py /absolute/path/to/frontend/repository
```

The administrative release script refuses dirty canonical sources and writes
`Backend/research_core/manifest.json` with source commit and exactSHA256 for
research-execution.js, historical-integrity.js, manual-replay-indicator.js,
integrity-backtest.js and research-strategies.js. Manifest replaced last; each
request verifies all vendored bytes before spawn. Missing/mismatched files fail
closed with503. The trusted bootstrap is separately tracked in the backend
commit. Never regenerate a manifest automatically during an API request.

Node binary comes from deployment-owned `RESEARCH_NODE_BINARY` (default `node`),
never request data. Official pinned Node packaging belongs in the exact deployed
backend base overlay; no deployment/runtime change is performed by this module.

The earlier8,000-candle candidate reached its sampled memory guard after the adapter set expanded. The HTTP budget was reduced to4,000 candles without raising the guard; final release measurements are recorded separately. This is not a strict OS RSS ceiling. The free512MiB container must still be startup/runtime verified. Full five-year ledgers are compared locally with the same sources; HTTP rejects more than4,000 candles rather than reading Neon or raising service memory.
