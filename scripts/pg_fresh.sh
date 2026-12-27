#!/usr/bin/env bash
# Start a brand-new PostgreSQL 15 + PostGIS cluster on a free port with a fresh data dir.
# Usage: bash scripts/pg_fresh.sh [port] [datadir]
set -u
export PATH=/workspace/pgenv/bin:$PATH
export LD_LIBRARY_PATH=/workspace/pgenv/lib
PORT=${1:-5434}
PGDATA=${2:-/tmp/pgdata3}

# 1) kill any stale postmaster (previous runs, crashed clusters)
for pidfile in /tmp/pgdata*/postmaster.pid; do
  [ -f "$pidfile" ] || continue
  pid=$(head -1 "$pidfile" 2>/dev/null)
  if [ -n "${pid:-}" ] && kill -0 "$pid" 2>/dev/null; then
    echo "killing stale postmaster $pid ($pidfile)"
    kill -9 "$pid" 2>/dev/null
  fi
  rm -f "$pidfile"
done
pkill -9 -f "pgenv/bin/postgres" 2>/dev/null
pkill -9 -f "postgres -D /tmp/pgdata" 2>/dev/null
sleep 1
rm -f /tmp/.s.PGSQL."$PORT" /tmp/.s.PGSQL."$PORT".lock

# 2) fresh cluster
rm -rf "$PGDATA"
initdb -D "$PGDATA" -U pharma --auth=trust -E UTF8 --locale=C.UTF-8 >/tmp/initdb-fresh.log 2>&1 || { echo "initdb failed"; tail -5 /tmp/initdb-fresh.log; exit 1; }
pg_ctl -D "$PGDATA" -o "-p $PORT -k /tmp -h 127.0.0.1" -l /tmp/pg-fresh.log start >/dev/null 2>&1
for i in $(seq 1 20); do
  pg_isready -h 127.0.0.1 -p "$PORT" >/dev/null 2>&1 && break
  sleep 1
done
if ! pg_isready -h 127.0.0.1 -p "$PORT" >/dev/null 2>&1; then
  echo "postgres did not start"; tail -10 /tmp/pg-fresh.log; exit 1
fi

psql -h 127.0.0.1 -p "$PORT" -U pharma -d postgres -c "CREATE DATABASE pharmacy" >/dev/null
psql -h 127.0.0.1 -p "$PORT" -U pharma -d pharmacy -c "CREATE EXTENSION IF NOT EXISTS postgis" >/dev/null
echo "postgres up on port $PORT (data: $PGDATA)"
psql -h 127.0.0.1 -p "$PORT" -U pharma -d pharmacy -tAc "select postgis_version()"
