SELECT *
FROM {{ ref('fact_stock_quotes') }}

WHERE
    current_price <= 0

    OR high_price < low_price

    OR (
        previous_close IS NOT NULL
        AND change IS NOT NULL
        AND ABS(
            change - (current_price - previous_close)
        ) > 0.01
    )

    OR (
        change_percent IS NOT NULL
        AND previous_close > 0
        AND ABS(
            change_percent -
            (
                (current_price - previous_close)
                / previous_close * 100
            )
        ) > 0.01
    )