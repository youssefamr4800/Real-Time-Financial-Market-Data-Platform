
import logging
import time
import uuid

from pathlib import Path

from src.streaming.kafka_consumer import KafkaConsumer
from src.storage.jsonl_writer import JSONLWriter
from src.storage.s3_storage import S3Storage
from src.storage.upload_manifest import UploadManifest


logger = logging.getLogger(__name__)

S3_BUCKET_NAME = "financial-market-data-youssef-2026"


class KafkaConsumerRunner:

    def __init__(
        self,
        batch_size: int = 100,
        flush_interval: float = 5.0,
        output_dir: str = "data/raw/stock_trades"
    ):
        self.consumer = KafkaConsumer()
        self.writer = JSONLWriter()

        self.s3_storage = S3Storage(
            bucket_name=S3_BUCKET_NAME
        )

        self.upload_manifest = UploadManifest()

        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.output_dir = Path(output_dir)

    def flush_batch(self, batch: list[dict]) -> None:

        if not batch:
            return

        # 1. Extract trade records
        trades = [
                    {
                        **item["trade"],
                        "kafka_metadata": item["kafka_metadata"]
                    }
                    for item in batch
                ]

        last_message = batch[-1]["message"]

        # 2. Generate a unique batch ID
        batch_id = str(uuid.uuid4())

        filename = f"batch_{batch_id}.jsonl"

        local_file_path = self.output_dir / filename

        s3_object_key = f"raw/stock_trades/{filename}"

        # 3. Persist the batch locally
        self.writer.write_records(
            file_path=str(local_file_path),
            records=trades
        )

        logger.info(
            "Successfully saved %d trades locally: %s",
            len(trades),
            local_file_path
        )

        # 4. Attempt S3 upload
        try:
            self.s3_storage.upload_jsonl(
                records=trades,
                object_key=s3_object_key
            )

            logger.info(
                "Successfully uploaded batch to S3: %s",
                s3_object_key
            )

        except Exception:
            logger.exception(
                "S3 upload failed for batch: %s",
                batch_id
            )

            # Register the local file for later recovery.
            # If this operation fails, the exception propagates
            # and the Kafka offset will NOT be committed.
            self.upload_manifest.add_pending(
                file_path=str(local_file_path),
                object_key=s3_object_key,
                dataset="stock_trades"
            )

            logger.warning(
                "Batch registered for S3 recovery: %s",
                s3_object_key
            )

        # 5. Commit Kafka offset only after durable storage
        self.consumer.commit_message(last_message)

        logger.info(
            "Batch completed | Batch ID: %s | Trades: %d",
            batch_id,
            len(trades)
        )

    def run(self):

        self.consumer.subscribe()

        batch = []
        last_flush_time = time.monotonic()
        shutdown_requested = False

        logger.info("Kafka consumer runner started")

        try:
            while True:

                result = self.consumer.consume(timeout=1.0)

                if result is not None:
                    batch.append(result)

                elapsed = time.monotonic() - last_flush_time

                should_flush = (
                    len(batch) >= self.batch_size
                    or (
                        bool(batch)
                        and elapsed >= self.flush_interval
                    )
                )

                if should_flush:

                    self.flush_batch(batch)

                    # Clear only after successful offset commit.
                    batch.clear()

                    last_flush_time = time.monotonic()

        except KeyboardInterrupt:
            shutdown_requested = True
            logger.info("Shutdown requested")

        finally:
            try:
                # Flush remaining messages only on graceful shutdown.
                # If another error caused the runner to exit,
                # leave uncommitted messages for Kafka to replay.
                if shutdown_requested and batch:
                    logger.info("Flushing remaining trades...")

                    try:
                        self.flush_batch(batch)
                        batch.clear()

                    except Exception:
                        logger.exception(
                            "Failed to flush remaining batch. "
                            "Kafka messages will remain uncommitted."
                        )

            finally:
                self.consumer.close()

            logger.info("Kafka consumer runner stopped")


def main():

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

    runner = KafkaConsumerRunner()
    runner.run()


if __name__ == "__main__":
    main()
