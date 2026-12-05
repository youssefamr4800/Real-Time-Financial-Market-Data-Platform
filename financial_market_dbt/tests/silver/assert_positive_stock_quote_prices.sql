{{ config(severity='warn') }}

SELECT *
FROM {{ ref('stg_stock_quotes') }}
WHERE current_price <= 0