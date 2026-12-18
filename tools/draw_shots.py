"""Draws the pictures in shots/ (1280x800) from a real run of the model on DuckDB-WASM.

    python -m pip install matplotlib==3.10.8
    python tools/draw_shots.py

Runs tools/run_wasm.mjs (the page's code: Malloy compiles the model, DuckDB-WASM runs it on the Arrow
files in site/data) and tools/see_it_run.py, then draws what the page shows from those results. Each
picture says that it is drawn, not a browser screenshot. Real browser screenshots: tools/take_shots.py.
"""
import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "shots"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", NO_COLOR="1")
TODAY = datetime.date.today().isoformat()
NOTE = (f"Drawn with matplotlib from the rows that Malloy on DuckDB-WASM returned in a real run on {TODAY}. "
        "Not a browser screenshot.")
BLUE, GREY, TEXT = "#1f5d99", "#8a93a0", "#1d2430"


def run(*cmd):
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)
    return p.returncode, p.stdout + p.stderr


def figure(title, sub):
    fig = plt.figure(figsize=(12.8, 8.0), dpi=100)
    fig.patch.set_facecolor("#f6f7f9")
    fig.text(0.02, 0.965, title, fontsize=18, weight="bold", va="top", color=TEXT)
    fig.text(0.02, 0.918, sub, fontsize=11, va="top", color="#5b6574")
    fig.text(0.02, 0.015, NOTE, fontsize=10, color="#6a6d70")
    return fig


def money(v):
    return "-" if v is None else f"${v:,.0f}"


def dashboard(q):
    d = q["job_market_dashboard"]["rows"][0]
    fig = figure("Job Market Model: dashboard", "Query job_market_dashboard in model/dashboard.malloy, "
                 "one query with five nested views")
    tiles = [("Postings", f"{d['posting_count']}"), ("Companies", f"{d['company_count']}"),
             ("State a salary", f"{d['with_salary']}"), ("Remote", f"{d['remote_share']:.0%}"),
             ("Average salary (USD/month)", money(d["avg_salary_usd"]))]
    for i, (label, value) in enumerate(tiles):
        x = 0.02 + i * 0.196
        fig.patches.append(plt.Rectangle((x, 0.76), 0.185, 0.12, transform=fig.transFigure, facecolor="white",
                                         edgecolor="#dde1e7"))
        fig.text(x + 0.01, 0.855, label, fontsize=10, color="#5b6574", va="top")
        fig.text(x + 0.01, 0.785, value, fontsize=22, weight="bold", color=TEXT)
    ax = fig.add_axes([0.06, 0.1, 0.42, 0.58])
    weeks = d["postings_per_week"]
    ax.plot([w["week_of"][5:] for w in weeks], [w["posting_count"] for w in weeks], marker="o", color=BLUE)
    ax.set_title("Postings per week (published)", loc="left", fontsize=12)
    ax.tick_params(axis="x", rotation=60, labelsize=9)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", color="#e5e8ec")
    ax2 = fig.add_axes([0.62, 0.1, 0.35, 0.58])
    skills = d["top_skills"][::-1]
    ax2.barh([s["skill"] for s in skills], [s["posting_count"] for s in skills], color=BLUE)
    for i, s in enumerate(skills):
        ax2.text(s["posting_count"] + 1, i, f"{s['posting_count']} ({s['share_of_all']:.0%})", va="center", fontsize=9)
    ax2.set_title("Top 10 skills: postings that ask for each", loc="left", fontsize=12)
    ax2.set_xlim(0, max(s["posting_count"] for s in skills) * 1.25)
    for a in (ax, ax2):
        a.spines[["top", "right"]].set_visible(False)
    fig.savefig(SHOTS / "1-dashboard.png")
    plt.close(fig)


def countries(q):
    fig = figure("Country profiles: two nested views per country",
                 "Query country_profiles: postings by country, each with nest top_skills (5) and nest by_work_mode")
    ax = fig.add_axes([0.0, 0.08, 0.98, 0.8])
    ax.axis("off")
    rows = []
    for c in q["country_profiles"]["rows"]:
        skills = ", ".join(f"{s['skill']} {s['posting_count']}" for s in (c["top_skills"] or [])) or "(no skills tagged)"
        modes = ", ".join(f"{m['work_mode']} {m['posting_count']}" for m in (c["by_work_mode"] or []))
        rows.append([c["country"], c["posting_count"], f"{c['remote_share']:.0%}", money(c["avg_salary_usd"]), skills, modes])
    table = ax.table(cellText=rows, colLabels=["Country", "Postings", "Remote", "Avg salary", "top_skills (nested)",
                                               "by_work_mode (nested)"],
                     colWidths=[0.1, 0.07, 0.06, 0.08, 0.41, 0.24], loc="upper left", cellLoc="left")
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 2.4)
    for (r, _c), cell in table.get_celld().items():
        cell.set_edgecolor("#dde1e7")
        if r == 0:
            cell.set_facecolor("#eef1f5")
            cell.set_text_props(weight="bold")
    fig.savefig(SHOTS / "2-country-profiles.png")
    plt.close(fig)


def salaries(q):
    fig = figure("Salary by seniority and role", "Queries seniority_salary and roles: postings that state a salary, "
                 "midpoint of the posted range, USD a month")
    ax = fig.add_axes([0.06, 0.16, 0.38, 0.64])
    levels = q["seniority_salary"]["rows"]
    xs = [lv["seniority_level"] for lv in levels]
    ax.bar(xs, [lv["avg_salary_usd"] for lv in levels], color=BLUE)
    ax.vlines(xs, [lv["min_salary_usd"] for lv in levels], [lv["max_salary_usd"] for lv in levels], color=GREY, lw=2)
    ax.set_xticks(range(len(levels)), [f"{lv['seniority_level']}\n{money(lv['avg_salary_usd'])}\nn={lv['with_salary']}"
                                       for lv in levels])
    ax.set_title("Average, with lowest to highest (grey line)", loc="left", fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e5e8ec")
    ax2 = fig.add_axes([0.5, 0.08, 0.48, 0.74])
    ax2.axis("off")
    rows = [[r["role_family"], r["posting_count"], f"{r['remote_share']:.0%}", r["with_salary"], money(r["avg_salary_usd"])]
            for r in q["roles"]["rows"]]
    t = ax2.table(cellText=rows, colLabels=["Role family", "Postings", "Remote", "With salary", "Avg salary"],
                  loc="upper left", cellLoc="left", colWidths=[0.32, 0.15, 0.14, 0.17, 0.17])
    t.auto_set_font_size(False)
    t.set_fontsize(11)
    t.scale(1, 2.1)
    for (r, _c), cell in t.get_celld().items():
        cell.set_edgecolor("#dde1e7")
        if r == 0:
            cell.set_facecolor("#eef1f5")
            cell.set_text_props(weight="bold")
    fig.savefig(SHOTS / "3-salary-and-roles.png")
    plt.close(fig)


def checks(output):
    fig = figure("python tools/see_it_run.py", f"The check script's own output in a real run on {TODAY}")
    fig.texts[-1].set_text(f"Text output of python tools/see_it_run.py in a real run on {TODAY}, set as a picture. "
                           "Not a screenshot.")
    lines = []
    for line in output.strip().splitlines():
        lines += textwrap.wrap(line, 130, subsequent_indent="      ") or [""]
    fig.text(0.02, 0.87, "\n".join(lines), fontsize=10, family="monospace", va="top", color=TEXT, linespacing=1.6)
    fig.savefig(SHOTS / "4-checks.png")
    plt.close(fig)


def main():
    node = shutil.which("node")
    code, out = run(node, "tools/run_wasm.mjs")
    if code:
        sys.exit(out)
    q = json.loads((ROOT / "out" / "wasm.json").read_text(encoding="utf-8"))["queries"]
    SHOTS.mkdir(exist_ok=True)
    dashboard(q)
    countries(q)
    salaries(q)
    code, out = run(sys.executable, "tools/see_it_run.py")
    checks(out)
    print("wrote shots/1-dashboard.png, 2-country-profiles.png, 3-salary-and-roles.png, 4-checks.png")


if __name__ == "__main__":
    main()
