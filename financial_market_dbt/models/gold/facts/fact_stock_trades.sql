
WITH trades AS (

    SELECT *
    FROM {{ ref('stg_stock_trades') }}

),

identified_trades AS (

    SELECT
        *,

        CASE
            WHEN kafka_topic IS NULL
              OR kafka_partition IS NULL
              OR kafka_offset IS NULL

            THEN ROW_NUMBER() OVER (
                PARTITION BY
                    trade_signature,
                    ingestion_timestamp,
                    loaded_at
                ORDER BY
                    symbol,
                    trade_timestamp_ms,
                    price,
                    volume,
                    trade_conditions
            )

        END AS legacy_occurrence_number

    FROM trades

),

current_companies AS (

    SELECT
        company_key,
        ticker

    FROM {{ ref('dim_companies') }}

    WHERE is_current = TRUE

),

dates AS (

    SELECT
        date_key,
        date_day

    FROM {{ ref('dim_dates') }}

),

joined AS (

    SELECT
        t.symbol AS ticker,

        c.company_key,
        d.date_key,

        -- Business-level identity
        t.trade_signature,

        -- Kafka-level identity
        t.kafka_topic,
        t.kafka_partition,
        t.kafka_offset,

        -- Legacy identity
        t.legacy_occurrence_number,

        -- Trade attributes
        t.trade_timestamp,
        t.trade_timestamp_ms,

        t.price,
        t.volume,

        t.price * t.volume AS trade_value,

        t.trade_conditions,

        -- Ingestion metadata
        t.ingestion_timestamp,
        t.loaded_at,

        -- Duplicate investigation flags
        t.signature_occurrences,
        t.has_repeated_signature,
        t.is_potential_duplicate

    FROM identified_trades AS t

    LEFT JOIN current_companies AS c
        ON t.symbol = c.ticker

    LEFT JOIN dates AS d
        ON CAST(t.trade_timestamp AS DATE) = d.date_day

),

final AS (

    SELECT

        CASE

            WHEN kafka_topic IS NOT NULL
             AND kafka_partition IS NOT NULL
             AND kafka_offset IS NOT NULL

            THEN MD5(
                kafka_topic || '|' ||
                kafka_partition::VARCHAR || '|' ||
                kafka_offset::VARCHAR || '|' ||
                ticker || '|' ||
                trade_timestamp_ms::VARCHAR
            )

            ELSE MD5(
                COALESCE(trade_signature, '') || '|' ||
                COALESCE(
                    TO_CHAR(
                        ingestion_timestamp,
                        'YYYY-MM-DD HH24:MI:SS.US'
                    ),
                    ''
                ) || '|' ||
                COALESCE(
                    TO_CHAR(
                        loaded_at,
                        'YYYY-MM-DD HH24:MI:SS.US'
                    ),
                    ''
                ) || '|' ||
                COALESCE(
                    legacy_occurrence_number::VARCHAR,
                    ''
                )
            )

        END AS trade_record_key,

        CASE

            WHEN kafka_topic IS NOT NULL
             AND kafka_partition IS NOT NULL
             AND kafka_offset IS NOT NULL

            THEN 'kafka_offset'

            ELSE 'legacy_fallback'

        END AS record_identity_type,

        company_key,
        ticker,
        date_key,

        trade_timestamp,
        trade_timestamp_ms,

        price,
        volume,
        trade_value,

        trade_conditions,

        -- Business-level identity
        trade_signature,
        signature_occurrences,
        has_repeated_signature,
        is_potential_duplicate,

        -- Kafka-level identity
        kafka_topic,
        kafka_partition,
        kafka_offset,

        -- Legacy identity
        legacy_occurrence_number,

        -- Ingestion metadata
        ingestion_timestamp,
        loaded_at

    FROM joined

)

SELECT *
FROM final
