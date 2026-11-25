SELECT *
FROM {{ ref('stg_company_news') }}
WHERE article_id <= 0
   OR published_at_seconds <= 0
   OR published_at IS NULL
   OR article_url NOT LIKE 'https://%'