# Real-Time Financial Market Data Platform

A data engineering platform that collects US stock market data from [Finnhub](https://finnhub.io/), organizes it through Bronze, Silver and Gold layers in Amazon Redshift, and serves it to an analytics dashboard [Streamlit Demo](https://drive.google.com/file/d/1iq73cyfLLGqZ3ZEzDozgYA_qcP8ElRZA/view?usp=sharing).

`Python` · `Apache Kafka` · `Amazon S3` · `Amazon Redshift` · `dbt` · `Apache Airflow` · `Prometheus` · `Grafana` · `Streamlit` · `Docker Compose`

![Data Pipeline Architecture](docs/images/architecture/Pipeline%20architecture.png)

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Data Pipeline](#data-pipeline)
- [Data Warehouse Design](#data-warehouse-design)
- [Data Quality](#data-quality)
- [Orchestration](#orchestration)
- [Monitoring and Observability](#monitoring-and-observability)
- [Dashboard](#dashboard)
- [Project Structure](#project-structure)
- [Installation and Setup](#installation-and-setup)
- [How to Run](#how-to-run)
- [Challenges and Engineering Decisions](#challenges-and-engineering-decisions)
- [Known Limitations](#known-limitations)
- [Future Improvements](#future-improvements)
- [Author](#author)

## Overview

### Business problem

Market analysis draws on prices, trades, company profiles, fundamentals, earnings, analyst ratings and news. These arrive through different endpoints, in different shapes and at different speeds, with repeated and incomplete records. Analysts need them consistent, traceable and queryable in one place.

### Solution

The platform ingests REST data in batches and trade events over WebSocket, keeps the raw payloads, models them into a dimensional warehouse, tests the results and exposes them for analysis. Operators can see pipeline runs, consumer health and warehouse freshness in Grafana.

"Real-time" refers to **trade ingestion** (WebSocket → Kafka → S3). Loading into Redshift and the dbt transformations run as a batch job, so the dashboard shows data as of the last warehouse run.

This is a portfolio project designed to run locally against AWS services. It is not hardened for production.

## Key Features

| Area | What is implemented |
|---|---|
| Batch ingestion | Symbol universe plus eight datasets from the Finnhub REST API, with throttling, retries and per-symbol checkpoints |
| Streaming ingestion | Finnhub WebSocket to Kafka, consumed in micro-batches with manual offset commits |
| Storage | Local JSONL, Amazon S3 raw zone, Redshift `SUPER` tables |
| Medallion architecture | Bronze (raw), Silver (10 models), Gold (2 dimensions, 8 facts, 1 bridge) |
| History | SCD Type 2 snapshot of company profiles |
| Data quality | Ingestion validators and 238 dbt data tests |
| Orchestration | Two Airflow DAGs |
| Observability | Prometheus consumer metrics and a Grafana dashboard over Prometheus, Airflow metadata and Redshift |
| Analytics | Multi-page Streamlit dashboard on the Gold layer |

## System Architecture

```mermaid
flowchart LR
    subgraph SRC["Source: Finnhub"]
        REST["REST API"]
        WS["WebSocket trades"]
    end

    subgraph ING["Ingestion (Python)"]
        BATCH["Batch pipelines<br/>+ validators"]
        PROD["WebSocket producer"]
        KAFKA[["Kafka topic<br/>stock-trades"]]
        CONS["Micro-batch consumer"]
    end

    S3[("Amazon S3<br/>raw/*.jsonl")]

    subgraph RS["Amazon Redshift"]
        BRONZE[("Bronze")]
        SILVER[("Silver")]
        SNAP[("Company snapshot")]
        GOLD[("Gold")]
    end

    DASH["Streamlit dashboard"]

    REST --> BATCH --> S3
    WS --> PROD --> KAFKA --> CONS --> S3
    S3 -->|COPY| BRONZE
    BRONZE -->|dbt| SILVER
    SILVER -->|dbt snapshot| SNAP
    SILVER -->|dbt| GOLD
    SNAP --> GOLD
    GOLD --> DASH

    AF["Apache Airflow"] -.->|runs| BATCH
    AF -.->|runs load, dbt, tests| RS

    CONS -.->|metrics :8000| PROM["Prometheus"]
    PROM --> GRAF["Grafana"]
    AF -.->|metadata DB| GRAF
    GOLD -.->|SQL| GRAF
```

The WebSocket producer and Kafka consumer run as processes on the host, outside Airflow. Kafka, Airflow, PostgreSQL (Airflow metadata), Prometheus, Grafana and Streamlit run in Docker Compose. S3 and Redshift are managed AWS services that you provision yourself.

## Technology Stack

| Responsibility | Technology | Why it is used |
|---|---|---|
| Language | Python 3.12+, [uv](https://docs.astral.sh/uv/) | Ingestion code and locked, reproducible dependencies |
| Source access | `requests`, `websocket-client` | REST extraction and streaming subscription |
| Streaming | Apache Kafka (KRaft, single node), `confluent-kafka` | Buffers trades and decouples the producer from storage |
| Raw storage | Amazon S3, `boto3` | Durable, replayable copy of source payloads |
| Warehouse | Amazon Redshift (`SUPER` type) | Loads semi-structured JSON and serves analytical SQL |
| Transformation | dbt (`dbt-redshift`) | Versioned SQL models, snapshots and tests |
| Orchestration | Apache Airflow 3.4.0 (LocalExecutor) | Task ordering, retries and run history |
| Local state | SQLite, JSON manifest | Extraction checkpoints and failed-upload tracking |
| Monitoring | Prometheus, Grafana | Metrics collection and dashboards |
| Visualization | Streamlit, Plotly, pandas | Interactive analysis of Gold data |
| Runtime | Docker, Docker Compose | Consistent local environment |

## Data Pipeline

### Batch ingestion

| Dataset | Finnhub endpoint | Notes |
|---|---|---|
| Symbol universe | `stock/symbol` | Keeps common stocks on `XNAS`, `XNYS`, `XASE`, `TXSE`; rewrites `config/symbols.json` |
| `stock_quotes` | `quote` | Point-in-time snapshot |
| `company_profiles` | `stock/profile2` | |
| `basic_financials` | `stock/metric` | Current metrics and annual/quarterly series |
| `company_peers` | `stock/peers` | |
| `earnings` | `stock/earnings` | Estimate, actual and surprise |
| `recommendations` | `stock/recommendation` | Analyst rating counts |
| `company_news` | `company-news` | Previous 7 days |
| `general_news` | `news` | General category |

Each record is wrapped with metadata (`source`, `endpoint`, `batch_id`, timestamps) and, for validated datasets, a `quality` block. A batch is written to `data/raw/<dataset>/` and uploaded to `raw/<dataset>/` in S3.

The configured universe holds about 4,900 symbols and requests are spaced at least 1.1 seconds apart, so **each per-symbol pipeline takes roughly 1.5 hours or more**.

### Streaming ingestion

1. `finnhub_websocket` subscribes to every symbol in `config/symbols.json`, normalizes each trade and publishes it to `stock-trades`, keyed by symbol, with `acks=all`.
2. `consumer_runner` collects up to 100 messages, or flushes after 5 seconds.
3. The batch is saved locally with its Kafka topic, partition and offset, then uploaded to S3.
4. The offset is committed only after the upload succeeds or the file is registered for recovery.

### From source to analytics

1. `load_bronze` lists S3 files, skips those recorded in `bronze.loaded_files`, and `COPY`s each new file.
2. dbt builds Silver: flattening nested JSON, typing, standardizing and deduplicating.
3. `dbt snapshot` records company profile changes.
4. dbt builds Gold, then runs the tests.

### Error handling and recovery

| Failure | Handling |
|---|---|
| HTTP 408, 429, 500, 502, 503, 504, timeouts, connection errors | Up to 3 retries with exponential backoff; 429 waits at least 60 s and honors a longer `Retry-After` |
| One symbol fails to extract | Marked `failed` in SQLite; the run continues |
| Interrupted batch run | Symbols not yet marked `completed` stay `pending`. Completion is recorded after the whole dataset batch is saved |
| S3 upload fails | Local file is added to `data/state/pending_s3_uploads.json` for manual recovery |
| WebSocket disconnects | Reconnects with backoff from 1 s up to 30 s |
| Consumer stops before commit | Kafka redelivers the uncommitted messages (at-least-once) |
| Redshift `COPY` fails | The file is not recorded as loaded, so the next run retries it |
| Airflow task fails | One retry after 2 minutes |

## Data Warehouse Design

| Layer | Schema | Materialization | Purpose |
|---|---|---|---|
| Bronze | `bronze` | Tables loaded by `COPY` | Raw payload in a `SUPER` column plus `loaded_at` |
| Silver | `silver` | dbt tables (`stg_*`) | Typed, flattened and cleaned records |
| History | `snapshots` | dbt snapshot | SCD Type 2 versions of company profiles |
| Gold | `gold` | dbt tables | Dimensions, facts and a bridge for analysis |

### Gold layer ERD

Key columns only. See the [Gold data catalog](docs/data-catalogs/gold_data_catalog.md) and the [full schema image](docs/images/architecture/gold_schema.png).

```mermaid
erDiagram
    dim_companies {
        varchar company_key PK
        varchar ticker
        varchar company_name
        varchar industry
        boolean is_current
    }
    dim_dates {
        int date_key PK
        date date_day
        int year
        int quarter
        int month
    }
    fact_stock_quotes {
        varchar quote_key PK
        varchar company_key FK
        int date_key FK
        timestamp quote_timestamp
        decimal current_price
    }
    fact_stock_trades {
        varchar trade_record_key PK
        varchar company_key FK
        int date_key FK
        decimal price
        int volume
    }
    fact_earnings {
        varchar earnings_key PK
        varchar company_key FK
        int date_key FK
        decimal estimate
        decimal actual
    }
    fact_recommendations {
        varchar recommendation_key PK
        varchar company_key FK
        int date_key FK
        decimal sentiment_score
    }
    fact_basic_financial_metrics {
        varchar financial_metric_key PK
        varchar company_key FK
        varchar metric_name
        varchar metric_value
    }
    fact_basic_financial_series {
        varchar financial_series_key PK
        varchar company_key FK
        int date_key FK
        varchar metric_name
        decimal metric_value
    }
    fact_company_news {
        varchar company_news_key PK
        varchar company_key FK
        int date_key FK
        bigint article_id
    }
    fact_general_news {
        varchar general_news_key PK
        int date_key FK
        bigint article_id
    }
    bridge_company_peers {
        varchar company_peer_key PK
        varchar company_key FK
        varchar peer_company_key FK
        varchar peer_ticker
    }

    dim_companies ||--o{ fact_stock_quotes : has
    dim_companies |o--o{ fact_stock_trades : has
    dim_companies |o--o{ fact_earnings : has
    dim_companies ||--o{ fact_recommendations : has
    dim_companies ||--o{ fact_basic_financial_metrics : has
    dim_companies ||--o{ fact_basic_financial_series : has
    dim_companies ||--o{ fact_company_news : has
    dim_companies ||--o{ bridge_company_peers : source
    dim_companies |o--o{ bridge_company_peers : peer
    dim_dates |o--o{ fact_stock_quotes : dates
    dim_dates |o--o{ fact_stock_trades : dates
    dim_dates |o--o{ fact_earnings : dates
    dim_dates |o--o{ fact_recommendations : dates
    dim_dates |o--o{ fact_basic_financial_series : dates
    dim_dates |o--o{ fact_company_news : dates
    dim_dates |o--o{ fact_general_news : dates
```

### Dimensions

| Table | Grain | Notes |
|---|---|---|
| `dim_companies` | One row per company profile version | Built from the snapshot; `is_current` marks the active version |
| `dim_dates` | One row per day, 1985-01-01 to 2035-12-31 | Generated calendar attributes |

### Facts

| Table | Grain |
|---|---|
| `fact_stock_quotes` | Ticker and quote timestamp |
| `fact_stock_trades` | Ingested trade record |
| `fact_earnings` | Ticker and earnings period |
| `fact_recommendations` | Ticker, period and batch |
| `fact_basic_financial_metrics` | Ticker, metric and batch |
| `fact_basic_financial_series` | Ticker, period type, metric, period and batch |
| `fact_company_news` | Ticker, article and batch |
| `fact_general_news` | Article (latest version kept in Silver) |

### Bridge

`bridge_company_peers` models the many-to-many, directional company-to-peer relationship, one row per ticker, peer and batch. Peers missing from `dim_companies` are kept, with a null `peer_company_key` and `is_peer_company_in_dim = false`.

Further reference: [data dictionary](docs/data-catalogs/data-dictionary.md), [Silver catalog](docs/data-catalogs/silver_data_catalog.md), [lineage graph](docs/images/architecture/Lineage%20Graph.png).

## Data Quality

### At ingestion

Validators in `src/validation/` check structure, required fields and ticker consistency. The quote validator also checks positive prices, `high >= low` and timestamps. Invalid records are **kept and flagged**, not dropped. Silver models for company profiles, earnings and recommendations, and the Gold quote fact, filter on the flag.

### In dbt

| Test group | Count | Severity |
|---|---|---|
| Generic (`not_null`, `unique`, `accepted_values`, `relationships`) | 195 | error |
| Custom SQL tests in `tests/silver` and `tests/gold` | 41 | error |
| Custom SQL tests in `tests/silver` | 2 | warn |
| **Total** | **238** | |

Custom tests cover grain and duplicates, referential integrity, timestamp conversion, price and volume ranges, earnings surprise arithmetic, recommendation metrics, calendar logic and one current version per company.

The two warn-level tests report rows without failing the run:

- `assert_company_floating_shares_valid`: floating shares exceed shares outstanding.
- `assert_positive_stock_quote_prices`: quote price is zero or negative.

**PASS / WARN results:** the counts above are test *definitions*, taken from `dbt ls`. The repository does not store `dbt test` output, so no pass or warn totals are claimed here.

### Python tests

`tests/unit/` and `tests/integration/` contain test code and manual connectivity scripts. The unit suite does not currently pass cleanly (see [Known Limitations](#known-limitations)).

## Orchestration

Both DAGs are manually triggered (`schedule=None`), allow one active run, and are paused when first created.

### `financial_market_batch_ingestion`

Runs the pipelines sequentially:

`symbol universe → quotes → company profiles → basic financials → peers → earnings → recommendations → company news → general news`

![Batch ingestion DAG](docs/images/dags/financial_market_batch_ingestion_dag.png)

### `financial_market_warehouse`

`load_bronze → run_dbt_silver → run_dbt_snapshot → run_dbt_gold → run_dbt_tests`

![Warehouse DAG](docs/images/dags/financial_market_warehouse_dag.png)

The DAGs are independent: trigger the warehouse DAG after ingestion finishes.

## Monitoring and Observability

### Prometheus metrics

The Kafka consumer exposes these on port `8000`; Prometheus scrapes them every 5 seconds.

| Metric | Type | Meaning |
|---|---|---|
| `kafka_messages_processed_total{topic}` | Counter | Messages processed and committed |
| `kafka_consumer_batch_size` | Gauge | Messages waiting in the current batch |
| `kafka_batch_processing_seconds` | Histogram | Time to persist and commit a batch |
| `s3_upload_failures_total` | Counter | Failed streaming batch uploads |
| `kafka_consumer_running` | Gauge | Whether the consumer is running |

Batch pipelines and the WebSocket producer do not expose Prometheus metrics.

### Grafana dashboard

[`monitoring/financial_pipeline_dashboard.json`](monitoring/financial_pipeline_dashboard.json) has four sections:

| Section | Data source | Shows |
|---|---|---|
| Overall health | Airflow DB, Prometheus | Success rate, time since last success, failed runs, consumer status |
| Airflow | Airflow DB | Run states, durations, slowest and failed tasks |
| Kafka | Prometheus | Throughput, batch size, p95 duration, S3 failures, scrape health |
| Warehouse | Redshift | Gold row counts, freshness, records by symbol, quality flags |

![Overall pipeline health](docs/images/monitoring/Overall%20Pipeline%20Health.png)

<details>
<summary>More monitoring screenshots</summary>

![Airflow monitoring](docs/images/monitoring/Airflow%20Monitoring.png)
![Kafka monitoring](docs/images/monitoring/Kafka%20Monitoring.png)
![Data warehouse monitoring](docs/images/monitoring/Data%20Warehouse%20Monitoring.png)

</details>

## Dashboard

The Streamlit "Market Terminal" turns the Gold layer into views for market, company and news analysis. Query results are cached for 5 minutes.

| Page | Content |
|---|---|
| Home | Company and industry counts, latest quote time |
| Market Overview | Advancers and decliners, daily change, relative performance, quote board |
| Stock Analysis | Candlesticks from captured quotes, hourly trade volume, VWAP |
| Fundamentals | Earnings, recommendations, metric trends and latest metrics |
| Market Intelligence | Peers, company comparison, industry coverage |
| News | Filterable company and market news with volume analytics |

![Market Overview page of the dashboard](docs/images/streamlit/Market%20Overview1.png)
![Stock Analysis](docs/images/streamlit/Stock%20Analysis.png)
![News](docs/images/streamlit/news.png)

<details>
<summary>More dashboard screenshots</summary>

![Home](docs/images/streamlit/Market%20Terminal.png)
![Relative performance and quote board](docs/images/streamlit/Market%20Overview2.png)
![Trading activity](docs/images/streamlit/Trading%20activity.png)
![Earnings](docs/images/streamlit/Earnings.png)
![Recommendations](docs/images/streamlit/recommendations.png)
![Metric trends](docs/images/streamlit/trends.png)
![All metrics](docs/images/streamlit/all%20metrics.png)
![Peers](docs/images/streamlit/Market%20Intelligence%20peers.png)
![Compare companies](docs/images/streamlit/Market%20Intelligence%20Compare%20companies.png)
![Companies by industry](docs/images/streamlit/Companies%20by%20industry.png)

</details>

<!-- To add a screenshot: save the image in docs/images/streamlit/ and add
     ![Description](docs/images/streamlit/your-file.png) in this section.
     Encode spaces in file names as %20. -->

## Project Structure

```text
.
├── airflow/
│   └── dags/                 # Batch ingestion and warehouse DAGs
├── config/
│   └── symbols.json          # Symbol universe
├── dashboard/                # Streamlit app (app.py, pages/, utils/, Dockerfile)
├── data/
│   └── state/                # Checkpoint database and S3 recovery manifest
├── docs/
│   ├── data-catalogs/        # Data dictionary, Silver and Gold catalogs
│   └── images/               # Architecture, DAG, monitoring and dashboard images
├── financial_market_dbt/
│   ├── analyses/             # Exploration SQL
│   ├── macros/
│   ├── models/               # bronze/ (sources), silver/, gold/
│   ├── snapshots/
│   ├── tests/                # silver/ and gold/
│   └── dbt_project.yml
├── monitoring/               # prometheus.yml and Grafana dashboard JSON
├── scripts/                  # API exploration scripts
├── src/
│   ├── ingestion/            # API client, extractors, pipelines, WebSocket producer
│   ├── monitoring/           # Prometheus metrics
│   ├── storage/              # JSONL, S3, upload manifest and recovery
│   ├── streaming/            # Kafka producer and consumer
│   ├── utils/                # Config, metadata, checkpoints
│   ├── validation/           # Record validators
│   └── warehouse/            # Redshift client and Bronze loader
├── tests/                    # unit/ and integration/
├── docker-compose.yml
├── Dockerfile                # Airflow image
├── pyproject.toml
└── uv.lock
```

## Installation and Setup

Run all commands from the repository root. Commands use a Bash-compatible shell.

### Prerequisites

- Docker with Docker Compose
- Python 3.12+ and [uv](https://docs.astral.sh/uv/getting-started/installation/)
- A [Finnhub API key](https://finnhub.io/) (check your plan's rate and WebSocket symbol limits)
- An AWS account with an S3 bucket, a Redshift endpoint reachable from your machine, and an IAM role attached to Redshift with read access to the bucket

### 1. Clone and install

```bash
git clone https://github.com/youssefamr4800/Real-Time-Financial-Market-Data-Platform.git
cd Real-Time-Financial-Market-Data-Platform
uv sync
```

### 2. Set your AWS resources

These values are set in code, not in environment variables. Replace them with your own:

| Value | Files |
|---|---|
| S3 bucket name | `src/streaming/consumer_runner.py`, `src/ingestion/ingestion_runner.py`, `src/ingestion/run_general_news_pipeline.py`, `src/storage/recover_s3_uploads.py`, `src/warehouse/bronze_loader.py`; also the manual test blocks in `src/storage/s3_client.py` and `s3_storage.py` |
| AWS region and profile name | `src/storage/s3_client.py` (the profile is also set in `docker-compose.yml`) |
| Redshift IAM role ARN | `src/warehouse/bronze_loader.py` |

Create the AWS profile the code expects:

```bash
aws configure --profile financial-market-data
```

### 3. Create `.env`

There is no `.env.example`, so create `.env` in the repository root. It is ignored by Git.

```dotenv
FINNHUB_API_KEY=<your-finnhub-api-key>

REDSHIFT_HOST=<your-redshift-endpoint>
REDSHIFT_PORT=5439
REDSHIFT_DATABASE=<database>
REDSHIFT_USER=<user>
REDSHIFT_PASSWORD=<password>

GRAFANA_ADMIN_PASSWORD=<choose-a-password>
AIRFLOW__API_AUTH__JWT_SECRET=<long-random-string>
```

### 4. Create the local Airflow files

```bash
mkdir -p airflow/logs airflow/plugins airflow/config
echo '{"airflow": "<choose-a-password>"}' > airflow/simple_auth_manager_passwords.json
```

Create the password file **before** starting Docker; otherwise Docker creates a directory at that path.

Create `airflow/config/profiles.yml` for dbt:

```yaml
financial_market_dbt:
  target: dev
  outputs:
    dev:
      type: redshift
      host: "{{ env_var('REDSHIFT_HOST') }}"
      port: 5439
      user: "{{ env_var('REDSHIFT_USER') }}"
      password: "{{ env_var('REDSHIFT_PASSWORD') }}"
      dbname: "{{ env_var('REDSHIFT_DATABASE') }}"
      schema: public
      threads: 4
      sslmode: require
```

### 5. Initialize the Bronze layer (once)

The DAGs do not create these objects.

```bash
uv run python -c "from src.warehouse.redshift_client import RedshiftClient; from src.warehouse.bronze_loader import BronzeLoader; c = RedshiftClient(); c.create_bronze_tables(); BronzeLoader(c).create_load_tracking_table()"
```

## How to Run

### Start the services

```bash
docker compose up -d --build
docker compose ps
```

| Service | URL | Login |
|---|---|---|
| Airflow | http://localhost:8080 | `airflow` and the password from step 4 |
| Streamlit | http://localhost:8501 | none |
| Grafana | http://localhost:3000 | `admin` / `GRAFANA_ADMIN_PASSWORD` |
| Prometheus | http://localhost:9090 | none |
| Consumer metrics | http://localhost:8000/metrics | available while the consumer runs |
| Kafka | `localhost:9092` | for host processes |

### Run the batch pipeline

In the Airflow UI, unpause and trigger `financial_market_batch_ingestion`. When it finishes, trigger `financial_market_warehouse`.

A single pipeline can also be run from the host:

```bash
uv run python -m src.ingestion.run_general_news_pipeline
```

### Run the streaming pipeline

In two terminals:

```bash
# Terminal 1: consumer
uv run python -m src.streaming.consumer_runner
```

```bash
# Terminal 2: producer
uv run python -m src.ingestion.finnhub_websocket
```

Trades arrive only when the market source is sending them. To send one synthetic AAPL trade instead (use a test environment, since the consumer stores it like a real one):

```bash
uv run python -m tests.integration.send_test_trade
```

Run the warehouse DAG to bring streamed trades into Redshift.

### Recover failed S3 uploads

```bash
uv run python -m src.storage.recover_s3_uploads
```

### Retry failed extractions

```bash
uv run python -c "from src.utils.extraction_state import reset_failed_tasks; reset_failed_tasks()"
```

Then run the batch DAG again.

### Set up Grafana

Data sources are not provisioned automatically.

1. Add a **Prometheus** data source with URL `http://prometheus:9090`.
2. Add a **PostgreSQL** data source named `grafana-postgresql-airflow`: host `postgres:5432`, database, user and password `airflow` (local development defaults), TLS disabled.
3. Add a **PostgreSQL** data source named `grafana-postgresql-datasource-redshift` using your Redshift connection, with TLS required.
4. Import `monitoring/financial_pipeline_dashboard.json`.

### Stop

```bash
docker compose down
```

## Challenges and Engineering Decisions

| Challenge | Decision | Trade-off |
|---|---|---|
| Not losing trades when S3 is unavailable | Disable auto-commit; commit only after S3 upload or registration in the recovery manifest | At-least-once delivery; recovery is manual |
| Identical trades may be real separate executions | Compute a `trade_signature` and **flag** repeats (`is_potential_duplicate`) without deleting them | Analysts decide whether to exclude flagged rows |
| Identifying each ingested trade | Key on Kafka topic, partition, offset, ticker and timestamp, with a fallback for older records without Kafka metadata | Identifies a delivered message, not an exchange execution |
| Reloading the same S3 file | Track loaded keys; run `COPY` and the tracking insert in one transaction | Relies on the loader being the only writer |
| Repeated quotes, profiles and earnings | Window-function deduplication; earnings prefer rows with both actual and estimate | Rules differ per dataset by design |
| Companies missing from the dimension | Trades and earnings use left joins to keep rows; quotes, recommendations, metrics and company news use inner joins; peers are flagged | Inner-joined facts exclude unknown companies |
| Changing company attributes | SCD Type 2 snapshot | Facts currently join to the current version only |
| Thousands of symbols under API limits | Request throttling, backoff and SQLite checkpoints | Long sequential runs |
| Semi-structured responses | Load JSON into `SUPER`, shape it in dbt | Parsing logic lives in SQL |

## Known Limitations

- **Checkpoints do not reset between runs.** Completed tasks are skipped on later runs. Only company news gets a new partition for each date window. Collecting new quotes, earnings or other datasets requires resetting `data/state/extraction_state.db`.
- **Partial failures can look successful.** Failed symbols and failed `COPY` files are logged but do not fail the Airflow task.
- **Offset commits assume one partition.** The consumer commits the last message in a batch, which covers only that message's partition.
- **No dead-letter handling.** A message that cannot be deserialized stops the consumer.
- **Full rebuilds.** Silver and Gold models are materialized as tables, not incrementally.
- **Local development setup.** Single-node Kafka without TLS or authentication, default Airflow database credentials, containers running as root, and `latest` image tags.
- **Unit tests.** `test_quote_extractor.py` calls the live API when imported, and two retry tests in `test_finnhub_client.py` fail. Some other files in `tests/unit/` define no pytest test functions.
- **State files are tracked in Git.** `data/state/` is listed in `.gitignore`, but its files were committed earlier. A fresh clone therefore starts with the author's completed checkpoints and pending-upload entries. Remove or reset them before your first run.

## Future Improvements

None of the following is implemented yet.

- Run-scoped checkpoints and scheduled DAGs, with the warehouse run triggered after ingestion
- Fail or alert on partial extraction and load failures
- Per-partition offset commits, a dead-letter topic and automated S3 recovery
- Incremental dbt models and point-in-time joins to `dim_companies`
- Move bucket, region and role settings to environment variables and add `.env.example`
- Provision Grafana data sources and dashboards as code, and add alert rules
- Run the producer and consumer as Compose services
- Fix and isolate unit tests, then run them and `dbt test` in CI
- Define AWS resources with infrastructure as code

## DeepWiki
For a deeper dive into the architecture, components, and implementation details, explore the project's DeepWiki documentation.

[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/youssefamr4800/Real-Time-Financial-Market-Data-Platform)

## Author

**Youssef Amr**, Data Engineer

- GitHub: [youssefamr4800](https://github.com/youssefamr4800)
- LinkedIn: [LinkedIn profile](https://www.linkedin.com/in/youssef-amr-01520224b/)

