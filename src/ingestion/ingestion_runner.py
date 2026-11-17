
import logging
from datetime import datetime, timezone

import requests

from src.utils.metadata_builder import MetadataBuilder
from src.storage.jsonl_writer import JSONLWriter


logger = logging.getLogger(__name__)


class IngestionRunner:

    def __init__(
        self,
        source: str,
        endpoint: str,
        dataset: str,
        extractor,
        validator=None
    ):
        self.source = source
        self.endpoint = endpoint
        self.dataset = dataset
        self.extractor = extractor
        self.validator = validator

        self.writer = JSONLWriter()

        self.metadata_builder = MetadataBuilder(
            source=source,
            endpoint=endpoint
        )

    def run(self, symbols: list[str]) -> list[dict]:

        records = []

        # Initialize ingestion counters
        extracted_count = 0
        failed_count = 0
        valid_count = 0
        invalid_count = 0

        logger.info("Starting ingestion for dataset: %s", self.dataset)

        for symbol in symbols:

            # 1. Extract data from the API
            try:
                data = self.extractor.extract(symbol)
                extracted_count += 1

            except requests.exceptions.RequestException:
                failed_count += 1

                logger.exception(
                    "Extraction failed for symbol: %s",
                    symbol
                )
                continue

            # 2. Extract event timestamp if available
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

            # 3. Build metadata
            metadata = self.metadata_builder.build(
                symbol=symbol,
                event_timestamp=event_timestamp
            )

            # 4. Build the complete record
            record = {
                "metadata": metadata,
                "data": data
            }

            # 5. Validate if a validator was provided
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
                # No validator means we cannot classify validity.
                valid_count += 1

            records.append(record)

        # 6. Save records
        if records:

            file_path = (
                f"data/raw/{self.dataset}/"
                f"batch_{self.metadata_builder.batch_id}.jsonl"
            )

            self.writer.write_records(file_path, records)

            logger.info("File saved: %s", file_path)

        # 7. Display ingestion summary
        logger.info("=" * 15 + " INGESTION SUMMARY " + "=" * 15)
        logger.info("Dataset: %s", self.dataset)
        logger.info("Total symbols: %s", len(symbols))
        logger.info("Successfully extracted: %s", extracted_count)
        logger.info("Failed extractions: %s", failed_count)
        logger.info("Valid records: %s", valid_count)
        logger.info("Invalid records: %s", invalid_count)
        logger.info("Records saved: %s", len(records))
        logger.info("Batch ID: %s", self.metadata_builder.batch_id)
        logger.info("=" * 50)

        return records
