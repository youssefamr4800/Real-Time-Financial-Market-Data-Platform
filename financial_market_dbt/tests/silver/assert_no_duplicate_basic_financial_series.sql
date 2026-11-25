SELECT
    ticker,
    period_type,
    metric_name,
    period,
    batch_id,
    COUNT(*) AS duplicate_count

FROM {{ ref('stg_basic_financial_series') }}

GROUP BY
    ticker,
    period_type,
    metric_name,
    period,
    batch_id

HAVING COUNT(*) > 1