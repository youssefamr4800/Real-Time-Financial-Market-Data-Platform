"""All dashboard SQL. User input is only ever passed as %s parameters."""

COMPANIES = """
SELECT company_key, ticker, company_name, industry, country, currency,
       exchange, ipo_date, website_url
FROM gold.dim_companies
WHERE is_current = TRUE
ORDER BY ticker
"""

# Facts join on ticker so that history tied to older company versions is kept.
LATEST_QUOTES = """
WITH ranked AS (
    SELECT ticker, quote_timestamp, current_price, change, change_percent,
           high_price, low_price, open_price, previous_close,
           ROW_NUMBER() OVER (PARTITION BY ticker
               ORDER BY quote_timestamp DESC, ingestion_timestamp DESC) AS rn
    FROM gold.fact_stock_quotes
)
SELECT r.*, c.company_name, c.industry
FROM ranked r
JOIN gold.dim_companies c ON c.ticker = r.ticker AND c.is_current = TRUE
WHERE r.rn = 1
ORDER BY r.ticker
"""

# Last quote of each day per ticker.
DAILY_PRICES = """
WITH ranked AS (
    SELECT ticker, CAST(quote_timestamp AS DATE) AS day,
           current_price, open_price, high_price, low_price,
           ROW_NUMBER() OVER (PARTITION BY ticker, CAST(quote_timestamp AS DATE)
               ORDER BY quote_timestamp DESC, ingestion_timestamp DESC) AS rn
    FROM gold.fact_stock_quotes
    WHERE ticker IN ({tickers})
      AND quote_timestamp >= DATEADD(day, -%s, GETDATE())
)
SELECT ticker, day, current_price, open_price, high_price, low_price
FROM ranked
WHERE rn = 1
ORDER BY day, ticker
"""

TRADES_HOURLY = """
SELECT DATE_TRUNC('hour', trade_timestamp) AS hour,
       COUNT(*) AS trades,
       SUM(volume) AS volume,
       SUM(trade_value) AS trade_value,
       SUM(CASE WHEN is_potential_duplicate THEN 1 ELSE 0 END) AS potential_duplicates
FROM gold.fact_stock_trades
WHERE ticker = %s
  AND trade_timestamp >= DATEADD(day, -%s, GETDATE())
GROUP BY 1
ORDER BY 1
"""

LATEST_METRICS = """
WITH ranked AS (
    SELECT ticker, metric_name, metric_value, metric_value_numeric,
           ROW_NUMBER() OVER (PARTITION BY ticker, metric_name
               ORDER BY ingestion_timestamp DESC) AS rn
    FROM gold.fact_basic_financial_metrics
    WHERE ticker IN ({tickers})
)
SELECT ticker, metric_name, metric_value, metric_value_numeric
FROM ranked
WHERE rn = 1
ORDER BY metric_name, ticker
"""

SERIES_NAMES = """
SELECT DISTINCT period_type, metric_name
FROM gold.fact_basic_financial_series
WHERE ticker = %s
ORDER BY 1, 2
"""

SERIES = """
WITH ranked AS (
    SELECT period, metric_value,
           ROW_NUMBER() OVER (PARTITION BY period ORDER BY ingestion_timestamp DESC) AS rn
    FROM gold.fact_basic_financial_series
    WHERE ticker = %s AND period_type = %s AND metric_name = %s
)
SELECT period, metric_value FROM ranked WHERE rn = 1 ORDER BY period
"""

EARNINGS = """
WITH ranked AS (
    SELECT period, fiscal_year, fiscal_quarter, estimate, actual, surprise, surprise_percent,
           ROW_NUMBER() OVER (PARTITION BY period ORDER BY ingestion_timestamp DESC) AS rn
    FROM gold.fact_earnings
    WHERE ticker = %s AND COALESCE(is_valid, TRUE)
)
SELECT period, fiscal_year, fiscal_quarter, estimate, actual, surprise, surprise_percent
FROM ranked WHERE rn = 1 ORDER BY period
"""

RECOMMENDATIONS = """
WITH ranked AS (
    SELECT period, strong_buy, buy, hold, sell, strong_sell,
           total_recommendations, bullish_percentage,
           ROW_NUMBER() OVER (PARTITION BY period ORDER BY ingestion_timestamp DESC) AS rn
    FROM gold.fact_recommendations
    WHERE ticker = %s AND COALESCE(is_valid, TRUE)
)
SELECT period, strong_buy, buy, hold, sell, strong_sell,
       total_recommendations, bullish_percentage
FROM ranked WHERE rn = 1 ORDER BY period
"""

PEERS = """
SELECT DISTINCT b.peer_ticker, c.company_name, c.industry
FROM gold.bridge_company_peers b
LEFT JOIN gold.dim_companies c ON c.ticker = b.peer_ticker AND c.is_current = TRUE
WHERE b.ticker = %s AND b.peer_ticker <> b.ticker
ORDER BY b.peer_ticker
"""

# ---------- News ----------
# `publisher` is the news outlet; the `source` column is pipeline lineage.
NEWS_BASE = """
WITH news AS (
    SELECT 'Company' AS news_type, article_id, ticker, published_at, headline,
           summary, publisher, article_url, ingestion_timestamp
    FROM gold.fact_company_news
    UNION ALL
    SELECT 'General', article_id, CAST(NULL AS VARCHAR), published_at, headline,
           summary, publisher, article_url, ingestion_timestamp
    FROM gold.fact_general_news
),
filtered AS (
    SELECT * FROM news
    WHERE {where}
)
"""

# One row per article, even when it is linked to several tickers.
NEWS_FEED = NEWS_BASE + """
SELECT news_type, article_id,
       LISTAGG(DISTINCT ticker, ', ') WITHIN GROUP (ORDER BY ticker) AS tickers,
       MAX(published_at) AS published_at,
       MAX(headline) AS headline,
       MAX(summary) AS summary,
       MAX(publisher) AS publisher,
       MAX(article_url) AS article_url
FROM filtered
GROUP BY news_type, article_id
ORDER BY published_at DESC, article_id DESC
LIMIT %s OFFSET %s
"""

NEWS_TOTALS = NEWS_BASE + """
SELECT news_type, COUNT(DISTINCT article_id) AS articles
FROM filtered GROUP BY news_type
"""

NEWS_VOLUME = NEWS_BASE + """
SELECT CAST(published_at AS DATE) AS day, news_type, COUNT(DISTINCT article_id) AS articles
FROM filtered GROUP BY 1, 2 ORDER BY 1
"""

NEWS_TOP_TICKERS = NEWS_BASE + """
SELECT ticker, COUNT(DISTINCT article_id) AS articles
FROM filtered WHERE ticker IS NOT NULL
GROUP BY ticker ORDER BY articles DESC, ticker LIMIT 10
"""

NEWS_OPTIONS = """
SELECT 'publisher' AS kind, publisher AS value FROM gold.fact_company_news
UNION SELECT 'publisher', publisher FROM gold.fact_general_news
UNION SELECT 'ticker', ticker FROM gold.fact_company_news
ORDER BY 1, 2
"""

NEWS_BOUNDS = """
SELECT MIN(published_at) AS first_at, MAX(published_at) AS last_at
FROM (
    SELECT published_at FROM gold.fact_company_news
    UNION ALL
    SELECT published_at FROM gold.fact_general_news
) n
"""
