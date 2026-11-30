
WITH source_data AS (
    SELECT
        ticker,
        data_ticker,
        batch_id,
        source,
        endpoint,
        ingestion_timestamp,
        loaded_at,
        period,
        strong_buy,
        buy,
        hold,
        sell,
        strong_sell,
        is_valid,
        quality_errors
    FROM {{ ref('stg_recommendations') }}
),

recommendation_metrics AS (
    SELECT
        *,
        strong_buy + buy AS bullish_recommendations,
        sell + strong_sell AS bearish_recommendations,

        strong_buy + buy + hold + sell + strong_sell
            AS total_recommendations

    FROM source_data
),


final AS (
    SELECT
        MD5(
            recommendations.ticker || '|' ||
            recommendations.period::VARCHAR || '|' ||
            recommendations.batch_id
        ) AS recommendation_key,

        company.company_key,
        dates.date_key,

        recommendations.ticker,
        recommendations.data_ticker,
        recommendations.period,

        recommendations.strong_buy,
        recommendations.buy,
        recommendations.hold,
        recommendations.sell,
        recommendations.strong_sell,

        recommendations.bullish_recommendations,
        recommendations.bearish_recommendations,
        recommendations.total_recommendations,

        ROUND(
            recommendations.bullish_recommendations::DECIMAL(18, 6)
            / NULLIF(recommendations.total_recommendations, 0) * 100,
            2
        ) AS bullish_percentage,

        ROUND(
            (
                recommendations.bullish_recommendations
                - recommendations.bearish_recommendations
            )::DECIMAL(18, 6)
            / NULLIF(recommendations.total_recommendations, 0),
            4
        ) AS sentiment_score,

        recommendations.batch_id,
        recommendations.source,
        recommendations.endpoint,
        recommendations.ingestion_timestamp,
        recommendations.loaded_at,
        recommendations.is_valid,
        recommendations.quality_errors

    FROM recommendation_metrics AS recommendations

    INNER JOIN {{ ref('dim_companies') }} AS company
        ON recommendations.ticker = company.ticker
        AND company.is_current = TRUE

    LEFT JOIN {{ ref('dim_dates') }} AS dates
        ON recommendations.period = dates.date_day
)


SELECT *
FROM final
