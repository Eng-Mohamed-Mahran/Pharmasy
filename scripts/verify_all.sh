#!/usr/bin/env bash
# One-shot verification run: fresh PG cluster -> seed -> API -> Next -> screenshots -> POST checks.
# Everything in one process tree because the sandbox reaps background jobs when a command returns.
set -u
cd /workspace/pharmacy-network-v2

PORT_DB=5436
export DATABASE_URL="postgresql+psycopg2://pharma@127.0.0.1:$PORT_DB/pharmacy"
export CORS_ORIGINS="http://127.0.0.1:3000,http://localhost:3000"

bash scripts/pg_fresh.sh "$PORT_DB" /tmp/pgdata4 2>&1 | tail -2

cd backend
echo "--- seed ---"
python3 -m app.seed 2>&1 | tail -4
nohup python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000 > /tmp/api.log 2>&1 &
API_PID=$!
cd ../frontend
nohup npx next start -p 3000 > /tmp/next.log 2>&1 &
NEXT_PID=$!

for i in $(seq 1 30); do
  code=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/health || true)
  [ "$code" = "200" ] && break
  sleep 1
done
for i in $(seq 1 30); do
  code=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:3000/login || true)
  [ "$code" = "200" ] && break
  sleep 1
done
echo "api: $(curl -s http://127.0.0.1:8000/api/health)"
if [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/health)" != "200" ]; then
  echo "--- api.log ---"; tail -25 /tmp/api.log
fi
echo "next: $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:3000/login)"

node /tmp/shot/final_shots.js || true
echo "--- POST checks on PostgreSQL ---"
python3 /workspace/pharmacy-network-v2/scripts/post_checks.py
echo "--- API suite ---"
python3 /workspace/pharmacy-network-v2/scripts/api_check.py 2>&1 | tail -6

kill $API_PID $NEXT_PID 2>/dev/null
