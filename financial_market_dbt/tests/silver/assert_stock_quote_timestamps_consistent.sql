SELECT *
FROM {{ ref('stg_stock_quotes') }}
WHERE
    quote_timestamp <>
        (
            TIMESTAMP '1970-01-01 00:00:00'
            + quote_timestamp_seconds * INTERVAL '1 SECOND'
        )
    OR quote_timestamp <> event_timestamp