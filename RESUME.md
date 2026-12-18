Job Market Model - a Malloy semantic model and dashboard on a DuckDB warehouse of real Latin American tech job postings, running in the browser on DuckDB-WASM | Malloy, DuckDB, DuckDB-WASM, SQL, LookML, Python, JavaScript

- Built a semantic model in Malloy (4 sources, one-to-one and one-to-many joins, 7 dimensions, 10 measures, nested views and a dashboard) on the DuckDB warehouse of 318 real Get on Board postings, built with the LatAm Tech Job Report's own pipeline.
- Proved every number: 708 values from the Malloy model equal hand-written SQL on the same DuckDB file, and posting counts and salary averages stay correct across the one-to-many skills join (318 postings, where a plain join gives 910 rows).
- Ran the same model in the browser with no server: Malloy compiles to SQL in the tab and DuckDB-WASM runs it on 215 KB of Arrow files, with identical rows to the DuckDB file in 11 of 11 queries; wrote the same model as LookML.

Skills: Malloy, semantic modeling, DuckDB, DuckDB-WASM, SQL, LookML, Apache Arrow, Python, JavaScript, esbuild, GitHub Actions, GitHub Pages
