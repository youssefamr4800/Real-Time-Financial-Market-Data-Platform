
import logging

from src.streaming.kafka_producer import KafkaProducer


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


def test_publish_trade():
    producer = KafkaProducer()

    sample_trade = {
        "metadata": {
            "source": "finnhub",
            "endpoint": "websocket",
            "symbol": "AAPL",
            "ingestion_timestamp": "2026-11-17T15:30:00+00:00",
            "event_timestamp": "2026-11-17T15:29:58+00:00"
        },
        "data": {
            "symbol": "AAPL",
            "price": 355.31,
            "volume": 100,
            "trade_conditions": ["1"],
            "trade_timestamp": 1794929398000
        }
    }

    try:
        producer.publish(sample_trade)

        remaining = producer.flush()

        assert remaining == 0, (
            f"Some messages were not delivered: {remaining}"
        )

    finally:
        producer.flush()
