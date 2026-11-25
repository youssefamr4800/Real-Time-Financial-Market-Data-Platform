SELECT
    ticker,
    article_id,
    batch_id,
    COUNT(*) AS occurrences
FROM {{ ref('stg_company_news') }}
GROUP BY ticker, article_id, batch_id
HAVING COUNT(*) > 1