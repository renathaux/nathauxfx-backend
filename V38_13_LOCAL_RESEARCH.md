# V38.13 local research runner

The five-year certification is intentionally not executed in the Render free
web process.  The staging job `04eec74a-6646-4def-b292-c4896a9189ae` was
stopped after Render reported `oomKilled`; its row and all earlier reports are
preserved.  V38.13 uses the exact V38.12 execution/oracle modules on the Mac.

## One-time setup

1. In the Neon console, copy the **direct** connection string for the staging
   branch `br-still-dawn-ax50yu7g`. Do not commit it or put it in a report.
2. Create a local owner-only broker evidence JSON file. It contains only the
   authenticated account/symbol observations, fresh quote observations and
   commission observations returned by the staging certification control—no
   OAuth tokens or client secrets. Its top-level keys are `broker`, `quotes`,
   and `commission`.
3. From the repository root, install the existing `Backend/requirements.txt`
   into a local virtual environment. No Render or Neon plan change is needed.

## Run and resume the existing job

```bash
export DATABASE_URL='postgresql://<staging-direct-connection-string>'
python3 source/scripts/run_v38_13_local.py \
  --job-id 04eec74a-6646-4def-b292-c4896a9189ae \
  --cache-dir "$HOME/Library/Caches/nathauxfx/v38-archive" \
  --output-dir "$HOME/Documents/nathauxfx-v38-reports" \
  --broker-json "$HOME/Documents/nathauxfx-broker-evidence.json"
```

The runner:

- verifies that the job payload's engine, source and configuration hashes are
  exactly the frozen V38.12 values;
- downloads each admitted EURUSD/XAUUSD M5 and M15 partition in 31-day SQL
  batches and verifies row counts and SHA-256 checksums;
- reuses the cached files on subsequent runs;
- monkey-patches only the archive/evidence adapters, then invokes the exact
  V38.12 certification and oracle code;
- writes JSON and HTML reports locally and completes **that same** Neon job
  row, so a new job cannot be created accidentally;
- stores the cache manifest and report hashes for later owner-authenticated
  display in Strategy Lab.

Render continues to serve authentication, charts, cTrader account switching,
and lightweight inference independently; it does not read the Mac filesystem
or require the runner to be online.

## Safety

The wrapper refuses an unknown job ID, a completed job, or any mismatched
execution identity. It never submits broker orders and does not enable Auto
Trading. The existing Render and Neon staging/production data remain intact.
