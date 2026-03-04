#!/bin/sh
echo "Кодогенерация"
sh /app/scripts/generate.sh || exit 1

echo "Миграции Alembic"
alembic upgrade head || exit 1

echo "Запуск приложения"
uvicorn app.main:app --host 0.0.0.0 --port 8080