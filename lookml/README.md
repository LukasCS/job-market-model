# The same model in LookML (written, not run)

These files describe the Job Market Model in LookML, Looker's modeling language, field for field with
`model/jobs.malloy`. They were **written, not run: Looker is a paid product that needs an account**, and
this project uses no login and no paid service. Nothing here was validated by the Looker IDE.

| Malloy (`model/jobs.malloy`) | LookML (this folder) |
|---|---|
| `source: postings` with `join_one: country`, `join_many: skills` | `explore: postings` with `relationship: many_to_one` and `one_to_many` joins |
| `dimension:` (work_mode, seniority_level, salary_band, has_salary) | `dimension:` with `case:` / `yesno` |
| `measure:` (posting_count, company_count, remote_share, avg_salary_usd ...) | `measure:` with `type: count`, `count_distinct`, `number`, `average` |
| symmetric aggregates across the one-to-many join (Malloy does this by itself) | `primary_key: yes` on each view, which Looker needs for its symmetric aggregates |
| `view:` (by_week, top_skills, salary_by_seniority ...) | dashboard elements in `dashboards/job_market.dashboard.lookml` |
| `source: set_aside is duckdb.sql(...)` | `derived_table: { sql: ... }` |

Looker does not connect to a DuckDB file on a laptop. To run these, the five tables would first have to be
loaded into a database Looker supports (for example the Arrow files in `site/data` into BigQuery or
PostgreSQL), and `connection:` in `job_market.model.lkml` set to that connection.

The one field with no Malloy twin is `median_salary_usd` (`type: median`): Malloy 0.0.443 has no median
aggregate, so the Malloy model reports the average.
