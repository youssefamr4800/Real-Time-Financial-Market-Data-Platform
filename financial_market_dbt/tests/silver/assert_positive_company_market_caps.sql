SELECT *
FROM {{ ref('stg_company_profiles') }}
WHERE market_capitalization < 0