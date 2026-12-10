# NathauxFX V38.2 deployment-readiness plan

Status: **prepared locally, not deployed**.

Branch: `codex/v38.1-lightweight`  
Parent implementation: `0f80333` (V38.1)  
V38.2 readiness commit: `2dc7bc3`

## Candidate deployment

The candidate uses Render's native Python runtime, the existing `source/Backend/requirements.txt`, and `harness/native/start-personal.sh`. It binds Uvicorn to `0.0.0.0:$PORT` and exposes `/personal/health` as the health check. `render.yaml` is intentionally configured with automatic deploys off and with `LIVE_AUTO_TRADE_ENABLED=false`.

The blueprint validates against Render's published JSON schema with zero errors. Render CLI was not installed locally, so no Render deployment, service update, environment-variable update, or remote health check was performed.

Required secret values remain dashboard-managed (`DATABASE_URL`, owner email, JWT secret, cTrader client credentials and redirect URI); no secret is committed to the repository.

## Functional verification boundary

The local suite verifies owner-only routing, CSRF protection, single-strategy access, replay input gates, static assets, and safe deployment defaults using an isolated FastAPI/SQLite fixture. It does not claim that live cTrader, Neon, Render, or broker execution is healthy: those require a staging service with the actual environment variables and a selected Render workspace.

## Recovery blocker

Production Neon remains at migration `20261010_0031`, and `LIVE_AUTO_TRADE_ENABLED=false`. The recorded owner recovery attempt is still `RECOVERY_BLOCKED` with conflict `RECOVERY_CHECKPOINT_READ_FAILED` and no accepted manifest hash. The database contains checkpoint-head metadata, but this checkout has no operator-provisioned `.cutover/<digest>.json`, transported checkpoint files, or `.recovery-generations` evidence. The fail-closed recovery reader must not be bypassed or repaired by inventing a manifest.

The legitimate next step is to restore the independently verified cutover/recovery bundle and its exact SHA-256 through the operator-controlled staging environment, set `FLOWSIGNAL_ADOPTION_MANIFEST` and `FLOWSIGNAL_ADOPTION_MANIFEST_SHA256`, run the startup coordinator, and verify broker/account fencing before any production approval. Alternatively, the owner must explicitly approve a new broker-backed recovery procedure that creates fresh evidence. Neither path was performed here.

## Render-specific blocker

The free Render runtime has an ephemeral filesystem. The candidate currently points state and cache roots at `/tmp`; that is acceptable for a smoke-test instance but not sufficient for durable recovery across a restart. A persistent recovery package or a reviewed Neon-backed state change is required before treating a free-plan deployment as operationally safe. The Render workspace was discovered but not selected because the Render connector requires explicit workspace confirmation before service inspection.

## Approval sequence

1. Confirm the Render workspace `tea-d7k6c4a8qa3s739b7j70` for read-only service inspection.
2. Provide/restore the verified cutover package and exact manifest SHA in staging, or approve the broker-backed recovery operation.
3. Run native Render staging checks against Neon Free: health, owner login, chart/history reads, account snapshot, paper controls, replay/backtest, and emergency-stop paths.
4. Review the staging report and rollback plan.
5. Give separate explicit approval for a production deployment. LIVE Auto remains off unless separately authorized.

No production database mutation, table deletion, subscription change, deployment, or broker order was performed for V38.2.
