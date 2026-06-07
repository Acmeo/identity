#!/bin/sh
# Run migrations, seed the integration fixtures, then start the command
# (uvicorn by default). Seeding is idempotent.
set -e

alembic upgrade head
python -m identity.seed

exec "$@"
