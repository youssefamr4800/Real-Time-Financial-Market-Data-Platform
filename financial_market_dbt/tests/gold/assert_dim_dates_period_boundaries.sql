SELECT *
FROM {{ ref('dim_dates') }}

WHERE
    is_month_start <> (date_day = month_start_date)
    OR is_month_end <> (date_day = month_end_date)
    OR is_quarter_start <> (date_day = quarter_start_date)
    OR is_quarter_end <> (date_day = quarter_end_date)
    OR is_year_start <> (date_day = year_start_date)
    OR is_year_end <> (date_day = year_end_date)