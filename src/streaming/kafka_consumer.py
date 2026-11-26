
import json
import logging

from confluent_kafka import Consumer, KafkaException

logger = logging.getLogger(__name__)


class KafkaConsumer:
    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        topic: str = "stock-trades",
        group_id: str = "financial-market-consumer"
    ):
        config = {
            "bootstrap.servers": bootstrap_servers,
            "group.id": group_id,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False
        }

        self.consumer = Consumer(config)
        self.topic = topic

    def subscribe(self):
        self.consumer.subscribe([self.topic])
        logger.info("Subscribed to topic: %s", self.topic)

    def consume(self, timeout: float = 1.0):
        message = self.consumer.poll(timeout)

        if message is None:
            return None

        if message.error():
            raise KafkaException(message.error())

        try:
            trade = json.loads(message.value().decode("utf-8"))

            logger.info(
                "Message received | Topic: %s | Partition: %s | Offset: %s",
                message.topic(),
                message.partition(),
                message.offset()
            )

            return {
                "trade": trade,
                "message": message,
                "kafka_metadata": {
                        "topic": message.topic(),
                        "partition": message.partition(),
                        "offset": message.offset() 
                    }
            }

        except (json.JSONDecodeError, UnicodeDecodeError):
            logger.exception("Failed to deserialize Kafka message")
            raise

    def commit_message(self, message):
        self.consumer.commit(
            message=message,
            asynchronous=False
        )

        logger.info(
            "Offset committed | Partition: %s | Next offset: %s",
            message.partition(),
            message.offset() + 1
        )

    def close(self):
        self.consumer.close()
        logger.info("Kafka consumer closed")
