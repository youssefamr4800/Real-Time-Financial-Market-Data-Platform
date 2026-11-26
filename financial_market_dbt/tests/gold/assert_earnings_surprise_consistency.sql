SELECT *
FROM {{ ref('fact_earnings') }}
WHERE ABS(surprise - (actual - estimate)) > 0.00001