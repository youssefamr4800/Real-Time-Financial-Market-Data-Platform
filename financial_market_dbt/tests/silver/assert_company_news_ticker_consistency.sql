SELECT *
FROM {{ ref('stg_company_news') }}
WHERE ticker <> related_ticker
   OR ticker IS NULL
   OR related_ticker IS NULL