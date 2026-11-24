
WITH source_data AS (

    SELECT
        UPPER(TRIM(payload.data.symbol::VARCHAR)) AS symbol,
        payload.data.price::DECIMAL(18, 6) AS price,
        payload.data.volume::INTEGER AS volume,

        payload.data.trade_timestamp::BIGINT AS trade_timestamp_ms,
        payload.data.trade_conditions AS trade_conditions,

        payload.metadata.source::VARCHAR AS source,
        payload.metadata.endpoint::VARCHAR AS endpoint,
        payload.metadata.event_timestamp::TIMESTAMP AS event_timestamp,
        payload.metadata.ingestion_timestamp::TIMESTAMP AS ingestion_timestamp,

        loaded_at

    FROM {{ source('finnhub', 'stock_trades') }}

),

signature_data AS (

    SELECT
        *,
        JSON_SERIALIZE(trade_conditions) AS trade_conditions_signature

    FROM source_data

),

ranked AS (

    SELECT
        *,

        {{ deduplication_window_functions(['symbol','trade_timestamp_ms','price','volume','trade_conditions_signature'],
                                        ['ingestion_timestamp ASC','loaded_at ASC']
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

    source,
    endpoint,
    event_timestamp,
    ingestion_timestamp,
    loaded_at,

    signature_occurrences,
    signature_occurrences > 1 AS has_repeated_signature

FROM ranked

WHERE duplicate_rank = 1
