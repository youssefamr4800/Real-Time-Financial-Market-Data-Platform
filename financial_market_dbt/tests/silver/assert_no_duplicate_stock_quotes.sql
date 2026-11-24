SELECT
    symbol,
    quote_timestamp,
    COUNT(*) AS occurrences

FROM {{ ref('stg_stock_quotes') }}

GROUP BY
    symbol,
    quote_timestamp

HAVING COUNT(*) > 1