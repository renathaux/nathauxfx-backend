# V38 NathauxFX Personal Edition

Branch: `codex/v38-personal-edition`  
Base: `648d3463b62f03ab9d2212c902c2181f3fda0758`  
Status: isolated implementation and verification only; production is unchanged.

## Runtime boundary

The personal runtime is assembled by `personal_edition.bootstrap:create_app`.
It reuses the verified cTrader, closed-candle, indicator-event, risk,
execution, recovery, trade-ledger, and replay services, then exposes a curated
single-owner route surface. The legacy application remains available as the
rollback source and is not imported as the public route surface of the
personal app.

The personal surface has one owner login, owner-only password rotation, two
symbols (EURUSD and XAUUSD), one versioned strategy contract, strategy
parameter updates, charts/market data, manual and automatic trading controls,
performance, and closed-candle replay. Signup, email verification, customer
approval, access requests, Strategy Studio CRUD, strategy cloning/deletion,
multi-user administration, and research strategy lists are not exposed.

`PERSONAL_OWNER_EMAIL` is mandatory. The owner role defaults to `admin` and can
be explicitly set with `PERSONAL_OWNER_ROLE=owner` when the recovered account
uses that role. Missing or invalid owner configuration fails closed.

## Strategy identity

The first release reuses the verified V3B execution profile rather than
silently changing trading logic:

- ID: `nathauxfx-personal-v1`
- Version: `V38-V3B`
- Source hash: `36f781995e1d3bf128d76e3dfd23b186c386867c9379baff930610dd23a4d741`
- Risk: 1% balance, one position, 1% combined-risk cap
- Symbols: EURUSD and XAUUSD

The personal API cannot create, clone, activate, or delete strategies. Only the
existing active profile's validated parameter fields can be updated.

## Database policy

Production has 46 public tables and approximately 96.2 MiB. No production row,
table, branch, snapshot, OAuth record, recovery record, or setting was changed.

The verified V37.8 dump remains the recovery baseline. Tables containing broker
credentials, execution submissions, risk audits, recovery ownership/checkpoints,
indicator candles/events, and trade state are explicitly retained. Strategy
Studio, registration/verification, retired Deriv, test-only, and sample tables
are review candidates only. Any deletion requires a separate export,
dependency check, isolated restore, and explicit approval.

## Resource comparison

| Metric | Legacy source surface | V38 personal surface | Change |
|---|---:|---:|---:|
| Unique HTTP paths | 94 | 44 | 53.2% fewer |
| Strategy Studio/research paths | 24 | 0 | removed from runtime surface |
| Public signup path | present | absent | removed |
| Database tables | 46 | 46 retained pending approval | no destructive change |
| Logical database size | ~96.2 MiB | ~96.2 MiB | unchanged |
| Indicator candles | 176,173 | retained | unchanged |
| Indicator events | 5,690 | retained | unchanged |
| Live Auto | available behind existing gates | same gates | remains OFF |

The route reduction is measured. A local cold-process measurement reported
approximately 173.6 MB peak RSS for the legacy import and 175.5 MB for the
personal composition. This is not a memory improvement yet because the first
composition still imports the legacy engine internally. CPU, memory, Neon
compute, and Render usage must be measured again after the package split in a
staging deployment; no staging runtime or deployment was authorized in this
phase.

## Safe next phase

1. Create an isolated Neon branch or use a disposable restored PostgreSQL copy.
2. Run owner login, cTrader account selection, candle/chart, manual order
   guards, replay, risk update, and recovery-fencing integration tests.
3. Measure process RSS/CPU, request counts, query counts, Neon CU usage, and
   Render response latency against the legacy runtime.
4. Export and reconcile any candidate Strategy Studio/registration tables.
5. Only after review, prepare a destructive migration and deployment candidate.

No production deployment, environment change, database deletion, subscription
change, or live trading action is part of this branch.

