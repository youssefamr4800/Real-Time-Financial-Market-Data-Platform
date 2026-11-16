
# Data Dictionary

## 1. Stock Quotes

**Source:** Finnhub `/quote`

**Grain:** One quote snapshot per symbol per collection.

| Field | Description |
|---|---|
| symbol | Stock ticker |
| c | Current price |
| d | Absolute price change |
| dp | Percentage price change |
| h | High price |
| l | Low price |
| o | Opening price |
| pc | Previous close |
| t | Source quote timestamp (Unix seconds) |
| ingestion_timestamp | Collection timestamp |
| batch_id | Ingestion execution identifier |

## 2. Company Profiles

**Source:** Finnhub `/stock/profile2`

**Grain:** One company profile snapshot.

Important fields:
- ticker
- name
- country
- currency
- exchange
- ipo
- marketCapitalization
- shareOutstanding
- finnhubIndustry
- weburl

## 3. Company Financial Metrics

**Source:** Finnhub `/stock/metric`

Two logical datasets:

### Current Metrics

One row per company, metric, and collection.

Fields:
- symbol
- metric_name
- metric_value
- ingestion_timestamp
- batch_id

### Historical Metrics

One row per company, metric, reporting period, and frequency.

Fields:
- symbol
- metric_name
- period
- frequency (annual or quarterly)
- metric_value
- ingestion_timestamp
- batch_id

## 4. Earnings

**Source:** Finnhub `/stock/earnings`

Fields:
- symbol
- estimate
- actual
- period
- surprise
- surprisePercent
- year
- quarter
- ingestion_timestamp
- batch_id

## 5. Recommendations

**Source:** Finnhub `/stock/recommendation`

Fields:
- symbol
- period
- strongBuy
- buy
- hold
- sell
- strongSell
- ingestion_timestamp
- batch_id

## 6. Company Peers

**Source:** Finnhub `/stock/peers`

Fields:
- symbol
- peer_symbol
- ingestion_timestamp
- batch_id

## 7. Company News

**Source:** Finnhub `/company-news`

Fields:
- id
- category
- datetime
- headline
- image
- related
- source
- summary
- url
- ingestion_timestamp
- batch_id

**Deduplication key:** id
