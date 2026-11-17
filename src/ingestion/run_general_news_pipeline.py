
import os
import logging

from dotenv import load_dotenv

from src.ingestion.finnhub_client import FinnhubClient
from src.ingestion.extractors.news_extractor import GeneralNewsExtractor
from src.utils.metadata_builder import MetadataBuilder
from src.storage.jsonl_writer import JSONLWriter


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def main():

    load_dotenv()

    api_key = os.getenv("FINNHUB_API_KEY")

    client = FinnhubClient(api_key=api_key)
    extractor = GeneralNewsExtractor(client)

    category = "general"

    batch_metadata = MetadataBuilder(
        source="finnhub",
        endpoint="news"
    )

    writer = JSONLWriter()

    try:
        articles = extractor.extract(category=category)

        logger.info("Articles retrieved: %s", len(articles))

        records = []

        for article in articles:

            event_timestamp = None

            timestamp = article.get("datetime")

            if isinstance(timestamp, (int, float)) and not isinstance(timestamp, bool) and timestamp > 0:
                from datetime import datetime, timezone

                event_timestamp = datetime.fromtimestamp(
                    timestamp,
                    tz=timezone.utc
                ).isoformat()

            metadata = batch_metadata.build(
                category=category,
                event_timestamp=event_timestamp
            )

            records.append({
                "metadata": metadata,
                "data": article
            })

        if records:

            file_path = (
                f"data/raw/general_news/"
                f"batch_{batch_metadata.batch_id}.jsonl"
            )

            writer.write_records(file_path, records)

            logger.info("Batch ID: %s", batch_metadata.batch_id)
            logger.info("Records saved: %s", len(records))
            logger.info("File saved: %s", file_path)

    except Exception:
        logger.exception("General news ingestion failed")
        raise


if __name__ == "__main__":
    main()
