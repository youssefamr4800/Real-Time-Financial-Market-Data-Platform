
SELECT *
FROM {{ ref('fact_stock_trades') }}

WHERE
    (
        record_identity_type = 'kafka_offset'
        AND (
            kafka_topic IS NULL
            OR kafka_partition IS NULL
            OR kafka_offset IS NULL
        )
    )

    OR

    (
        record_identity_type = 'legacy_fallback'
        AND kafka_topic IS NOT NULL
        AND kafka_partition IS NOT NULL
        AND kafka_offset IS NOT NULL
    )
