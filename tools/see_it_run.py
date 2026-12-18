"""Checks that the Job Market Model works, printing one line per check. Exit code 0 means every check passed.

    python tools/see_it_run.py

Needs git, Node.js 22+, and Python 3.10+ with the packages in requirements.txt (duckdb, pyarrow).
Installs the npm packages from package-lock.json (`npm ci`) if node_modules is missing. Clones row 17
(LatAm Tech Job Report) from GitHub to build the warehouse. Needs no account and no key.
Not checked here: the page in a real browser (the same Malloy and DuckDB-WASM code is run in Node
instead, on the files the page serves), and Looker (the LookML in lookml/ needs a paid Looker instance).
"""
import functools
import hashlib
import http.server
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", NO_COLOR="1", FORCE_COLOR="0")
results = []


def tool(name):
    """Finds npm, npx or node. On Windows these are .cmd files, so shutil.which is needed."""
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"{name} was not found on PATH; install Node.js 22 or newer")
    return path


def check(name):
    def wrap(fn):
        def run():
            try:
                detail = fn()
                results.append(True)
                print(f"PASS  {name}: {detail}", flush=True)
            except Exception as e:  # noqa: BLE001 - every failure is reported the same way
                results.append(False)
                print(f"FAIL  {name}: {e}", flush=True)
        return run
    return wrap


def sh(*cmd, timeout=900):
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout, env=ENV)
    if p.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, cmd))} exited {p.returncode}\n{p.stdout[-2500:]}\n{p.stderr[-2500:]}")
    return p.stdout + p.stderr


def data_hashes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((SITE / "data").glob("*"))}


def read_json(*parts):
    return json.loads(ROOT.joinpath(*parts).read_text(encoding="utf-8"))


@check("npm packages installed from package-lock.json")
def install():
    if (ROOT / "node_modules" / "@malloydata" / "malloy").exists():
        return "node_modules already present"
    sh(tool("npm"), "ci", "--no-audit", "--no-fund")
    return "npm ci done"


@check("warehouse built by row 17's own pipeline; the browser copies in site/data are unchanged")
def warehouse():
    before = data_hashes()
    sh(sys.executable, "warehouse/build.py")
    after = data_hashes()
    if before != after:
        changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        raise RuntimeError(f"a fresh build differs from the committed site/data: {changed}")
    import duckdb
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    counts = {t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
              for t in ("raw.postings", "core.rejected", "core.reposts", "core.postings", "core.posting_skills")}
    con.close()
    want = {"raw.postings": 389, "core.rejected": 64, "core.reposts": 7, "core.postings": 318, "core.posting_skills": 839}
    if counts != want:
        raise RuntimeError(f"row counts {counts}, expected {want}")
    return ("389 raw rows -> 64 rejected, 7 reposts, 318 postings, 839 posting-skill links; "
            f"{len(after)} files in site/data byte-identical to the committed ones")


@check("Malloy runs every named query on the DuckDB file")
def native():
    sh(tool("node"), "tools/run_model.mjs")
    out = read_json("out", "native.json")
    head = out["join_fanout_check"]["rows"][0]
    if len(out) != 11 or head["posting_count"] != 318:
        raise RuntimeError(f"{len(out)} queries, posting_count {head['posting_count']}")
    return f"{len(out)} queries ran; 318 postings, {head['with_salary']} with a salary"


@check("Malloy measures equal plain SQL on the same DuckDB file (python -m unittest)")
def measures():
    out = sh(sys.executable, "-m", "unittest", "-v", "tests.test_measures")
    ran = re.search(r"Ran (\d+) tests?", out)
    values = re.search(r"(\d+) values compared between Malloy and plain SQL, all equal", out)
    if not ran or not values or not out.rstrip().endswith("OK"):
        raise RuntimeError(out[-2500:])
    return f"{ran.group(1)} tests OK, {values.group(1)} values compared, all equal"


@check("DuckDB-WASM gives the same rows as the DuckDB file (node --test)")
def wasm():
    out = sh(tool("node"), "--test", "tests/test_wasm.mjs")
    counts = dict(re.findall(r"^\S* ?(tests|pass|fail) (\d+)", out, re.M))
    if counts.get("fail") != "0" or not counts.get("pass"):
        raise RuntimeError(out[-2500:])
    return f"{counts['pass']} of {counts['tests']} passed"


@check("site/ builds: page bundle, DuckDB-WASM and the model files")
def build():
    out = sh(tool("node"), "tools/build_site.mjs").strip().splitlines()[-1]
    for rel in ("app.js", "duckdb/duckdb-eh.wasm", "duckdb/duckdb-browser-eh.worker.js",
                "model/jobs.malloy", "model/dashboard.malloy", "index.html", "style.css"):
        if not (SITE / rel).is_file():
            raise RuntimeError(f"site/{rel} is missing")
    return out


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@check("site/ served as static files: the page's data path runs the model in DuckDB-WASM over HTTP")
def served():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}/"
    try:
        with urllib.request.urlopen(base, timeout=10) as r:
            html = r.read().decode("utf-8")
        ids = set(re.findall(r"\$\('([a-z-]+)'\)", (ROOT / "web" / "main.js").read_text(encoding="utf-8")))
        missing = sorted(i for i in ids if f'id="{i}"' not in html)
        if missing:
            raise RuntimeError(f"index.html lacks elements the page script uses: {missing}")
        with urllib.request.urlopen(base + "duckdb/duckdb-eh.wasm", timeout=30) as r:
            kind = r.headers.get("Content-Type")
            r.read()
        if kind != "application/wasm":
            raise RuntimeError(f"duckdb-eh.wasm served as {kind}")
        sh(tool("node"), "tools/run_wasm.mjs", "--from", base)
    finally:
        server.shutdown()
    over_http = read_json("out", "wasm.json")
    native_rows = read_json("out", "native.json")
    if not over_http["over_http"]:
        raise RuntimeError("run_wasm did not fetch over HTTP")
    for name, r in native_rows.items():
        if over_http["queries"][name]["rows"] != r["rows"]:
            raise RuntimeError(f"{name}: rows differ")
    return (f"index.html has all {len(ids)} elements, wasm served as application/wasm, "
            f"{len(native_rows)} queries over HTTP equal the DuckDB file")


@check("LookML in lookml/ defines the same measures (written, not run: needs paid Looker)")
def lookml():
    malloy = (ROOT / "model" / "jobs.malloy").read_text(encoding="utf-8")
    block = malloy.split("source: postings", 1)[1].split("\n  view:", 1)[0]
    names = set(re.findall(r"^\s+([a-z_]+) is", block.split("measure:", 1)[1], re.M))
    names.discard("share_of_all")  # a percent of the whole; Looker does this as a table calculation
    lkml = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "lookml").rglob("*.lkml"))
    defined = set(re.findall(r"measure: ([a-z_]+)", lkml))
    missing = sorted(names - defined)
    if missing:
        raise RuntimeError(f"LookML lacks measures {missing}")
    files = len(list((ROOT / "lookml").rglob("*.lkml"))) + len(list((ROOT / "lookml").rglob("*.lookml")))
    return f"{len(names)} posting measures present in {files} LookML files"


if __name__ == "__main__":
    for fn in (install, warehouse, native, measures, wasm, build, served, lookml):
        fn()
    print(f"{sum(results)} of {len(results)} checks passed")
    sys.exit(0 if all(results) else 1)
