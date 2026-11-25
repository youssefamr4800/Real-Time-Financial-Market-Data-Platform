SELECT *
FROM {{ ref('stg_earnings') }}
WHERE ticker IS NULL
   OR data_ticker IS NULL
   OR ticker <> data_ticker