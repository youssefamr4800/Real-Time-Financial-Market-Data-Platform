
WITH source_data AS (
    SELECT
        ticker,
        batch_id,
        source,
        endpoint,
        ingestion_timestamp,
        loaded_at,
        period_type,
        metric_name,
        period,
        metric_value_type,
        metric_value
    FROM {{ ref('stg_basic_financial_series') }}
),


final AS (
    SELECT
        MD5(
            source_data.ticker || '|' ||
            source_data.period_type || '|' ||
            source_data.metric_name || '|' ||
            source_data.period::VARCHAR || '|' ||
            source_data.batch_id
        ) AS financial_series_key,

        company.company_key,
        dates.date_key,

        source_data.ticker,
        source_data.period_type,
        source_data.metric_name,
        source_data.period,
        source_data.metric_value,
        source_data.metric_value_type,
        source_data.batch_id,
        source_data.source,
        source_data.endpoint,
        source_data.ingestion_timestamp,
        source_data.loaded_at

    FROM source_data

    INNER JOIN {{ ref('dim_companies') }} AS company
        ON source_data.ticker = company.ticker
        AND company.is_current = TRUE

    LEFT JOIN {{ ref('dim_dates') }} AS dates
        ON source_data.period = dates.date_day
)


SELECT *
FROM final
