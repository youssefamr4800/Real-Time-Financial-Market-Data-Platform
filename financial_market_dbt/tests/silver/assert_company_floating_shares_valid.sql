{{ config(severity='warn') }}

SELECT *
FROM {{ ref('stg_company_profiles') }}
WHERE floating_shares > shares_outstanding