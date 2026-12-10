#!/bin/sh
set -eu

: "${DATABASE_URL:?DATABASE_URL is required; refusing an ephemeral personal database}"
: "${PERSONAL_OWNER_EMAIL:?PERSONAL_OWNER_EMAIL is required; refusing a multi-user fallback}"
: "${JWT_SECRET_KEY:?JWT_SECRET_KEY is required}"

python -B -m startup_recovery.migrate
exec uvicorn personal_edition.bootstrap:create_app --factory \
  --host 0.0.0.0 --port "${PORT:-10000}"

