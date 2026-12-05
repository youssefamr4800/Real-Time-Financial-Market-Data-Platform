# Gold Layer Data Catalog

## 1. Overview

The Gold layer is the business-facing presentation layer of the financial market data platform. It organizes validated Silver data into dimensions, facts, and a bridge table to support company-level analysis, stock-market monitoring, financial performance analysis, analyst sentiment analysis, and news analysis.

**Model types**
- **Dimensions:** `dim_companies`, `dim_dates`
- **Facts:** `fact_stock_quotes`, `fact_stock_trades`, `fact_earnings`, `fact_basic_financial_metrics`, `fact_basic_financial_series`, `fact_recommendations`, `fact_company_news`, `fact_general_news`
- **Bridge:** `bridge_company_peers`

> **Data type note:** The supplied SQL and YAML define the selected columns and their transformations, but do not expose the compiled Redshift column types for every field. Types below are therefore logical/inferred types based on the SQL expressions and source usage. Confirm exact physical types from the dbt manifest or Redshift catalog before treating them as authoritative.

## 2. Dimensional model

- `dim_companies` is a historical company dimension built from the SCD Type 2 snapshot. `company_key` identifies a particular version of a company; `is_current` identifies the active version.
- `dim_dates` is a generated calendar dimension covering 1985-01-01 through 2035-12-31.
- Fact models use `company_key` and/or `date_key` to connect observations to descriptive company and calendar context.
- `bridge_company_peers` represents directional company-to-peer relationships. A peer can be absent from `dim_companies`, in which case `peer_company_key` is null and `is_peer_company_in_dim` is false.

## 3. Dimensions

### 3.1 `dim_companies`

**Business purpose:** Provides company profile attributes and historical versions for analysis over time.

**Grain:** One row per company profile version (SCD Type 2).

**Primary key:** `company_key`

| Column | Logical type | Description |
|---|---|---|
| `company_key` | VARCHAR | Hash-based surrogate key generated from ticker and `dbt_valid_from`; identifies a specific company version. |
| `ticker` | VARCHAR | Company stock ticker. |
| `company_name` | VARCHAR | Company name. |
| `country` | VARCHAR | Company country. |
| `currency` | VARCHAR | Company reporting/trading currency. |
| `estimate_currency` | VARCHAR | Currency used for estimates. |
| `exchange` | VARCHAR | Stock exchange associated with the company. |
| `ipo_date` | DATE | Company IPO date; may be null when not supplied. |
| `industry` | VARCHAR | Company industry classification. |
| `phone` | VARCHAR | Company contact phone number. |
| `website_url` | VARCHAR | Company website URL. |
| `logo_url` | VARCHAR | Company logo URL. |
| `dbt_valid_from` | TIMESTAMP | Timestamp when this historical version became valid. |
| `dbt_valid_to` | TIMESTAMP | Timestamp when this version ceased to be valid; null for the current version. |
| `is_current` | BOOLEAN | True when `dbt_valid_to` is null; identifies the current company version. |

**Business rules**
- Rows are sourced from `company_profiles_snapshot`.
- Blank tickers are excluded.
- `company_key` is an MD5 hash of ticker and `dbt_valid_from`.
- `is_current` is true when `dbt_valid_to` is null.
- Facts that join to current companies filter on `is_current = TRUE`.

### 3.2 `dim_dates`

**Business purpose:** Provides reusable calendar attributes for filtering, grouping, and comparing financial and market events by date.

**Grain:** One row per calendar date.

**Primary key:** `date_key`

| Column | Logical type | Description |
|---|---|---|
| `date_key` | INTEGER | Date key formatted as YYYYMMDD. |
| `date_day` | DATE | Calendar date. |
| `year` | INTEGER | Calendar year. |
| `year_start_date` | DATE | First date of the calendar year. |
| `year_end_date` | DATE | Last date of the calendar year. |
| `quarter` | INTEGER | Calendar quarter, 1–4. |
| `quarter_name` | VARCHAR | Quarter label, such as Q1. |
| `year_quarter` | VARCHAR | Combined year and quarter label, such as 2026-Q1. |
| `quarter_start_date` | DATE | First date of the calendar quarter. |
| `quarter_end_date` | DATE | Last date of the calendar quarter. |
| `month` | INTEGER | Calendar month, 1–12. |
| `month_name` | VARCHAR | Full month name. |
| `month_short_name` | VARCHAR | Abbreviated month name. |
| `year_month` | VARCHAR | Year-month label formatted as YYYY-MM. |
| `year_month_number` | INTEGER | Numeric year-month value calculated as year × 100 + month. |
| `month_start_date` | DATE | First date of the month. |
| `month_end_date` | DATE | Last date of the month. |
| `week_of_year` | INTEGER | Week number within the year. |
| `week_start_date` | DATE | First date of the week according to Redshift `DATE_TRUNC('week', ...)`. |
| `week_end_date` | DATE | Week end date, calculated as six days after week start. |
| `day_of_month` | INTEGER | Day number within the month. |
| `day_of_year` | INTEGER | Day number within the year. |
| `day_of_week` | INTEGER | Day of week, where 0=Sunday and 6=Saturday. |
| `day_name` | VARCHAR | Full weekday name. |
| `day_short_name` | VARCHAR | Abbreviated weekday name. |
| `is_weekend` | BOOLEAN | True when day of week is Sunday or Saturday. |
| `is_weekday` | BOOLEAN | True when day of week is not Sunday or Saturday. |
| `is_month_start` | BOOLEAN | True when the date is the first day of its month. |
| `is_month_end` | BOOLEAN | True when the date is the last day of its month. |
| `is_quarter_start` | BOOLEAN | True when the date is the first day of its quarter. |
| `is_quarter_end` | BOOLEAN | True when the date is the last day of its quarter. |
| `is_year_start` | BOOLEAN | True when the date is the first day of its year. |
| `is_year_end` | BOOLEAN | True when the date is the last day of its year. |
| `is_leap_year` | BOOLEAN | True when the calendar year is a leap year. |

**Business rules**
- The date spine is generated from 1985-01-01 through 2035-12-31, inclusive.
- `date_key` is generated using `TO_CHAR(date_day, 'YYYYMMDD')::INTEGER`.
- Weekend logic treats Sunday (0) and Saturday (6) as weekend days.

## 4. Fact tables

### 4.1 `fact_stock_quotes`

**Business purpose:** Stores valid stock quote observations for market-price monitoring and historical price analysis.

**Grain:** One row per ticker per quote timestamp.

**Primary key:** `quote_key`

| Column | Logical type | Description |
|---|---|---|
| `quote_key` | VARCHAR | MD5 key generated from ticker and quote timestamp. |
| `company_key` | VARCHAR | Foreign key to the current company version in `dim_companies`. |
| `ticker` | VARCHAR | Stock ticker for the quote. |
| `date_key` | INTEGER | Foreign key to `dim_dates`, based on the quote timestamp's date. |
| `quote_timestamp` | TIMESTAMP | Timestamp of the quote observation. |
| `current_price` | DECIMAL | Current stock price at the observation timestamp. |
| `change` | DECIMAL | Price change relative to the previous close, as supplied by the source. |
| `change_percent` | DECIMAL | Percentage price change, as supplied by the source. |
| `high_price` | DECIMAL | High price in the quote data. |
| `low_price` | DECIMAL | Low price in the quote data. |
| `open_price` | DECIMAL | Opening price in the quote data. |
| `previous_close` | DECIMAL | Previous closing price. |
| `batch_id` | VARCHAR | Ingestion batch identifier. |
| `ingestion_timestamp` | TIMESTAMP | Timestamp when the data was ingested. |

**Business rules**
- Only rows with `is_valid = TRUE` from `stg_stock_quotes` are included.
- The company join uses the current company version.
- `date_key` is looked up using the date portion of `quote_timestamp`.
- The model's declared grain is ticker plus quote timestamp.

### 4.2 `fact_stock_trades`

**Business purpose:** Stores individual stock trade records from the streaming pipeline, with record-identity and duplicate-investigation attributes.

**Grain:** One row per ingested trade record retained by the staging model.

**Primary key:** `trade_record_key`

| Column | Logical type | Description |
|---|---|---|
| `trade_record_key` | VARCHAR | Technical record key generated from Kafka identity when available, otherwise from a legacy fallback identity. |
| `record_identity_type` | VARCHAR | Identity method: `kafka_offset` or `legacy_fallback`. |
| `company_key` | VARCHAR, nullable | Foreign key to `dim_companies`; nullable when no current company dimension match exists. |
| `ticker` | VARCHAR | Stock ticker from the trade event. |
| `date_key` | INTEGER | Foreign key to `dim_dates`, based on trade date. |
| `trade_timestamp` | TIMESTAMP | Trade event timestamp. |
| `trade_timestamp_ms` | BIGINT | Trade event timestamp in milliseconds. |
| `price` | DECIMAL | Execution price of the trade. |
| `volume` | DECIMAL/BIGINT | Trade volume. |
| `trade_value` | DECIMAL | Derived trade value calculated as price × volume. |
| `trade_conditions` | VARCHAR/ARRAY | Trade condition information carried by the source event. |
| `trade_signature` | VARCHAR | Business-level signature used to identify matching trade content. |
| `signature_occurrences` | INTEGER | Number of occurrences of the trade signature, as supplied by staging. |
| `has_repeated_signature` | BOOLEAN | Indicates whether the signature occurs more than once. |
| `is_potential_duplicate` | BOOLEAN | Staging duplicate-investigation flag. |
| `kafka_topic` | VARCHAR | Kafka topic from which the record was consumed. |
| `kafka_partition` | INTEGER | Kafka partition containing the record. |
| `kafka_offset` | BIGINT | Kafka offset associated with the record. |
| `legacy_occurrence_number` | BIGINT | Row-number fallback used when Kafka identity fields are unavailable. |
| `ingestion_timestamp` | TIMESTAMP | Timestamp when the trade was ingested. |
| `loaded_at` | TIMESTAMP | Timestamp when the record was loaded into the warehouse. |

**Business rules**
- Kafka identity is used when topic, partition, and offset are all present.
- Kafka-based key input includes topic, partition, offset, ticker, and trade timestamp in milliseconds.
- If Kafka identity fields are missing, the model uses a fallback based on trade signature, ingestion timestamp, load timestamp, and legacy occurrence number.
- `record_identity_type` records which identity method was used.
- Company and date joins are left joins. Therefore `company_key` can be null when a ticker has no current company dimension match; `date_key` can be null when no date match exists.
- `trade_value` is calculated as `price * volume`.
- Repeated-signature fields are retained for investigation; they are not themselves a statement that every repeated signature is an invalid duplicate.

### 4.3 `fact_earnings`

**Business purpose:** Stores company earnings results and estimates for analyzing reporting performance and earnings surprises.

**Grain:** One row per ticker per earnings period, as described in the model YAML.

**Primary key:** `earnings_key`

| Column | Logical type | Description |
|---|---|---|
| `earnings_key` | VARCHAR | MD5 key generated from ticker and period. |
| `company_key` | VARCHAR, nullable | Foreign key to the current company version; nullable when no company match exists. |
| `date_key` | INTEGER, nullable | Date dimension key matching the earnings period; the SQL uses a left join. |
| `ticker` | VARCHAR | Company stock ticker. |
| `period` | DATE | Earnings reporting period. |
| `fiscal_year` | INTEGER | Fiscal year associated with the earnings record. |
| `fiscal_quarter` | INTEGER, nullable | Fiscal quarter; staging may set invalid quarter values to null. |
| `estimate` | DECIMAL | Earnings estimate. |
| `actual` | DECIMAL | Reported actual earnings value. |
| `surprise` | DECIMAL | Difference between actual and estimate, as supplied by staging. |
| `surprise_percent` | DECIMAL | Earnings surprise percentage, as supplied by staging. |
| `batch_id` | VARCHAR | Ingestion batch identifier. |
| `source` | VARCHAR | Source system/provider. |
| `endpoint` | VARCHAR | Source API endpoint. |
| `ingestion_timestamp` | TIMESTAMP | Timestamp when the data was ingested. |
| `loaded_at` | TIMESTAMP | Timestamp when the record was loaded into the warehouse. |
| `is_valid` | BOOLEAN | Staging data-quality validity flag. |
| `quality_errors` | VARCHAR/ARRAY | Quality issues recorded by staging. |

**Business rules**
- Company and date dimensions are left joined.
- The key is generated from ticker and period.
- Fiscal quarter is tested against values 1–4 when present.
- `company_key` can be null when the company is not present in the current company dimension.

### 4.4 `fact_basic_financial_metrics`

**Business purpose:** Stores company-level basic financial metric snapshots for comparing financial indicators across companies and ingestion batches.

**Grain:** One row per ticker, metric name, and ingestion batch.

**Primary key:** `financial_metric_key`

| Column | Logical type | Description |
|---|---|---|
| `financial_metric_key` | VARCHAR | MD5 key generated from ticker, metric name, and batch ID. |
| `company_key` | VARCHAR | Foreign key to the current company version. |
| `ticker` | VARCHAR | Company stock ticker. |
| `metric_name` | VARCHAR | Name of the financial metric. |
| `metric_value` | VARIANT/VARCHAR | Original metric value from staging; exact physical type depends on the staging model. |
| `metric_value_numeric` | DECIMAL | Numeric representation of the metric value, when available. |
| `metric_value_type` | VARCHAR | Classification of the metric value's type. |
| `batch_id` | VARCHAR | Ingestion batch identifier. |
| `source` | VARCHAR | Source system/provider. |
| `endpoint` | VARCHAR | Source API endpoint. |
| `ingestion_timestamp` | TIMESTAMP | Timestamp when the data was ingested. |
| `loaded_at` | TIMESTAMP | Timestamp when the record was loaded into the warehouse. |

**Business rules**
- Only current company dimension records are joined.
- Rows without a current company match are excluded by the inner join.
- The key includes ticker, metric name, and batch ID, so snapshots from different batches remain distinguishable.

### 4.5 `fact_basic_financial_series`

**Business purpose:** Stores historical annual and quarterly financial metric observations for trend and period-over-period analysis.

**Grain:** One row per ticker, period type, metric name, reporting period, and ingestion batch.

**Primary key:** `financial_series_key`

| Column | Logical type | Description |
|---|---|---|
| `financial_series_key` | VARCHAR | MD5 key generated from ticker, period type, metric name, period, and batch ID. |
| `company_key` | VARCHAR | Foreign key to the current company version. |
| `date_key` | INTEGER, nullable | Date dimension key matching the financial reporting period; the SQL uses a left join. |
| `ticker` | VARCHAR | Company stock ticker. |
| `period_type` | VARCHAR | Reporting frequency, such as `annual` or `quarterly`. |
| `metric_name` | VARCHAR | Name of the financial metric. |
| `period` | DATE | Financial reporting period. |
| `metric_value` | DECIMAL/VARCHAR | Financial metric value from staging; exact type depends on source and staging definition. |
| `metric_value_type` | VARCHAR | Classification of the metric value's type. |
| `batch_id` | VARCHAR | Ingestion batch identifier. |
| `source` | VARCHAR | Source system/provider. |
| `endpoint` | VARCHAR | Source API endpoint. |
| `ingestion_timestamp` | TIMESTAMP | Timestamp when the data was ingested. |
| `loaded_at` | TIMESTAMP | Timestamp when the record was loaded into the warehouse. |

**Business rules**
- Only current company dimension records are included through an inner join.
- `date_key` is matched using `period = dim_dates.date_day`.
- The model tests `period_type` for `annual` or `quarterly`.
- Batch ID is part of the key, preserving separate ingested snapshots.

### 4.6 `fact_recommendations`

**Business purpose:** Provides monthly analyst recommendation snapshots and derived sentiment indicators for company-level sentiment analysis.

**Grain:** One row per ticker, recommendation period, and ingestion batch.

**Primary key:** `recommendation_key`

| Column | Logical type | Description |
|---|---|---|
| `recommendation_key` | VARCHAR | MD5 key generated from ticker, period, and batch ID. |
| `company_key` | VARCHAR | Foreign key to the current company version. |
| `date_key` | INTEGER, nullable | Date dimension key matching the recommendation period. |
| `ticker` | VARCHAR | Company ticker used to join to the company dimension. |
| `data_ticker` | VARCHAR | Ticker value retained from the source data. |
| `period` | DATE | Recommendation snapshot period. |
| `strong_buy` | INTEGER | Number of strong-buy recommendations. |
| `buy` | INTEGER | Number of buy recommendations. |
| `hold` | INTEGER | Number of hold recommendations. |
| `sell` | INTEGER | Number of sell recommendations. |
| `strong_sell` | INTEGER | Number of strong-sell recommendations. |
| `bullish_recommendations` | INTEGER | Derived total of strong-buy plus buy recommendations. |
| `bearish_recommendations` | INTEGER | Derived total of sell plus strong-sell recommendations. |
| `total_recommendations` | INTEGER | Sum of strong-buy, buy, hold, sell, and strong-sell counts. |
| `bullish_percentage` | DECIMAL | Bullish recommendations as a percentage of total recommendations; null when total is zero. |
| `sentiment_score` | DECIMAL | Net bullish-minus-bearish recommendations divided by total recommendations; null when total is zero. |
| `batch_id` | VARCHAR | Ingestion batch identifier. |
| `source` | VARCHAR | Source system/provider. |
| `endpoint` | VARCHAR | Source API endpoint. |
| `ingestion_timestamp` | TIMESTAMP | Timestamp when the data was ingested. |
| `loaded_at` | TIMESTAMP | Timestamp when the record was loaded into the warehouse. |
| `is_valid` | BOOLEAN | Staging data-quality validity flag. |
| `quality_errors` | VARCHAR/ARRAY | Quality issues recorded by staging. |

**Business rules**
- Current company records are required through an inner join.
- Recommendation period is matched to `dim_dates`.
- `bullish_recommendations = strong_buy + buy`.
- `bearish_recommendations = sell + strong_sell`.
- `total_recommendations` is the sum of all five recommendation categories.
- `bullish_percentage` is rounded to two decimal places.
- `sentiment_score` is rounded to four decimal places.
- Both derived ratios use `NULLIF(total_recommendations, 0)` to avoid division by zero.

### 4.7 `fact_company_news`

**Business purpose:** Connects company-related news articles to companies and publication dates for company-specific news analysis.

**Model type:** Factless fact table.

**Grain:** One row per company, news article, and ingestion batch.

**Primary key:** `company_news_key`

| Column | Logical type | Description |
|---|---|---|
| `company_news_key` | VARCHAR | MD5 key generated from ticker, article ID, and batch ID. |
| `company_key` | VARCHAR | Foreign key to the current company version. |
| `date_key` | INTEGER, nullable | Date dimension key based on the article publication date. |
| `ticker` | VARCHAR | Company ticker associated with the article. |
| `article_id` | BIGINT/VARCHAR | Source article identifier. |
| `batch_id` | VARCHAR | Ingestion batch identifier. |
| `category` | VARCHAR | News category. |
| `published_at` | TIMESTAMP | Article publication timestamp. |
| `headline` | VARCHAR | Article headline. |
| `image_url` | VARCHAR | Article image URL. |
| `related_ticker` | VARCHAR | Related ticker value supplied by the source. |
| `publisher` | VARCHAR | Publisher name. |
| `summary` | VARCHAR | Article summary. |
| `article_url` | VARCHAR | URL of the full article. |
| `source` | VARCHAR | Source system/provider. |
| `endpoint` | VARCHAR | Source API endpoint. |
| `ingestion_timestamp` | TIMESTAMP | Timestamp when the data was ingested. |
| `loaded_at` | TIMESTAMP | Timestamp when the record was loaded into the warehouse. |

**Business rules**
- Current company dimension match is required through an inner join.
- Publication date is matched to `dim_dates` using the date portion of `published_at`.
- `date_key` can be null if no date match exists.
- The model preserves article and ingestion metadata for traceability.

### 4.8 `fact_general_news`

**Business purpose:** Stores general market news articles with calendar context for broad market-news analysis.

**Model type:** Factless fact table.

**Grain:** One row per general news article and ingestion batch.

**Primary key:** `general_news_key`

| Column | Logical type | Description |
|---|---|---|
| `general_news_key` | VARCHAR | MD5 key generated from article ID and batch ID. |
| `date_key` | INTEGER, nullable | Date dimension key based on publication date. |
| `article_id` | BIGINT/VARCHAR | Source article identifier. |
| `category` | VARCHAR | News category. |
| `published_at` | TIMESTAMP | Article publication timestamp. |
| `headline` | VARCHAR | Article headline. |
| `image_url` | VARCHAR | Article image URL. |
| `publisher` | VARCHAR | Publisher name. |
| `summary` | VARCHAR | Article summary. |
| `article_url` | VARCHAR | URL of the full article. |
| `batch_id` | VARCHAR | Ingestion batch identifier. |
| `source` | VARCHAR | Source system/provider. |
| `endpoint` | VARCHAR | Source API endpoint. |
| `ingestion_timestamp` | TIMESTAMP | Timestamp when the data was ingested. |
| `loaded_at` | TIMESTAMP | Timestamp when the record was loaded into the warehouse. |

**Business rules**
- Date dimension lookup is a left join using the date portion of `published_at`.
- `date_key` can be null when no matching date is found.
- The key includes article ID and batch ID.

## 5. Bridge table

### 5.1 `bridge_company_peers`

**Business purpose:** Represents directional peer relationships between companies and supports analysis of company peer groups.

**Grain:** One row per source ticker, peer ticker, and ingestion batch.

**Primary key:** `company_peer_key`

| Column | Logical type | Description |
|---|---|---|
| `company_peer_key` | VARCHAR | MD5 key generated from source ticker, peer ticker, and batch ID. |
| `company_key` | VARCHAR | Foreign key to the current source company in `dim_companies`. |
| `peer_company_key` | VARCHAR, nullable | Foreign key to the current peer company in `dim_companies`; null when the peer is not found in the dimension. |
| `ticker` | VARCHAR | Source company ticker. |
| `peer_ticker` | VARCHAR | Peer company ticker. |
| `batch_id` | VARCHAR | Ingestion batch identifier. |
| `source` | VARCHAR | Source system/provider. |
| `endpoint` | VARCHAR | Source API endpoint. |
| `ingestion_timestamp` | TIMESTAMP | Timestamp when the relationship was ingested. |
| `loaded_at` | TIMESTAMP | Timestamp when the relationship was loaded into the warehouse. |
| `is_peer_company_in_dim` | BOOLEAN | True when the peer company has a current record in `dim_companies`. |

**Business rules**
- The source company must exist in the current company dimension; the source-company join is an inner join.
- The peer-company join is a left join so relationships are retained even when the peer is not in the company dimension.
- `is_peer_company_in_dim` is true when `peer_company_key` is not null.
- Relationships are directional: the source ticker and peer ticker have distinct roles.

## 6. Relationship summary

| Model | Related model | Join key | Relationship / notes |
|---|---|---|---|
| `fact_stock_quotes` | `dim_companies` | `company_key` | Each quote is associated with a current company version. |
| `fact_stock_quotes` | `dim_dates` | `date_key` | Quote observation date. |
| `fact_stock_trades` | `dim_companies` | `company_key` | Optional match; null when no current company match exists. |
| `fact_stock_trades` | `dim_dates` | `date_key` | Trade date lookup; SQL uses a left join. |
| `fact_earnings` | `dim_companies` | `company_key` | Optional match; SQL uses a left join. |
| `fact_earnings` | `dim_dates` | `date_key` | Earnings period lookup; SQL uses a left join. |
| `fact_basic_financial_metrics` | `dim_companies` | `company_key` | Current company match required. |
| `fact_basic_financial_series` | `dim_companies` | `company_key` | Current company match required. |
| `fact_basic_financial_series` | `dim_dates` | `date_key` | Financial period lookup; SQL uses a left join. |
| `fact_recommendations` | `dim_companies` | `company_key` | Current company match required. |
| `fact_recommendations` | `dim_dates` | `date_key` | Recommendation period lookup; SQL uses a left join. |
| `fact_company_news` | `dim_companies` | `company_key` | Current company match required. |
| `fact_company_news` | `dim_dates` | `date_key` | Publication date lookup; SQL uses a left join. |
| `fact_general_news` | `dim_dates` | `date_key` | Publication date lookup; SQL uses a left join. |
| `bridge_company_peers` | `dim_companies` | `company_key` | Source company match required. |
| `bridge_company_peers` | `dim_companies` | `peer_company_key` | Optional peer-company match. |

## 7. Data quality and interpretation notes

1. **Current versus historical company records:** Company joins in several models explicitly filter `dim_companies` to `is_current = TRUE`. The company dimension itself retains historical SCD Type 2 versions.
2. **Nullable dimension keys are intentional in some facts:** The SQL uses left joins for selected company/date lookups. In particular, `fact_stock_trades.company_key`, `fact_earnings.company_key`, and some `date_key` values may be null.
3. **Invalid stock quotes are excluded:** `fact_stock_quotes` filters to `is_valid = TRUE`; invalid quote records do not flow into this Gold fact.
4. **Trade identity is technical:** `trade_record_key` identifies an ingested record. It should not be interpreted as a guarantee that two records with the same business signature represent the same exchange event.
5. **Batch-aware keys preserve ingestion snapshots:** Several fact keys include `batch_id`, so the same business entity/period may appear in more than one ingestion batch.
6. **Financial metric values are source-dependent:** The exact physical type and interpretation of `metric_value` should be checked against the Silver model and source metadata before aggregating it.
7. **News tables are factless:** Their primary analytical value is recording article occurrences and enabling slicing by company/date/category/publisher rather than storing additive numeric measures.

## 8. Source coverage

This catalog documents the Gold model SQL and `schema.yml` supplied for:
- `dim_companies`
- `dim_dates`
- `fact_stock_quotes`
- `fact_stock_trades`
- `fact_earnings`
- `fact_basic_financial_metrics`
- `fact_basic_financial_series`
- `fact_recommendations`
- `fact_company_news`
- `fact_general_news`
- `bridge_company_peers`

Exact physical Redshift data types, column encodings, sort keys, and distribution styles were not present in the supplied material and are intentionally not asserted here.
