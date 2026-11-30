WITH company_news AS (
    SELECT
        news.ticker,
        news.article_id,
        news.batch_id,
        news.category,
        news.published_at,
        news.headline,
        news.image_url,
        news.related_ticker,
        news.publisher,
        news.summary,
        news.article_url,
        news.source,
        news.endpoint,
        news.ingestion_timestamp,
        news.loaded_at
    FROM {{ ref('stg_company_news') }} AS news
),

enriched_news AS (
    SELECT
        companies.company_key,
        dates.date_key,

        news.ticker,
        news.article_id,
        news.batch_id,
        news.category,
        news.published_at,
        news.headline,
        news.image_url,
        news.related_ticker,
        news.publisher,
        news.summary,
        news.article_url,
        news.source,
        news.endpoint,
        news.ingestion_timestamp,
        news.loaded_at

    FROM company_news AS news

    INNER JOIN {{ ref('dim_companies') }} AS companies
        ON news.ticker = companies.ticker
        AND companies.is_current = TRUE

    LEFT JOIN {{ ref('dim_dates') }} AS dates
        ON CAST(news.published_at AS DATE) = dates.date_day
)

SELECT
    MD5(
        ticker || '|' ||
        article_id::VARCHAR || '|' ||
        batch_id
    ) AS company_news_key,

    company_key,
    date_key,
    ticker,
    article_id,
    batch_id,
    category,
    published_at,
    headline,
    image_url,
    related_ticker,
    publisher,
    summary,
    article_url,
    source,
    endpoint,
    ingestion_timestamp,
    loaded_at

FROM enriched_news