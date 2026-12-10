# V38.1 Lightweight Architecture

Branch: `codex/v38.1-lightweight`
Base: V38 personal edition (`168c6c7`)
Status: isolated partial architecture; no production deployment or data deletion.

## Implemented architecture

V38.1 adds a real personal frontend and moves manual execution controls behind
owner-authenticated personal endpoints:

- `/personal/manual-order`
- `/personal/close-trade`
- `/personal/modify-trade`
- `/personal/paper-auto`
- `/personal/live-auto`

The legacy root execution/toggle paths are not exposed by the personal app.
Manual orders still use the existing cTrader execution, risk, recovery, and
account-fencing functions.

The personal auth store now defines only `flowsignal_users` and
`flowsignal_sessions`. It does not call `metadata.create_all`, so auth requests
cannot recreate removed legacy tables.

## Frontend

The personal runtime serves a small static dashboard containing:

- owner login/logout;
- EURUSD and XAUUSD market cards with closed-candle chart lines;
- strategy identity and source hash;
- account/status and performance data;
- Paper Auto and Live Auto controls;
- owner-gated manual-order JSON entry.

The legacy commercial pages are not loaded by the V38.1 backend.

## Cleanup migration

`source/Backend/personal_edition/cleanup_migration.sql` is deliberately not an
Alembic revision. It requires an explicit PostgreSQL session setting and zero
rows in every candidate table before dropping anything. The isolated restored
database correctly refused preflight because it contains:

- 4 email-verification rows;
- 3 password-reset rows;
- 1 broker-integration test row;
- 20 sample `playing_with_neon` rows.

The following remain retained because recovery or live-integrity code still
references them: `saved_strategies`, `strategy_studio_selection`,
`strategy_studio_live_state`, and all execution/recovery/indicator tables.

## Before/after measurements

| Metric | Legacy import | V38.1 personal | Result |
|---|---:|---:|---|
| OpenAPI HTTP paths (Python 3.11) | 88 | 34 | 61.4% fewer |
| Strategy/research paths | 19 | 1 | only the versioned personal strategy descriptor remains |
| Direct requirements | 16 | 16 | unchanged pending import split |
| Locked packages | 39 | 39 | unchanged pending import split |
| Personal frontend bundle | legacy multi-page | 8,583 bytes | new isolated surface |
| Cold-process peak RSS | ~138.5 MB | ~137.3 MB | small improvement; not a package split |

The measurements are intentionally conservative evidence, not a success claim:
`closed_market_bootstrap` still imports the legacy API and recovery composition.
A true dependency/memory reduction requires extracting cTrader and execution
functions from `api.py` into the personal core, followed by a fresh staging
measurement.

## Safety and next step

Production Neon remains at migration `20261010_0031`; the verified V37.8 dump
and September 9 snapshot are preserved. No production schema, OAuth record,
Render setting, subscription, or LIVE Auto value changed.

Before applying any cleanup, archive candidate rows, run the isolated SQL
preflight, restore the archive into a separate database, and obtain explicit
approval. Strategy Studio/recovery table removal is blocked until the recovery
reader and live-integrity snapshot dependencies are replaced with the personal
strategy contract.

## Native Render preparation

`harness/native/start-personal.sh` is a separate native-Python Render start
command. It changes into `source/Backend`, requires `DATABASE_URL`,
`PERSONAL_OWNER_EMAIL`, and `JWT_SECRET_KEY`, runs the existing recovery
migration check, and starts the personal factory with Uvicorn. It has only been
syntax-checked locally; it has not been deployed or pointed at production.

The route-pruning implementation also handles FastAPI versions that retain
included routers as lazy wrappers. The isolated policy suite passes 4 tests
with this behavior covered explicitly.
