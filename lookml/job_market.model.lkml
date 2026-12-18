# Job Market Model in LookML. Written, not run: needs paid Looker. Mirrors model/jobs.malloy.
connection: "job_warehouse"

include: "/views/*.view.lkml"
include: "/dashboards/*.dashboard.lookml"

datagroup: job_market_default {
  sql_trigger: SELECT max(run_date) FROM core.postings ;;
  max_cache_age: "24 hours"
}

persist_with: job_market_default

explore: postings {
  label: "Tech job postings"
  description: "One row per distinct job from Get on Board, cleaned by the LatAm Tech Job Report pipeline."

  join: countries {
    type: left_outer
    relationship: many_to_one
    sql_on: ${postings.country_code} = ${countries.country_code} ;;
  }

  join: posting_skills {
    type: left_outer
    relationship: one_to_many
    sql_on: ${postings.posting_id} = ${posting_skills.posting_id} ;;
  }
}

explore: set_aside {
  label: "Rows set aside by the pipeline"
}
