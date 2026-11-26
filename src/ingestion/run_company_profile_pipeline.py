
import os
import json
import logging

from dotenv import load_dotenv

from src.ingestion.finnhub_client import FinnhubClient
from src.ingestion.extractors.company_extractor import CompanyProfileExtractor
from src.ingestion.ingestion_runner import IngestionRunner
from src.validation.company_profile_validator import CompanyProfileValidator
from src.utils.extraction_state import (
    initialize_database,
    initialize_tasks,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def load_symbols() -> list[str]:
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
    load_dotenv()

    api_key = os.getenv("FINNHUB_API_KEY")

    if not api_key:
        raise ValueError("FINNHUB_API_KEY is missing from .env")

    symbols = load_symbols()

    # Initialize checkpoint database and register tasks.
    initialize_database()

    initialize_tasks(
        endpoints=["stock/profile2"],
        symbols=symbols
    )

    client = FinnhubClient(api_key=api_key)

    try:
        logger.info("Starting company profile pipeline")

        profile_extractor = CompanyProfileExtractor(client)
        profile_validator = CompanyProfileValidator()

        runner = IngestionRunner(
            source="finnhub",
            endpoint="stock/profile2",
            dataset="company_profiles",
            extractor=profile_extractor,
            validator=profile_validator,
            checkpointing=True
        )

        records = runner.run(symbols)

        valid_records = sum(
            1 for record in records
            if record.get("quality", {}).get("is_valid", False)
        )

        invalid_records = len(records) - valid_records

        logger.info("========== INGESTION SUMMARY ==========")
        logger.info("Configured symbols: %s", len(symbols))
        logger.info("Extracted records: %s", len(records))
        logger.info("Valid records: %s", valid_records)
        logger.info("Invalid records: %s", invalid_records)
        logger.info("=======================================")

        logger.info("Company profile pipeline finished")

    finally:
        client.close()


if __name__ == "__main__":
    main()
