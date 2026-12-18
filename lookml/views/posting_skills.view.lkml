view: posting_skills {
  sql_table_name: core.posting_skills ;;

  dimension: link_id {
    primary_key: yes
    hidden: yes
    type: string
    sql: ${TABLE}.posting_id || '|' || ${TABLE}.skill ;;
  }

  dimension: posting_id {
    hidden: yes
    type: string
    sql: ${TABLE}.posting_id ;;
  }

  dimension: skill {
    type: string
    sql: ${TABLE}.skill ;;
  }

  dimension: skill_category {
    type: string
    sql: ${TABLE}.category ;;
  }

  measure: skill_links {
    type: count
  }
}
