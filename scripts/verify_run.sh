#!/usr/bin/env bash
# Verification run against an already-running cluster (see pg_fresh.sh).
set -u
cd /workspace/pharmacy-network-v2
export DATABASE_URL="postgresql+psycopg2://pharma@127.0.0.1:5436/pharmacy"
export CORS_ORIGINS="http://127.0.0.1:3000,http://localhost:3000"

cd backend
echo "--- seed ---"
python3 -m app.seed 2>&1 | tail -3
nohup python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000 > /tmp/api.log 2>&1 &
API_PID=$!
cd ../frontend
nohup npx next start -p 3000 > /tmp/next.log 2>&1 &
NEXT_PID=$!

for i in $(seq 1 25); do
  [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/health)" = "200" ] && break
  sleep 1
done
for i in $(seq 1 25); do
  [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:3000/login)" = "200" ] && break
  sleep 1
done
echo "api: $(curl -s http://127.0.0.1:8000/api/health)"
echo "next: $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:3000/login)"

echo "--- routes ---"
for p in / /login /dashboard /scan /prescriptions /prescriptions/new /prescriptions/RX-2026-0007 /patients /patients/PT-100003 /drugs /drugs/1 /inventory /warehouse /admin; do
  printf "%s %s\n" "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:3000$p)" "$p"
done

echo "--- qr ---"
curl -s -o /tmp/qr3.png http://127.0.0.1:8000/api/prescriptions/RX-2026-0007/qr.png
python3 -c "import cv2; d=cv2.QRCodeDetector(); print('decoded:', d.detectAndDecode(cv2.imread('/tmp/qr3.png'))[0])"

echo "--- screenshots ---"
node /tmp/shot/final_shots.js || true

echo "--- POST checks ---"
python3 /workspace/pharmacy-network-v2/scripts/post_checks.py 2>&1 | tail -20

echo "--- concurrency ---"
python3 /workspace/pharmacy-network-v2/scripts/concurrency_test_pg.py 2>&1 | tail -5

kill $API_PID $NEXT_PID 2>/dev/null
