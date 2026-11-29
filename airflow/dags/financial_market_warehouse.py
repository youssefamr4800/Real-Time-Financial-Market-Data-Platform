
from datetime import datetime, timedelta

from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator


PROJECT_DIR = "/opt/airflow/project"

with DAG(
    dag_id="financial_market_warehouse",
    description="Load Bronze data and run dbt Gold transformations",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "data-engineering",
        "retries": 1,
        "retry_delay": timedelta(minutes=2),
    },
    tags=["warehouse", "redshift", "dbt"],
) as dag:

    load_bronze = BashOperator(
        task_id="load_bronze",
        bash_command=(
            f"cd {PROJECT_DIR} && "
            "python -m src.warehouse.load_bronze"
        ),
    )

    run_dbt_silver = BashOperator(
        task_id="run_dbt_silver",
        bash_command=(
            f"cd {PROJECT_DIR}/financial_market_dbt && "
            "dbt run --profiles-dir /opt/airflow/config/ --select silver"
        ),
    )


    run_dbt_snapshot = BashOperator(
        task_id="run_dbt_snapshot",
        bash_command=(
            f"cd {PROJECT_DIR}/financial_market_dbt && "
            "dbt snapshot --profiles-dir /opt/airflow/config/"
        ),
    )

    run_dbt_gold = BashOperator(
        task_id="run_dbt_gold",
        bash_command=(
            f"cd {PROJECT_DIR}/financial_market_dbt && "
            "dbt run --profiles-dir /opt/airflow/config/ --select gold"
        ),
    )

    run_dbt_tests = BashOperator(
        task_id="run_dbt_tests",
        bash_command=(
            f"cd {PROJECT_DIR}/financial_market_dbt && "
            "dbt test --profiles-dir /opt/airflow/config/"
        ),
    )

    load_bronze >> run_dbt_silver >> run_dbt_snapshot >> run_dbt_gold >> run_dbt_tests
