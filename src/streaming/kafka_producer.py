import json
import logging

from confluent_kafka import Producer

logger = logging.getLogger(__name__)


class KafkaProducer:
    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        topic: str = "stock-trades"
    ):
        self.topic = topic

        config = {
            "bootstrap.servers": bootstrap_servers,
            "acks": "all",
        }

        self.producer = Producer(config)

    def delivery_report(self, error, message):
        if error is not None:
            logger.error("Message delivery failed: %s", error)
            return

        logger.info(
            "Message delivered | Topic: %s | Partition: %s | Offset: %s",
            message.topic(),
            message.partition(),
            message.offset()
        )

    def publish(self, trade: dict):
        symbol = trade["metadata"]["symbol"]

        self.producer.produce(
            topic=self.topic,
            key=symbol,
            value=json.dumps(trade),
            callback=self.delivery_report
        )

        self.producer.poll(0)

    def flush(self):
        remaining = self.producer.flush(timeout=10)
        if remaining > 0:
            logger.warning(
                "%s messages were not delivered",
                remaining
            )

        return remaining