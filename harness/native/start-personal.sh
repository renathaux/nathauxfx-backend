#!/bin/sh
set -eu

# Render native-Python start command for the isolated V38.1 personal build.
# The launcher refuses to start without the production database and owner-only
# authentication settings. LIVE Auto remains disabled by the application and
# must be enabled separately by an explicit owner action.
: "${DATABASE_URL:?DATABASE_URL is required; refusing an ephemeral personal database}"
: "${PERSONAL_OWNER_EMAIL:?PERSONAL_OWNER_EMAIL is required; refusing a multi-user fallback}"
: "${JWT_SECRET_KEY:?JWT_SECRET_KEY is required}"

# Personal account management uses its own durable Neon registry. It never
# reads or writes commercial checkpoint files.
export NATHAUXFX_PERSONAL_RUNTIME=1

cd "$(dirname "$0")/../../source/Backend"
python -B -m startup_recovery.migrate
exec uvicorn personal_edition.bootstrap:create_app --factory \
  --host 0.0.0.0 --port "${PORT:-10000}"
