
WITH quotes AS (

    SELECT *
    FROM {{ ref('stg_stock_quotes') }}
    WHERE is_valid = TRUE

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
        q.symbol AS ticker,
        c.company_key,
        d.date_key,

        q.quote_timestamp,

        q.current_price,
        q.change,
        q.change_percent,
        q.high_price,
        q.low_price,
        q.open_price,
        q.previous_close,

        q.batch_id,
        q.ingestion_timestamp

    FROM quotes AS q

    INNER JOIN current_companies AS c
        ON q.symbol = c.ticker

    LEFT JOIN dates AS d
        ON CAST(q.quote_timestamp AS DATE) = d.date_day

),

final AS (

    SELECT
        MD5(
            COALESCE(ticker, '') || '|' ||
            COALESCE(
                TO_CHAR(
                    quote_timestamp,
                    'YYYY-MM-DD HH24:MI:SS.US'
                ),
                ''
            )
        ) AS quote_key,

        company_key,
        ticker,
        date_key,

        quote_timestamp,

        current_price,
        change,
        change_percent,
        high_price,
        low_price,
        open_price,
        previous_close,

        batch_id,
        ingestion_timestamp

    FROM joined

)

SELECT *
FROM final
