
SELECT
    ticker,
    batch_id,
    metric_name,
    COUNT(*) AS occurrences

FROM {{ ref('stg_basic_financial_metrics') }}

GROUP BY
    ticker,
    batch_id,
    metric_name

HAVING COUNT(*) > 1
