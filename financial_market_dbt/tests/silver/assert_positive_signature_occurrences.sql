SELECT *
FROM {{ ref('stg_stock_trades') }}
WHERE signature_occurrences < 1