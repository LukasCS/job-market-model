view: countries {
  sql_table_name: seeds.countries ;;

  dimension: country_code {
    primary_key: yes
    hidden: yes
    type: string
    sql: ${TABLE}.country_code ;;
  }

  dimension: country {
    type: string
    map_layer_name: countries
    sql: ${TABLE}.country_name ;;
  }

  dimension: currency {
    type: string
    sql: ${TABLE}.currency ;;
  }
}
