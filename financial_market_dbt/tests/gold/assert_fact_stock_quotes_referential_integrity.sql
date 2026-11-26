SELECT
    f.quote_key,
    f.company_key,
    f.date_key

FROM {{ ref('fact_stock_quotes') }} AS f

LEFT JOIN {{ ref('dim_companies') }} AS c
    ON f.company_key = c.company_key

LEFT JOIN {{ ref('dim_dates') }} AS d
    ON f.date_key = d.date_key

WHERE
    c.company_key IS NULL
    OR d.date_key IS NULL