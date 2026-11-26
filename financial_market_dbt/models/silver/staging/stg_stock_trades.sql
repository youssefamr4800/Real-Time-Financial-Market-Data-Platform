
WITH source_data AS (

    SELECT
        UPPER(TRIM(payload.data.symbol::VARCHAR)) AS symbol,

        payload.data.price::DECIMAL(18, 6) AS price,
        payload.data.volume::INTEGER AS volume,

        payload.data.trade_timestamp::BIGINT AS trade_timestamp_ms,
        payload.data.trade_conditions AS trade_conditions,

        payload.metadata.source::VARCHAR AS source,
        payload.metadata.endpoint::VARCHAR AS endpoint,

        payload.kafka_metadata.topic::VARCHAR AS kafka_topic,
        payload.kafka_metadata.partition::INTEGER AS kafka_partition,
        payload.kafka_metadata.offset::BIGINT AS kafka_offset,

        payload.metadata.event_timestamp::TIMESTAMP AS event_timestamp,
        payload.metadata.ingestion_timestamp::TIMESTAMP AS ingestion_timestamp,

        loaded_at

    FROM {{ source('finnhub', 'stock_trades') }}

),

signature_data AS (

    SELECT
        *,

        JSON_SERIALIZE(trade_conditions) AS trade_conditions_signature,

        MD5(
            COALESCE(symbol, '') || '|' ||
            COALESCE(trade_timestamp_ms::VARCHAR, '') || '|' ||
            COALESCE(price::VARCHAR, '') || '|' ||
            COALESCE(volume::VARCHAR, '') || '|' ||
            COALESCE(JSON_SERIALIZE(trade_conditions), '')
        ) AS trade_signature

    FROM source_data

),

ranked AS (

    SELECT
        *,

        {{ deduplication_window_functions(
            ['trade_signature'],
            ['ingestion_timestamp ASC', 'loaded_at ASC']
        ) }}

    FROM signature_data

)

SELECT
    symbol,

    price,
    volume,

    {{ convert_epoch_timestamp('trade_timestamp_ms', 'milliseconds') }}
        AS trade_timestamp,

    trade_timestamp_ms,
    trade_conditions,

    trade_signature,

    source,
    endpoint,

    kafka_topic,
    kafka_partition,
    kafka_offset,    

    event_timestamp,
    ingestion_timestamp,
    loaded_at,

    signature_occurrences,

    signature_occurrences > 1 AS has_repeated_signature,

    duplicate_rank > 1 AS is_potential_duplicate

FROM ranked
