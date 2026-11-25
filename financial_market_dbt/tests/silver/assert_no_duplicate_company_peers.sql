SELECT
    ticker,
    peer_ticker,
    batch_id,
    COUNT(*) AS occurrences
FROM {{ ref('stg_company_peers') }}
GROUP BY
    ticker,
    peer_ticker,
    batch_id
HAVING COUNT(*) > 1