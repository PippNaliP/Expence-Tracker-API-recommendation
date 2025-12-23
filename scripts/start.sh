#!/bin/bash
set -e

echo "Starting Expense Tracker API..."

echo "Waiting for database to be ready..."
sleep 5

echo "Running database migrations..."
uv run alembic upgrade head

echo "Starting FastAPI server..."
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000

