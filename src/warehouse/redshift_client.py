
import os
import logging

import psycopg
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class RedshiftClient:
    """Manage connections and SQL execution against Amazon Redshift."""

    def __init__(self):
        self.host = os.getenv("REDSHIFT_HOST")
        self.port = int(os.getenv("REDSHIFT_PORT", "5439"))
        self.database = os.getenv("REDSHIFT_DATABASE")
        self.user = os.getenv("REDSHIFT_USER")
        self.password = os.getenv("REDSHIFT_PASSWORD")

        self._validate_config()

    def _validate_config(self):
        required = {
            "REDSHIFT_HOST": self.host,
            "REDSHIFT_DATABASE": self.database,
            "REDSHIFT_USER": self.user,
            "REDSHIFT_PASSWORD": self.password,
        }

        missing = [key for key, value in required.items() if not value]

        if missing:
            raise ValueError(
                f"Missing Redshift environment variables: {missing}"
            )

    def connect(self):
        """Create and return a Redshift database connection."""

        logger.info("Connecting to Amazon Redshift...")

        return psycopg.connect(
            host=self.host,
            port=self.port,
            dbname=self.database,
            user=self.user,
            password=self.password,
            sslmode="require",
            connect_timeout=10,
        )

    def execute(self, sql: str, params=None):
        """Execute SQL and commit the transaction."""

        with self.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(sql, params)

                try:
                    result = cursor.fetchall()
                except psycopg.ProgrammingError:
                    result = None

            connection.commit()

        return result

    
    def create_bronze_tables(self):
        """Create the Bronze schema and raw tables for all datasets."""

        datasets = [
            "stock_quotes",
            "company_profiles",
            "basic_financials",
            "earnings",
            "recommendations",
            "company_peers",
            "company_news",
            "general_news",
            "stock_trades",
        ]

        with self.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("CREATE SCHEMA IF NOT EXISTS bronze;")

                for dataset in datasets:
                    sql = f"""
                    CREATE TABLE IF NOT EXISTS bronze.{dataset} (
                        payload SUPER,
                        loaded_at TIMESTAMP DEFAULT GETDATE()
                    );
                    """
                    cursor.execute(sql)
                    logger.info("Bronze table ready: bronze.%s", dataset)

            connection.commit()

        logger.info("All Bronze tables initialized successfully.")

