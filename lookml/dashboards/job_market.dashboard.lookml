# The dashboard of model/dashboard.malloy (query job_market_dashboard) as a LookML dashboard.
# Written, not run: needs paid Looker.
- dashboard: job_market
  title: "LatAm tech job market"
  layout: newspaper
  preferred_viewer: dashboards-next
  description: "Real Get on Board postings, 2026-09-14 to 2026-12-10, from the LatAm Tech Job Report warehouse."

  elements:
  - name: headline
    title: "Postings, companies and salaries"
    model: job_market
    explore: postings
    type: single_value
    fields: [postings.posting_count, postings.company_count, postings.with_salary, postings.remote_share,
      postings.avg_salary_usd]
    row: 0
    col: 0
    width: 24
    height: 3

  - name: postings_per_week
    title: "Postings per week"
    model: job_market
    explore: postings
    type: looker_line
    fields: [postings.week_of, postings.posting_count]
    sorts: [postings.week_of]
    row: 3
    col: 0
    width: 12
    height: 7

  - name: top_skills
    title: "Skills asked for most"
    model: job_market
    explore: postings
    type: looker_bar
    fields: [posting_skills.skill, posting_skills.skill_category, postings.posting_count]
    filters:
      posting_skills.skill: "-NULL"
    sorts: [postings.posting_count desc]
    limit: 10
    row: 3
    col: 12
    width: 12
    height: 7

  - name: by_country
    title: "Countries"
    model: job_market
    explore: postings
    type: looker_grid
    fields: [countries.country, postings.posting_count, postings.remote_share, postings.with_salary,
      postings.avg_salary_usd]
    sorts: [postings.posting_count desc]
    row: 10
    col: 0
    width: 12
    height: 6

  - name: salary_by_seniority
    title: "Salary by seniority (postings with a salary)"
    model: job_market
    explore: postings
    type: looker_grid
    fields: [postings.seniority_level, postings.with_salary, postings.avg_salary_usd,
      postings.median_salary_usd, postings.min_salary_usd, postings.max_salary_usd]
    filters:
      postings.has_salary: "Yes"
    row: 10
    col: 12
    width: 12
    height: 6

  - name: by_role
    title: "Role families"
    model: job_market
    explore: postings
    type: looker_grid
    fields: [postings.role_family, postings.posting_count, postings.remote_share, postings.with_salary,
      postings.avg_salary_usd]
    sorts: [postings.posting_count desc]
    row: 16
    col: 0
    width: 24
    height: 6
