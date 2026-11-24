SELECT *
FROM {{ ref('stg_company_profiles') }}
WHERE
    shares_outstanding < 0
    OR floating_shares < 0