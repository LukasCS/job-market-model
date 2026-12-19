"""Holds every number the Malloy model returns to plain SQL on the same DuckDB file.

    python -m unittest -v tests.test_measures

Runs `node tools/run_model.mjs` once (Malloy on data/warehouse.duckdb), then computes each view again with
hand-written SQL through the duckdb Python package on the same file, and compares value by value. Floats
are compared to 1e-9. Needs data/warehouse.duckdb (python warehouse/build.py) and node_modules (npm ci).
"""
import json
import math
import pathlib
import shutil
import subprocess
import unittest

import duckdb

ROOT = pathlib.Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "warehouse.duckdb"
COMPARED = {"values": 0}


def run_model():
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node was not found on PATH")
    subprocess.run([node, "tools/run_model.mjs"], cwd=ROOT, check=True, capture_output=True,
                   text=True, encoding="utf-8", errors="replace")
    return json.loads((ROOT / "out" / "native.json").read_text(encoding="utf-8"))


def as_value(v):
    if hasattr(v, "isoformat"):
        return v.isoformat()[:10]
    return v


class MeasureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DB.exists():
            raise unittest.SkipTest("data/warehouse.duckdb is missing; run: python warehouse/build.py")
        cls.malloy = run_model()
        cls.con = duckdb.connect(str(DB), read_only=True)

    @classmethod
    def tearDownClass(cls):
        cls.con.close()

    def sql(self, query):
        cur = self.con.execute(query)
        names = [d[0] for d in cur.description]
        return [{k: as_value(v) for k, v in zip(names, row)} for row in cur.fetchall()]

    def same(self, malloy_rows, sql_rows, keys):
        # Malloy returns null for a nested view with no rows; plain SQL gives no rows.
        malloy_rows = malloy_rows or []
        self.assertEqual(len(malloy_rows), len(sql_rows), "row count")
        for m, s in zip(malloy_rows, sql_rows):
            for k in keys:
                a, b = m[k], s[k]
                if isinstance(a, float) or isinstance(b, float):
                    self.assertIsNotNone(a, k)
                    self.assertIsNotNone(b, k)
                    self.assertTrue(math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9), f"{k}: {a} != {b}")
                else:
                    self.assertEqual(a, b, k)
                COMPARED["values"] += 1

    def rows(self, name):
        return self.malloy[name]["rows"]

    def test_headline_numbers(self):
        m = self.rows("job_market_dashboard")[0]
        s = self.sql("""
            SELECT count(*) AS posting_count, count(DISTINCT company) AS company_count,
                   count(salary_mid_usd) AS with_salary,
                   count(*) FILTER (WHERE remote = 'remote') / count(*) AS remote_share,
                   avg(salary_mid_usd) AS avg_salary_usd
            FROM core.postings""")
        self.same([m], s, ["posting_count", "company_count", "with_salary", "remote_share", "avg_salary_usd"])

    def test_postings_per_week(self):
        s = self.sql("""
            SELECT week_start AS week_of, count(*) AS posting_count, count(DISTINCT company) AS company_count,
                   count(salary_mid_usd) AS with_salary,
                   count(*) FILTER (WHERE remote = 'remote') / count(*) AS remote_share,
                   avg(salary_mid_usd) AS avg_salary_usd
            FROM core.postings GROUP BY 1 ORDER BY 1""")
        self.same(self.rows("weekly"), s, ["week_of", "posting_count", "company_count", "with_salary", "remote_share"])
        with_avg = [(m, r) for m, r in zip(self.rows("weekly"), s) if r["avg_salary_usd"] is not None]
        self.same([m for m, _ in with_avg], [r for _, r in with_avg], ["avg_salary_usd"])
        dash = self.rows("job_market_dashboard")[0]["postings_per_week"]
        self.same(dash, s, ["week_of", "posting_count"])

    def test_weeks_match_row_17_mart(self):
        # Row 17's own mart table, built by its pipeline, gives the same postings and companies per week.
        s = self.sql("SELECT week_start AS week_of, postings AS posting_count, companies AS company_count "
                     "FROM mart.weekly_overview ORDER BY 1")
        self.same(self.rows("weekly"), s, ["week_of", "posting_count", "company_count"])

    def test_countries(self):
        s = self.sql("""
            SELECT c.country_name AS country, count(*) AS posting_count,
                   count(*) / sum(count(*)) OVER () AS share_of_all,
                   count(*) FILTER (WHERE remote = 'remote') / count(*) AS remote_share,
                   count(salary_mid_usd) AS with_salary
            FROM core.postings p LEFT JOIN seeds.countries c USING (country_code)
            GROUP BY 1 ORDER BY 2 DESC, 1""")
        keys = ["country", "posting_count", "share_of_all", "remote_share", "with_salary"]
        self.same(self.rows("country_ranking"), s, keys)
        self.same(self.rows("job_market_dashboard")[0]["by_country"], s, keys)

    def test_top_skills_count_postings_not_links(self):
        s = self.sql("""
            SELECT k.skill, k.category AS skill_category, count(DISTINCT k.posting_id) AS posting_count,
                   count(DISTINCT k.posting_id) / (SELECT count(*) FROM core.postings) AS share_of_all
            FROM core.posting_skills k GROUP BY 1, 2 ORDER BY 3 DESC, 1 LIMIT 15""")
        keys = ["skill", "skill_category", "posting_count", "share_of_all"]
        self.same(self.rows("skills_top"), s, keys)
        # The dashboard's bar chart takes one dimension, so its top_skills has no skill_category.
        self.same(self.rows("job_market_dashboard")[0]["top_skills"], s[:10], ["skill", "posting_count", "share_of_all"])

    def test_skills_match_row_17_mart(self):
        s = self.sql("""
            SELECT skill, sum(postings) AS posting_count FROM mart.weekly_skill
            GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 15""")
        self.same(self.rows("skills_top"), s, ["skill", "posting_count"])

    def test_salary_by_seniority(self):
        s = self.sql("""
            SELECT CASE seniority WHEN 'junior' THEN 'Junior' WHEN 'mid' THEN 'Mid' WHEN 'senior' THEN 'Senior'
                                  WHEN 'lead' THEN 'Lead' ELSE 'Not stated' END AS seniority_level,
                   count(*) AS with_salary, avg(salary_mid_usd) AS avg_salary_usd,
                   min(salary_min_usd) AS min_salary_usd, max(salary_max_usd) AS max_salary_usd
            FROM core.postings WHERE salary_mid_usd IS NOT NULL
            GROUP BY 1 ORDER BY CASE seniority_level WHEN 'Junior' THEN 1 WHEN 'Mid' THEN 2 WHEN 'Senior' THEN 3
                                  WHEN 'Lead' THEN 4 ELSE 5 END""")
        keys = ["seniority_level", "with_salary", "avg_salary_usd", "min_salary_usd", "max_salary_usd"]
        self.same(self.rows("seniority_salary"), s, keys)
        self.same(self.rows("job_market_dashboard")[0]["salary_by_seniority"], s, keys)

    def test_roles(self):
        s = self.sql("""
            SELECT role_family, count(*) AS posting_count,
                   count(*) FILTER (WHERE remote = 'remote') / count(*) AS remote_share,
                   count(salary_mid_usd) AS with_salary, avg(salary_mid_usd) AS avg_salary_usd
            FROM core.postings GROUP BY 1 ORDER BY 2 DESC, 1""")
        self.same(self.rows("roles"), s, ["role_family", "posting_count", "remote_share", "with_salary", "avg_salary_usd"])

    def test_work_modes(self):
        s = self.sql("""
            SELECT CASE remote WHEN 'remote' THEN 'Remote' WHEN 'hybrid' THEN 'Hybrid' WHEN 'onsite' THEN 'On site'
                               ELSE 'Unknown' END AS work_mode,
                   count(*) AS posting_count, count(*) / sum(count(*)) OVER () AS share_of_all
            FROM core.postings GROUP BY 1 ORDER BY 2 DESC, 1""")
        self.same(self.rows("work_modes"), s, ["work_mode", "posting_count", "share_of_all"])

    def test_country_profiles_nested(self):
        profiles = self.rows("country_profiles")
        countries = self.sql("""
            SELECT c.country_name AS country, p.country_code, count(*) AS posting_count
            FROM core.postings p LEFT JOIN seeds.countries c USING (country_code)
            GROUP BY 1, 2 ORDER BY 3 DESC, 1""")
        self.same(profiles, countries, ["country", "posting_count"])
        for m, c in zip(profiles, countries):
            code = c["country_code"]
            skills = self.sql(f"""
                SELECT k.skill, count(DISTINCT k.posting_id) AS posting_count,
                       count(DISTINCT k.posting_id) / {c['posting_count']} AS share_of_all
                FROM core.posting_skills k JOIN core.postings p USING (posting_id)
                WHERE p.country_code = '{code}' GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 5""")
            self.same(m["top_skills"], skills, ["skill", "posting_count", "share_of_all"])
            modes = self.sql(f"""
                SELECT CASE remote WHEN 'remote' THEN 'Remote' WHEN 'hybrid' THEN 'Hybrid'
                                   WHEN 'onsite' THEN 'On site' ELSE 'Unknown' END AS work_mode,
                       count(*) AS posting_count
                FROM core.postings WHERE country_code = '{code}' GROUP BY 1 ORDER BY 2 DESC, 1""")
            self.same(m["by_work_mode"], modes, ["work_mode", "posting_count"])

    def test_skills_by_month_nested(self):
        rows = self.rows("skills_by_month")
        top = self.sql("""
            SELECT skill, count(DISTINCT posting_id) AS posting_count FROM core.posting_skills
            GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 8""")
        self.same(rows, top, ["skill", "posting_count"])
        for m in rows:
            months = self.sql(f"""
                SELECT date_trunc('month', p.published_date)::DATE AS published_month,
                       count(DISTINCT p.posting_id) AS posting_count
                FROM core.postings p JOIN core.posting_skills k USING (posting_id)
                WHERE k.skill = '{m['skill'].replace("'", "''")}' GROUP BY 1 ORDER BY 1""")
            self.same(m["per_month"], months, ["published_month", "posting_count"])

    def test_join_fanout_does_not_inflate(self):
        m = self.rows("join_fanout_check")[0]
        s = self.sql("""
            SELECT (SELECT count(*) FROM core.postings) AS posting_count,
                   (SELECT count(salary_mid_usd) FROM core.postings) AS with_salary,
                   (SELECT avg(salary_mid_usd) FROM core.postings) AS avg_salary_usd,
                   (SELECT count(*) FROM core.posting_skills) AS skill_links""")
        self.same([m], s, ["posting_count", "with_salary", "avg_salary_usd", "skill_links"])
        # A plain join gives other numbers; the model must not.
        naive = self.sql("""
            SELECT count(*) AS n, avg(p.salary_mid_usd) AS avg_salary_usd
            FROM core.postings p LEFT JOIN core.posting_skills k USING (posting_id)""")[0]
        self.assertNotEqual(naive["n"], m["posting_count"])
        self.assertFalse(math.isclose(naive["avg_salary_usd"], m["avg_salary_usd"], rel_tol=1e-9))

    def test_rows_set_aside(self):
        s = self.sql("""
            SELECT kind, reason, count(*) AS row_count FROM (
              SELECT 'rejected' AS kind, reason FROM core.rejected
              UNION ALL SELECT 'repost' AS kind, reason FROM core.reposts)
            GROUP BY 1, 2 ORDER BY 3 DESC, 1, 2""")
        self.same(self.rows("pipeline_set_aside"), s, ["kind", "reason", "row_count"])

    def test_zz_report_count(self):
        # Runs last (alphabetical order): prints how many values were compared.
        print(f"\n{COMPARED['values']} values compared between Malloy and plain SQL, all equal")
        self.assertGreater(COMPARED["values"], 0)


if __name__ == "__main__":
    unittest.main()
