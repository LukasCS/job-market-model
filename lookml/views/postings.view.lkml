view: postings {
  sql_table_name: core.postings ;;

  dimension: posting_id {
    primary_key: yes
    type: string
    sql: ${TABLE}.posting_id ;;
  }

  dimension: company {
    type: string
    sql: ${TABLE}.company ;;
  }

  dimension: country_code {
    type: string
    sql: ${TABLE}.country_code ;;
  }

  dimension: title {
    type: string
    sql: ${TABLE}.title ;;
  }

  dimension: role_family {
    type: string
    sql: ${TABLE}.role_family ;;
  }

  dimension_group: published {
    type: time
    timeframes: [date, week, month]
    datatype: date
    convert_tz: no
    sql: ${TABLE}.published_date ;;
  }

  dimension: week_of {
    label: "Week"
    type: date
    convert_tz: no
    sql: ${TABLE}.week_start ;;
  }

  dimension: work_mode {
    case: {
      when: { sql: ${TABLE}.remote = 'remote' ;; label: "Remote" }
      when: { sql: ${TABLE}.remote = 'hybrid' ;; label: "Hybrid" }
      when: { sql: ${TABLE}.remote = 'onsite' ;; label: "On site" }
      else: "Unknown"
    }
  }

  dimension: seniority_level {
    case: {
      when: { sql: ${TABLE}.seniority = 'junior' ;; label: "Junior" }
      when: { sql: ${TABLE}.seniority = 'mid' ;; label: "Mid" }
      when: { sql: ${TABLE}.seniority = 'senior' ;; label: "Senior" }
      when: { sql: ${TABLE}.seniority = 'lead' ;; label: "Lead" }
      else: "Not stated"
    }
  }

  dimension: salary_mid_usd {
    hidden: yes
    type: number
    sql: ${TABLE}.salary_mid_usd ;;
  }

  dimension: salary_min_usd {
    hidden: yes
    type: number
    sql: ${TABLE}.salary_min_usd ;;
  }

  dimension: salary_max_usd {
    hidden: yes
    type: number
    sql: ${TABLE}.salary_max_usd ;;
  }

  dimension: has_salary {
    type: yesno
    sql: ${TABLE}.salary_mid_usd IS NOT NULL ;;
  }

  dimension: salary_band {
    case: {
      when: { sql: ${TABLE}.salary_mid_usd < 1500 ;; label: "Under 1,500" }
      when: { sql: ${TABLE}.salary_mid_usd < 3000 ;; label: "1,500 to 2,999" }
      when: { sql: ${TABLE}.salary_mid_usd < 4500 ;; label: "3,000 to 4,499" }
      when: { sql: ${TABLE}.salary_mid_usd >= 4500 ;; label: "4,500 and more" }
      else: "No salary"
    }
  }

  measure: posting_count {
    type: count
    value_format_name: decimal_0
    drill_fields: [posting_id, title, company, country_code, published_date]
  }

  measure: company_count {
    type: count_distinct
    sql: ${company} ;;
  }

  measure: with_salary {
    type: count
    filters: [has_salary: "yes"]
  }

  measure: salary_share {
    type: number
    value_format_name: percent_1
    sql: 1.0 * ${with_salary} / NULLIF(${posting_count}, 0) ;;
  }

  measure: remote_postings {
    type: count
    filters: [work_mode: "Remote"]
  }

  measure: remote_share {
    type: number
    value_format_name: percent_1
    sql: 1.0 * ${remote_postings} / NULLIF(${posting_count}, 0) ;;
  }

  measure: avg_salary_usd {
    type: average
    value_format_name: usd_0
    sql: ${salary_mid_usd} ;;
  }

  # LookML only: Malloy 0.0.443 has no median aggregate.
  measure: median_salary_usd {
    type: median
    value_format_name: usd_0
    sql: ${salary_mid_usd} ;;
  }

  measure: min_salary_usd {
    type: min
    value_format_name: usd_0
    sql: ${salary_min_usd} ;;
  }

  measure: max_salary_usd {
    type: max
    value_format_name: usd_0
    sql: ${salary_max_usd} ;;
  }
}
