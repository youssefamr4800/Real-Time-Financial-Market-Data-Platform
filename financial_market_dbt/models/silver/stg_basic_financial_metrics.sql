
WITH source_data AS (

    SELECT
        payload.metadata.symbol::VARCHAR AS ticker,
        payload.metadata.batch_id::VARCHAR AS batch_id,
        payload.metadata.source::VARCHAR AS source,
        payload.metadata.endpoint::VARCHAR AS endpoint,
        payload.metadata.ingestion_timestamp::TIMESTAMPTZ
            AS ingestion_timestamp,

        payload.data.metric AS metrics,

        loaded_at

    FROM {{ source('finnhub', 'basic_financials') }}

),

unpivoted_metrics AS (

    SELECT
        s.ticker,
        s.batch_id,
        s.source,
        s.endpoint,
        s.ingestion_timestamp,
        s.loaded_at,

        metric_name::VARCHAR AS metric_name,
        metric_value,

        JSON_TYPEOF(metric_value) AS metric_value_type

    FROM source_data AS s,
         UNPIVOT s.metrics AS metric_value AT metric_name

),

typed_metrics AS (

    SELECT
        ticker,
        batch_id,
        source,
        endpoint,
        ingestion_timestamp,
        loaded_at,

        metric_name,

        metric_value::VARCHAR AS metric_value,

        CASE
            WHEN metric_value_type = 'number'
                THEN metric_value::DECIMAL(20, 6)
            ELSE NULL
        END AS metric_value_numeric,

        metric_value_type

    FROM unpivoted_metrics

)

SELECT *
FROM typed_metrics
