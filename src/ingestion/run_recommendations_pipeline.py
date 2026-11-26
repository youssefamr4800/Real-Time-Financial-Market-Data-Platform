
import os
import json
import logging

from dotenv import load_dotenv

from src.ingestion.finnhub_client import FinnhubClient
from src.ingestion.extractors.financial_extractor import RecommendationExtractor
from src.ingestion.ingestion_runner import IngestionRunner
from src.validation.recommendation_validator import RecommendationValidator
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

    initialize_database()

    initialize_tasks(
        endpoints=["stock/recommendation"],
        symbols=symbols
    )

    client = FinnhubClient(api_key=api_key)

    try:
        logger.info("Starting recommendations pipeline")

        extractor = RecommendationExtractor(client)
        validator = RecommendationValidator()

        runner = IngestionRunner(
            source="finnhub",
            endpoint="stock/recommendation",
            dataset="recommendations",
            extractor=extractor,
            validator=validator,
            checkpointing=True
        )

        records = runner.run(symbols)

        valid_count = sum(
            1 for record in records
            if record["quality"]["is_valid"]
        )

        invalid_count = len(records) - valid_count

        logger.info("========== RECOMMENDATIONS INGESTION SUMMARY ==========")
        logger.info("Configured symbols: %s", len(symbols))
        logger.info("Successfully extracted: %s", len(records))
        logger.info("Valid records: %s", valid_count)
        logger.info("Invalid records: %s", invalid_count)
        logger.info("========================================================")

        logger.info("Recommendations pipeline finished")

    finally:
        client.close()


if __name__ == "__main__":
    main()
