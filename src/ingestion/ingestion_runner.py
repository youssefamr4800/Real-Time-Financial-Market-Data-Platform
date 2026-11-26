
import logging
from datetime import datetime, timezone

import requests

from src.utils.metadata_builder import MetadataBuilder
from src.utils.extraction_state import (
    get_pending_tasks,
    mark_attempt_started,
    mark_completed,
    mark_failed,
    get_extraction_progress,
)
from src.storage.jsonl_writer import JSONLWriter
from src.storage.s3_storage import S3Storage
from src.storage.upload_manifest import UploadManifest


logger = logging.getLogger(__name__)

S3_BUCKET_NAME = "financial-market-data-youssef-2026"


class IngestionRunner:

    def __init__(
        self,
        source: str,
        endpoint: str,
        dataset: str,
        extractor,
        validator=None,
        checkpointing=False,
        checkpoint_partition=""
    ):
        self.source = source
        self.endpoint = endpoint
        self.dataset = dataset
        self.extractor = extractor
        self.validator = validator
        self.checkpointing = checkpointing
        self.checkpoint_partition = checkpoint_partition

        self.writer = JSONLWriter()

        self.s3_storage = S3Storage(
            bucket_name=S3_BUCKET_NAME
        )

        self.upload_manifest = UploadManifest()

        self.metadata_builder = MetadataBuilder(
            source=source,
            endpoint=endpoint
        )

    def run(self, symbols: list[str]) -> list[dict]:

        records = []
        successful_symbols = []

        extracted_count = 0
        failed_count = 0
        valid_count = 0
        invalid_count = 0

        logger.info(
            "Starting ingestion for dataset: %s",
            self.dataset
        )

        # 1. Retrieve pending tasks.
        if self.checkpointing:

            pending_tasks = get_pending_tasks(
                endpoint=self.endpoint,
                task_partition=self.checkpoint_partition
            )

            pending_symbols = {
                task["symbol"] for task in pending_tasks
            }

            symbols = [
                symbol for symbol in symbols
                if symbol in pending_symbols
            ]

            logger.info(
                "Pending extraction tasks: %s",
                len(symbols)
            )

        if not symbols:
            logger.info(
                "No pending tasks for endpoint: %s",
                self.endpoint
            )
            return records

        # 2. Extract data.
        for symbol in symbols:

            if self.checkpointing:
                mark_attempt_started(
                    self.endpoint,
                    symbol,
                    self.checkpoint_partition
                )

            try:
                data = self.extractor.extract(symbol)
                extracted_count += 1
                successful_symbols.append(symbol)

            except requests.exceptions.RequestException as error:
                failed_count += 1

                if self.checkpointing:
                    mark_failed(
                        self.endpoint,
                        symbol,
                        str(error),
                        self.checkpoint_partition
                    )

                logger.exception(
                    "Extraction failed for symbol: %s",
                    symbol
                )
                continue

            # 3. Extract event timestamp.
            event_timestamp = None

            if isinstance(data, dict):
                timestamp = data.get("t")

                if (
                    isinstance(timestamp, (int, float))
                    and not isinstance(timestamp, bool)
                    and timestamp > 0
                ):
                    event_timestamp = datetime.fromtimestamp(
                        timestamp,
                        tz=timezone.utc
                    ).isoformat()

            # 4. Build metadata.
            metadata = self.metadata_builder.build(
                symbol=symbol,
                event_timestamp=event_timestamp
            )

            record = {
                "metadata": metadata,
                "data": data
            }

            # 5. Validate record.
            if self.validator:

                quality = self.validator.validate(record)
                record["quality"] = quality

                if quality["is_valid"]:
                    valid_count += 1
                else:
                    invalid_count += 1

                    logger.warning(
                        "Invalid data for symbol: %s. Errors: %s",
                        symbol,
                        quality["errors"]
                    )

            else:
                valid_count += 1

            records.append(record)

        # 6. Save records locally and upload to S3.
        if records:

            batch_id = self.metadata_builder.batch_id

            local_file_path = (
                f"data/raw/{self.dataset}/"
                f"batch_{batch_id}.jsonl"
            )

            self.writer.write_records(
                local_file_path,
                records
            )

            logger.info(
                "Local file saved: %s",
                local_file_path
            )

            # Local persistence succeeded.
            if self.checkpointing:
                for symbol in successful_symbols:
                    mark_completed(
                        self.endpoint,
                        symbol,
                        self.checkpoint_partition
                    )

            s3_object_key = (
                f"raw/{self.dataset}/"
                f"batch_{batch_id}.jsonl"
            )

            try:
                self.s3_storage.upload_jsonl(
                    records=records,
                    object_key=s3_object_key
                )

                logger.info(
                    "S3 file location: s3://%s/%s",
                    S3_BUCKET_NAME,
                    s3_object_key
                )

            except Exception:
                logger.exception(
                    "S3 upload failed for dataset: %s, batch_id: %s",
                    self.dataset,
                    batch_id
                )

                self.upload_manifest.add_pending(
                    file_path=local_file_path,
                    object_key=s3_object_key,
                    dataset=self.dataset
                )

                logger.warning(
                    "Batch registered for S3 recovery: %s",
                    s3_object_key
                )

        # 7. Display summary.
        logger.info("=" * 15 + " INGESTION SUMMARY " + "=" * 15)
        logger.info("Dataset: %s", self.dataset)
        logger.info("Total symbols processed: %s", len(symbols))
        logger.info("Successfully extracted: %s", extracted_count)
        logger.info("Failed extractions: %s", failed_count)
        logger.info("Valid records: %s", valid_count)
        logger.info("Invalid records: %s", invalid_count)
        logger.info("Records saved: %s", len(records))
        logger.info("Batch ID: %s", self.metadata_builder.batch_id)

        if self.checkpointing:
            logger.info(
                "Checkpoint summary: %s",
                get_extraction_progress(
                    endpoint=self.endpoint,
                    task_partition=self.checkpoint_partition
                )
            )

        logger.info("=" * 50)

        return records
