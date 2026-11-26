SELECT
    ticker,
    quote_timestamp,
    COUNT(*) AS row_count

FROM {{ ref('fact_stock_quotes') }}

GROUP BY
    ticker,
    quote_timestamp

HAVING COUNT(*) > 1