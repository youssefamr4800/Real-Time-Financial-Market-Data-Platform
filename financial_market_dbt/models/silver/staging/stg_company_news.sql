WITH source_data AS (
    SELECT
        payload.metadata.symbol::VARCHAR AS ticker,
        payload.metadata.batch_id::VARCHAR AS batch_id,
        payload.metadata.source::VARCHAR AS source,
        payload.metadata.endpoint::VARCHAR AS endpoint,
        payload.metadata.ingestion_timestamp::TIMESTAMPTZ AS ingestion_timestamp,
        payload.data AS articles,
        loaded_at
    FROM {{ source('finnhub', 'company_news') }}
),

expanded_news AS (
    SELECT
        s.ticker,
        s.batch_id,
        s.source,
        s.endpoint,
        s.ingestion_timestamp,
        s.loaded_at,

        article.id::BIGINT AS article_id,
        article.category::VARCHAR AS category,

        article.datetime::BIGINT AS published_at_seconds,
        {{ convert_epoch_timestamp('article.datetime::BIGINT', 'seconds') }} AS published_at,

        article.headline::VARCHAR AS headline,
        article.image::VARCHAR AS image_url,
        article.related::VARCHAR AS related_ticker,
        article.source::VARCHAR AS publisher,
        article.summary::VARCHAR AS summary,
        article.url::VARCHAR AS article_url

    FROM source_data AS s,
         s.articles AS article
)

SELECT *
FROM expanded_news