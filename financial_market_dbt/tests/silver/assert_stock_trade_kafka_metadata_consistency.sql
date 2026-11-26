
SELECT *
FROM {{ ref('stg_stock_trades') }}
WHERE
    (
        kafka_topic IS NOT NULL
        OR kafka_partition IS NOT NULL
        OR kafka_offset IS NOT NULL
    )
    AND (
        kafka_topic IS NULL
        OR kafka_partition IS NULL
        OR kafka_offset IS NULL
    )
