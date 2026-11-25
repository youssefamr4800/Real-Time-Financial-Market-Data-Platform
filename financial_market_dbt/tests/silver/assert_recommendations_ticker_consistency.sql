SELECT *
FROM {{ ref('stg_recommendations') }}
WHERE ticker <> data_ticker
   OR ticker IS NULL
   OR data_ticker IS NULL