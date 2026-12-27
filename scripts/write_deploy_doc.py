import os

BASE = "/workspace/pharmacy-network-v2"

DEPLOY = """# Deploy brief — منظومة ربط الصيدليات

Two services + one managed database. Render is the shorter path because its managed Postgres
already ships the PostGIS extension; Railway works too but needs the `postgis/postgis` image.

Nothing here needs a build step beyond the commands below. Do not commit `.env` files.

---

## A. Render (recommended)

### 1. Create the database first
Dashboard → **New → Postgres**
- Name: `pharmacy-db`
- Database: `pharmacy`
- Region: Frankfurt (closest to Egypt) or the one you use for the other services
- Plan: Free (or Starter)
- PostgreSQL version: 15

After it is created, open it and copy **Internal Database URL** (starts with `postgres://`).
The PostGIS extension is created by the seed script (`CREATE EXTENSION IF NOT EXISTS postgis`); no extra step.

### 2. Create the API service
Dashboard → **New → Web Service** → connect the repo (or use *Public Git repository* with the zip pushed to GitHub).
- Name: `pharmacy-api`
- Root Directory: `backend`
- Runtime: Python 3
- Build Command: `pip install -r requirements.txt`
- Start Command: `python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health Check Path: `/api/health`
- Plan: Free

Environment variables (exact names):

| Name | Value |
|---|---|
| `DATABASE_URL` | the Internal Database URL from step 1, with the prefix changed from `postgres://` to `postgresql+psycopg2://` (SQLAlchemy needs the driver name) |
| `JWT_SECRET` | a long random string — Render can generate one, or run `openssl rand -hex 32` |
| `CORS_ORIGINS` | the frontend URL from step 3, e.g. `https://pharmacy-web.onrender.com` (set it in step 4 if you do not know it yet) |
| `JWT_TTL_HOURS` | `12` (optional, defaults to 12) |

Deploy. When it is live, open `https://<api>.onrender.com/api/health` — it must return
`{"status":"ok","postgres":"PostgreSQL 15...","postgis":"3.4 ..."}`. If `postgis` is missing, the
database user cannot create extensions; use the Render Postgres owner role (the default).

### 3. Create the web service
Dashboard → **New → Web Service** → same repo.
- Name: `pharmacy-web`
- Root Directory: `frontend`
- Runtime: Node
- Build Command: `npm install && npm run build`
- Start Command: `npm start`
- Plan: Free

Environment variables:

| Name | Value |
|---|---|
| `NEXT_PUBLIC_API_BASE` | `https://<api-service>.onrender.com` (no trailing slash) |

`NEXT_PUBLIC_*` is baked in at build time — if you change it, redeploy (Clear build cache + deploy).

### 4. Close the loop
Go back to `pharmacy-api` → Environment → set `CORS_ORIGINS` to the web URL from step 3 → save (it redeploys).
Then open the web URL and log in with `tanta.nour / pharm123`.

### 5. Smoke test after every deploy
1. `https://<api>/api/health` → status ok, postgis present.
2. Web login as `tanta.nour / pharm123` → dashboard shows KPI cards.
3. Open `RX-2026-0007` → warnings appear, and for the out-of-stock item the nearest pharmacies show with km values.
4. Log in as `cairo.misr / pharm123` → the same prescription shows the missing-drug banner.
5. Log in as `admin / admin123` → `/admin` numbers are non-zero.

---

## B. Railway (alternative)

1. **New Project → Deploy from GitHub repo**.
2. Add a database: **New → Database → PostgreSQL**. Railway's default image does **not** include PostGIS.
   If `CREATE EXTENSION postgis` fails, deploy the `postgis/postgis:15-3.4` image as a service instead and
   point `DATABASE_URL` at it.
3. API service: root directory `backend`,
   start command `python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT`,
   variables `DATABASE_URL` (Railway's `${{Postgres.DATABASE_URL}}`, prefix changed to `postgresql+psycopg2://`),
   `JWT_SECRET`, `CORS_ORIGINS`.
4. Web service: root directory `frontend`, build `npm install && npm run build`, start `npm start`,
   variable `NEXT_PUBLIC_API_BASE=https://<api-domain>`.
5. `railway.json` in the repo already sets the build/start commands and the health check path.

---

## C. What the person clicking through must know

- **The start command re-seeds the database on every deploy.** `python -m app.seed` drops the `public`
  schema and rebuilds it with the demo data (15 pharmacies, 12 patients, 14 prescriptions, 25,070 medicines).
  That is intended for a demo; it means anything entered in the app is lost on redeploy.
  For a persistent deployment, remove `python -m app.seed &&` from the start command after the first deploy.
- **Free plan cold starts.** Render free web services sleep after inactivity; the first request takes ~30s.
  Open the site once before the defence.
- **Two services must be created in the order above** because the API needs the database URL, and the web
  service needs the API URL. CORS can only be set after the web service exists — that is step 4, not a mistake.
- **No secrets in the repo.** `JWT_SECRET` is generated in the dashboard. The demo passwords in the README are
  for the demo accounts only; change them if the link is shared publicly.
- **Custom domain** (optional): Render → Settings → Custom Domain on the web service, then add the same host
  to `CORS_ORIGINS` on the API.

---

## D. Files that make this work

| File | Purpose |
|---|---|
| `render.yaml` | Blueprint: API + web + Postgres, if he prefers *New → Blueprint* instead of clicking |
| `railway.json` | Railway build/start commands + health check |
| `Procfile` | Generic process file for Heroku-style hosts |
| `backend/Dockerfile` | Container build for the API |
| `.env.example` | Every environment variable with a sample value |
"""

GITIGNORE = """node_modules/
.next/
__pycache__/
*.pyc
.env
.env.local
data/cache/
*.db
*.sqlite
.DS_Store
"""

for path, content in {"DEPLOY.md": DEPLOY, ".gitignore": GITIGNORE}.items():
    with open(os.path.join(BASE, path), "w", encoding="utf-8") as fh:
        fh.write(content)
    print("wrote", path)
