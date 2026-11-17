import os
import json
import logging
import requests

from dotenv import load_dotenv

from src.ingestion.finnhub_client import FinnhubClient
from src.ingestion.extractors.quote_extractor import QuoteExtractor
from src.utils.metadata_builder import MetadataBuilder
from src.storage.jsonl_writer import JSONLWriter
from src.validation.quote_validator import QuoteValidator


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def load_symbols() -> list[str]:
    """Load stock symbols from the JSON configuration file."""

    config_path = "config/symbols.json"

    with open(config_path, "r", encoding="utf-8") as file:
        config = json.load(file)

    symbols = config.get("symbols")

    if not isinstance(symbols, list) or not symbols:
        raise ValueError(
            "Symbols configuration must contain a non-empty list"
        )

    if not all(
        isinstance(symbol, str) and symbol.strip()
        for symbol in symbols
    ):
        raise ValueError(
            "Every symbol must be a non-empty string"
        )

    return [symbol.strip().upper() for symbol in symbols]


def main():
    # 1. Load environment variables
    load_dotenv()

    api_key = os.getenv("FINNHUB_API_KEY")

    if not api_key:
        raise ValueError("FINNHUB_API_KEY is missing from .env")

    # 2. Load symbols from configuration
    symbols = load_symbols()

    logger.info("Starting quote ingestion for %s symbols", len(symbols))

    # 3. Initialize components
    client = FinnhubClient(api_key=api_key)
    extractor = QuoteExtractor(client)

    metadata_builder = MetadataBuilder(
        source="finnhub",
        endpoint="quote"
    )

    validator = QuoteValidator()
    writer = JSONLWriter()

    records = []
    failed_symbols = []

    try:
        # 4. Process each symbol independently
        for symbol in symbols:

            try:
                logger.info("Extracting quote for %s", symbol)

                # Extract quote
                quote = extractor.extract(symbol)
                if not quote:
                    raise ValueError(f"Empty response for symbol: {symbol}")

                # Extract event timestamp
                event_timestamp = None

                if quote.get("t") and quote["t"] > 0:
                    from datetime import datetime, timezone

                    event_timestamp = datetime.fromtimestamp(
                        quote["t"],
                        tz=timezone.utc
                    ).isoformat()

                # Build metadata
                metadata = metadata_builder.build(
                    symbol=symbol,
                    event_timestamp=event_timestamp
                )

                # Validate record
                validation_result = validator.validate({
                    "metadata": metadata,
                    "data": quote
                })

                # Build final record
                record = {
                    "metadata": metadata,
                    "data": quote,
                    "quality": validation_result
                }

                records.append(record)

                logger.info(
                    "Successfully processed %s (valid=%s)",
                    symbol,
                    validation_result["is_valid"]
                )

            except requests.RequestException as error:
                logger.error(
                    "Failed to extract quote for %s: %s",
                    symbol,
                    error
                )

                failed_symbols.append(symbol)
                continue

        # 5. Save successful records
        if records:
            file_path = (
                f"data/raw/stock_quotes/"
                f"batch_{metadata_builder.batch_id}.jsonl"
            )

            writer.write_records(file_path, records)

            logger.info("Saved records to %s", file_path)

        else:
            logger.warning(
                "No records were extracted. No output file created."
            )

        # 6. Calculate execution statistics
        valid_records = sum(
            1 for record in records
            if record["quality"]["is_valid"]
        )

        invalid_records = len(records) - valid_records

        successful_symbols = len(records)

        # 7. Print execution summary
        print("\n========== INGESTION SUMMARY ==========")

        print(f"Batch ID: {metadata_builder.batch_id}")
        print(f"Configured symbols: {len(symbols)}")
        print(f"Successful symbols: {successful_symbols}")
        print(f"Failed symbols: {len(failed_symbols)}")
        print(f"Valid records: {valid_records}")
        print(f"Invalid records: {invalid_records}")

        if records:
            print(f"File saved: {file_path}")

        if failed_symbols:
            print(f"Failed symbols: {failed_symbols}")

        print("=======================================\n")

    finally:
        # 8. Always close the HTTP session
        client.close()


if __name__ == "__main__":
    main()