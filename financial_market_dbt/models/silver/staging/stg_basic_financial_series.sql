
WITH source_data AS (

    SELECT
        payload.metadata.symbol::VARCHAR AS ticker,
        payload.metadata.batch_id::VARCHAR AS batch_id,
        payload.metadata.source::VARCHAR AS source,
        payload.metadata.endpoint::VARCHAR AS endpoint,
        payload.metadata.ingestion_timestamp::TIMESTAMPTZ
            AS ingestion_timestamp,

        payload.data.series AS series,

        loaded_at

    FROM {{ source('finnhub', 'basic_financials') }}

),

expanded_observations AS (

    SELECT
        s.ticker,
        s.batch_id,
        s.source,
        s.endpoint,
        s.ingestion_timestamp,
        s.loaded_at,

        period_type,
        metric_name,

        observation.period::DATE AS period,

        JSON_TYPEOF(observation.v) AS metric_value_type,

        observation.v::DECIMAL(20, 6) AS metric_value

    FROM source_data AS s,

         UNPIVOT s.series
         AS series_values AT period_type,

         UNPIVOT series_values
         AS metric_values AT metric_name,

         metric_values AS observation

)

SELECT *
FROM expanded_observations
