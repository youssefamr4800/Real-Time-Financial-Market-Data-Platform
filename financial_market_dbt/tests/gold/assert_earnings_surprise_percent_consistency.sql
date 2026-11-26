SELECT *
FROM {{ ref('fact_earnings') }}
WHERE ABS(estimate) > 0.000001
  AND ABS(
      surprise_percent -
      ((actual - estimate) / ABS(estimate) * 100)
  ) > 0.01