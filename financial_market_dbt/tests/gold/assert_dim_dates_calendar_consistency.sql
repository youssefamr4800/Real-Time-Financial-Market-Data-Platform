SELECT *
FROM {{ ref('dim_dates') }}

WHERE
    quarter <> EXTRACT(QUARTER FROM date_day)
    OR month <> EXTRACT(MONTH FROM date_day)
    OR year <> EXTRACT(YEAR FROM date_day)
    OR day_of_month <> EXTRACT(DAY FROM date_day)
    OR day_of_year <> EXTRACT(DOY FROM date_day)
    OR day_of_week <> EXTRACT(DOW FROM date_day)