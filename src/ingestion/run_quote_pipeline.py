
import os
from dotenv import load_dotenv

from src.ingestion.finnhub_client import FinnhubClient
from src.ingestion.extractors.quote_extractor import QuoteExtractor
from src.utils.metadata_builder import MetadataBuilder
from src.storage.jsonl_writer import JSONLWriter


def main():
    load_dotenv()

    api_key = os.getenv("FINNHUB_API_KEY")

    if not api_key:
        raise ValueError("FINNHUB_API_KEY is missing from .env")

    symbols = ["AAPL", "MSFT"]

    client = FinnhubClient(api_key=api_key)
    extractor = QuoteExtractor(client)

    # One builder = one ingestion batch.
    metadata_builder = MetadataBuilder(
        source="finnhub",
        endpoint="quote"
    )

    records = []

    try:
        for symbol in symbols:

            # 1. Extract original response.
            quote = extractor.extract(symbol)

            # 2. Convert Finnhub Unix timestamp to UTC.
            event_timestamp = None

            if quote.get("t") is not None:
                from datetime import datetime, timezone

                event_timestamp = datetime.fromtimestamp(
                    quote["t"],
                    tz=timezone.utc
                ).isoformat()

            # 3. Build metadata.
            metadata = metadata_builder.build(
                symbol=symbol,
                event_timestamp=event_timestamp
            )

            # 4. Combine metadata and original response.
            record = {
                "metadata": metadata,
                "data": quote
            }

            records.append(record)

        # 5. Store the batch in a unique file.
        file_path = (
            f"data/raw/stock_quotes/"
            f"batch_{metadata_builder.batch_id}.jsonl"
        )

        writer = JSONLWriter()
        writer.write_records(file_path, records)

        print(f"Batch ID: {metadata_builder.batch_id}")
        print(f"Records extracted: {len(records)}")
        print(f"File saved: {file_path}")

    finally:
        client.close()


if __name__ == "__main__":
    main()
