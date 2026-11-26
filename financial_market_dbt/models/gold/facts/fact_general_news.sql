WITH general_news AS (
    SELECT
        article_id,
        category,
        published_at,
        headline,
        image_url,
        publisher,
        summary,
        article_url,
        batch_id,
        source,
        endpoint,
        ingestion_timestamp,
        loaded_at
    FROM {{ ref('stg_general_news') }}
),

enriched_news AS (
    SELECT
        dates.date_key,

        news.article_id,
        news.category,
        news.published_at,
        news.headline,
        news.image_url,
        news.publisher,
        news.summary,
        news.article_url,
        news.batch_id,
        news.source,
        news.endpoint,
        news.ingestion_timestamp,
        news.loaded_at

    FROM general_news AS news

    LEFT JOIN {{ ref('dim_dates') }} AS dates
        ON CAST(news.published_at AS DATE) = dates.date_day
)

SELECT
    MD5(
        article_id::VARCHAR || '|' ||
        batch_id
    ) AS general_news_key,

    date_key,
    article_id,
    category,
    published_at,
    headline,
    image_url,
    publisher,
    summary,
    article_url,
    batch_id,
    source,
    endpoint,
    ingestion_timestamp,
    loaded_at

FROM enriched_news