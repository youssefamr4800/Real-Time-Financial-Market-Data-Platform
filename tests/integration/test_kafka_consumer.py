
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

        result = None
        deadline = time.time() + 10

        while time.time() < deadline:
            result = consumer.consume(timeout=1.0)

            if result is not None:
                break

        assert result is not None, "No message received from Kafka"

        trade = result["trade"]
        message = result["message"]

        assert trade["metadata"]["symbol"] == "AAPL"
        assert trade["data"]["price"] == 355.31
        assert trade["data"]["volume"] == 100

        assert message.topic() == "stock-trades"
        assert message.partition() == 0
        assert message.offset() >= 0

        logging.info(
            "Successfully consumed trade at offset %s",
            message.offset()
        )

    finally:
        consumer.close()
