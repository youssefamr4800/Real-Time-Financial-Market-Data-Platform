SELECT
    ticker,
    period
FROM
    "dev"."silver"."stg_basic_financial_series"
ORDER BY period ASC
LIMIT 5;

SELECT
    'basic_financial_series' AS dataset,
    MIN(period) AS min_date,
    MAX(period) AS max_date,
    COUNT(*) AS total_records
FROM silver.stg_basic_financial_series

UNION ALL

SELECT
    'earnings',
    MIN(period),
    MAX(period),
    COUNT(*)
FROM silver.stg_earnings

UNION ALL

SELECT
    'recommendations',
    MIN(period),
    MAX(period),
    COUNT(*)
FROM silver.stg_recommendations

UNION ALL

SELECT
    'stock_quotes',
    MIN(quote_timestamp),
    MAX(quote_timestamp),
    COUNT(*)
FROM silver.stg_stock_quotes

UNION ALL

SELECT
    'stock_trades',
    MIN(trade_timestamp),
    MAX(trade_timestamp),
    COUNT(*)
FROM silver.stg_stock_trades;

SELECT
    COUNT(*) AS total_dates,
    COUNT(DISTINCT date_key) AS unique_date_keys,
    MIN(date_day) AS first_date,
    MAX(date_day) AS last_date
FROM gold.dim_dates;


WITH date_check AS (
    SELECT
        date_day,
        LAG(date_day) OVER (ORDER BY date_day) AS previous_date
    FROM gold.dim_dates
)

SELECT *
FROM date_check
WHERE previous_date IS NOT NULL
  AND DATEDIFF(day, previous_date, date_day) <> 1;


SELECT
    SUM(CASE WHEN is_month_start THEN 1 ELSE 0 END) AS month_starts,
    SUM(CASE WHEN is_month_end THEN 1 ELSE 0 END) AS month_ends,
    SUM(CASE WHEN is_quarter_start THEN 1 ELSE 0 END) AS quarter_starts,
    SUM(CASE WHEN is_quarter_end THEN 1 ELSE 0 END) AS quarter_ends,
    SUM(CASE WHEN is_year_start THEN 1 ELSE 0 END) AS year_starts,
    SUM(CASE WHEN is_year_end THEN 1 ELSE 0 END) AS year_ends,
    SUM(CASE WHEN is_leap_year THEN 1 ELSE 0 END) AS leap_year_days
FROM gold.dim_dates;



SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT quote_key) AS unique_quote_keys,
    COUNT(DISTINCT ticker) AS unique_tickers,
    COUNT(DISTINCT date_key) AS unique_dates,
    COUNT(DISTINCT ticker || '|' || quote_timestamp::VARCHAR)
        AS unique_quote_observations
FROM gold.fact_stock_quotes;


SELECT
    COUNT(*) AS total_rows,

    SUM(
        CASE WHEN company_key IS NULL THEN 1 ELSE 0 END
    ) AS missing_company_keys,

    SUM(
        CASE WHEN date_key IS NULL THEN 1 ELSE 0 END
    ) AS missing_date_keys

FROM gold.fact_stock_quotes;


SELECT
    COUNT(*) AS total_rows,

    SUM(CASE
        WHEN current_price IS NULL OR current_price <= 0
        THEN 1 ELSE 0
    END) AS invalid_current_prices,

    SUM(CASE
        WHEN high_price < low_price
        THEN 1 ELSE 0
    END) AS invalid_high_low_relationships,

    SUM(CASE
        WHEN previous_close IS NOT NULL
         AND ABS(
             change - (current_price - previous_close)
         ) > 0.01
        THEN 1 ELSE 0
    END) AS inconsistent_price_changes,

    SUM(CASE
        WHEN change_percent IS NOT NULL
         AND previous_close > 0
         AND ABS(
             change_percent -
             ((current_price - previous_close) / previous_close * 100)
         ) > 0.01
        THEN 1 ELSE 0
    END) AS inconsistent_change_percentages

FROM gold.fact_stock_quotes;


SELECT
    f.quote_key,
    f.ticker,
    c.company_name,
    f.date_key,
    d.date_day,
    f.quote_timestamp,
    f.current_price,
    f.change,
    f.change_percent,
    f.high_price,
    f.low_price,
    f.open_price,
    f.previous_close
FROM gold.fact_stock_quotes f
LEFT JOIN gold.dim_companies c
    ON f.company_key = c.company_key
LEFT JOIN gold.dim_dates d
    ON f.date_key = d.date_key
ORDER BY f.ticker, f.quote_timestamp
LIMIT 10;


SELECT *
FROM silver.stg_stock_trades;



SELECT
    COUNT(*) AS total_trades,

    COUNT(DISTINCT symbol) AS unique_tickers,

    SUM(
        CASE
            WHEN has_repeated_signature THEN 1
            ELSE 0
        END
    ) AS rows_with_repeated_signatures,

    SUM(
        CASE
            WHEN price IS NULL OR price <= 0
            THEN 1 ELSE 0
        END
    ) AS invalid_prices,

    SUM(
        CASE
            WHEN volume IS NULL OR volume <= 0
            THEN 1 ELSE 0
        END
    ) AS invalid_volumes,

    SUM(
        CASE
            WHEN trade_timestamp IS NULL
            THEN 1 ELSE 0
        END
    ) AS missing_timestamps

FROM silver.stg_stock_trades;


SELECT
    MIN(CAST(trade_timestamp AS DATE)) AS first_trade_date,
    MAX(CAST(trade_timestamp AS DATE)) AS last_trade_date,
    COUNT(DISTINCT CAST(trade_timestamp AS DATE)) AS trading_days
FROM silver.stg_stock_trades;


SELECT
    COUNT(*) AS total_trades,
    COUNT(DISTINCT trade_key) AS unique_trade_keys,
    COUNT(DISTINCT ticker) AS unique_tickers,
    COUNT(DISTINCT date_key) AS unique_trading_days,

    SUM(volume) AS total_shares_traded,
    SUM(trade_value) AS total_trade_value,

    SUM(
        CASE WHEN company_key IS NULL THEN 1 ELSE 0 END
    ) AS missing_company_keys,

    SUM(
        CASE WHEN date_key IS NULL THEN 1 ELSE 0 END
    ) AS missing_date_keys

FROM gold.fact_stock_trades;

SELECT * FROM gold.fact_stock_trades;


SELECT
    COUNT(*) AS total_records,

    SUM(CASE WHEN company_key IS NULL THEN 1 ELSE 0 END)
        AS null_company_keys,

    SUM(CASE WHEN date_key IS NULL THEN 1 ELSE 0 END)
        AS null_date_keys

FROM gold.fact_stock_trades;


SELECT
    kafka_topic,
    kafka_partition,
    kafka_offset,
    symbol,
    trade_timestamp,
    price,
    volume,
    COUNT(*) AS record_count,
    MIN(ingestion_timestamp) AS first_ingestion,
    MAX(ingestion_timestamp) AS last_ingestion

FROM silver.stg_stock_trades

WHERE kafka_topic IS NOT NULL
  AND kafka_partition IS NOT NULL
  AND kafka_offset IS NOT NULL

GROUP BY
    kafka_topic,
    kafka_partition,
    kafka_offset,
    symbol,
    trade_timestamp,
    price,
    volume

HAVING COUNT(*) > 1

ORDER BY record_count DESC;




SELECT
    symbol,
    trade_signature,
    signature_occurrences,
    is_potential_duplicate,

    trade_timestamp,
    price,
    volume,
    trade_conditions,

    kafka_topic,
    kafka_partition,
    kafka_offset,

    ingestion_timestamp,
    loaded_at

FROM silver.stg_stock_trades

WHERE has_repeated_signature = TRUE

ORDER BY
    symbol,
    trade_signature,
    ingestion_timestamp;


SELECT
    payload,
    loaded_at
FROM bronze.stock_trades
WHERE payload.metadata.symbol = 'AAPL'
  AND loaded_at >= '2026-11-19 01:42:00'
  AND loaded_at <  '2026-11-19 01:43:00'
ORDER BY loaded_at;


SELECT
    column_name,
    data_type
FROM information_schema.columns
WHERE table_schema = 'bronze'
  AND table_name = 'loaded_files'
ORDER BY ordinal_position;


SELECT
    dataset_name,
    s3_key,
    loaded_at
FROM bronze.loaded_files
WHERE dataset_name = 'stock_trades'
  AND loaded_at >= '2026-11-19 01:40:00'
  AND loaded_at <  '2026-11-19 01:45:00'
ORDER BY loaded_at;

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT trade_record_key) AS unique_record_keys,

    COUNT(*) - COUNT(DISTINCT trade_record_key)
        AS duplicate_record_keys,

    COUNT(CASE
        WHEN record_identity_type = 'kafka_offset' THEN 1
    END) AS kafka_records,

    COUNT(CASE
        WHEN record_identity_type = 'legacy_fallback' THEN 1
    END) AS legacy_records,

    COUNT(CASE
        WHEN has_repeated_signature THEN 1
    END) AS repeated_signature_records

FROM gold.fact_stock_trades;






SELECT
    ticker,
    COUNT(*) AS trade_records,
    COUNT(DISTINCT trade_record_key) AS unique_records,
    COUNT(DISTINCT trade_signature) AS unique_signatures,
    SUM(volume) AS total_volume,
    SUM(trade_value) AS total_trade_value
FROM gold.fact_stock_trades
GROUP BY ticker
ORDER BY trade_records DESC;


SELECT
    ticker,
    CAST(trade_timestamp AS DATE) AS trade_date,
    COUNT(*) AS trade_records,
    SUM(volume) AS total_volume,
    ROUND(SUM(trade_value), 2) AS observed_trade_value,
    ROUND(AVG(price), 4) AS average_trade_price,
    MIN(price) AS minimum_price,
    MAX(price) AS maximum_price
FROM gold.fact_stock_trades
GROUP BY
    ticker,
    CAST(trade_timestamp AS DATE)
ORDER BY
    trade_date,
    ticker;



WITH daily_volume AS (
    SELECT
        ticker,
        CAST(trade_timestamp AS DATE) AS trade_date,
        SUM(volume) AS observed_volume
    FROM gold.fact_stock_trades
    GROUP BY
        ticker,
        CAST(trade_timestamp AS DATE)
)
SELECT
    ticker,
    trade_date,
    observed_volume,
    ROUND(
        observed_volume * 100.0 /
        SUM(observed_volume) OVER (PARTITION BY ticker),
        2
    ) AS volume_share_pct
FROM daily_volume
ORDER BY ticker, trade_date;


SELECT
    COUNT(*) AS total_records,
    SUM(CASE WHEN company_key IS NULL THEN 1 ELSE 0 END) AS missing_company_keys,
    SUM(CASE WHEN date_key IS NULL THEN 1 ELSE 0 END) AS missing_date_keys
FROM gold.fact_stock_trades;


SELECT
    ticker,
    period,
    fiscal_year,
    fiscal_quarter,
    COUNT(*) AS record_count,
    COUNT(DISTINCT batch_id) AS batch_count,
    MIN(ingestion_timestamp) AS first_ingestion,
    MAX(ingestion_timestamp) AS latest_ingestion
FROM silver.stg_earnings
GROUP BY
    ticker,
    period,
    fiscal_year,
    fiscal_quarter
HAVING COUNT(*) > 1
ORDER BY ticker, period;


SELECT *
FROM silver.stg_earnings
ORDER BY ticker, period DESC
LIMIT 10;


SELECT
    COUNT(*) AS total_records,
    SUM(CASE WHEN ticker IS NULL THEN 1 ELSE 0 END) AS missing_ticker,
    SUM(CASE WHEN period IS NULL THEN 1 ELSE 0 END) AS missing_period,
    SUM(CASE WHEN fiscal_year IS NULL THEN 1 ELSE 0 END) AS missing_fiscal_year,
    SUM(CASE WHEN fiscal_quarter NOT BETWEEN 1 AND 4
             OR fiscal_quarter IS NULL THEN 1 ELSE 0 END) AS invalid_quarter,
    SUM(CASE WHEN estimate IS NULL THEN 1 ELSE 0 END) AS missing_estimate,
    SUM(CASE WHEN actual IS NULL THEN 1 ELSE 0 END) AS missing_actual,
    SUM(CASE WHEN is_valid = FALSE THEN 1 ELSE 0 END) AS invalid_records
FROM silver.stg_earnings;



SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT earnings_key) AS unique_earnings,
    SUM(CASE WHEN company_key IS NULL THEN 1 ELSE 0 END) AS missing_company_keys,
    SUM(CASE WHEN date_key IS NULL THEN 1 ELSE 0 END) AS missing_date_keys
FROM gold.fact_earnings;


SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT ticker) AS companies,
    COUNT(DISTINCT metric_name) AS distinct_metrics,
    COUNT(DISTINCT batch_id) AS ingestion_batches,
    SUM(CASE WHEN metric_name IS NULL THEN 1 ELSE 0 END) AS missing_metric_names,
    SUM(CASE WHEN metric_value IS NULL THEN 1 ELSE 0 END) AS missing_metric_values,
    SUM(CASE WHEN metric_value_numeric IS NOT NULL THEN 1 ELSE 0 END) AS numeric_metrics,
    SUM(CASE WHEN metric_value_numeric IS NULL THEN 1 ELSE 0 END) AS non_numeric_or_null_metrics
FROM silver.stg_basic_financial_metrics;


SELECT
    metric_name,
    metric_value,
    metric_value_type,
    COUNT(*) AS occurrences
FROM silver.stg_basic_financial_metrics
WHERE metric_value_numeric IS NULL
GROUP BY
    metric_name,
    metric_value,
    metric_value_type
ORDER BY metric_name;


SELECT
    ticker,
    metric_name,
    batch_id,
    COUNT(*) AS record_count
FROM silver.stg_basic_financial_metrics
GROUP BY
    ticker,
    metric_name,
    batch_id
HAVING COUNT(*) > 1
ORDER BY ticker, metric_name;


SELECT
    m.ticker,
    COUNT(*) AS metric_records
FROM silver.stg_basic_financial_metrics AS m
LEFT JOIN gold.dim_companies AS c
    ON UPPER(TRIM(m.ticker)) = UPPER(TRIM(c.ticker))
   AND c.is_current = TRUE
WHERE c.company_key IS NULL
GROUP BY m.ticker;


SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT financial_metric_key) AS unique_keys,
    SUM(CASE WHEN company_key IS NULL THEN 1 ELSE 0 END) AS missing_company_keys,
    SUM(CASE WHEN metric_name IS NULL THEN 1 ELSE 0 END) AS missing_metric_names,
    SUM(CASE WHEN metric_value IS NULL THEN 1 ELSE 0 END) AS missing_values,
    COUNT(DISTINCT ticker) AS companies,
    COUNT(DISTINCT metric_name) AS distinct_metrics
FROM gold.fact_basic_financial_metrics;


SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT ticker) AS companies,
    COUNT(DISTINCT metric_name) AS distinct_metrics,
    COUNT(DISTINCT period_type) AS period_types,
    COUNT(DISTINCT batch_id) AS ingestion_batches,

    SUM(CASE WHEN ticker IS NULL THEN 1 ELSE 0 END) AS missing_tickers,
    SUM(CASE WHEN metric_name IS NULL THEN 1 ELSE 0 END) AS missing_metrics,
    SUM(CASE WHEN period IS NULL THEN 1 ELSE 0 END) AS missing_periods,
    SUM(CASE WHEN metric_value IS NULL THEN 1 ELSE 0 END) AS missing_values

FROM silver.stg_basic_financial_series;


SELECT
    period_type,
    COUNT(*) AS total_records,
    COUNT(DISTINCT ticker) AS companies,
    COUNT(DISTINCT metric_name) AS distinct_metrics,
    COUNT(DISTINCT period) AS distinct_periods,
    COUNT(DISTINCT batch_id) AS ingestion_batches,
    SUM(
        CASE WHEN metric_value IS NULL THEN 1 ELSE 0 END
    ) AS missing_values,
    MIN(period) AS earliest_period,
    MAX(period) AS latest_period
FROM silver.stg_basic_financial_series
GROUP BY period_type
ORDER BY period_type;


SELECT
    ticker,
    period_type,
    metric_name,
    period,
    batch_id,
    COUNT(*) AS occurrences
FROM silver.stg_basic_financial_series
GROUP BY
    ticker,
    period_type,
    metric_name,
    period,
    batch_id
HAVING COUNT(*) > 1
ORDER BY occurrences DESC
LIMIT 20;

SELECT column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'gold'
  AND table_name = 'dim_dates'
ORDER BY ordinal_position;


SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT financial_series_key) AS unique_keys,
    COUNT(DISTINCT ticker) AS companies,
    COUNT(DISTINCT metric_name) AS distinct_metrics,
    COUNT(DISTINCT period_type) AS period_types,

    SUM(CASE WHEN company_key IS NULL THEN 1 ELSE 0 END)
        AS missing_company_keys,

    SUM(CASE WHEN date_key IS NULL THEN 1 ELSE 0 END)
        AS missing_date_keys,

    SUM(CASE WHEN metric_value IS NULL THEN 1 ELSE 0 END)
        AS missing_values

FROM gold.fact_basic_financial_series;



SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT ticker) AS companies,
    COUNT(DISTINCT period) AS distinct_periods,
    COUNT(DISTINCT batch_id) AS ingestion_batches,

    SUM(CASE WHEN ticker IS NULL THEN 1 ELSE 0 END)
        AS missing_tickers,

    SUM(CASE WHEN period IS NULL THEN 1 ELSE 0 END)
        AS missing_periods,

    SUM(CASE WHEN strong_buy IS NULL THEN 1 ELSE 0 END)
        AS missing_strong_buy,

    SUM(CASE WHEN buy IS NULL THEN 1 ELSE 0 END)
        AS missing_buy,

    SUM(CASE WHEN hold IS NULL THEN 1 ELSE 0 END)
        AS missing_hold,

    SUM(CASE WHEN sell IS NULL THEN 1 ELSE 0 END)
        AS missing_sell,

    SUM(CASE WHEN strong_sell IS NULL THEN 1 ELSE 0 END)
        AS missing_strong_sell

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
HAVING COUNT(*) > 1
ORDER BY occurrences DESC;


SELECT
    ticker,
    period,
    strong_buy,
    buy,
    hold,
    sell,
    strong_sell,
    (
        strong_buy + buy + hold + sell + strong_sell
    ) AS total_recommendations,
    is_valid
FROM silver.stg_recommendations
ORDER BY ticker, period;


SELECT
    COUNT(*) AS total_records,

    SUM(
        CASE WHEN ticker <> data_ticker
             THEN 1 ELSE 0 END
    ) AS ticker_mismatches,

    SUM(
        CASE WHEN strong_buy < 0
               OR buy < 0
               OR hold < 0
               OR sell < 0
               OR strong_sell < 0
             THEN 1 ELSE 0 END
    ) AS negative_count_records,

    SUM(
        CASE WHEN NOT is_valid
             THEN 1 ELSE 0 END
    ) AS invalid_records

FROM silver.stg_recommendations;


SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT recommendation_key) AS unique_keys,
    COUNT(DISTINCT ticker) AS companies,

    SUM(CASE WHEN company_key IS NULL THEN 1 ELSE 0 END)
        AS missing_company_keys,

    SUM(CASE WHEN date_key IS NULL THEN 1 ELSE 0 END)
        AS missing_date_keys,

    SUM(
        CASE
            WHEN total_recommendations <>
                strong_buy + buy + hold + sell + strong_sell
            THEN 1 ELSE 0
        END
    ) AS incorrect_totals,

    SUM(
        CASE
            WHEN bullish_recommendations <> strong_buy + buy
              OR bearish_recommendations <> sell + strong_sell
            THEN 1 ELSE 0
        END
    ) AS incorrect_sentiment_counts,

    SUM(
        CASE
            WHEN sentiment_score < -1 OR sentiment_score > 1
            THEN 1 ELSE 0
        END
    ) AS invalid_sentiment_scores

FROM gold.fact_recommendations;


SELECT
    COUNT(*) AS total_relationships,
    COUNT(DISTINCT ticker) AS source_companies,
    COUNT(DISTINCT peer_ticker) AS distinct_peer_companies,
    COUNT(DISTINCT batch_id) AS ingestion_batches,

    COUNT(DISTINCT ticker || '|' || peer_ticker)
        AS distinct_relationships,

    SUM(CASE WHEN ticker IS NULL THEN 1 ELSE 0 END)
        AS missing_source_tickers,

    SUM(CASE WHEN peer_ticker IS NULL THEN 1 ELSE 0 END)
        AS missing_peer_tickers

FROM silver.stg_company_peers;



SELECT
    COUNT(*) AS total_relationships,
    SUM(CASE WHEN source_company.company_key IS NULL THEN 1 ELSE 0 END) AS unresolved_source_companies,
    SUM(CASE WHEN peer_company.company_key IS NULL THEN 1 ELSE 0 END) AS unresolved_peer_companies,
    COUNT(DISTINCT CASE
        WHEN peer_company.company_key IS NULL THEN peers.peer_ticker
    END) AS unresolved_peer_ticker_count
FROM silver.stg_company_peers AS peers
LEFT JOIN gold.dim_companies AS source_company
    ON peers.ticker = source_company.ticker
    AND source_company.is_current = TRUE
LEFT JOIN gold.dim_companies AS peer_company
    ON peers.peer_ticker = peer_company.ticker
    AND peer_company.is_current = TRUE;


SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT company_peer_key) AS unique_relationship_keys,
    COUNT(DISTINCT ticker) AS source_companies,
    COUNT(DISTINCT peer_ticker) AS peer_companies,
    COUNT(DISTINCT batch_id) AS ingestion_batches,

    SUM(CASE WHEN company_key IS NULL THEN 1 ELSE 0 END)
        AS missing_source_company_keys,

    SUM(CASE WHEN peer_company_key IS NULL THEN 1 ELSE 0 END)
        AS unresolved_peer_company_keys,

    SUM(CASE WHEN is_peer_company_in_dim = FALSE THEN 1 ELSE 0 END)
        AS unresolved_peer_flags

FROM gold.bridge_company_peers;


SELECT *
FROM silver.stg_company_news
LIMIT 5;


SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT article_id) AS distinct_articles,
    COUNT(DISTINCT ticker) AS tracked_companies,
    COUNT(DISTINCT batch_id) AS ingestion_batches,

    SUM(CASE WHEN article_id IS NULL THEN 1 ELSE 0 END)
        AS missing_article_ids,

    SUM(CASE WHEN headline IS NULL OR headline = '' THEN 1 ELSE 0 END)
        AS missing_headlines,

    SUM(CASE WHEN published_at IS NULL THEN 1 ELSE 0 END)
        AS missing_publication_dates,

    SUM(CASE WHEN article_url IS NULL OR article_url = '' THEN 1 ELSE 0 END)
        AS missing_urls

FROM silver.stg_company_news;



SELECT
    article_id,
    COUNT(*) AS occurrences,
    COUNT(DISTINCT ticker) AS associated_companies,
    COUNT(DISTINCT batch_id) AS ingestion_batches,
    MIN(published_at) AS published_at,
    MIN(headline) AS headline
FROM silver.stg_company_news
GROUP BY article_id
HAVING COUNT(*) > 1
ORDER BY occurrences DESC, article_id
LIMIT 20;



SELECT
    COUNT(*) AS total_records,

    COUNT(DISTINCT
        ticker || '|' ||
        article_id::VARCHAR || '|' ||
        batch_id
    ) AS distinct_company_article_batch,

    SUM(
        CASE WHEN article_id IS NULL THEN 1 ELSE 0 END
    ) AS missing_article_ids

FROM silver.stg_company_news;

SELECT
    COUNT(*) AS total_relationships,

    SUM(
        CASE WHEN companies.company_key IS NULL THEN 1 ELSE 0 END
    ) AS unresolved_companies,

    COUNT(DISTINCT news.ticker) AS source_companies

FROM silver.stg_company_news AS news

LEFT JOIN gold.dim_companies AS companies
    ON news.ticker = companies.ticker
    AND companies.is_current = TRUE;

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT company_news_key) AS unique_keys,
    COUNT(DISTINCT article_id) AS distinct_articles,
    COUNT(DISTINCT ticker) AS companies,

    SUM(CASE WHEN company_key IS NULL THEN 1 ELSE 0 END)
        AS missing_company_keys,

    SUM(CASE WHEN date_key IS NULL THEN 1 ELSE 0 END)
        AS missing_date_keys,

    SUM(CASE WHEN article_id IS NULL THEN 1 ELSE 0 END)
        AS missing_article_ids,

    SUM(CASE WHEN headline IS NULL OR headline = '' THEN 1 ELSE 0 END)
        AS missing_headlines

FROM gold.fact_company_news;



SELECT *
FROM silver.stg_general_news;

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT article_id) AS distinct_articles,
    COUNT(DISTINCT batch_id) AS ingestion_batches,
    COUNT(DISTINCT category) AS distinct_categories,
    COUNT(DISTINCT publisher) AS distinct_publishers,

    SUM(CASE WHEN article_id IS NULL THEN 1 ELSE 0 END)
        AS missing_article_ids,

    SUM(CASE WHEN headline IS NULL OR headline = '' THEN 1 ELSE 0 END)
        AS missing_headlines,

    SUM(CASE WHEN published_at IS NULL THEN 1 ELSE 0 END)
        AS missing_publication_dates,

    SUM(CASE WHEN article_url IS NULL OR article_url = '' THEN 1 ELSE 0 END)
        AS missing_urls,

    SUM(CASE WHEN related_ticker IS NULL OR related_ticker = '' THEN 1 ELSE 0 END)
        AS articles_without_related_ticker

FROM silver.stg_general_news;


SELECT
    COUNT(*) AS total_articles,

    SUM(
        CASE WHEN dates.date_key IS NULL THEN 1 ELSE 0 END
    ) AS missing_date_keys,

    COUNT(DISTINCT CAST(news.published_at AS DATE))
        AS distinct_publication_dates

FROM silver.stg_general_news AS news

LEFT JOIN gold.dim_dates AS dates
    ON CAST(news.published_at AS DATE) = dates.date_day;

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT general_news_key) AS unique_keys,
    COUNT(DISTINCT article_id) AS distinct_articles,
    COUNT(DISTINCT category) AS categories,
    COUNT(DISTINCT publisher) AS publishers,

    SUM(CASE WHEN date_key IS NULL THEN 1 ELSE 0 END)
        AS missing_date_keys,

    SUM(CASE WHEN article_id IS NULL THEN 1 ELSE 0 END)
        AS missing_article_ids,

    SUM(CASE WHEN headline IS NULL OR headline = '' THEN 1 ELSE 0 END)
        AS missing_headlines,

    SUM(CASE WHEN article_url IS NULL OR article_url = '' THEN 1 ELSE 0 END)
        AS missing_urls

FROM gold.fact_general_news;
