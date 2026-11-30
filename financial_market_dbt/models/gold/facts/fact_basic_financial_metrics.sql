
WITH metrics AS (

    SELECT *
    FROM {{ ref('stg_basic_financial_metrics') }}

),

current_companies AS (

    SELECT
        company_key,
        ticker
    FROM {{ ref('dim_companies') }}
    WHERE is_current = TRUE

),

joined AS (

    SELECT
        c.company_key,

        m.ticker,
        m.metric_name,
        m.metric_value,
        m.metric_value_numeric,
        m.metric_value_type,

        m.batch_id,
        m.source,
        m.endpoint,
        m.ingestion_timestamp,
        m.loaded_at

    FROM metrics AS m

    INNER JOIN current_companies AS c
        ON UPPER(TRIM(m.ticker)) = UPPER(TRIM(c.ticker))

),

final AS (

    SELECT
        MD5(
            COALESCE(ticker, '') || '|' ||
            COALESCE(metric_name, '') || '|' ||
            COALESCE(batch_id, '')
        ) AS financial_metric_key,

        *
    FROM joined

)

SELECT *
FROM final
