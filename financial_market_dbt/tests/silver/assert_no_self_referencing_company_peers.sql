SELECT *
FROM {{ ref('stg_company_peers') }}
WHERE ticker = peer_ticker