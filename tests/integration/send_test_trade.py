
from datetime import datetime, timezone

from src.streaming.kafka_producer import KafkaProducer


def main():
    producer = KafkaProducer()

    sample_trade = {
        "metadata": {
            "source": "finnhub",
            "endpoint": "websocket",
            "symbol": "AAPL",
            "ingestion_timestamp": datetime.now(timezone.utc).isoformat(),
            "event_timestamp": datetime.now(timezone.utc).isoformat()
        },
        "data": {
            "symbol": "AAPL",
            "price": 250.50,
            "volume": 10,
            "trade_conditions": [],
            "trade_timestamp": int(
                datetime.now(timezone.utc).timestamp() * 1000
            )
        }
    }

    try:
        producer.publish(sample_trade)
        remaining = producer.flush()

        if remaining == 0:
            print("Test message successfully delivered to Kafka")
        else:
            print(f"{remaining} messages remain undelivered")

    finally:
        producer.flush()


if __name__ == "__main__":
    main()
