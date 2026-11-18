
import logging
import time

from src.streaming.kafka_consumer import KafkaConsumer
from src.storage.jsonl_writer import JSONLWriter

logger = logging.getLogger(__name__)


class KafkaConsumerRunner:
    def __init__(
        self,
        batch_size: int = 100,
        flush_interval: float = 5.0,
        output_path: str = "data/raw/stock_trades/trades.jsonl"
    ):
        self.consumer = KafkaConsumer()
        self.writer = JSONLWriter()

        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.output_path = output_path

    def flush_batch(self, batch: list[dict]) -> None:
        if not batch:
            return

        # Extract financial trade records
        trades = [item["trade"] for item in batch]

        # Get the last Kafka message in the batch
        last_message = batch[-1]["message"]

        # Step 1: Save trades to JSONL
        self.writer.write_records(self.output_path, trades)

        logger.info(
            "Successfully stored %s trades in %s",
            len(trades),
            self.output_path
        )

        # Step 2: Commit the last message's offset
        self.consumer.commit_message(last_message)

    def run(self):
        self.consumer.subscribe()

        batch = []
        last_flush_time = time.monotonic()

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

                    batch.clear()
                    last_flush_time = time.monotonic()

        except KeyboardInterrupt:
            logger.info("Shutdown requested")

        finally:
            try:
                if batch:
                    logger.info("Flushing remaining trades...")
                    self.flush_batch(batch)
                    batch.clear()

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
