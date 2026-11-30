
WITH normalized_source AS (
    SELECT
        LOWER_ATTRIBUTE_NAMES(payload.data) AS data,

        payload.metadata.source::VARCHAR AS source,
        payload.metadata.endpoint::VARCHAR AS endpoint,
        payload.metadata.batch_id::VARCHAR AS batch_id,
        payload.metadata.event_timestamp::TIMESTAMP AS event_timestamp,
        payload.metadata.ingestion_timestamp::TIMESTAMP
            AS ingestion_timestamp,

        payload.quality.is_valid::BOOLEAN AS is_valid,
        payload.quality.errors AS quality_errors,

        loaded_at

    FROM {{ source('finnhub', 'company_profiles') }}
),

source_data AS (
    SELECT
        UPPER(TRIM(data.ticker::VARCHAR)) AS ticker,
        TRIM(data.name::VARCHAR) AS company_name,
        UPPER(TRIM(data.country::VARCHAR)) AS country,
        UPPER(TRIM(data.currency::VARCHAR)) AS currency,
        UPPER(TRIM(data.estimatecurrency::VARCHAR))
            AS estimate_currency,
        TRIM(data.exchange::VARCHAR) AS exchange,
        NULLIF(TRIM(data.ipo::VARCHAR), '')::DATE AS ipo_date,

        data.marketcapitalization::DECIMAL(20, 6)
            AS market_capitalization,
        data.shareoutstanding::DECIMAL(20, 6)
            AS shares_outstanding,
        data.floatingshare::DECIMAL(20, 6)
            AS floating_shares,

        TRIM(data.logo::VARCHAR) AS logo_url,
        TRIM(data.finnhubindustry::VARCHAR) AS industry,
        TRIM(data.phone::VARCHAR) AS phone,
        TRIM(data.weburl::VARCHAR) AS website_url,

        source,
        endpoint,
        batch_id,
        event_timestamp,
        ingestion_timestamp,
        is_valid,
        quality_errors,
        loaded_at

    FROM normalized_source
    WHERE is_valid = TRUE
    AND NULLIF(TRIM(data.ticker::VARCHAR), '') IS NOT NULL
    AND NULLIF(TRIM(data.name::VARCHAR), '') IS NOT NULL
),

ranked AS (
    SELECT
        *,
        {{ deduplication_window_functions(
            ['ticker'],
            ['ingestion_timestamp DESC', 'loaded_at DESC']
        ) }}

    FROM source_data
)

SELECT
    ticker,
    company_name,
    country,
    currency,
    estimate_currency,
    exchange,
    ipo_date,
    market_capitalization,
    shares_outstanding,
    floating_shares,
    logo_url,
    industry,
    phone,
    website_url,
    source,
    endpoint,
    batch_id,
    event_timestamp,
    ingestion_timestamp,
    is_valid,
    quality_errors,
    loaded_at,

    signature_occurrences AS source_record_count,
    signature_occurrences > 1 AS has_repeated_records

FROM ranked
WHERE duplicate_rank = 1
