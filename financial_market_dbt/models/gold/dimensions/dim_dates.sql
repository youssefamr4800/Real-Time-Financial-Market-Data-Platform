
WITH RECURSIVE date_spine (date_day) AS (

    SELECT DATE '1985-01-01'

    UNION ALL

    SELECT DATEADD(day, 1, date_day)::DATE
    FROM date_spine
    WHERE date_day < DATE '2035-12-31'

),

date_attributes AS (

    SELECT
        date_day,

        EXTRACT(YEAR FROM date_day)::INTEGER AS year,
        EXTRACT(QUARTER FROM date_day)::INTEGER AS quarter,
        EXTRACT(MONTH FROM date_day)::INTEGER AS month,
        EXTRACT(WEEK FROM date_day)::INTEGER AS week_of_year,

        EXTRACT(DAY FROM date_day)::INTEGER AS day_of_month,
        EXTRACT(DOY FROM date_day)::INTEGER AS day_of_year,
        EXTRACT(DOW FROM date_day)::INTEGER AS day_of_week,

        DATE_TRUNC('year', date_day)::DATE AS year_start_date,

        DATEADD(
            day,
            -1,
            DATEADD(year, 1, DATE_TRUNC('year', date_day))
        )::DATE AS year_end_date,

        DATE_TRUNC('quarter', date_day)::DATE AS quarter_start_date,

        DATEADD(
            day,
            -1,
            DATEADD(quarter, 1, DATE_TRUNC('quarter', date_day))
        )::DATE AS quarter_end_date,

        DATE_TRUNC('month', date_day)::DATE AS month_start_date,
        LAST_DAY(date_day)::DATE AS month_end_date,

        DATE_TRUNC('week', date_day)::DATE AS week_start_date,

        DATEADD(
            day,
            6,
            DATE_TRUNC('week', date_day)
        )::DATE AS week_end_date

    FROM date_spine

),

final AS (

    SELECT
        -- Primary key
        TO_CHAR(date_day, 'YYYYMMDD')::INTEGER AS date_key,
        date_day,

        -- Year attributes
        year,
        year_start_date,
        year_end_date,

        -- Quarter attributes
        quarter,
        'Q' || quarter::VARCHAR AS quarter_name,
        year || '-Q' || quarter::VARCHAR AS year_quarter,
        quarter_start_date,
        quarter_end_date,

        -- Month attributes
        month,
        TRIM(TO_CHAR(date_day, 'Month')) AS month_name,
        TRIM(TO_CHAR(date_day, 'Mon')) AS month_short_name,
        TO_CHAR(date_day, 'YYYY-MM') AS year_month,
        year * 100 + month AS year_month_number,
        month_start_date,
        month_end_date,

        -- Week attributes
        week_of_year,
        week_start_date,
        week_end_date,

        -- Day attributes
        day_of_month,
        day_of_year,
        day_of_week,
        TRIM(TO_CHAR(date_day, 'Day')) AS day_name,
        TRIM(TO_CHAR(date_day, 'Dy')) AS day_short_name,

        -- Calendar flags
        day_of_week IN (0, 6) AS is_weekend,
        day_of_week NOT IN (0, 6) AS is_weekday,

        date_day = month_start_date AS is_month_start,
        date_day = month_end_date AS is_month_end,

        date_day = quarter_start_date AS is_quarter_start,
        date_day = quarter_end_date AS is_quarter_end,

        date_day = year_start_date AS is_year_start,
        date_day = year_end_date AS is_year_end,

        -- Leap year
        (
            MOD(year, 400) = 0
            OR (
                MOD(year, 4) = 0
                AND MOD(year, 100) <> 0
            )
        ) AS is_leap_year

    FROM date_attributes

)

SELECT *
FROM final
