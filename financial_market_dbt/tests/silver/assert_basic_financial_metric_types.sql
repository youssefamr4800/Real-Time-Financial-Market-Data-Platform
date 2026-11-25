
SELECT *
FROM {{ ref('stg_basic_financial_metrics') }}
WHERE
    (
        metric_value_type = 'number'
        AND metric_value_numeric IS NULL
    )
    OR
    (
        metric_value_type IN ('string', 'null')
        AND metric_value_numeric IS NOT NULL
    )
