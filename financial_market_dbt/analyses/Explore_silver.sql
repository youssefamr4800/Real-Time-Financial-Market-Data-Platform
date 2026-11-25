CREATE SCHEMA IF NOT EXISTS bronze;

CREATE SCHEMA IF NOT EXISTS silver;

CREATE SCHEMA IF NOT EXISTS gold;


SELECT * FROM silver.stg_stock_trades;

SELECT
    symbol,
    price,
    volume,
    trade_value,
    ingestion_latency_ms
FROM silver.int_stock_trade_metrics
LIMIT 10;


-- Overall row count
SELECT COUNT(*) AS total_rows
FROM bronze.stock_trades;

-- Inspect 10 raw records
SELECT
    payload.metadata AS metadata,
    payload.data AS trade_data,
    loaded_at
FROM bronze.stock_trades
LIMIT 10;



SELECT
    payload.data.symbol::VARCHAR AS symbol,
    payload.data.trade_timestamp::BIGINT AS trade_timestamp_ms,
    COUNT(*) AS occurrences,
    COUNT(DISTINCT payload.data.price::VARCHAR) AS distinct_prices,
    COUNT(DISTINCT payload.data.volume::VARCHAR) AS distinct_volumes,
    COUNT(DISTINCT payload.data.trade_conditions::VARCHAR) AS distinct_conditions
FROM bronze.stock_trades
GROUP BY 1, 2
HAVING COUNT(*) > 1
ORDER BY occurrences DESC;






SELECT
    payload.data.symbol::VARCHAR AS symbol,
    payload.data.trade_timestamp::BIGINT AS trade_timestamp_ms,
    payload.data.price::DECIMAL(18,6) AS price,
    payload.data.volume::INTEGER AS volume,
    COUNT(*) AS occurrences,
    COUNT(DISTINCT payload.metadata.ingestion_timestamp::VARCHAR)
        AS ingestion_count,
    MIN(payload.metadata.ingestion_timestamp::VARCHAR)
        AS first_ingestion,
    MAX(payload.metadata.ingestion_timestamp::VARCHAR)
        AS last_ingestion
FROM bronze.stock_trades
GROUP BY 1, 2, 3, 4
HAVING COUNT(*) > 1
ORDER BY occurrences DESC;


SELECT
    payload.metadata.source::VARCHAR AS source,
    payload.metadata.endpoint::VARCHAR AS endpoint,
    payload.metadata.symbol::VARCHAR AS metadata_symbol,
    payload.metadata.event_timestamp::VARCHAR AS event_timestamp,
    payload.metadata.ingestion_timestamp::VARCHAR AS ingestion_timestamp,

    payload.data.symbol::VARCHAR AS trade_symbol,
    payload.data.price::DECIMAL(18,6) AS price,
    payload.data.volume::INTEGER AS volume,
    payload.data.trade_timestamp::BIGINT AS trade_timestamp_ms,
    payload.data.trade_conditions[0]::VARCHAR AS condition_1,
    payload.data.trade_conditions[1]::VARCHAR AS condition_2,

    loaded_at
FROM bronze.stock_trades
WHERE payload.data.symbol::VARCHAR = 'NVDA'
  AND payload.data.trade_timestamp::BIGINT = 1795022089861
ORDER BY payload.metadata.ingestion_timestamp::VARCHAR;



SELECT
    COUNT(*) AS total_records,

    COUNT(DISTINCT payload.data.symbol::VARCHAR)
        AS distinct_symbols,

    COUNT(DISTINCT payload.data.trade_timestamp::BIGINT)
        AS distinct_trade_timestamps,

    COUNT(DISTINCT payload.data.price::DECIMAL(18,6))
        AS distinct_prices,

    COUNT(DISTINCT payload.data.volume::INTEGER)
        AS distinct_volumes,

    MIN(payload.data.price::DECIMAL(18,6))
        AS min_price,

    MAX(payload.data.price::DECIMAL(18,6))
        AS max_price,

    MIN(payload.data.volume::INTEGER)
        AS min_volume,

    MAX(payload.data.volume::INTEGER)
        AS max_volume,

    MIN(payload.metadata.ingestion_timestamp::TIMESTAMP)
        AS first_ingestion,

    MAX(payload.metadata.ingestion_timestamp::TIMESTAMP)
        AS last_ingestion

FROM bronze.stock_trades;


SELECT
    COUNT(*) AS total_records,

    SUM(CASE
        WHEN payload.data.symbol IS NULL THEN 1
        ELSE 0
    END) AS missing_symbol,

    SUM(CASE
        WHEN payload.data.price IS NULL THEN 1
        ELSE 0
    END) AS missing_price,

    SUM(CASE
        WHEN payload.data.volume IS NULL THEN 1
        ELSE 0
    END) AS missing_volume,

    SUM(CASE
        WHEN payload.data.trade_timestamp IS NULL THEN 1
        ELSE 0
    END) AS missing_trade_timestamp,

    SUM(CASE
        WHEN payload.metadata.ingestion_timestamp IS NULL THEN 1
        ELSE 0
    END) AS missing_ingestion_timestamp,

    SUM(CASE
        WHEN payload.data.price::DECIMAL(18,6) <= 0 THEN 1
        ELSE 0
    END) AS non_positive_prices,

    SUM(CASE
        WHEN payload.data.volume::INTEGER <= 0 THEN 1
        ELSE 0
    END) AS non_positive_volumes,

    SUM(CASE
        WHEN payload.data.trade_timestamp::BIGINT <= 0 THEN 1
        ELSE 0
    END) AS invalid_trade_timestamps

FROM bronze.stock_trades;



SELECT
    payload.data.symbol::VARCHAR AS symbol,

    COUNT(*) AS total_trades,

    COUNT(DISTINCT payload.data.trade_timestamp::BIGINT)
        AS distinct_trade_timestamps,

    MIN(payload.data.price::DECIMAL(18,6))
        AS min_price,

    MAX(payload.data.price::DECIMAL(18,6))
        AS max_price,

    MIN(payload.data.volume::INTEGER)
        AS min_volume,

    MAX(payload.data.volume::INTEGER)
        AS max_volume

FROM bronze.stock_trades

GROUP BY 1

ORDER BY symbol;



SELECT
    payload.data.symbol::VARCHAR AS symbol,

    payload.data.trade_timestamp::BIGINT AS trade_timestamp_ms,

    TIMESTAMP '1970-01-01 00:00:00'
        + payload.data.trade_timestamp::BIGINT
          * INTERVAL '0.001 SECOND' AS converted_trade_timestamp,

    payload.metadata.event_timestamp::TIMESTAMP
        AS metadata_event_timestamp,

    DATEDIFF(
        millisecond,
        TIMESTAMP '1970-01-01 00:00:00'
            + payload.data.trade_timestamp::BIGINT
              * INTERVAL '0.001 SECOND',
        payload.metadata.event_timestamp::TIMESTAMP
    ) AS timestamp_difference_ms

FROM bronze.stock_trades
ORDER BY symbol, trade_timestamp_ms
LIMIT 10;


SELECT
    payload.data.trade_conditions[0]::VARCHAR AS condition_1,
    payload.data.trade_conditions[1]::VARCHAR AS condition_2,
    payload.data.trade_conditions[2]::VARCHAR AS condition_3,
    COUNT(*) AS occurrences

FROM bronze.stock_trades

GROUP BY 1, 2, 3

ORDER BY occurrences DESC;


SELECT
    payload.metadata.source::VARCHAR AS source,
    payload.metadata.endpoint::VARCHAR AS endpoint,

    COUNT(*) AS total_records,

    COUNT(DISTINCT payload.metadata.symbol::VARCHAR)
        AS metadata_symbols,

    SUM(CASE
        WHEN payload.metadata.symbol::VARCHAR
             <> payload.data.symbol::VARCHAR
        THEN 1
        ELSE 0
    END) AS symbol_mismatches,

    COUNT(DISTINCT payload.metadata.event_timestamp::VARCHAR)
        AS distinct_event_timestamps,

    COUNT(DISTINCT payload.metadata.ingestion_timestamp::VARCHAR)
        AS distinct_ingestion_timestamps

FROM bronze.stock_trades

GROUP BY 1, 2;



SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT symbol) AS distinct_symbols,

    SUM(CASE WHEN symbol IS NULL THEN 1 ELSE 0 END) AS null_symbols,
    SUM(CASE WHEN price IS NULL THEN 1 ELSE 0 END) AS null_prices,
    SUM(CASE WHEN volume IS NULL THEN 1 ELSE 0 END) AS null_volumes,
    SUM(CASE WHEN trade_timestamp IS NULL THEN 1 ELSE 0 END) AS null_timestamps,

    SUM(CASE WHEN price <= 0 THEN 1 ELSE 0 END) AS invalid_prices,
    SUM(CASE WHEN volume <= 0 THEN 1 ELSE 0 END) AS invalid_volumes

FROM silver.stg_stock_trades;


SELECT
    symbol,
    COUNT(*) AS trade_count,
    COUNT(DISTINCT trade_timestamp_ms) AS distinct_timestamps,
    MIN(price) AS min_price,
    MAX(price) AS max_price,
    MIN(volume) AS min_volume,
    MAX(volume) AS max_volume
FROM silver.stg_stock_trades
GROUP BY symbol
ORDER BY symbol;


SELECT
    COUNT(*) AS total_records,

    SUM(
        CASE
            WHEN trade_timestamp <>
                (
                    TIMESTAMP '1970-01-01 00:00:00'
                    + trade_timestamp_ms * INTERVAL '0.001 SECOND'
                )
            THEN 1 ELSE 0
        END
    ) AS conversion_mismatches,

    SUM(
        CASE
            WHEN DATEDIFF(
                millisecond,
                trade_timestamp,
                event_timestamp
            ) <> 0
            THEN 1 ELSE 0
        END
    ) AS event_timestamp_mismatches,

    MIN(trade_timestamp) AS first_trade,
    MAX(trade_timestamp) AS last_trade

FROM silver.stg_stock_trades;



SELECT
    symbol,
    trade_timestamp_ms,
    price,
    volume,
    JSON_SERIALIZE(trade_conditions) AS trade_conditions,
    COUNT(*) AS occurrences,
    MIN(ingestion_timestamp) AS first_received,
    MAX(ingestion_timestamp) AS last_received

FROM silver.stg_stock_trades

GROUP BY
    symbol,
    trade_timestamp_ms,
    price,
    volume,
    JSON_SERIALIZE(trade_conditions)

HAVING COUNT(*) > 1

ORDER BY occurrences DESC;



SELECT
    (SELECT COUNT(*) FROM bronze.stock_trades) AS bronze_count,
    (SELECT COUNT(*) FROM silver.stg_stock_trades) AS silver_count,
    (SELECT SUM(signature_occurrences)
     FROM silver.stg_stock_trades) AS original_count_reconstructed,
    (SELECT SUM(signature_occurrences - 1)
     FROM silver.stg_stock_trades) AS duplicates_removed,
    (SELECT COUNT(*)
     FROM silver.stg_stock_trades
     WHERE has_repeated_signature = TRUE) AS repeated_signatures;



SELECT
    payload,
    loaded_at
FROM bronze.stock_quotes
LIMIT 3;



SELECT
    COUNT(*) AS total_records,

    COUNT(DISTINCT symbol) AS distinct_symbols,

    COUNT(*) - COUNT(symbol) AS missing_symbols,
    COUNT(*) - COUNT(current_price) AS missing_current_prices,
    COUNT(*) - COUNT(quote_timestamp) AS missing_timestamps,

    SUM(CASE WHEN is_valid = FALSE THEN 1 ELSE 0 END)
        AS invalid_records,

    SUM(CASE WHEN current_price <= 0 THEN 1 ELSE 0 END)
        AS non_positive_prices,

    MIN(quote_timestamp) AS earliest_quote,
    MAX(quote_timestamp) AS latest_quote

FROM silver.stg_stock_quotes;



SELECT
    symbol,

    COUNT(*) AS total_quotes,
    COUNT(DISTINCT quote_timestamp) AS distinct_timestamps,

    MIN(current_price) AS min_price,
    MAX(current_price) AS max_price,

    MIN(quote_timestamp) AS first_quote,
    MAX(quote_timestamp) AS last_quote,

    COUNT(DISTINCT batch_id) AS ingestion_batches

FROM silver.stg_stock_quotes

GROUP BY symbol
ORDER BY symbol;


SELECT
    symbol,
    quote_timestamp,
    COUNT(*) AS occurrences

FROM silver.stg_stock_quotes

GROUP BY
    symbol,
    quote_timestamp

HAVING COUNT(*) > 1;

SELECT
    COUNT(*) AS total_records,

    SUM(
        CASE
            WHEN quote_timestamp <> event_timestamp THEN 1
            ELSE 0
        END
    ) AS timestamp_mismatches

FROM silver.stg_stock_quotes;


SELECT
    payload,
    loaded_at
FROM bronze.company_profiles
LIMIT 3;

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT ticker) AS unique_tickers,

    SUM(CASE WHEN ticker IS NULL THEN 1 ELSE 0 END)
        AS missing_tickers,

    SUM(CASE WHEN company_name IS NULL THEN 1 ELSE 0 END)
        AS missing_company_names,

    SUM(CASE WHEN market_capitalization < 0 THEN 1 ELSE 0 END)
        AS negative_market_caps,

    SUM(CASE WHEN shares_outstanding < 0 THEN 1 ELSE 0 END)
        AS negative_shares,

    SUM(CASE WHEN is_valid = FALSE THEN 1 ELSE 0 END)
        AS invalid_records,

    SUM(CASE WHEN has_repeated_records THEN 1 ELSE 0 END)
        AS deduplicated_tickers

FROM silver.stg_company_profiles;


SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT payload.data.ticker::VARCHAR) AS unique_tickers,
    COUNT(DISTINCT payload.metadata.batch_id::VARCHAR) AS unique_batches,
    COUNT(*) - COUNT(DISTINCT payload.data.ticker::VARCHAR)
        AS extra_records,
    MIN(loaded_at) AS first_loaded_at,
    MAX(loaded_at) AS last_loaded_at
FROM bronze.company_profiles;

SELECT
    payload.data.ticker::VARCHAR AS ticker,
    COUNT(*) AS records,
    COUNT(DISTINCT payload.metadata.batch_id::VARCHAR) AS batches,
    MIN(loaded_at) AS first_loaded_at,
    MAX(loaded_at) AS last_loaded_at
FROM bronze.company_profiles
GROUP BY 1
ORDER BY 1;

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT ticker) AS unique_tickers,

    SUM(CASE WHEN ticker IS NULL THEN 1 ELSE 0 END)
        AS missing_tickers,

    SUM(CASE WHEN company_name IS NULL THEN 1 ELSE 0 END)
        AS missing_company_names,

    SUM(CASE WHEN market_capitalization < 0 THEN 1 ELSE 0 END)
        AS negative_market_caps,

    SUM(CASE WHEN shares_outstanding < 0 THEN 1 ELSE 0 END)
        AS negative_shares,

    SUM(CASE WHEN is_valid = FALSE THEN 1 ELSE 0 END)
        AS invalid_records,

    SUM(CASE WHEN has_repeated_records THEN 1 ELSE 0 END)
        AS deduplicated_tickers

FROM silver.stg_company_profiles;



SELECT
    ticker,
    company_name,
    industry,
    market_capitalization,
    shares_outstanding,
    floating_shares,
    ipo_date,
    ingestion_timestamp,
    source_record_count,
    has_repeated_records
FROM silver.stg_company_profiles
ORDER BY ticker;

SELECT
    payload.metadata.symbol::VARCHAR AS symbol,
    payload.metadata.batch_id::VARCHAR AS batch_id,
    payload.metadata.ingestion_timestamp::TIMESTAMP AS ingestion_timestamp,
    loaded_at,

    JSON_SERIALIZE(payload.data) AS raw_profile,

    payload.data.marketCapitalization::VARCHAR
        AS market_capitalization,

    payload.data.shareOutstanding::VARCHAR
        AS shares_outstanding,

    payload.data.floatingShare::VARCHAR
        AS floating_shares,

    payload.data.finnhubIndustry::VARCHAR
        AS industry

FROM bronze.company_profiles
WHERE payload.metadata.symbol::VARCHAR = 'AAPL'
ORDER BY ingestion_timestamp DESC;


WITH normalized AS (
    SELECT
        LOWER_ATTRIBUTE_NAMES(payload.data) AS data
    FROM bronze.company_profiles
    WHERE payload.metadata.symbol::VARCHAR = 'AAPL'
    LIMIT 1
)

SELECT
    data.ticker::VARCHAR AS ticker,
    data.marketcapitalization::DECIMAL(20, 6)
        AS market_capitalization,
    data.shareoutstanding::DECIMAL(20, 6)
        AS shares_outstanding,
    data.floatingshare::DECIMAL(20, 6)
        AS floating_shares,
    data.finnhubindustry::VARCHAR AS industry,
    data.estimatecurrency::VARCHAR AS estimate_currency
FROM normalized;


SELECT
    ticker,
    COUNT(*) AS version_count,
    SUM(
        CASE WHEN dbt_valid_to IS NULL THEN 1 ELSE 0 END
    ) AS active_versions
FROM snapshots.company_profiles_snapshot
GROUP BY ticker
ORDER BY ticker;

SELECT
    payload.metadata.symbol::VARCHAR AS symbol,
    payload.metadata.endpoint::VARCHAR AS endpoint,
    JSON_SERIALIZE(payload.data) AS data_json,
    payload.quality.is_valid::BOOLEAN AS is_valid,
    loaded_at
FROM bronze.basic_financials
ORDER BY loaded_at DESC
LIMIT 1;

SELECT
    payload.metadata.symbol::VARCHAR AS ticker,
    COUNT(*) AS total_records,
    COUNT(DISTINCT payload.metadata.batch_id::VARCHAR) AS batches,
    SUM(
        CASE
            WHEN payload.quality.is_valid::BOOLEAN THEN 1
            ELSE 0
        END
    ) AS valid_records,
    MIN(loaded_at) AS first_loaded_at,
    MAX(loaded_at) AS last_loaded_at
FROM bronze.basic_financials
GROUP BY 1
ORDER BY 1;


SELECT
    b.payload.metadata.symbol::VARCHAR AS ticker,
    metric_name AS metric_name,
    metric_value::VARCHAR AS metric_value
FROM bronze.basic_financials AS b,
     UNPIVOT b.payload.data.metric AS metric_value AT metric_name
WHERE b.payload.metadata.symbol::VARCHAR = 'AAPL'
LIMIT 15;


SELECT
    JSON_TYPEOF(metric_value) AS metric_value_type,
    COUNT(*) AS metric_count
FROM bronze.basic_financials AS b,
     UNPIVOT b.payload.data.metric AS metric_value AT metric_name
GROUP BY 1
ORDER BY 1;



SELECT
    payload.metadata.symbol::VARCHAR AS ticker,
    payload.metadata.batch_id::VARCHAR AS batch_id,
    payload.metadata.ingestion_timestamp::VARCHAR AS ingestion_timestamp,
    payload.metadata.source::VARCHAR AS source,
    payload.metadata.endpoint::VARCHAR AS endpoint,
    loaded_at
FROM bronze.basic_financials
ORDER BY loaded_at DESC;


SELECT
    ticker,
    COUNT(*) AS total_metrics,
    COUNT(DISTINCT metric_name) AS unique_metrics,
    COUNT(DISTINCT batch_id) AS batches,
    SUM(CASE WHEN metric_value_type = 'number' THEN 1 ELSE 0 END)
        AS numeric_metrics,
    SUM(CASE WHEN metric_value_type = 'string' THEN 1 ELSE 0 END)
        AS string_metrics,
    SUM(CASE WHEN metric_value_type = 'null' THEN 1 ELSE 0 END)
        AS null_metrics,
    SUM(CASE WHEN metric_value_numeric IS NOT NULL THEN 1 ELSE 0 END)
        AS converted_numeric_metrics
FROM silver.stg_basic_financial_metrics
GROUP BY ticker
ORDER BY ticker;

SELECT
    ticker,
    batch_id,
    metric_name,
    COUNT(*) AS occurrences
FROM silver.stg_basic_financial_metrics
GROUP BY
    ticker,
    batch_id,
    metric_name
HAVING COUNT(*) > 1;


SELECT
    payload.metadata.symbol::VARCHAR AS ticker,
    series_type,
    metric_name,
    JSON_SERIALIZE(metric_values) AS observations
FROM bronze.basic_financials AS b,
     UNPIVOT b.payload.data.series AS series_values AT series_type,
     UNPIVOT series_values AS metric_values AT metric_name
WHERE payload.metadata.symbol::VARCHAR = 'AAPL'
LIMIT 10;


SELECT
    period_type,
    JSON_TYPEOF(observation.v) AS value_type,
    COUNT(*) AS observation_count

FROM bronze.basic_financials AS b,

     UNPIVOT b.payload.data.series
     AS series_values AT period_type,

     UNPIVOT series_values
     AS metric_values AT metric_name,

     metric_values AS observation

GROUP BY
    period_type,
    value_type

ORDER BY
    period_type,
    value_type;

SELECT
    ticker,
    period_type,
    COUNT(*) AS total_observations,
    COUNT(DISTINCT metric_name) AS unique_metrics,
    COUNT(DISTINCT period) AS unique_periods,

    SUM(
        CASE WHEN metric_value_type = 'number' THEN 1 ELSE 0 END
    ) AS numeric_observations,

    SUM(
        CASE WHEN metric_value_type = 'null' THEN 1 ELSE 0 END
    ) AS null_observations,

    COUNT(DISTINCT batch_id) AS batches

FROM silver.stg_basic_financial_series

GROUP BY
    ticker,
    period_type

ORDER BY
    ticker,
    period_type;


SELECT
    ticker,
    period_type,
    metric_name,
    period,
    batch_id,
    COUNT(*) AS duplicate_count

FROM silver.stg_basic_financial_series

GROUP BY
    ticker,
    period_type,
    metric_name,
    period,
    batch_id

HAVING COUNT(*) > 1

ORDER BY duplicate_count DESC;


SELECT
    JSON_SERIALIZE(payload) AS earnings_record,
    loaded_at
FROM bronze.earnings
ORDER BY loaded_at;

SELECT
    b.payload.metadata.symbol::VARCHAR AS ticker,
    b.payload.metadata.batch_id::VARCHAR AS batch_id,

    earning.symbol::VARCHAR AS data_ticker,
    earning.period::DATE AS period,
    earning.year::INTEGER AS fiscal_year,
    earning.quarter::INTEGER AS fiscal_quarter,

    earning.estimate::DECIMAL(18, 6) AS estimate,
    earning.actual::DECIMAL(18, 6) AS actual,
    earning.surprise::DECIMAL(18, 6) AS surprise,
    earning.surprisePercent::DECIMAL(18, 6) AS surprise_percent

FROM bronze.earnings AS b,
     b.payload.data AS earning

ORDER BY ticker, period;


WITH expanded AS (

    SELECT
        b.payload.metadata.symbol::VARCHAR AS ticker,
        b.payload.metadata.batch_id::VARCHAR AS batch_id,
        b.payload.metadata.source::VARCHAR AS source,
        b.payload.metadata.endpoint::VARCHAR AS endpoint,
        b.payload.metadata.ingestion_timestamp::TIMESTAMPTZ
            AS ingestion_timestamp,

        LOWER_ATTRIBUTE_NAMES(earning) AS earning,

        b.loaded_at

    FROM bronze.earnings AS b,
         b.payload.data AS earning

)

SELECT
    ticker,
    batch_id,
    earning.symbol::VARCHAR AS data_ticker,
    earning.period::DATE AS period,
    earning.year::INTEGER AS fiscal_year,
    earning.quarter::INTEGER AS fiscal_quarter,
    earning.estimate::DECIMAL(18, 6) AS estimate,
    earning.actual::DECIMAL(18, 6) AS actual,
    earning.surprise::DECIMAL(18, 6) AS surprise,
    earning.surprisepercent::DECIMAL(18, 6) AS surprise_percent

FROM expanded

ORDER BY ticker, period;


SELECT
    COUNT(*) AS total_observations,

    COUNT(DISTINCT ticker) AS unique_tickers,

    COUNT(DISTINCT period) AS unique_periods,

    COUNT(DISTINCT batch_id) AS batches,

    SUM(CASE WHEN ticker IS NULL THEN 1 ELSE 0 END)
        AS missing_tickers,

    SUM(CASE WHEN data_ticker IS NULL THEN 1 ELSE 0 END)
        AS missing_data_tickers,

    SUM(CASE WHEN ticker <> data_ticker THEN 1 ELSE 0 END)
        AS ticker_mismatches,

    SUM(CASE WHEN period IS NULL THEN 1 ELSE 0 END)
        AS missing_periods,

    SUM(CASE WHEN estimate IS NULL THEN 1 ELSE 0 END)
        AS missing_estimates,

    SUM(CASE WHEN actual IS NULL THEN 1 ELSE 0 END)
        AS missing_actuals,

    SUM(CASE WHEN surprise IS NULL THEN 1 ELSE 0 END)
        AS missing_surprises,

    SUM(CASE WHEN surprise_percent IS NULL THEN 1 ELSE 0 END)
        AS missing_surprise_percent,

    SUM(CASE WHEN is_valid = FALSE THEN 1 ELSE 0 END)
        AS invalid_records

FROM silver.stg_earnings;


SELECT
    ticker,
    fiscal_year,
    fiscal_quarter,
    COUNT(*) AS observations,
    MIN(period) AS first_period,
    MAX(period) AS last_period

FROM silver.stg_earnings

GROUP BY
    ticker,
    fiscal_year,
    fiscal_quarter
HAVING fiscal_quarter = 1
ORDER BY
    ticker,
    fiscal_year,
    fiscal_quarter;


SELECT
    ticker,
    period,
    batch_id,
    COUNT(*) AS duplicate_count

FROM silver.stg_earnings

GROUP BY
    ticker,
    period,
    batch_id

HAVING COUNT(*) > 1

ORDER BY duplicate_count DESC;

SELECT
    JSON_SERIALIZE(payload) AS recommendation_record,
    loaded_at

FROM bronze.recommendations

ORDER BY loaded_at;


SELECT
    b.payload.metadata.symbol::VARCHAR AS ticker,
    b.payload.metadata.batch_id::VARCHAR AS batch_id,

    recommendation.symbol::VARCHAR AS data_ticker,
    recommendation.period::DATE AS period,

    recommendation.strongBuy::INTEGER AS strong_buy,
    recommendation.buy::INTEGER AS buy,
    recommendation.hold::INTEGER AS hold,
    recommendation.sell::INTEGER AS sell,
    recommendation.strongSell::INTEGER AS strong_sell

FROM bronze.recommendations AS b,
     b.payload.data AS recommendation

ORDER BY ticker, period;

WITH expanded_recommendations AS (

    SELECT
        b.payload.metadata.symbol::VARCHAR AS ticker,
        b.payload.metadata.batch_id::VARCHAR AS batch_id,

        LOWER_ATTRIBUTE_NAMES(recommendation) AS recommendation

    FROM bronze.recommendations AS b,
         b.payload.data AS recommendation

)

SELECT
    ticker,
    batch_id,

    recommendation.symbol::VARCHAR AS data_ticker,
    recommendation.period::DATE AS period,

    recommendation.strongbuy::INTEGER AS strong_buy,
    recommendation.buy::INTEGER AS buy,
    recommendation.hold::INTEGER AS hold,
    recommendation.sell::INTEGER AS sell,
    recommendation.strongsell::INTEGER AS strong_sell

FROM expanded_recommendations

ORDER BY ticker, period;


SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT ticker) AS distinct_tickers,
    COUNT(DISTINCT period) AS distinct_periods,
    COUNT(DISTINCT batch_id) AS distinct_batches,

    SUM(CASE WHEN ticker IS NULL THEN 1 ELSE 0 END) AS null_tickers,
    SUM(CASE WHEN period IS NULL THEN 1 ELSE 0 END) AS null_periods,
    SUM(CASE WHEN strong_buy IS NULL THEN 1 ELSE 0 END) AS null_strong_buy,
    SUM(CASE WHEN buy IS NULL THEN 1 ELSE 0 END) AS null_buy,
    SUM(CASE WHEN hold IS NULL THEN 1 ELSE 0 END) AS null_hold,
    SUM(CASE WHEN sell IS NULL THEN 1 ELSE 0 END) AS null_sell,
    SUM(CASE WHEN strong_sell IS NULL THEN 1 ELSE 0 END) AS null_strong_sell,

    SUM(CASE WHEN ticker <> data_ticker THEN 1 ELSE 0 END) AS ticker_mismatches,

    SUM(CASE WHEN is_valid = false THEN 1 ELSE 0 END) AS invalid_records

FROM silver.stg_recommendations;


SELECT
    ticker,
    period,
    batch_id,
    COUNT(*) AS occurrences
FROM silver.stg_recommendations
GROUP BY
    ticker,
    period,
    batch_id
HAVING COUNT(*) > 1;


SELECT *
FROM silver.stg_recommendations
WHERE
    strong_buy < 0
    OR buy < 0
    OR hold < 0
    OR sell < 0
    OR strong_sell < 0;


SELECT
    payload.metadata.symbol::VARCHAR AS ticker,
    payload.metadata.batch_id::VARCHAR AS batch_id,
    payload.metadata.endpoint::VARCHAR AS endpoint,
    payload.metadata.ingestion_timestamp::TIMESTAMPTZ AS ingestion_timestamp,
    payload.data AS peers,
    loaded_at
FROM bronze.company_peers
LIMIT 10;



SELECT
    b.payload.metadata.symbol::VARCHAR AS ticker,
    peer::VARCHAR AS peer_ticker,
    COUNT(*) AS occurrences
FROM bronze.company_peers AS b,
     b.payload.data AS peer
GROUP BY
    ticker,
    peer_ticker
HAVING COUNT(*) > 1
ORDER BY ticker, peer_ticker;



SELECT
    COUNT(*) AS total_relationships,
    COUNT(DISTINCT ticker) AS distinct_companies,
    COUNT(DISTINCT peer_ticker) AS distinct_peer_tickers,

    SUM(
        CASE WHEN ticker = peer_ticker THEN 1 ELSE 0 END
    ) AS self_references,

    SUM(
        CASE WHEN has_repeated_relationship THEN 1 ELSE 0 END
    ) AS repeated_relationships,

    SUM(relationship_occurrences - 1) AS removed_duplicate_occurrences,

    SUM(
        CASE WHEN ticker IS NULL THEN 1 ELSE 0 END
    ) AS null_tickers,

    SUM(
        CASE WHEN peer_ticker IS NULL THEN 1 ELSE 0 END
    ) AS null_peer_tickers

FROM silver.stg_company_peers;




SELECT
    ticker,
    peer_ticker,
    batch_id,
    COUNT(*) AS occurrences
FROM silver.stg_company_peers
GROUP BY
    ticker,
    peer_ticker,
    batch_id
HAVING COUNT(*) > 1;

SELECT *
FROM silver.stg_company_peers;



SELECT
    payload.metadata.symbol::VARCHAR AS ticker,
    payload.metadata.batch_id::VARCHAR AS batch_id,
    payload.metadata.source::VARCHAR AS source,
    payload.metadata.endpoint::VARCHAR AS endpoint,
    payload.metadata.ingestion_timestamp::TIMESTAMPTZ AS ingestion_timestamp,
    payload.data AS articles,
    loaded_at
FROM bronze.company_news
LIMIT 5;


SELECT
    b.payload.metadata.symbol::VARCHAR AS ticker,
    b.payload.metadata.batch_id::VARCHAR AS batch_id,
    article.id::BIGINT AS article_id,
    article.category::VARCHAR AS category,
    article.datetime::BIGINT AS published_at_seconds,
    article.headline::VARCHAR AS headline,
    article.related::VARCHAR AS related_ticker,
    article.source::VARCHAR AS publisher,
    article.url::VARCHAR AS article_url
FROM bronze.company_news AS b,
     b.payload.data AS article
LIMIT 20;


WITH expanded_news AS (
    SELECT
        b.payload.metadata.symbol::VARCHAR AS ticker,
        b.payload.metadata.batch_id::VARCHAR AS batch_id,
        article.id::BIGINT AS article_id,
        article.datetime::BIGINT AS published_at_seconds,
        article.headline::VARCHAR AS headline,
        article.related::VARCHAR AS related_ticker,
        article.source::VARCHAR AS publisher,
        article.url::VARCHAR AS article_url
    FROM bronze.company_news AS b,
         b.payload.data AS article
)
SELECT
    COUNT(*) AS total_articles,
    COUNT(DISTINCT ticker) AS distinct_tickers,
    COUNT(DISTINCT article_id) AS distinct_articles,
    COUNT(DISTINCT batch_id) AS distinct_batches,

    SUM(CASE WHEN ticker IS NULL THEN 1 ELSE 0 END) AS null_tickers,
    SUM(CASE WHEN article_id IS NULL THEN 1 ELSE 0 END) AS null_article_ids,
    SUM(CASE WHEN published_at_seconds IS NULL THEN 1 ELSE 0 END) AS null_timestamps,
    SUM(CASE WHEN headline IS NULL THEN 1 ELSE 0 END) AS null_headlines,
    SUM(CASE WHEN article_url IS NULL THEN 1 ELSE 0 END) AS null_urls,

    SUM(
        CASE
            WHEN ticker = related_ticker THEN 1
            ELSE 0
        END
    ) AS matching_tickers

FROM expanded_news;




WITH expanded_news AS (
    SELECT
        b.payload.metadata.symbol::VARCHAR AS ticker,
        b.payload.metadata.batch_id::VARCHAR AS batch_id,
        article.id::BIGINT AS article_id
    FROM bronze.company_news AS b,
         b.payload.data AS article
)
SELECT
    ticker,
    article_id,
    batch_id,
    COUNT(*) AS occurrences
FROM expanded_news
GROUP BY ticker, article_id, batch_id
HAVING COUNT(*) > 1
ORDER BY occurrences DESC;


WITH expanded_news AS (
    SELECT
        b.payload.metadata.symbol::VARCHAR AS ticker,
        b.payload.metadata.batch_id::VARCHAR AS batch_id,
        article.id::BIGINT AS article_id,
        article.related::VARCHAR AS related_ticker
    FROM bronze.company_news AS b,
         b.payload.data AS article
)
SELECT
    article_id,
    COUNT(*) AS occurrences,
    COUNT(DISTINCT ticker) AS distinct_tickers
FROM expanded_news
GROUP BY article_id
HAVING COUNT(DISTINCT ticker) > 1
ORDER BY distinct_tickers DESC, occurrences DESC
LIMIT 20;

SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT ticker) AS distinct_tickers,
    COUNT(DISTINCT article_id) AS distinct_articles,
    COUNT(DISTINCT batch_id) AS distinct_batches,

    SUM(CASE WHEN ticker IS NULL THEN 1 ELSE 0 END) AS null_tickers,
    SUM(CASE WHEN article_id IS NULL THEN 1 ELSE 0 END) AS null_article_ids,
    SUM(CASE WHEN published_at IS NULL THEN 1 ELSE 0 END) AS null_published_at,
    SUM(CASE WHEN headline IS NULL THEN 1 ELSE 0 END) AS null_headlines,
    SUM(CASE WHEN article_url IS NULL THEN 1 ELSE 0 END) AS null_urls

FROM silver.stg_company_news;


SELECT
    ticker,
    COUNT(*) AS article_count,
    COUNT(DISTINCT article_id) AS unique_articles
FROM silver.stg_company_news
GROUP BY ticker
ORDER BY ticker;


SELECT
    ticker,
    article_id,
    batch_id,
    COUNT(*) AS occurrences
FROM silver.stg_company_news
GROUP BY ticker, article_id, batch_id
HAVING COUNT(*) > 1;


SELECT
    COUNT(*) AS total_rows,
    SUM(
        CASE
            WHEN DATEDIFF(
                second,
                TIMESTAMP '1970-01-01 00:00:00',
                published_at
            ) <> published_at_seconds
            THEN 1
            ELSE 0
        END
    ) AS timestamp_mismatches,
    MIN(published_at) AS earliest_article,
    MAX(published_at) AS latest_article
FROM silver.stg_company_news;



SELECT
    payload
FROM bronze.general_news
LIMIT 5;


SELECT
    COUNT(*) AS total_articles,
    COUNT(DISTINCT payload.metadata.batch_id::VARCHAR) AS distinct_batches,
    COUNT(DISTINCT payload.data.id::BIGINT) AS distinct_articles,

    SUM(CASE WHEN payload.data.id IS NULL THEN 1 ELSE 0 END) AS null_article_ids,
    SUM(CASE WHEN payload.data.datetime IS NULL THEN 1 ELSE 0 END) AS null_timestamps,
    SUM(CASE WHEN payload.data.headline IS NULL THEN 1 ELSE 0 END) AS null_headlines,
    SUM(CASE WHEN payload.data.url IS NULL THEN 1 ELSE 0 END) AS null_urls,
    SUM(CASE WHEN payload.data.source IS NULL THEN 1 ELSE 0 END) AS null_publishers

FROM bronze.general_news;

SELECT
    payload.metadata.category::VARCHAR AS requested_category,
    payload.data.category::VARCHAR AS article_category,
    COUNT(*) AS article_count
FROM bronze.general_news
GROUP BY 1, 2
ORDER BY article_count DESC;


SELECT
    payload.metadata AS metadata,
    payload.data AS article,
    payload.quality AS quality,
    loaded_at
FROM bronze.general_news
WHERE payload.data.id IS NULL;


SELECT
    payload.data.id::BIGINT AS article_id,
    COUNT(*) AS occurrences,
    COUNT(DISTINCT payload.metadata.batch_id::VARCHAR) AS batch_count
FROM bronze.general_news
WHERE payload.data.id IS NOT NULL
GROUP BY payload.data.id
HAVING COUNT(*) > 1
ORDER BY occurrences DESC;


SELECT
    b.payload.metadata.symbol::VARCHAR AS ticker,
    b.payload.metadata.batch_id::VARCHAR AS batch_id,
    article.id::BIGINT AS article_id,
    article.datetime::BIGINT AS published_at_seconds,
    article.headline::VARCHAR AS headline,
    article.source::VARCHAR AS publisher
FROM bronze.company_news AS b,
     b.payload.data AS article
LIMIT 10;


SELECT
    COUNT(*) AS total_articles,
    SUM(CASE WHEN article.id IS NULL THEN 1 ELSE 0 END)
        AS null_article_ids,
    SUM(CASE WHEN article.datetime IS NULL THEN 1 ELSE 0 END)
        AS null_timestamps,
    SUM(CASE WHEN article.headline IS NULL THEN 1 ELSE 0 END)
        AS null_headlines,
    SUM(CASE WHEN article.url IS NULL THEN 1 ELSE 0 END)
        AS null_urls
FROM bronze.company_news AS b,
     b.payload.data AS article;



SELECT
    payload.metadata.source::VARCHAR AS source,
    payload.metadata.endpoint::VARCHAR AS endpoint,
    payload.metadata.batch_id::VARCHAR AS batch_id,
    payload.metadata.ingestion_timestamp::TIMESTAMPTZ
        AS ingestion_timestamp,
    JSON_TYPEOF(payload.data) AS data_type,
    loaded_at
FROM bronze.general_news
LIMIT 5;

SELECT
    JSON_SERIALIZE(payload.data) AS data_json,
    payload.data.id::VARCHAR AS article_id,
    payload.data.category::VARCHAR AS category,
    payload.data.datetime::BIGINT AS published_at_seconds,
    payload.data.headline::VARCHAR AS headline,
    payload.data.source::VARCHAR AS publisher,
    payload.data.url::VARCHAR AS article_url
FROM bronze.general_news
LIMIT 5;




SELECT
    COUNT(*) AS total_records,

    COUNT(DISTINCT payload.data.id::BIGINT)
        AS distinct_article_ids,

    SUM(CASE WHEN payload.data.id IS NULL THEN 1 ELSE 0 END)
        AS null_article_ids,

    SUM(CASE WHEN payload.data.headline IS NULL THEN 1 ELSE 0 END)
        AS null_headlines,

    SUM(CASE WHEN payload.data.datetime IS NULL THEN 1 ELSE 0 END)
        AS null_timestamps,

    SUM(CASE WHEN payload.data.url IS NULL THEN 1 ELSE 0 END)
        AS null_urls,

    SUM(CASE WHEN payload.data.source IS NULL THEN 1 ELSE 0 END)
        AS null_publishers

FROM bronze.general_news;



SELECT
    payload.metadata.batch_id::VARCHAR AS batch_id,
    payload.metadata.ingestion_timestamp::TIMESTAMPTZ
        AS ingestion_timestamp,

    payload.data.id::BIGINT AS article_id,
    payload.data.category::VARCHAR AS category,
    payload.data.datetime::BIGINT AS published_at_seconds,
    payload.data.headline::VARCHAR AS headline,
    payload.data.source::VARCHAR AS publisher,
    payload.data.url::VARCHAR AS article_url

FROM bronze.general_news

WHERE payload.data.id IS NULL
   OR payload.data.headline IS NULL
   OR payload.data.datetime IS NULL
   OR payload.data.url IS NULL
   OR payload.data.source IS NULL;


SELECT
    payload.data.id::BIGINT AS article_id,
    COUNT(*) AS occurrences
FROM bronze.general_news
WHERE payload.data.id IS NOT NULL
GROUP BY payload.data.id
HAVING COUNT(*) > 1
ORDER BY occurrences DESC;


SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT article_id) AS distinct_article_ids,

    SUM(CASE WHEN article_id IS NULL THEN 1 ELSE 0 END)
        AS null_article_ids,

    SUM(CASE WHEN headline IS NULL THEN 1 ELSE 0 END)
        AS null_headlines,

    SUM(CASE WHEN published_at IS NULL THEN 1 ELSE 0 END)
        AS null_published_at,

    SUM(CASE WHEN article_url IS NULL THEN 1 ELSE 0 END)
        AS null_article_urls,

    SUM(CASE WHEN publisher IS NULL THEN 1 ELSE 0 END)
        AS null_publishers

FROM silver.stg_general_news;

SELECT
    article_id,
    published_at_seconds,
    published_at,
    DATEDIFF(
        second,
        TIMESTAMP '1970-01-01 00:00:00',
        published_at
    ) AS reconstructed_epoch,

    CASE
        WHEN published_at_seconds =
             DATEDIFF(
                 second,
                 TIMESTAMP '1970-01-01 00:00:00',
                 published_at
             )
        THEN 'VALID'
        ELSE 'INVALID'
    END AS timestamp_status

FROM silver.stg_general_news
LIMIT 10;


SELECT
    article_id,
    COUNT(*) AS occurrences,
    COUNT(DISTINCT batch_id) AS batch_count
FROM silver.stg_general_news
GROUP BY article_id
HAVING COUNT(*) > 1
ORDER BY occurrences DESC;