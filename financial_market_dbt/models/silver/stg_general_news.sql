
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
        article.source::VARCHAR AS publisher,
        article.summary::VARCHAR AS summary,
        article.url::VARCHAR AS article_url

    FROM source_data
),

ranked_news AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY article_id
            ORDER BY ingestion_timestamp DESC, loaded_at DESC
        ) AS row_num
    FROM transformed
    WHERE article_id IS NOT NULL
)

SELECT
    batch_id,
    source,
    endpoint,
    ingestion_timestamp,
    loaded_at,
    article_id,
    category,
    published_at_seconds,
    published_at,
    headline,
    image_url,
    publisher,
    summary,
    article_url
FROM ranked_news
WHERE row_num = 1
