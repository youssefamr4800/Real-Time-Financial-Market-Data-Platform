
WITH expanded_earnings AS (

    SELECT
        UPPER(TRIM(
            b.payload.metadata.symbol::VARCHAR
        )) AS ticker,

        b.payload.metadata.batch_id::VARCHAR AS batch_id,

        b.payload.metadata.source::VARCHAR AS source,

        b.payload.metadata.endpoint::VARCHAR AS endpoint,

        b.payload.metadata.ingestion_timestamp::TIMESTAMPTZ
            AS ingestion_timestamp,

        LOWER_ATTRIBUTE_NAMES(earning) AS earning,

        b.payload.quality.is_valid::BOOLEAN AS is_valid,

        b.payload.quality.errors AS quality_errors,

        b.loaded_at

    FROM {{ source('finnhub', 'earnings') }} AS b,
         b.payload.data AS earning

),

typed_earnings AS (

    SELECT
        ticker,
        batch_id,
        source,
        endpoint,
        ingestion_timestamp,
        loaded_at,

        UPPER(TRIM(earning.symbol::VARCHAR)) AS data_ticker,

        earning.period::DATE AS period,

        earning.year::INTEGER AS fiscal_year,

        CASE
            WHEN earning.quarter::INTEGER BETWEEN 1 AND 4
                THEN earning.quarter::INTEGER
            ELSE NULL
        END AS fiscal_quarter,

        earning.estimate::DECIMAL(18, 6) AS estimate,

        earning.actual::DECIMAL(18, 6) AS actual,

        earning.surprise::DECIMAL(18, 6) AS surprise,

        earning.surprisepercent::DECIMAL(18, 6)
            AS surprise_percent,

        is_valid,
        quality_errors

    FROM expanded_earnings

),

valid_earnings AS (

    SELECT *
    FROM typed_earnings
    WHERE is_valid = TRUE
      AND ticker IS NOT NULL
      AND data_ticker = ticker

),

ranked_earnings AS (

    SELECT
        *,

        {{ deduplication_window_functions(
            ['ticker', 'period'],
            [
                "CASE WHEN actual IS NOT NULL AND estimate IS NOT NULL THEN 1 WHEN actual IS NOT NULL THEN 2 ELSE 3 END",
                'ingestion_timestamp DESC',
                'loaded_at DESC'
            ]
        ) }}

    FROM valid_earnings

)

SELECT *
FROM ranked_earnings
WHERE duplicate_rank = 1
