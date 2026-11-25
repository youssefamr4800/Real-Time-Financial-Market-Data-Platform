SELECT *
FROM {{ ref('stg_general_news') }}
WHERE article_id <= 0