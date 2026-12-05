# Silver Layer Data Catalog
## Financial Market Data Engineering Platform

**Source:** Finnhub API  
**Warehouse:** Amazon Redshift  
**Transformation framework:** dbt  
**Layer:** Silver — staging models

This catalog documents the 10 Silver staging datasets in the project. It describes each model's purpose, row-level grain, output columns, and important transformation or data-quality behavior.

> **Type convention:** Types shown below are the types explicitly cast in the model SQL. For columns without an explicit cast (for example, `loaded_at`, `quality_errors`, and some window-function outputs), the exact Redshift type should be confirmed from the built relation or warehouse metadata.

---

# 1. `stg_basic_financial_metrics`

**Source endpoint:** Finnhub Basic Financials  
**Purpose:** Normalizes the current company-level financial metrics returned by Finnhub into one row per metric.

**Grain:** One row per ticker, ingestion batch, and metric name.

| Column | SQL type / representation | Description |
|---|---|---|
| `ticker` | VARCHAR | Stock ticker identifying the company. Extracted from ingestion metadata. |
| `batch_id` | VARCHAR | Identifier of the ingestion batch that produced the record. |
| `source` | VARCHAR | Name of the upstream data provider. |
| `endpoint` | VARCHAR | API endpoint from which the data was retrieved. |
| `ingestion_timestamp` | TIMESTAMPTZ | Time when the ingestion pipeline received the source data. |
| `loaded_at` | Inherited from Bronze | Time when the record was loaded into the Bronze table. |
| `metric_name` | VARCHAR | Name of the financial metric, produced by unpivoting the nested metrics object. |
| `metric_value` | VARCHAR | Original metric value serialized/cast as text, preserving a readable representation across source value types. |
| `metric_value_numeric` | DECIMAL(20,6), nullable | Numeric version of the metric value. Populated only when the original JSON value type is `number`; otherwise NULL. |
| `metric_value_type` | VARCHAR | Original JSON value type, such as `number`, `string`, or `null`. |

**Transformation notes**
- The nested `payload.data.metric` object is unpivoted into metric-name/value rows.
- Numeric values are additionally cast to `DECIMAL(20,6)`.
- String and null values are retained in `metric_value`; they are not forced into the numeric column.

---

# 2. `stg_basic_financial_series`

**Source endpoint:** Finnhub Basic Financials  
**Purpose:** Converts nested annual and quarterly historical financial series into a normalized observation-level dataset.

**Grain:** One row per ticker, ingestion batch, period type, metric name, and reporting period.

| Column | SQL type / representation | Description |
|---|---|---|
| `ticker` | VARCHAR | Stock ticker identifying the company. |
| `batch_id` | VARCHAR | Identifier of the ingestion batch. |
| `source` | VARCHAR | Name of the upstream data provider. |
| `endpoint` | VARCHAR | API endpoint from which the data was retrieved. |
| `ingestion_timestamp` | TIMESTAMPTZ | Time when the ingestion pipeline received the source data. |
| `loaded_at` | Inherited from Bronze | Time when the record was loaded into the Bronze table. |
| `period_type` | VARCHAR | Reporting frequency represented by the observation, such as `annual` or `quarterly`. |
| `metric_name` | VARCHAR | Name of the financial metric represented by the observation. |
| `period` | DATE | Financial reporting period associated with the metric value. |
| `metric_value_type` | VARCHAR | Original JSON type of the observation value, such as `number` or `null`. |
| `metric_value` | DECIMAL(20,6), nullable | Financial metric value for the specified ticker, metric, and reporting period. |

**Transformation notes**
- Nested annual and quarterly series are expanded using PartiQL `UNPIVOT`.
- Each metric's array of period/value observations is expanded into individual rows.
- Null values are preserved rather than silently discarded.

---

# 3. `stg_company_news`

**Source endpoint:** Finnhub Company News  
**Purpose:** Flattens company-specific news articles into individual rows while retaining the ticker used to request the news.

**Grain:** One row per company-news article returned for a ticker and ingestion batch.

| Column | SQL type / representation | Description |
|---|---|---|
| `ticker` | VARCHAR | Company ticker used for the company-news request. |
| `batch_id` | VARCHAR | Identifier of the ingestion batch. |
| `source` | VARCHAR | Name of the upstream data provider. |
| `endpoint` | VARCHAR | API endpoint from which the article data was retrieved. |
| `ingestion_timestamp` | TIMESTAMPTZ | Time when the ingestion pipeline received the article data. |
| `loaded_at` | Inherited from Bronze | Time when the source record was loaded into the Bronze table. |
| `article_id` | BIGINT | Finnhub identifier for the news article. |
| `category` | VARCHAR | News category assigned by Finnhub. |
| `published_at_seconds` | BIGINT | Original article publication time as a Unix timestamp in seconds. |
| `published_at` | TIMESTAMP | Article publication timestamp converted from Unix seconds. |
| `headline` | VARCHAR | News article headline. |
| `image_url` | VARCHAR | URL of the article's associated image, when supplied. |
| `related_ticker` | VARCHAR | Related ticker symbol supplied by Finnhub. |
| `publisher` | VARCHAR | Publisher or source name associated with the article. |
| `summary` | VARCHAR | Article summary supplied by Finnhub. |
| `article_url` | VARCHAR | URL of the original news article. |

**Transformation notes**
- The nested company-news article array is expanded into one row per article.
- The source Unix timestamp is retained alongside its converted timestamp.
- The requested company ticker is retained as context for each article.

---

# 4. `stg_company_peers`

**Source endpoint:** Finnhub Company Peers  
**Purpose:** Represents relationships between a company and the peer tickers returned by Finnhub.

**Grain:** One row per company ticker, peer ticker, and ingestion batch.

| Column | SQL type / representation | Description |
|---|---|---|
| `ticker` | VARCHAR | Ticker of the company for which peers were requested. |
| `peer_ticker` | VARCHAR | Ticker symbol of a related peer company. |
| `batch_id` | VARCHAR | Identifier of the ingestion batch. |
| `source` | VARCHAR | Name of the upstream data provider. |
| `endpoint` | VARCHAR | API endpoint from which the peer relationship was retrieved. |
| `ingestion_timestamp` | TIMESTAMPTZ | Time when the ingestion pipeline received the peer data. |
| `loaded_at` | Inherited from Bronze | Time when the source record was loaded into the Bronze table. |

**Transformation notes**
- The peer ticker array is expanded into individual company-peer rows.
- Duplicate relationships within the same ticker and batch are reduced to one row.
- Self-referencing relationships (`ticker = peer_ticker`) are excluded.
- The intermediate `duplicate_rank` and `relationship_occurrences` calculations are not included in the final output.

---

# 5. `stg_company_profiles`

**Source endpoint:** Finnhub Company Profile  
**Purpose:** Provides the latest standardized company profile for each ticker, with source quality and deduplication metadata.

**Grain:** One row per ticker, representing the latest selected source record.

| Column | SQL type / representation | Description |
|---|---|---|
| `ticker` | VARCHAR | Normalized company ticker. |
| `company_name` | VARCHAR | Company's official or commonly used name as supplied by Finnhub. |
| `country` | VARCHAR | Country associated with the company profile. |
| `currency` | VARCHAR | Trading currency associated with the company. |
| `estimate_currency` | VARCHAR | Currency used for financial estimates. |
| `exchange` | VARCHAR | Stock exchange on which the company is listed. |
| `ipo_date` | DATE, nullable | Company's initial public offering date. Empty source strings are converted to NULL. |
| `market_capitalization` | DECIMAL(20,6) | Market capitalization value supplied by Finnhub. |
| `shares_outstanding` | DECIMAL(20,6) | Number of shares outstanding, as supplied by Finnhub. |
| `floating_shares` | DECIMAL(20,6) | Number of floating shares, as supplied by Finnhub. |
| `logo_url` | VARCHAR | URL of the company's logo. |
| `industry` | VARCHAR | Industry classification supplied by Finnhub. |
| `phone` | VARCHAR | Company phone number, when supplied. |
| `website_url` | VARCHAR | Company's website URL. |
| `source` | VARCHAR | Name of the upstream data provider. |
| `endpoint` | VARCHAR | API endpoint from which the profile was retrieved. |
| `batch_id` | VARCHAR | Identifier of the selected ingestion batch. |
| `event_timestamp` | TIMESTAMP, nullable | Source event timestamp, when available. |
| `ingestion_timestamp` | TIMESTAMP | Time when the ingestion pipeline received the profile. |
| `is_valid` | BOOLEAN | Source data-quality flag indicating whether the record passed ingestion validation. |
| `quality_errors` | Inherited semi-structured value | Validation errors associated with the source record. |
| `loaded_at` | Inherited from Bronze | Time when the source record was loaded into the Bronze table. |
| `source_record_count` | Window-function count | Number of source records sharing the ticker in the rows considered by the model before the latest-record filter. |
| `has_repeated_records` | BOOLEAN | Indicates whether more than one source record existed for the ticker in the rows considered by the model. |

**Transformation notes**
- Profile attribute names are normalized with `LOWER_ATTRIBUTE_NAMES`.
- Text attributes are trimmed; ticker, country, and currency values are uppercased.
- Empty IPO date strings are converted to NULL.
- One latest record per ticker is selected using ingestion timestamp and load timestamp.
- The SCD Type 2 snapshot is maintained separately from this latest-profile staging model.

---

# 6. `stg_earnings`

**Source endpoint:** Finnhub Earnings  
**Purpose:** Standardizes quarterly earnings observations, including estimated EPS, reported EPS, and earnings surprises.

**Grain:** One row per ticker, earnings reporting period, and ingestion batch.

| Column | SQL type / representation | Description |
|---|---|---|
| `ticker` | VARCHAR | Normalized ticker from ingestion metadata. |
| `batch_id` | VARCHAR | Identifier of the ingestion batch. |
| `source` | VARCHAR | Name of the upstream data provider. |
| `endpoint` | VARCHAR | API endpoint from which the earnings data was retrieved. |
| `ingestion_timestamp` | TIMESTAMPTZ | Time when the ingestion pipeline received the earnings data. |
| `loaded_at` | Inherited from Bronze | Time when the source record was loaded into the Bronze table. |
| `data_ticker` | VARCHAR | Ticker symbol included within the individual earnings observation. |
| `period` | DATE | Earnings reporting period. |
| `fiscal_year` | INTEGER | Fiscal year associated with the earnings observation. |
| `fiscal_quarter` | INTEGER | Fiscal quarter associated with the earnings observation. |
| `estimate` | DECIMAL(18,6) | Estimated earnings per share (EPS). |
| `actual` | DECIMAL(18,6) | Reported actual earnings per share (EPS). |
| `surprise` | DECIMAL(18,6) | Earnings surprise value supplied by Finnhub, representing the difference between actual and estimated EPS. |
| `surprise_percent` | DECIMAL(18,6) | Earnings surprise percentage supplied by Finnhub. |
| `is_valid` | BOOLEAN | Source data-quality flag indicating whether the record passed ingestion validation. |
| `quality_errors` | Inherited semi-structured value | Validation errors associated with the source record. |

**Transformation notes**
- The nested earnings observations are expanded into individual rows.
- Attribute names are normalized before extracting mixed-case source fields.
- Fiscal year and quarter are retained as supplied by Finnhub.
- The source ticker and observation ticker are both retained so their consistency can be tested.

---

# 7. `stg_general_news`

**Source endpoint:** Finnhub General News  
**Purpose:** Cleans and standardizes general financial news articles that are not tied to a specific company-news request.

**Grain:** One row per valid general-news article.

| Column | SQL type / representation | Description |
|---|---|---|
| `batch_id` | VARCHAR | Identifier of the ingestion batch. |
| `source` | VARCHAR | Name of the upstream data provider. |
| `endpoint` | VARCHAR | API endpoint from which the article was retrieved. |
| `ingestion_timestamp` | TIMESTAMPTZ | Time when the ingestion pipeline received the article data. |
| `loaded_at` | Inherited from Bronze | Time when the source record was loaded into the Bronze table. |
| `article_id` | BIGINT | Finnhub identifier for the news article. |
| `category` | VARCHAR | News category assigned by Finnhub. |
| `published_at_seconds` | BIGINT | Original article publication time as a Unix timestamp in seconds. |
| `published_at` | TIMESTAMP | Article publication timestamp converted from Unix seconds. |
| `headline` | VARCHAR | News article headline. |
| `image_url` | VARCHAR | URL of the article's associated image, when supplied. |
| `related_ticker` | VARCHAR | Related ticker symbol supplied by Finnhub, when available. |
| `publisher` | VARCHAR | Publisher or source name associated with the article. |
| `summary` | VARCHAR | Article summary supplied by Finnhub. |
| `article_url` | VARCHAR | URL of the original news article. |

**Transformation notes**
- The general-news payload contains one article object per source row.
- The article publication timestamp is retained in both Unix-seconds and converted timestamp forms.
- Rows with a NULL `article_id` are excluded from this Silver model.

---

# 8. `stg_recommendations`

**Source endpoint:** Finnhub Recommendation Trends  
**Purpose:** Stores monthly analyst recommendation counts for each stock ticker.

**Grain:** One row per ticker, recommendation period, and ingestion batch.

| Column | SQL type / representation | Description |
|---|---|---|
| `ticker` | VARCHAR | Ticker from ingestion metadata identifying the requested company. |
| `data_ticker` | VARCHAR | Ticker symbol included in the recommendation observation. |
| `batch_id` | VARCHAR | Identifier of the ingestion batch. |
| `source` | VARCHAR | Name of the upstream data provider. |
| `endpoint` | VARCHAR | API endpoint from which the recommendations were retrieved. |
| `ingestion_timestamp` | TIMESTAMPTZ | Time when the ingestion pipeline received the recommendation data. |
| `loaded_at` | Inherited from Bronze | Time when the source record was loaded into the Bronze table. |
| `period` | DATE | Month represented by the recommendation observation. |
| `strong_buy` | INTEGER | Number of analysts issuing a strong-buy recommendation. |
| `buy` | INTEGER | Number of analysts issuing a buy recommendation. |
| `hold` | INTEGER | Number of analysts issuing a hold recommendation. |
| `sell` | INTEGER | Number of analysts issuing a sell recommendation. |
| `strong_sell` | INTEGER | Number of analysts issuing a strong-sell recommendation. |
| `is_valid` | BOOLEAN | Source data-quality flag indicating whether the record passed ingestion validation. |
| `quality_errors` | Inherited semi-structured value | Validation errors associated with the source record. |

**Transformation notes**
- The nested monthly recommendation objects are expanded into individual rows.
- Source attribute names are normalized to handle mixed-case JSON keys.
- Recommendation counts are cast to integers.
- Both metadata ticker and observation ticker are retained for consistency checks.

---

# 9. `stg_stock_quotes`

**Source endpoint:** Finnhub Stock Quote  
**Purpose:** Provides cleaned and standardized stock quote snapshots, including prices and quote observation timestamps.

**Grain:** One row per ticker and quote timestamp after deduplication.

| Column | SQL type / representation | Description |
|---|---|---|
| `symbol` | VARCHAR | Normalized stock ticker symbol. |
| `current_price` | DECIMAL(18,6) | Current/latest price returned by Finnhub for the quote observation. |
| `change` | DECIMAL(18,6) | Absolute price change compared with the previous close. |
| `change_percent` | DECIMAL(18,6) | Percentage price change compared with the previous close. |
| `high_price` | DECIMAL(18,6) | Highest price for the current trading day, as returned by Finnhub. |
| `low_price` | DECIMAL(18,6) | Lowest price for the current trading day, as returned by Finnhub. |
| `open_price` | DECIMAL(18,6) | Opening price for the current trading day, as returned by Finnhub. |
| `previous_close` | DECIMAL(18,6) | Previous trading session's closing price. |
| `quote_timestamp_seconds` | BIGINT | Original quote observation time as a Unix timestamp in seconds. |
| `source` | VARCHAR | Name of the upstream data provider. |
| `endpoint` | VARCHAR | API endpoint from which the quote was retrieved. |
| `batch_id` | VARCHAR | Identifier of the ingestion batch. |
| `event_timestamp` | TIMESTAMP, nullable | Source event timestamp, when available. |
| `ingestion_timestamp` | TIMESTAMP | Time when the ingestion pipeline received the quote. |
| `is_valid` | BOOLEAN | Source data-quality flag indicating whether the record passed ingestion validation. |
| `quality_errors` | Inherited semi-structured value | Validation errors associated with the source record. |
| `loaded_at` | Inherited from Bronze | Time when the source record was loaded into the Bronze table. |
| `quote_timestamp` | TIMESTAMP | Quote observation timestamp converted from Unix seconds. |
| `duplicate_rank` | Window-function row number | Rank assigned to records sharing the same symbol and quote timestamp. The model retains rank 1; because the final query uses `SELECT *`, this helper column is currently exposed. |
| `signature_occurrences` | Window-function count | Number of source rows sharing the same symbol and quote timestamp before deduplication. |
| `has_repeated_signature` | BOOLEAN | Indicates whether more than one source row shared the symbol and quote timestamp. |

**Transformation notes**
- Price fields are cast to `DECIMAL(18,6)`.
- The Unix quote timestamp is converted to a Redshift timestamp.
- Records are deduplicated by `(symbol, quote_timestamp)`.
- The latest ingestion timestamp and load timestamp determine which record is retained.
- **Implementation note:** The final `SELECT *` currently exposes `duplicate_rank`, even though it is primarily a deduplication helper. Consider explicitly selecting the desired output columns if you do not want this helper in the published Silver schema.

---

# 10. `stg_stock_trades`

**Source endpoint:** Finnhub Stock Trades WebSocket  
**Purpose:** Cleans and standardizes individual stock trade events received through the Finnhub WebSocket stream.

**Grain:** One row per unique trade signature, identified by symbol, trade timestamp, price, volume, and serialized trade conditions.

| Column | SQL type / representation | Description |
|---|---|---|
| `symbol` | VARCHAR | Normalized ticker symbol associated with the trade. |
| `price` | DECIMAL(18,6) | Execution price of the trade. |
| `volume` | INTEGER | Number of shares represented by the trade event. |
| `trade_timestamp` | TIMESTAMP | Trade event timestamp converted from Unix milliseconds. |
| `trade_timestamp_ms` | BIGINT | Original trade event timestamp in Unix milliseconds. |
| `trade_conditions` | SUPER / semi-structured | Trade condition information supplied with the WebSocket event. |
| `source` | VARCHAR | Name of the upstream data provider. |
| `endpoint` | VARCHAR | Source endpoint or stream identifier recorded during ingestion. |
| `event_timestamp` | TIMESTAMP, nullable | Timestamp associated with the source event, when available. |
| `ingestion_timestamp` | TIMESTAMP | Time when the ingestion pipeline received the trade event. |
| `loaded_at` | Inherited from Bronze | Time when the event was loaded into the Bronze table. |
| `signature_occurrences` | Window-function count | Number of source rows sharing the same trade signature before deduplication. |
| `has_repeated_signature` | BOOLEAN | Indicates whether the trade signature appeared more than once in the source rows. |

**Transformation notes**
- Trade timestamps are converted from Unix milliseconds.
- Trade conditions are serialized to create a stable component of the deduplication signature.
- Duplicate signatures are ranked using ingestion timestamp and load timestamp; the earliest is retained by the current ordering.
- The final model exposes the occurrence count and repeated-signature indicator for observability.

---

# Shared metadata glossary

The following columns appear in multiple Silver datasets:

| Column | Meaning |
|---|---|
| `source` | Upstream provider that supplied the data. In this project, the provider is Finnhub. |
| `endpoint` | API endpoint or stream identifier associated with the ingested dataset. |
| `batch_id` | Identifier used to trace records back to a specific ingestion batch. |
| `ingestion_timestamp` | Timestamp recording when the ingestion pipeline received the source data. |
| `loaded_at` | Timestamp recording when the record was loaded into the Bronze warehouse table. |
| `is_valid` | Boolean quality indicator created during ingestion validation, where included in the source payload. |
| `quality_errors` | Semi-structured collection of validation issues recorded during ingestion, where included in the source payload. |

# Important modeling distinctions

1. **Event time vs ingestion time:** `published_at`, `quote_timestamp`, and `trade_timestamp` describe when an event or observation occurred. `ingestion_timestamp` describes when the pipeline received it. `loaded_at` describes when it reached the Bronze table.
2. **Batch lineage:** `batch_id` helps trace records to the ingestion batch that produced them.
3. **Source values vs normalized values:** Some models retain both an original source representation and a standardized representation, such as Unix timestamp seconds and a converted timestamp.
4. **Current profile vs historical profile:** `stg_company_profiles` selects the latest profile per ticker. Historical profile versions are tracked separately by the SCD Type 2 snapshot.
5. **Deduplication observability:** Models may expose counts or flags indicating repeated source signatures. These are useful for monitoring ingestion behavior and should not automatically be interpreted as proof of a source-system error.

---

## Catalog maintenance

When a model changes:
- Update its model and column descriptions in this catalog.
- Confirm the documented grain still matches the SQL.
- Verify explicitly cast types against the model SQL and Redshift relation.
- Document new tests or data-quality rules when they affect how consumers should interpret the data.
- Regenerate dbt documentation after updating the dbt YAML descriptions.
