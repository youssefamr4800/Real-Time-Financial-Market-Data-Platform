
SELECT *
FROM {{ ref('fact_recommendations') }}
WHERE
    total_recommendations <>
        strong_buy + buy + hold + sell + strong_sell

    OR bullish_recommendations <> strong_buy + buy

    OR bearish_recommendations <> sell + strong_sell
