# V38.3 — simplified personal-runtime recovery assessment

Status: **read-only investigation complete; no deployment or database mutation**.

## What is running on Render

Workspace `tea-d7k6c4a8qa3s739b7j70` contains several historical services. The active service is:

- service: `nathauxfx-backend`
- service ID: `srv-d7lbh1jbc2fs73bcppg0`
- plan/region: Free / Oregon
- runtime: GHCR image, not native Python
- image reference: `ghcr.io/renathaux/nathauxfx-backend@sha256:4586028f8a434c5caab99d6f656cf9c6da34827fa6f3c6f8dc26931485c08c47`
- service URL: `https://flowsignal-backend-3.onrender.com`
- automatic deploy: enabled on service updates
- configured health path: empty

The live `/health-check` response identified build `70de4d87c0591d5e479f50dfcec5f5ff3f028c11`, build identity `248d30930de6bdda9e5e758fe5cfa1d99c42a1a283858b8c23d6c7215ede5ec6`, and source-manifest hash `14f3a04382caa1be1785eaf9193f72a29bfef236cf8d075d8c94a88b249852ee`. It reported `research-only`, `trading_recovery_started=false`, `order_execution_available=false`, `persisted_trading_preferences_restored=false`, and `live_quotes_available=false`.

`/personal/health` returned HTTP 423 `RESEARCH_ONLY_EXECUTION_DISABLED`; it is not the V38.2 personal endpoint. The older `Flowsignal-backend`, `Flowsignal-backend-1`, and `Flowsignal-backend-2` services are suspended or have failed historical builds. No Render setting was changed.

The active service exposes environment-variable names for cTrader credentials, Neon, `FLOWSIGNAL_ADOPTION_MANIFEST`, `FLOWSIGNAL_ADOPTION_MANIFEST_SHA256`, and stream-recovery flags. Values were never requested or exposed.

## Can the old cutover requirement be replaced?

**Yes, conditionally.** It can be replaced for a new personal-runtime mode only by adding a separately versioned, additive `personal-recovery-v1` receipt generated from fresh database and cTrader observations. It cannot be replaced by clearing `RECOVERY_BLOCKED`, inventing a manifest, accepting the newest checkpoint, or deleting the old adoption checks.

The old commercial path must remain intact for rollback. The personal path would use a distinct recovery mode and a fresh canonical snapshot, so old legacy-cutover evidence is not silently reinterpreted.

## Proposed personal recovery contract

1. Read the selected owner/account from Neon and verify migration `20261010_0031`, execution protocol, reservation guard, and account scope.
2. Authenticate to cTrader for the pinned demo/live account and read balance, equity, positions, pending orders, deals, instrument metadata, and a bounded history watermark. Repeat broker and database reads until both snapshots are stable.
3. Compare broker positions/orders/submissions against the database lifecycle and accepted-execution records. Any missing broker position, extra broker position, duplicate submission, protection mismatch, account mismatch, or unstable read leaves the runtime `READ_ONLY_QUARANTINED`.
4. Construct a canonical personal-recovery snapshot from the observed account scope, broker snapshot hash, database snapshot hash, strategy ID/configuration hash, execution-history watermark, and recovery generation. Generate its hash from the canonical bytes and store an additive receipt; do not reuse a legacy cutover hash.
5. Rebuild only essential state: broker exposure/protection, execution watermarks, active single-strategy identity, and safe paper state. Missing or ambiguous signal/news state is quarantined or reset to empty; it never becomes an entry permission.
6. Persist the new receipt and checkpoint heads only after all pre-write validation succeeds. The writer remains fenced to the new epoch, boot ID, account scope, strategy identity, and snapshot hash.
7. Start position management in read-only mode. `NEW_ENTRIES_READY` remains false until an explicit owner authorization and all risk/execution gates pass. LIVE Auto stays false by default.

This design preserves the existing submission-reservation and broker-reconciliation safeguards while removing dependency on unavailable historical filesystem files for the personal path. It does not weaken the old path; both modes are separately identifiable and auditable.

## Required isolated migration and verification

The migration should be additive and tested against the verified V37.8 dump first. It should add only a personal-recovery receipt/mode and canonical snapshot tables (or an equivalent namespaced record), with no destructive DDL. The rollback is to stop selecting `personal-recovery-v1` and leave the old tables untouched.

Before any staging deployment, verify fixtures for:

- matching DB/broker state becomes read-only-management-ready;
- missing or extra broker position quarantines without an order;
- duplicate submission and stale protection are rejected;
- unstable repeated reads quarantine;
- account/environment mismatch is rejected;
- deterministic snapshot hashes reproduce across restart;
- restart cannot create a duplicate order;
- owner authorization is required before entry mode;
- LIVE Auto remains off under every failure path.

Staging then needs a cTrader demo account, a Neon branch restored from the verified backup, and the exact native Render candidate. No live account or production database should be used for first validation.

## Decision

The historical cutover manifest is not safely replaceable by a shortcut. It is safely replaceable only through the additive personal-recovery receipt described above, with independent broker/database reconciliation and a read-only quarantine on failure. That migration has **not** been implemented or verified yet, so the current Render service remains research-only and the V38.2 candidate remains undeployed.
