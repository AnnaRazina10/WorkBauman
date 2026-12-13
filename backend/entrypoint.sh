#!/bin/sh
# Порядок запуска контейнера backend: миграции БД -> первый врач и демонстрационные данные -> веб-сервер
set -e
alembic upgrade head
python -m app.bootstrap
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers
