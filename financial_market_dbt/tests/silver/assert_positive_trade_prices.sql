SELECT *
FROM {{ ref('stg_stock_trades') }}
WHERE price <= 0