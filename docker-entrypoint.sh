#!/bin/sh
set -e

# Apply pending database migrations before starting the server.
alembic upgrade head

# Optionally load demo users and products (SEED_DEMO_DATA=true).
case "$(echo "${SEED_DEMO_DATA:-false}" | tr '[:upper:]' '[:lower:]')" in
  true|1|yes) python -m app.scripts.seed ;;
esac

# No command given: start the API on $PORT (set by hosts such as Render), default 8000.
if [ "$#" -eq 0 ]; then
  set -- uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips "*"
fi

exec "$@"
