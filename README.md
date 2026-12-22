# Job Market Model

A semantic model and an explorable dashboard on the warehouse of the
[LatAm Tech Job Report](https://github.com/LukasCS/latam-job-report): 318 real tech job postings from
[Get on Board](https://www.getonbrd.com), a job board for Latin America, published 2026-09-14 to 2026-12-10
and still open on 2026-12-11. The model is written in **[Malloy](https://www.malloydata.dev/)** on
**DuckDB**: sources with joins, dimensions, measures, views, nested views, and a dashboard. The same model is
also written as **LookML** in `lookml/`.

Live page (after the GitHub Pages deploy): https://lukascs.github.io/job-market-model/

The live page needs no server. Malloy compiles the model to SQL in the browser tab, and DuckDB-WASM (DuckDB
built as WebAssembly) runs that SQL there on the warehouse tables, which the page downloads as Arrow files
(215 KB). The page shows 11 named queries with the SQL Malloy wrote for each, the model's source, and a box
where any Malloy query can be typed and run.

What the data shows (318 postings, 90 companies, most of them in Chile): SQL is asked for in 31% of
postings, Python in 27%, JavaScript in 23%; 23% of postings are remote; the 127 postings that state a
salary average 2,519 USD a month (midpoint of the posted range). Only jobs still open on 2026-12-11 are in
the data, so these numbers describe that board on that day, not the whole market.

## Why it proves the skill

- **A semantic layer, not a pile of queries:** `model/jobs.malloy` defines the sources `postings`,
  `skills`, `countries` and `set_aside`, a one-to-one join (posting to country) and a one-to-many join
  (posting to its skills), 7 dimensions (week, month, work mode, seniority, salary band, ...) and 10
  measures (posting count, companies, salary share, remote share, average, lowest and highest salary,
  share of all). Every query and the dashboard are built from those definitions.
- **Measures that stay right across a one-to-many join:** a posting with five skills is still one posting.
  The query `join_fanout_check` uses the skills join and still counts 318 postings and averages the 127
  salaries (2,519 USD); a plain SQL join of the same tables gives 910 rows and an average of 2,537 USD.
  A test checks both.
- **Nested views and a dashboard:** `country_profiles` gives each country its five top skills and its work
  modes in one query; `skills_by_month` gives each top skill its postings per month;
  `job_market_dashboard` (tagged `# dashboard`) is one query with five nested views.
- **Every Malloy number is checked against plain SQL:** `tests/test_measures.py` runs the model on the
  DuckDB file and compares 698 values with hand-written SQL on the same file, and with the marts that
  row 17's own pipeline builds (`mart.weekly_overview`, `mart.weekly_skill`). All 698 are equal.
- **The browser runs the same model:** `tests/test_wasm.mjs` runs all 11 queries on DuckDB-WASM (the
  page's code) and on the DuckDB file, and requires identical rows. They are identical for 11 of 11.
- **The warehouse comes from row 17's own pipeline:** `warehouse/build.py` clones row 17 at a fixed commit
  and runs its `backfill` command on its committed snapshot of real postings. A fresh build gives
  byte-identical files in `site/data`.

## Run it (one command)

```
python -m pip install -r requirements.txt
npm ci
python tools/see_it_run.py
```

`see_it_run.py` prints one line per check and exits 0 when all 8 pass: npm packages, warehouse build with
row 17's pipeline (row counts and byte-identical browser files), Malloy on the DuckDB file, Malloy against
plain SQL (14 tests), DuckDB-WASM against the DuckDB file, the site build, the site served as static files
with the model run over HTTP the way the page loads it, and the LookML measures. Needs git, Node.js 22 and
Python 3.10 or newer; no account and no key.

Other commands:

| What | Command |
|---|---|
| Build the warehouse with row 17's pipeline | `python warehouse/build.py` |
| Run every named query on the DuckDB file (writes `out/native.json`) | `node tools/run_model.mjs` (add `--sql` to print the SQL) |
| Run every named query on DuckDB-WASM (writes `out/wasm.json`) | `node tools/run_wasm.mjs` |
| Malloy against plain SQL | `python -m unittest -v tests.test_measures` |
| DuckDB-WASM against the DuckDB file | `node --test tests/test_wasm.mjs` |
| Build the page | `node tools/build_site.mjs` |
| Open the page the way GitHub Pages serves it | `python -m http.server -d site 8000`, then http://localhost:8000 |
| Re-measure the numbers below | `python tools/prove.py` |
| Draw the pictures in `shots/` from a real run | `python tools/draw_shots.py` (needs matplotlib) |
| Browser screenshots (needs Playwright and a browser) | `python tools/take_shots.py` |

## Measured numbers

Measured on 2026-12-18 with `python tools/prove.py` (after `python tools/see_it_run.py`). Counts are the
same on every computer; times are the median of three runs on the build machine (Linux, Node 22). The
count of compared values was measured again on 2026-12-19 on Windows 11 (698, after the dashboard's
skills chart lost its category column); the times there were 440 ms, 748 ms and 335 ms.

| Number | Value |
|---|---|
| Raw postings in row 17's snapshot window | 389 |
| Postings after the pipeline (64 rejected, 7 reposts) | 318 |
| Posting-skill links | 839 |
| Postings that state a salary | 127 |
| Values compared, Malloy against plain SQL (all equal) | 698 |
| Named queries with identical rows on DuckDB-WASM and on the DuckDB file | 11 of 11 |
| All 11 queries on the DuckDB file, total | 629 ms |
| DuckDB-WASM: load the 5 tables from Arrow | 1,222 ms |
| DuckDB-WASM: the dashboard query (5 nested views) | 550 ms |
| Arrow data the page downloads | 215 KB |

## Files

```
model/jobs.malloy          sources, joins, dimensions, measures, views
model/dashboard.malloy     the dashboard and the 10 other named queries
lookml/                    the same model as LookML (written, not run: needs paid Looker)
warehouse/build.py         clones row 17 at warehouse/ROW17_COMMIT, runs its pipeline, exports site/data
site/data/                 the five warehouse tables as Arrow files, and manifest.json with row counts
web/main.js                the page: Malloy + DuckDB-WASM + Malloy's renderer
web/warehouse_views.js     loads the Arrow files into DuckDB-WASM (used by the page and by the tests)
tools/run_model.mjs        runs the queries on the DuckDB file (@duckdb/node-api)
tools/run_wasm.mjs         runs the queries on DuckDB-WASM, as the page does
tests/                     Malloy against plain SQL (Python), DuckDB-WASM against DuckDB (Node)
```

## LookML

`lookml/` holds the same model as LookML: a model file with two explores (`postings` joined to countries
and skills, and `set_aside`), four views and a dashboard with six tiles. `lookml/README.md` maps each
Malloy name to its LookML name.

**Written, not run: needs paid Looker.** Looker and Looker Studio need an account and Looker is a paid
product, so the LookML was not validated or run. A Looker instance would also need a database that Looker
supports in place of the DuckDB file. One difference: the LookML defines a median salary, which this Malloy
version cannot express as a measure (it has no median aggregate), so the Malloy model uses the average.

## Tested versions

Python 3.13.18, DuckDB 2.0.1 (Python, used by row 17's pipeline), pyarrow 26.0.1, Node.js 22.23.5,
npm 10.9.9, Malloy 0.0.443 (`@malloydata/malloy`, `@malloydata/db-duckdb`, `@malloydata/render`),
`@duckdb/node-api` 2.0.1-r.1 (set in `package.json` overrides so Malloy can open the DuckDB 2.0.1 file),
`@duckdb/duckdb-wasm` 1.33.1-dev57.0 (DuckDB engine v1.5.4), esbuild 0.28.2, git 2.43.0. Row 17 at commit
`cae09697c8641cdf4b2765e29d8a20a162c150ed`. All text files are UTF-8.

## Notes on the browser build

- DuckDB-WASM reads Parquet only through an extension that it downloads from extensions.duckdb.org, so the
  warehouse tables are exported as Arrow IPC files, which DuckDB-WASM reads with no extension.
- The page turns off DuckDB's automatic extension loading and skips Malloy's `SET TimeZone` statement,
  which would load the ICU extension over the network; all dates in the model are plain dates.
- Only DuckDB-WASM's "eh" build (WebAssembly exceptions) is shipped; it needs Chrome 95, Firefox 100 or
  Safari 15.2 or newer.

## Run on Windows 11 and in a real browser (2026-12-19)

- `python tools/see_it_run.py`: 8 of 8 checks on Windows 11 with Node.js 26.13.0 and Python 3.13.
- The page in Chromium (`python tools/take_shots.py`): the pictures `shots/browser-1-dashboard.png`,
  `shots/browser-2-country-profiles.png` and `shots/browser-3-own-query.png` are real browser screenshots.
  The other pictures in `shots/` are drawn with matplotlib from the rows of a DuckDB-WASM run, and say so.
- Four problems that showed up only there, now fixed:
  - The page stopped at start with "process is not defined": a bundled helper reads
    `process.env.NODE_DEBUG`, which a browser does not have. `tools/build_site.mjs` now defines it.
  - Malloy's renderer drew nothing: it draws only when its box has a height above 0, and the result box
    had only a minimum height. `site/style.css` gives the result boxes a fixed height of 560 pixels.
  - The dashboard's skills bar chart showed "Too many dimensions" in place of a chart: the chart takes
    one dimension, so the dashboard has its own skills view without the category column.
  - On Windows, Malloy's Node.js loader for DuckDB-WASM cannot find its files (it looks for `/dist/`
    with forward slashes), and a fresh warehouse build labelled `published_at` with the computer's own
    time zone. `tools/run_wasm.mjs` finds the files itself, and `warehouse/build.py` sets the time zone
    to `Etc/UTC`, so a fresh build again gives byte-identical files.

## Not run yet

- **Looker:** the LookML in `lookml/` (paid product, needs an account).
- **The GitHub Actions workflow and the Pages deploy** (they run after the repository is pushed).

## Data and license

The postings come from Get on Board's public API, collected by
[latam-job-report](https://github.com/LukasCS/latam-job-report) on 2026-12-11. Code: MIT license
(`LICENSE`).

## Screenshots

![Dashboard](shots/browser-1-dashboard.png)

![Country profiles](shots/browser-2-country-profiles.png)

![Own query](shots/browser-3-own-query.png)
