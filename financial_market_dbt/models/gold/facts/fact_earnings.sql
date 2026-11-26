
WITH earnings AS (

    SELECT *
    FROM {{ ref('stg_earnings') }}

),

current_companies AS (

    SELECT
        company_key,
        ticker
    FROM {{ ref('dim_companies') }}
    WHERE is_current = TRUE

),

dates AS (

    SELECT
        date_key,
        date_day
    FROM {{ ref('dim_dates') }}

),

joined AS (

    SELECT
        c.company_key,
        d.date_key,

        e.ticker,
        e.period,
        e.fiscal_year,
        e.fiscal_quarter,

        e.estimate,
        e.actual,
        e.surprise,
        e.surprise_percent,

        e.batch_id,
        e.source,
        e.endpoint,
        e.ingestion_timestamp,
        e.loaded_at,

        e.is_valid,
        e.quality_errors

    FROM earnings AS e

    LEFT JOIN current_companies AS c
        ON e.ticker = c.ticker

    LEFT JOIN dates AS d
        ON e.period = d.date_day

),

final AS (

    SELECT
        MD5(
            COALESCE(ticker, '') || '|' ||
            COALESCE(TO_CHAR(period, 'YYYY-MM-DD'), '')
        ) AS earnings_key,

        *
    FROM joined

)

SELECT *
FROM final
