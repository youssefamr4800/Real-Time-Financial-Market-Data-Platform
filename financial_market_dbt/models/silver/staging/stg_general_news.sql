
WITH source_data AS (
    SELECT
        payload.metadata.batch_id::VARCHAR AS batch_id,
        payload.metadata.source::VARCHAR AS source,
        payload.metadata.endpoint::VARCHAR AS endpoint,
        payload.metadata.ingestion_timestamp::TIMESTAMPTZ
            AS ingestion_timestamp,

        payload.data AS article,
        loaded_at

    FROM {{ source('finnhub', 'general_news') }}
),

transformed AS (
    SELECT
        -- Ingestion metadata
        batch_id,
        source,
        endpoint,
        ingestion_timestamp,
        loaded_at,

        -- Article attributes
        article.id::BIGINT AS article_id,
        article.category::VARCHAR AS category,

        -- Publication timestamp
        article.datetime::BIGINT AS published_at_seconds,

        {{ convert_epoch_timestamp(
            'article.datetime::BIGINT',
            'seconds'
        ) }} AS published_at,

        -- Article content
        article.headline::VARCHAR AS headline,
        article.image::VARCHAR AS image_url,
        article.related::VARCHAR AS related_ticker,
        article.source::VARCHAR AS publisher,
        article.summary::VARCHAR AS summary,
        article.url::VARCHAR AS article_url

    FROM source_data
)

SELECT *
FROM transformed
WHERE article_id IS NOT NULL
