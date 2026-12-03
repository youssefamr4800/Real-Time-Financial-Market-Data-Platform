from prometheus_client import Counter, Gauge, Histogram, start_http_server


# Total messages successfully committed
MESSAGES_PROCESSED = Counter(
    "kafka_messages_processed_total",
    "Total number of Kafka messages successfully committed",
    ["topic"]
)

# Number of messages waiting in the current batch
BATCH_SIZE = Gauge(
    "kafka_consumer_batch_size",
    "Current number of messages waiting to be flushed"
)

# Time spent processing and persisting a batch
BATCH_DURATION = Histogram(
    "kafka_batch_processing_seconds",
    "Time spent processing a Kafka batch"
)

# S3 upload failures
S3_UPLOAD_FAILURES = Counter(
    "s3_upload_failures_total",
    "Total number of failed S3 batch uploads"
)

# Consumer running state
CONSUMER_RUNNING = Gauge(
    "kafka_consumer_running",
    "Whether the Kafka consumer is running"
)


def start_metrics_server(port: int = 8000):
    start_http_server(port)