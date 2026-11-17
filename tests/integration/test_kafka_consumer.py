
import logging
import time

from src.streaming.kafka_consumer import KafkaConsumer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


def test_consume_trade():
    consumer = KafkaConsumer(
        topic="stock-trades",
        group_id=f"test-consumer-{time.time_ns()}"
    )

    try:
        consumer.subscribe()

        trade = None
        deadline = time.time() + 10

        while time.time() < deadline:
            trade = consumer.consume(timeout=1.0)

            if trade is not None:
                break

        assert trade is not None, "No message received from Kafka"

        assert trade["metadata"]["symbol"] == "AAPL"
        assert trade["data"]["price"] == 355.31
        assert trade["data"]["volume"] == 100

        logging.info("Successfully consumed and validated trade")

    finally:
        consumer.close()
