#!/usr/bin/env bash
# Start a local PostgreSQL 15 + PostGIS 3 cluster (no root needed) for the demo.
# In deployment (Render/Railway) this is replaced by the managed Postgres add-on.
set -e
export PATH=/workspace/pgenv/bin:$PATH
export LD_LIBRARY_PATH=/workspace/pgenv/lib
export PGDATA=${PGDATA:-/tmp/pgdata}
PORT=${PGPORT:-5433}

if [ ! -f "$PGDATA/PG_VERSION" ]; then
  rm -rf "$PGDATA"
  initdb -D "$PGDATA" -U pharma --auth=trust -E UTF8 --locale=C.UTF-8 >/tmp/initdb.log 2>&1
fi

if ! pg_ctl -D "$PGDATA" status >/dev/null 2>&1; then
  rm -f "$PGDATA/postmaster.pid"
  pg_ctl -D "$PGDATA" -o "-p $PORT -k /tmp" -l /tmp/pg.log start >/dev/null 2>&1 || true
  for i in 1 2 3 4 5 6 7 8 9 10; do
    pg_isready -h /tmp -p "$PORT" >/dev/null 2>&1 && break
    sleep 1
  done
fi

psql -h /tmp -p "$PORT" -U pharma -d postgres -tAc "SELECT 1" >/dev/null 2>&1 || \
  psql -h /tmp -p "$PORT" -U pharma -d postgres -c "SELECT 1" >/dev/null

psql -h /tmp -p "$PORT" -U pharma -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='pharmacy'" | grep -q 1 || \
  psql -h /tmp -p "$PORT" -U pharma -d postgres -c "CREATE DATABASE pharmacy" >/dev/null

psql -h /tmp -p "$PORT" -U pharma -d pharmacy -c "CREATE EXTENSION IF NOT EXISTS postgis" >/dev/null
echo "postgres up on port $PORT"
psql -h /tmp -p "$PORT" -U pharma -d pharmacy -tAc "select postgis_version()"
psql -h /tmp -p "$PORT" -U pharma -d pharmacy -tAc "select round(ST_Distance(ST_SetSRID(ST_MakePoint(31.0004,30.7865),4326)::geography, ST_SetSRID(ST_MakePoint(31.3785,31.0409),4326)::geography)::numeric/1000,1)"
