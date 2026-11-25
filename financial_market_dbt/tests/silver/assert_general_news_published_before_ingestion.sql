SELECT *
FROM {{ ref('stg_general_news') }}
WHERE published_at > ingestion_timestamp