WITH source_data AS (
    SELECT
        payload.metadata.symbol::VARCHAR AS ticker,
        payload.metadata.batch_id::VARCHAR AS batch_id,
        payload.metadata.source::VARCHAR AS source,
        payload.metadata.endpoint::VARCHAR AS endpoint,
        payload.metadata.ingestion_timestamp::TIMESTAMPTZ AS ingestion_timestamp,
        payload.quality.is_valid::BOOLEAN AS is_valid,
        payload.quality.errors AS quality_errors,
        payload.data AS recommendations,
        loaded_at
    FROM {{ source('finnhub', 'recommendations') }}
),

expanded_recommendations AS (
    SELECT
        s.ticker,
        s.batch_id,
        s.source,
        s.endpoint,
        s.ingestion_timestamp,
        s.is_valid,
        s.quality_errors,
        s.loaded_at,
        LOWER_ATTRIBUTE_NAMES(recommendation) AS recommendation
    FROM source_data AS s,
         s.recommendations AS recommendation
),

typed_recommendations AS (
    SELECT
        ticker,
        recommendation.symbol::VARCHAR AS data_ticker,
        batch_id,
        source,
        endpoint,
        ingestion_timestamp,
        loaded_at,

        recommendation.period::DATE AS period,

        recommendation.strongbuy::INTEGER AS strong_buy,
        recommendation.buy::INTEGER AS buy,
        recommendation.hold::INTEGER AS hold,
        recommendation.sell::INTEGER AS sell,
        recommendation.strongsell::INTEGER AS strong_sell,

        is_valid,
        quality_errors

    FROM expanded_recommendations
),

valid_recommendations AS (
    SELECT *
    FROM typed_recommendations
    WHERE is_valid = TRUE
      AND ticker IS NOT NULL
      AND data_ticker = ticker
)

SELECT *
FROM valid_recommendations