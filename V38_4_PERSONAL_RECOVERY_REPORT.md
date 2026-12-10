# V38.4 — Personal Recovery V1 implementation report

Status: **implemented and locally verified; staging candidate prepared; not deployed**.

## Implementation

`source/Backend/personal_edition/recovery_v1.py` adds a separate single-owner recovery lifecycle:

- bounded Neon/database and cTrader observations;
- account/environment/authentication and balance/equity checks;
- duplicate position/order detection;
- durable submission and protection reconciliation;
- canonical `personal-recovery-v1` receipt hashing and atomic persistence;
- stale/changed receipt rejection;
- read-only quarantine on every failure;
- file locking plus a legacy-runtime conflict check;
- explicit owner authorization before `can_execute` becomes true;
- receipt reuse across restart when semantic observations are unchanged.

The personal bootstrap removes the commercial recovery startup hook from the personal composition and installs this path only when `PERSONAL_RECOVERY_V1_ENABLED=true`. The legacy recovery code remains intact in the repository for rollback. Dashboard and account reads remain reachable while recovery is quarantined; execution routes remain owner/CSRF gated and cannot enable either auto mode without personal recovery authorization.

The UI now displays the recovery state and reason. Render's native Python candidate enables the personal recovery hook for staging, while `LIVE_AUTO_TRADE_ENABLED=false` and `PAPER_AUTO_TRADE_ENABLED=false` remain explicit defaults.

## Isolated restored database verification

The preserved V37.8 dump was restored into a temporary local PostgreSQL 18 instance (not Neon production). Observed results:

- migration: `20261010_0031`;
- protocol: `indicator-event-execution-v2`;
- public tables: 46;
- indicator candles: 176,173;
- indicator events: 5,690;
- `ProductionDependencies.verify_database()`: PASS;
- personal recovery against the restored database plus a simulated authenticated, empty broker snapshot: `MANAGEMENT_READY` with a canonical receipt hash.

The temporary database was stopped after verification. The original dump and September 9 snapshot were preserved.

## Tests

The focused personal suite passes **17 tests** (one dependency deprecation warning). It covers:

- successful receipt creation and explicit owner authorization;
- authentication failure and network failure;
- unexpected positions and duplicate orders;
- stop/target protection mismatch;
- stale receipts and deterministic restart reuse;
- interrupted/corrupt receipt files;
- legacy-runtime conflict and concurrent personal-runtime locking;
- expected pending-order reconciliation.

Existing selected recovery suites also pass. A full repository run produced 1,481 passed and 212 skipped, but 48 failures and 588 errors are environment prerequisites unrelated to this change (Linux-only filesystem fixtures, required disposable PostgreSQL DSN, and other isolated infrastructure fixtures). The focused suites are the valid local certification signal on this macOS workstation.

## Safety decision

The old historical cutover manifest is not bypassed. Personal V1 uses a distinct receipt and quarantine state. A failure cannot create an order, promote a stale snapshot, or enable automatic trading. The implementation is ready for a staging deployment only after the candidate is connected to a cTrader demo account and a restored Neon branch.

No production deployment, Neon mutation, table deletion, subscription change, credential exposure, or broker order was performed.
