#!/bin/sh
set -e

python manage.py migrate --noinput
python manage.py collectstatic --noinput

# DigitalOcean App Platform PORT ortam değişkenini destekle
PORT="${PORT:-8000}"

exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT}" \
    --workers 3 \
    --timeout 60 \
    --access-logfile - \
    --error-logfile -
