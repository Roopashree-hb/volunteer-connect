#!/usr/bin/env bash
set -euo pipefail
: "${SECRET_KEY:?Set a unique SECRET_KEY environment variable in Render.}"
python -m flask --app app db upgrade
python -c 'from app import app; from seed import seed_reference_data; ctx = app.app_context(); ctx.push(); seed_reference_data(); ctx.pop()'
exec gunicorn --bind "0.0.0.0:${PORT:-10000}" --workers 1 --threads 2 --timeout 120 app:app
