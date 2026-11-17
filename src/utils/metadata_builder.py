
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
        self.batch_id = batch_id or str(uuid.uuid4())

    def build(
        self,
        symbol: str | None = None,
        category: str | None = None,
        event_timestamp: str | None = None
    ) -> dict:

        metadata = {
            "source": self.source,
            "endpoint": self.endpoint,
            "batch_id": self.batch_id,
            "ingestion_timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "event_timestamp": event_timestamp
        }

        if symbol is not None:
            metadata["symbol"] = symbol

        if category is not None:
            metadata["category"] = category

        return metadata
