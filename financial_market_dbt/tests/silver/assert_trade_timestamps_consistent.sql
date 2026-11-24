SELECT *
FROM {{ ref('stg_stock_trades') }}
WHERE
    trade_timestamp <>
        (
            TIMESTAMP '1970-01-01 00:00:00'
            + trade_timestamp_ms * INTERVAL '0.001 SECOND'
        )
    OR trade_timestamp <> event_timestamp