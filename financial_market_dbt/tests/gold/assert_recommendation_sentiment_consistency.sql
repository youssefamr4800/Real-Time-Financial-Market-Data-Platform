
SELECT *
FROM {{ ref('fact_recommendations') }}
WHERE
    ABS(
        sentiment_score -
        (
            (bullish_recommendations - bearish_recommendations)::DECIMAL(18, 6)
            / NULLIF(total_recommendations, 0)
        )
    ) > 0.0001

    OR ABS(
        bullish_percentage -
        (
            bullish_recommendations::DECIMAL(18, 6)
            / NULLIF(total_recommendations, 0) * 100
        )
    ) > 0.01
