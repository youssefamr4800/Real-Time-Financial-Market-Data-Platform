SELECT
    ticker,
    COUNT(*) AS occurrences
FROM {{ ref('stg_company_profiles') }}
GROUP BY ticker
HAVING COUNT(*) > 1