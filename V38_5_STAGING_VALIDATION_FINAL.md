# V38.5 staging validation — final

Date: 2026-12-10 (America/Toronto)

## Safety

Validation was performed only on the temporary native-Python Render service. Production Render and the Neon production branch were not modified. LIVE Auto and Paper Auto remained off; no broker order endpoint was called.

## Candidate

- Service: `nathauxfx-personal-v38-2-candidate-trj0`
- URL: https://nathauxfx-personal-v38-2-candidate-trj0.onrender.com
- Commit: `635c03652984d34b49a590ca737b4fa825f090e7`
- Runtime: native Python, Render Free, auto deploy off
- Staging database: Neon branch `br-still-dawn-ax50yu7g`, migration `20261010_0031`

## Verified

- `/personal/health`: HTTP 200.
- `/health-check`: HTTP 200; PostgreSQL connected; Personal Recovery V1 `MANAGEMENT_READY`; selected demo account `48817926`; balance/equity `10093.72`; zero positions and pending orders; `read_only=true`.
- `/ctrader/status`: HTTP 200; authenticated fixed-account observation; `execution_ready=false`; Auto disabled.
- `/database-status`: HTTP 200; PostgreSQL/psycopg2, durable connection, migration `20261010_0031`.
- `/auth/session`: HTTP 200 with `authenticated=false` (route is healthy; owner password was not entered during this automated read-only run).
- `/chart/candles-history?symbol=EURUSD&timeframe=1h&days=1`: HTTP 200; 23 closed native cTrader candles returned. The route uses the fixed-account read-only reader and no legacy checkpoint/account-selection path.
- Focused local suite: **36 passed, 3 skipped, 7 warnings**.

## Remaining blocker

`/live-prices` is intentionally HTTP 200/read-only but reports `UNAVAILABLE`. Render logs record `BROKER_QUOTE_UNAVAILABLE_NONE`: the authenticated spot subscription produced no spot event within the bounded three-second observation window. This is not an authentication failure—the account snapshot and historical trendbar request succeed. It prevents certifying live EURUSD/XAUUSD quotes until cTrader emits a spot event (or a separately approved broker-feed diagnostic is run). No fallback to legacy execution state was introduced.

The 1-minute research window remains explicitly unsupported in the personal reader and fails closed; 5m/15m/1h chart history is supported through the fixed-account trendbar reader.

## Recovery and execution safety

Personal Recovery V1 generates and validates a canonical receipt, uses a process lease, quarantines on reconciliation failure, and keeps entry authorization false. No authorization call was made. The legacy commercial recovery middleware is not active in this personal composition, but production remains on its prior service/image.

## Decision

**CONDITIONALLY READY for staging management/dashboard validation; NOT READY for live-quote certification or any automatic execution.** The remaining user action, if desired, is to open the staging dashboard and complete the owner login manually. Keep Auto Trading off.
