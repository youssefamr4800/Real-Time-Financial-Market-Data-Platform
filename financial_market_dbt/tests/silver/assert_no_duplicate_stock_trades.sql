
SELECT
    symbol,
    trade_timestamp_ms,
    price,
    volume,
    trade_conditions,
    COUNT(*) AS duplicate_count

FROM {{ ref('stg_stock_trades') }}

GROUP BY
    symbol,
    trade_timestamp_ms,
    price,
    volume,
    trade_conditions

HAVING COUNT(*) > 1
