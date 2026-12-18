view: set_aside {
  derived_table: {
    sql:
      SELECT posting_id, run_date, 'rejected' AS kind, reason FROM core.rejected
      UNION ALL
      SELECT posting_id, run_date, 'repost' AS kind, reason FROM core.reposts ;;
  }

  dimension: row_key {
    primary_key: yes
    hidden: yes
    type: string
    sql: ${TABLE}.kind || '|' || ${TABLE}.posting_id || '|' || CAST(${TABLE}.run_date AS VARCHAR) ;;
  }

  dimension: kind {
    type: string
    sql: ${TABLE}.kind ;;
  }

  dimension: reason {
    type: string
    sql: ${TABLE}.reason ;;
  }

  measure: row_count {
    type: count
  }
}
