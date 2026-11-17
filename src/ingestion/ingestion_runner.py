
from datetime import datetime, timezone

from src.utils.metadata_builder import MetadataBuilder
from src.storage.jsonl_writer import JSONLWriter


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

        for symbol in symbols:

            try:
                # 1. Extract data from the API
                data = self.extractor.extract(symbol)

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
                    record["quality"] = self.validator.validate(record)

                records.append(record)

            except Exception as error:
                print(f"Failed to process {symbol}: {error}")
                continue

        # 6. Save records
        if records:
            file_path = (
                f"data/raw/{self.dataset}/"
                f"batch_{self.metadata_builder.batch_id}.jsonl"
            )

            self.writer.write_records(file_path, records)

            print(f"\nDataset: {self.dataset}")
            print(f"Batch ID: {self.metadata_builder.batch_id}")
            print(f"Records extracted: {len(records)}")
            print(f"File saved: {file_path}")

        return records
