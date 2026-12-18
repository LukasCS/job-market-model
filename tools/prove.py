"""Re-measures every number in README.md and prints it with the command that produced it.

    python tools/prove.py

Run tools/see_it_run.py first (it builds data/warehouse.duckdb and site/). Timings are the median of
three runs on this computer, so they differ from computer to computer; the counts do not.
"""
import json
import os
import pathlib
import re
import shutil
import statistics
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", NO_COLOR="1")


def sh(*cmd):
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)
    if p.returncode != 0:
        sys.exit(f"{' '.join(cmd)} exited {p.returncode}\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}")
    return p.stdout + p.stderr


def node():
    path = shutil.which("node")
    if not path:
        sys.exit("node was not found on PATH")
    return path


def read(name):
    return json.loads((ROOT / "out" / name).read_text(encoding="utf-8"))


def main():
    import duckdb
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    count = lambda t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]  # noqa: E731
    rows = [("raw postings in row 17's snapshot", count("raw.postings"), "SELECT count(*) FROM raw.postings"),
            ("postings after the pipeline", count("core.postings"), "SELECT count(*) FROM core.postings"),
            ("posting-skill links", count("core.posting_skills"), "SELECT count(*) FROM core.posting_skills"),
            ("postings that state a salary", con.execute(
                "SELECT count(*) FROM core.postings WHERE salary_mid_usd IS NOT NULL").fetchone()[0],
             "SELECT count(*) FROM core.postings WHERE salary_mid_usd IS NOT NULL")]
    con.close()

    out = sh(sys.executable, "-m", "unittest", "tests.test_measures")
    values = int(re.search(r"(\d+) values compared", out).group(1))
    rows.append(("values compared, Malloy vs plain SQL (all equal)", values, "python -m unittest tests.test_measures"))

    native_ms, wasm_load, wasm_dash = [], [], []
    for _ in range(3):
        sh(node(), "tools/run_model.mjs")
        sh(node(), "tools/run_wasm.mjs")
        native, wasm = read("native.json"), read("wasm.json")
        native_ms.append(sum(q["ms"] for q in native.values()))
        wasm_load.append(wasm["load_ms"])
        wasm_dash.append(wasm["queries"]["job_market_dashboard"]["ms"])
    same = sum(native[n]["rows"] == wasm["queries"][n]["rows"] for n in native)
    rows.append(("named queries with identical rows on DuckDB-WASM and the DuckDB file", f"{same} of {len(native)}",
                 "node tools/run_model.mjs && node tools/run_wasm.mjs"))
    rows.append(("all 11 queries on the DuckDB file, total ms (median of 3)", round(statistics.median(native_ms)),
                 "node tools/run_model.mjs"))
    rows.append(("DuckDB-WASM: load the 5 tables from Arrow, ms (median of 3)", round(statistics.median(wasm_load)),
                 "node tools/run_wasm.mjs"))
    rows.append(("DuckDB-WASM: dashboard query (5 nested views), ms (median of 3)", round(statistics.median(wasm_dash)),
                 "node tools/run_wasm.mjs"))
    data = sum(p.stat().st_size for p in (ROOT / "site" / "data").glob("*.arrow"))
    rows.append(("Arrow data the page downloads, KB", round(data / 1024), "size of site/data/*.arrow"))

    width = max(len(r[0]) for r in rows)
    for label, value, how in rows:
        print(f"{label:<{width}}  {value!s:>8}   {how}")
    print(f"DuckDB {duckdb.__version__} (file), {wasm['duckdb_wasm']} (DuckDB-WASM engine)")


if __name__ == "__main__":
    main()
