from datetime import datetime, timezone
import uuid


class MetadataBuilder:

    def __init__(
        self,
        source: str,
        endpoint: str,
        batch_id: str | None = None
    ):
        self.source = source
        self.endpoint = endpoint

        # Generate one ID for the entire ingestion batch.
        self.batch_id = batch_id or str(uuid.uuid4())

    def build(
        self,
        symbol: str,
        event_timestamp: str | None = None
    ) -> dict:

        ingestion_timestamp = datetime.now(timezone.utc).isoformat()

        return {
            "source": self.source,
            "endpoint": self.endpoint,
            "symbol": symbol,
            "batch_id": self.batch_id,
            "ingestion_timestamp": ingestion_timestamp,
            "event_timestamp": event_timestamp
        }
