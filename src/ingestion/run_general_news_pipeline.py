
import os
import logging

from datetime import datetime, timezone
from dotenv import load_dotenv

from src.ingestion.finnhub_client import FinnhubClient
from src.ingestion.extractors.news_extractor import GeneralNewsExtractor
from src.validation.general_news_validator import GeneralNewsValidator
from src.utils.metadata_builder import MetadataBuilder
from src.utils.extraction_state import (
    initialize_database,
    initialize_tasks,
    get_pending_tasks,
    mark_attempt_started,
    mark_completed,
    mark_failed,
    get_extraction_progress,
)
from src.storage.jsonl_writer import JSONLWriter
from src.storage.s3_storage import S3Storage
from src.storage.upload_manifest import UploadManifest


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

S3_BUCKET_NAME = "financial-market-data-youssef-2026"
CATEGORY = "general"
ENDPOINT = "news"


def main():
    load_dotenv()

    api_key = os.getenv("FINNHUB_API_KEY")

    if not api_key:
        raise ValueError("FINNHUB_API_KEY is missing")

    # 1. Initialize and register the category checkpoint.
    initialize_database()

    initialize_tasks(
        endpoints=[ENDPOINT],
        symbols=[CATEGORY]
    )

    pending_tasks = get_pending_tasks(
        endpoint=ENDPOINT
    )

    if not any(
        task["symbol"] == CATEGORY
        for task in pending_tasks
    ):
        logger.info("No pending general news extraction task.")
        logger.info(
            "Checkpoint summary: %s",
            get_extraction_progress(endpoint=ENDPOINT)
        )
        return

    client = FinnhubClient(api_key=api_key)

    try:
        extractor = GeneralNewsExtractor(client)
        validator = GeneralNewsValidator()

        metadata_builder = MetadataBuilder(
            source="finnhub",
            endpoint=ENDPOINT
        )

        writer = JSONLWriter()
        s3_storage = S3Storage(bucket_name=S3_BUCKET_NAME)
        upload_manifest = UploadManifest()

        mark_attempt_started(
            ENDPOINT,
            CATEGORY
        )

        try:
            # 2. Extract all articles.
            articles = extractor.extract(category=CATEGORY)

            if not isinstance(articles, list):
                raise TypeError(
                    "General news extraction must return a list"
                )

        except Exception as error:
            mark_failed(
                ENDPOINT,
                CATEGORY,
                str(error)
            )
            raise

        logger.info("Articles retrieved: %d", len(articles))

        records = []
        valid_count = 0
        invalid_count = 0

        # 3. Build and validate one record per article.
        for article in articles:

            timestamp = (
                article.get("datetime")
                if isinstance(article, dict)
                else None
            )

            event_timestamp = None

            if (
                isinstance(timestamp, (int, float))
                and not isinstance(timestamp, bool)
                and timestamp > 0
            ):
                event_timestamp = datetime.fromtimestamp(
                    timestamp,
                    tz=timezone.utc
                ).isoformat()

            metadata = metadata_builder.build(
                category=CATEGORY,
                event_timestamp=event_timestamp
            )

            record = {
                "metadata": metadata,
                "data": article
            }

            quality = validator.validate(record)
            record["quality"] = quality

            if quality["is_valid"]:
                valid_count += 1
            else:
                invalid_count += 1

                logger.warning(
                    "Invalid article. Errors: %s",
                    quality["errors"]
                )

            records.append(record)

        # 4. Save locally and upload the batch to S3.
        if records:

            batch_id = metadata_builder.batch_id

            local_file_path = (
                f"data/raw/general_news/"
                f"batch_{batch_id}.jsonl"
            )

            writer.write_records(
                local_file_path,
                records
            )

            logger.info(
                "Local file saved: %s",
                local_file_path
            )

            # Local persistence succeeded.
            mark_completed(
                ENDPOINT,
                CATEGORY
            )

            s3_object_key = (
                f"raw/general_news/"
                f"batch_{batch_id}.jsonl"
            )

            try:
                s3_storage.upload_jsonl(
                    records=records,
                    object_key=s3_object_key
                )

                logger.info(
                    "S3 file location: s3://%s/%s",
                    S3_BUCKET_NAME,
                    s3_object_key
                )

            except Exception:
                logger.exception("S3 upload failed")

                upload_manifest.add_pending(
                    file_path=local_file_path,
                    object_key=s3_object_key,
                    dataset="general_news"
                )

                logger.warning(
                    "Batch registered for S3 recovery: %s",
                    s3_object_key
                )

        else:
            # An empty response is still a successful extraction.
            mark_completed(
                ENDPOINT,
                CATEGORY
            )

            logger.warning(
                "No general news articles were returned."
            )

        # 5. Summary.
        logger.info("========== GENERAL NEWS SUMMARY ==========")
        logger.info("Articles retrieved: %d", len(articles))
        logger.info("Valid articles: %d", valid_count)
        logger.info("Invalid articles: %d", invalid_count)
        logger.info("Records saved: %d", len(records))
        logger.info("Batch ID: %s", metadata_builder.batch_id)
        logger.info(
            "Checkpoint summary: %s",
            get_extraction_progress(endpoint=ENDPOINT)
        )
        logger.info("==========================================")

    finally:
        client.close()


if __name__ == "__main__":
    main()
