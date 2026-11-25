SELECT
    ticker,
    period,
    batch_id,
    COUNT(*) AS occurrences
FROM {{ ref('stg_recommendations') }}
GROUP BY
    ticker,
    period,
    batch_id
HAVING COUNT(*) > 1