SELECT *
FROM {{ ref('stg_stock_trades') }}
WHERE volume <= 0