SELECT
    ticker,
    period,
    batch_id,
    COUNT(*) AS duplicate_count

FROM {{ ref('stg_earnings') }}

GROUP BY
    ticker,
    period,
    batch_id

HAVING COUNT(*) > 1