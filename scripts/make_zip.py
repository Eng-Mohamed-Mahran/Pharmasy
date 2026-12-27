import os
import zipfile

BASE = "/workspace/pharmacy-network-v2"
OUT = "/downloads/pharmacy-network-v2.zip"
EXCLUDE_DIRS = {"node_modules", ".next", "__pycache__", ".git", "cache", "pgdata", "pgdata2", "pgdata3", "pgdata4", ".mamba", "venv", ".venv"}
EXCLUDE_EXT = {".pyc", ".db", ".sqlite", ".log"}

count = 0
size = 0
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for root, dirs, files in os.walk(BASE):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for name in files:
            if os.path.splitext(name)[1].lower() in EXCLUDE_EXT:
                continue
            full = os.path.join(root, name)
            arc = os.path.relpath(full, BASE)
            try:
                zf.write(full, arc)
                count += 1
                size += os.path.getsize(full)
            except OSError:
                pass

print("files:", count, "uncompressed MB: %.1f" % (size / 1e6), "zip MB: %.1f" % (os.path.getsize(OUT) / 1e6))
with zipfile.ZipFile(OUT) as zf:
    names = zf.namelist()
    for key in ["README.md", "COVERAGE.md", "DEPLOY.md", "render.yaml", "railway.json", "Procfile",
                ".env.example", "backend/app/main.py", "backend/app/seed.py", "backend/requirements.txt",
                "frontend/package.json", "frontend/app/dashboard/page.tsx", "data/egyptian-drugs.csv",
                "data/stock_catalog.json", "data/interactions.json", "scripts/pg_fresh.sh",
                "scripts/concurrency_test_pg.py", "scripts/post_checks.py", "scripts/api_check.py"]:
        print(("OK  " if key in names else "MISS"), key)
    print("total entries:", len(names))
