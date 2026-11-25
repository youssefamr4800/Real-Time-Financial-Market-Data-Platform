SELECT *
FROM {{ ref('dim_dates') }}

WHERE
    is_weekend <> (day_of_week IN (0, 6))
    OR is_weekday <> (day_of_week NOT IN (0, 6))