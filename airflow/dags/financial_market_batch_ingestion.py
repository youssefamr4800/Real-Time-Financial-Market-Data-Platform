from datetime import datetime, timedelta

from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator

PROJECT_DIR = "/opt/airflow/project"

PIPELINES = [
    ("extract_symbol_universe", "run_symbol_universe_pipeline"),
    ("extract_quotes", "run_quote_pipeline"),
    ("extract_company_profiles", "run_company_profile_pipeline"),
    ("extract_basic_financials", "run_basic_financials_pipeline"),
    ("extract_company_peers", "run_company_peers_pipeline"),
    ("extract_earnings", "run_earnings_pipeline"),
    ("extract_recommendations", "run_recommendations_pipeline"),
    ("extract_company_news", "run_company_news_pipeline"),
    ("extract_general_news", "run_general_news_pipeline"),
]


with DAG(
    dag_id="financial_market_batch_ingestion",
    description="Run Finnhub batch extraction pipelines sequentially",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "data-engineering",
        "retries": 1,
        "retry_delay": timedelta(minutes=2),
    },
    tags=["finnhub", "ingestion", "batch"],
) as dag:

    previous_task = None

    for task_id, module_name in PIPELINES:
        task = BashOperator(
            task_id=task_id,
            bash_command=(
                f"cd {PROJECT_DIR} && " f"python -m src.ingestion.{module_name}"
            ),
        )

        if previous_task:
            previous_task >> task

        previous_task = task
