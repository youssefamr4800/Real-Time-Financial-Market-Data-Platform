SELECT *
FROM {{ ref('stg_earnings') }}
WHERE ABS(surprise - (actual - estimate)) > 0.0001