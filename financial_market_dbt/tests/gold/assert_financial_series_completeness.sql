WITH source_counts AS (
    SELECT
        COUNT(*) AS total_records,
        SUM(
            CASE WHEN s.metric_value IS NULL THEN 1 ELSE 0 END
        ) AS missing_values
    FROM {{ ref('stg_basic_financial_series') }} s
    INNER JOIN {{ ref('dim_companies') }} c
        ON s.ticker = c.ticker
       AND c.is_current = TRUE
),

gold_counts AS (
    SELECT
        COUNT(*) AS total_records,
        SUM(
            CASE WHEN metric_value IS NULL THEN 1 ELSE 0 END
        ) AS missing_values
    FROM {{ ref('fact_basic_financial_series') }}
)

SELECT
    source_counts.total_records AS source_records,
    gold_counts.total_records AS gold_records,
    source_counts.missing_values AS source_missing_values,
    gold_counts.missing_values AS gold_missing_values

FROM source_counts
CROSS JOIN gold_counts

WHERE
    source_counts.total_records <> gold_counts.total_records
    OR source_counts.missing_values <> gold_counts.missing_values