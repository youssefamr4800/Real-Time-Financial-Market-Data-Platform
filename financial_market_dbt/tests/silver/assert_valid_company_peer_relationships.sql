SELECT *
FROM {{ ref('stg_company_peers') }}
WHERE
    ticker IS NULL
    OR peer_ticker IS NULL
    OR ticker = ''
    OR peer_ticker = ''
    OR batch_id IS NULL