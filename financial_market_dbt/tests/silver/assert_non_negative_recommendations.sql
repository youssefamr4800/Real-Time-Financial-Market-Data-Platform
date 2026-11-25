SELECT *
FROM {{ ref('stg_recommendations') }}
WHERE
    strong_buy < 0
    OR buy < 0
    OR hold < 0
    OR sell < 0
    OR strong_sell < 0