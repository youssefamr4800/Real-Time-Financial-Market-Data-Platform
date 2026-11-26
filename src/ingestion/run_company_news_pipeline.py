
import os
import json
import logging

from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

from src.ingestion.finnhub_client import FinnhubClient
from src.ingestion.extractors.news_extractor import CompanyNewsExtractor
from src.ingestion.ingestion_runner import IngestionRunner
from src.validation.company_news_validator import CompanyNewsValidator

from src.utils.extraction_state import (
    initialize_database,
    initialize_tasks
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def load_symbols() -> list[str]:
    with open("config/symbols.json", "r", encoding="utf-8") as file:
        config = json.load(file)

    return [
        symbol.strip().upper()
        for symbol in config["symbols"]
        if isinstance(symbol, str) and symbol.strip()
    ]


def main():
    load_dotenv()

    api_key = os.getenv("FINNHUB_API_KEY")

    if not api_key:
        raise ValueError("FINNHUB_API_KEY is missing")

    symbols = load_symbols()

    # Collect news from the previous 7 days.
    today = datetime.now(timezone.utc).date()
    from_date = (today - timedelta(days=7)).isoformat()
    to_date = today.isoformat()

    logger.info(
        "News date range: %s to %s",
        from_date,
        to_date
    )

    # Create a unique checkpoint partition for this date range.
    checkpoint_partition = f"{from_date}_to_{to_date}"

    # Initialize checkpoint database and register tasks.
    initialize_database()

    initialize_tasks(
        endpoints=["company-news"],
        symbols=symbols,
        task_partition=checkpoint_partition
    )

    client = FinnhubClient(api_key=api_key)

    try:
        extractor = CompanyNewsExtractor(client)

        # Adapter: IngestionRunner calls extract(symbol),
        # while CompanyNewsExtractor also requires a date range.
        class DatedCompanyNewsExtractor:

            def extract(self, symbol: str):
                return extractor.extract(
                    symbol=symbol,
                    from_date=from_date,
                    to_date=to_date
                )

        validator = CompanyNewsValidator()

        runner = IngestionRunner(
            source="finnhub",
            endpoint="company-news",
            dataset="company_news",
            extractor=DatedCompanyNewsExtractor(),
            validator=validator,
            checkpointing=True,
            checkpoint_partition=checkpoint_partition
        )

        records = runner.run(symbols)

        valid_count = sum(
            1 for record in records
            if record["quality"]["is_valid"]
        )

        invalid_count = len(records) - valid_count

        total_articles = sum(
            len(record["data"])
            for record in records
            if isinstance(record["data"], list)
        )

        logger.info(
            "========== COMPANY NEWS INGESTION SUMMARY =========="
        )
        logger.info("Configured symbols: %s", len(symbols))
        logger.info("Successfully extracted: %s", len(records))
        logger.info("Total articles: %s", total_articles)
        logger.info("Valid records: %s", valid_count)
        logger.info("Invalid records: %s", invalid_count)

    finally:
        client.close()


if __name__ == "__main__":
    main()
