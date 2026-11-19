import logging
from psycopg import sql
from src.warehouse.redshift_client import RedshiftClient
from src.storage.s3_client import create_s3_client

logger = logging.getLogger(__name__)


class BronzeLoader:
    """Load raw JSONL files from S3 into Redshift Bronze tables."""

    S3_BUCKET = "financial-market-data-youssef-2026"

    IAM_ROLE = (
        "arn:aws:iam::525426877694:"
        "role/FinancialMarketRedshiftS3Role"
    )

    def __init__(self, redshift_client: RedshiftClient):
        self.redshift = redshift_client


    def load_dataset(self, dataset: str) -> dict:
        """Incrementally load new S3 files into a Bronze table."""

        allowed_datasets = {
            "stock_quotes",
            "company_profiles",
            "basic_financials",
            "earnings",
            "recommendations",
            "company_peers",
            "company_news",
            "general_news",
            "stock_trades",
        }

        if dataset not in allowed_datasets:
            raise ValueError(f"Unsupported dataset: {dataset}")

        logger.info("Starting Bronze ingestion for: %s", dataset)

        # 1. Discover available S3 files.
        s3_files = self.list_s3_files(dataset)

        # 2. Retrieve previously loaded files.
        loaded_files = self.get_loaded_files(dataset)

        # 3. Identify files that haven't been processed.
        new_files = sorted(set(s3_files) - loaded_files)

        logger.info(
            "Dataset: %s | Total files: %s | New files: %s",
            dataset,
            len(s3_files),
            len(new_files),
        )

        loaded_count = 0
        skipped_count = len(s3_files) - len(new_files)
        failed_files = []

        # 4. Load each new file individually.
        for s3_key in new_files:
            try:
                if self.load_file(dataset, s3_key):
                    loaded_count += 1

            except Exception:
                logger.exception("Failed to load S3 file: %s", s3_key)
                failed_files.append(s3_key)

        summary = {
            "dataset": dataset,
            "discovered": len(s3_files),
            "loaded": loaded_count,
            "skipped": skipped_count,
            "failed": len(failed_files),
            "failed_files": failed_files,
        }

        logger.info("Bronze ingestion summary: %s", summary)

        return summary


    
    def list_s3_files(self, dataset: str) -> list[str]:
        """Discover JSONL files belonging to a dataset in S3."""

        prefix = f"raw/{dataset}/"
        s3_client = create_s3_client()

        paginator = s3_client.get_paginator("list_objects_v2")

        files = []

        for page in paginator.paginate(
            Bucket=self.S3_BUCKET,
            Prefix=prefix,
        ):
            for obj in page.get("Contents", []):
                key = obj["Key"]

                if key.endswith(".jsonl"):
                    files.append(key)

        logger.info(
            "Discovered %s JSONL files for dataset %s",
            len(files),
            dataset,
        )

        return sorted(files)


    def create_load_tracking_table(self):
        """Create a table to track successfully loaded S3 files."""

        sql = """
        CREATE TABLE IF NOT EXISTS bronze.loaded_files (
            dataset_name VARCHAR(100) NOT NULL,
            s3_key VARCHAR(1024) NOT NULL,
            loaded_at TIMESTAMP DEFAULT GETDATE()
        );
        """

        self.redshift.execute(sql)

        logger.info("Bronze load tracking table is ready.")



    def get_loaded_files(self, dataset: str) -> set[str]:
        """Return S3 keys already loaded for a dataset."""

        sql = """
        SELECT s3_key
        FROM bronze.loaded_files
        WHERE dataset_name = %s;
        """

        results = self.redshift.execute(sql, (dataset,))

        loaded_files = {row[0] for row in results}

        logger.info(
            "Found %s previously loaded files for %s",
            len(loaded_files),
            dataset,
        )

        return loaded_files


    def load_file(self, dataset: str, s3_key: str) -> bool:
        """Load one S3 JSONL file and track it in one transaction."""

        allowed_datasets = {
            "stock_quotes",
            "company_profiles",
            "basic_financials",
            "earnings",
            "recommendations",
            "company_peers",
            "company_news",
            "general_news",
            "stock_trades",
        }

        if dataset not in allowed_datasets:
            raise ValueError(f"Unsupported dataset: {dataset}")

        if not s3_key.startswith(f"raw/{dataset}/") or not s3_key.endswith(".jsonl"):
            raise ValueError(f"Invalid S3 key for dataset {dataset}: {s3_key}")

        s3_uri = f"s3://{self.S3_BUCKET}/{s3_key}"

        with self.redshift.connect() as connection:
            with connection.cursor() as cursor:

                # Check whether this file was already loaded.
                cursor.execute(
                    """
                    SELECT 1
                    FROM bronze.loaded_files
                    WHERE dataset_name = %s AND s3_key = %s
                    LIMIT 1;
                    """,
                    (dataset, s3_key),
                )

                if cursor.fetchone():
                    logger.info("File already loaded, skipping: %s", s3_key)
                    return False

                # Load the complete JSON object into the SUPER column.
                copy_query = sql.SQL("""
                    COPY {} (payload)
                    FROM {}
                    IAM_ROLE {}
                    FORMAT AS JSON 'noshred';
                    """).format(
                        sql.Identifier("bronze", dataset),
                        sql.Literal(s3_uri),
                        sql.Literal(self.IAM_ROLE),
                )

                cursor.execute(copy_query)

                # Record the file only after COPY succeeds.
                cursor.execute(
                    """
                    INSERT INTO bronze.loaded_files
                        (dataset_name, s3_key)
                    VALUES (%s, %s);
                    """,
                    (dataset, s3_key),
                )

        logger.info("Successfully loaded and tracked: %s", s3_key)
        return True

