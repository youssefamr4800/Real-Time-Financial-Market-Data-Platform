
WITH source_data AS (
    SELECT
        UPPER(TRIM(payload.metadata.symbol::VARCHAR)) AS symbol,
        payload.data.c::DECIMAL(18, 6) AS current_price,
        payload.data.d::DECIMAL(18, 6) AS change,
        payload.data.dp::DECIMAL(18, 6) AS change_percent,
        payload.data.h::DECIMAL(18, 6) AS high_price,
        payload.data.l::DECIMAL(18, 6) AS low_price,
        payload.data.o::DECIMAL(18, 6) AS open_price,
        payload.data.pc::DECIMAL(18, 6) AS previous_close,
        payload.data.t::BIGINT AS quote_timestamp_seconds,
        payload.metadata.source::VARCHAR AS source,
        payload.metadata.endpoint::VARCHAR AS endpoint,
        payload.metadata.batch_id::VARCHAR AS batch_id,
        payload.metadata.event_timestamp::TIMESTAMP AS event_timestamp,
        payload.metadata.ingestion_timestamp::TIMESTAMP AS ingestion_timestamp,
        payload.quality.is_valid::BOOLEAN AS is_valid,
        payload.quality.errors AS quality_errors,
        loaded_at
    FROM {{ source('finnhub', 'stock_quotes') }}
),

standardized AS (
    SELECT
        *,
        {{ convert_epoch_timestamp(
            'quote_timestamp_seconds',
            'seconds'
        ) }} AS quote_timestamp
    FROM source_data
),

ranked AS (
    SELECT
        *,
        {{ deduplication_window_functions(
            ['symbol', 'quote_timestamp'],
            ['ingestion_timestamp DESC', 'loaded_at DESC']
        ) }}
    FROM standardized
)

SELECT *
FROM ranked
WHERE duplicate_rank = 1
