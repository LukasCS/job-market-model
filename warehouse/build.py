"""Builds the warehouse of row 17 (LatAm Tech Job Report) with that project's own pipeline.

    python warehouse/build.py

1. Clones https://github.com/LukasCS/latam-job-report at the commit in warehouse/ROW17_COMMIT into
   .cache/latam-job-report (or reuses it), and checks that the checkout is at that commit.
2. Runs its pipeline on its committed snapshot of real Get on Board postings (2026-12-11):
   `python -m jobreport --data data backfill --start 2026-09-14 --end 2026-12-10 --source getonbrd ...`
   This writes data/warehouse.duckdb.
3. Exports the tables the Malloy model reads to site/data/*.arrow (Arrow IPC stream files), for the page
   that runs the model in the browser on DuckDB-WASM, and writes site/data/manifest.json with each table's
   row count. Arrow is used because DuckDB-WASM reads it with no extension; its Parquet reader is an
   extension that it would download from extensions.duckdb.org.

Needs git and the Python packages in requirements.txt (duckdb, pyarrow). Nothing here needs an account
or a key.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys

import duckdb
import pyarrow as pa
import pyarrow.ipc as ipc

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "latam-job-report"
DATA = ROOT / "data"
OUT = ROOT / "site" / "data"
REPO = "https://github.com/LukasCS/latam-job-report.git"
COMMIT = (ROOT / "warehouse" / "ROW17_COMMIT").read_text(encoding="utf-8").strip()
SNAPSHOT = "snapshots/getonbrd-2026-12-11.jsonl"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")

# Tables the model reads, and the Arrow file each one is exported to.
TABLES = {
    "core.postings": "postings.arrow",
    "core.posting_skills": "posting_skills.arrow",
    "core.rejected": "rejected.arrow",
    "core.reposts": "reposts.arrow",
    "seeds.countries": "countries.arrow",
}


def git(*args, cwd=None):
    exe = shutil.which("git")
    if not exe:
        sys.exit("git was not found on PATH")
    return subprocess.run([exe, *args], cwd=cwd, check=True, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=ENV).stdout.strip()


def checkout():
    if not (CACHE / ".git").exists():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        git("clone", "--quiet", REPO, str(CACHE))
    head = git("rev-parse", "HEAD", cwd=CACHE)
    if not head.startswith(COMMIT):
        git("fetch", "--quiet", "origin", cwd=CACHE)
        git("checkout", "--quiet", COMMIT, cwd=CACHE)
        head = git("rev-parse", "HEAD", cwd=CACHE)
    if not head.startswith(COMMIT):
        sys.exit(f"row 17 checkout is at {head}, expected {COMMIT}")
    return head


def run_pipeline():
    if DATA.exists():
        shutil.rmtree(DATA)
    cmd = [sys.executable, "-m", "jobreport", "--data", str(DATA), "backfill",
           "--start", "2026-09-14", "--end", "2026-12-10", "--source", "getonbrd", "--input", SNAPSHOT]
    p = subprocess.run(cmd, cwd=CACHE, capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)
    if p.returncode != 0:
        sys.exit(f"row 17 pipeline failed with exit code {p.returncode}\n{p.stdout}\n{p.stderr}")
    return p.stdout.strip()


def export():
    if OUT.exists():
        for old in OUT.glob("*.parquet"):
            old.unlink()
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DATA / "warehouse.duckdb"), read_only=True)
    # DuckDB labels timestamp columns with the computer's own time zone. Fixed to UTC so the files are the
    # same on every computer (a laptop in Chile wrote published_at as America/Santiago, 2026-12-19).
    con.execute("SET TimeZone = 'Etc/UTC'")  # the name the committed files carry
    counts = {}
    for table, name in TABLES.items():
        # Rows are written in a fixed order, so the files are the same on every run.
        cols = [r[0] for r in con.execute(
            "select column_name from information_schema.columns where table_schema = ? and table_name = ? "
            "order by ordinal_position", table.split(".")).fetchall()]
        order = ", ".join(cols[:3])
        arrow = con.sql(f"SELECT * FROM {table} ORDER BY {order}").to_arrow_table()
        with ipc.new_stream(str(OUT / name), arrow.schema) as writer:
            writer.write_table(arrow)
        counts[table] = con.execute(f"SELECT count(*) FROM {table}").fetchall()[0][0]
    con.close()
    manifest = {"source": REPO.removesuffix(".git"), "commit": COMMIT, "snapshot": SNAPSHOT,
                "duckdb": duckdb.__version__, "tables": {t: {"file": TABLES[t], "rows": n} for t, n in counts.items()}}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return counts


def main():
    head = checkout()
    print(f"row 17 at {head[:12]}")
    print(run_pipeline())
    counts = export()
    for table, n in counts.items():
        print(f"{table}: {n} rows -> site/data/{TABLES[table]}")
    print(f"warehouse: {(DATA / 'warehouse.duckdb').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
