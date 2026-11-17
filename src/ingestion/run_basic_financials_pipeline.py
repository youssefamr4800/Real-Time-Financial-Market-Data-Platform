
import os
import json

from dotenv import load_dotenv

from src.ingestion.finnhub_client import FinnhubClient
from src.ingestion.extractors.company_extractor import BasicFinancialsExtractor
from src.ingestion.ingestion_runner import IngestionRunner
from src.validation.basic_financials_validator import BasicFinancialsValidator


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

    client = FinnhubClient(api_key=api_key)

    try:

        financial_extractor = BasicFinancialsExtractor(client)
        financial_validator = BasicFinancialsValidator()

        runner = IngestionRunner(
            source="finnhub",
            endpoint="stock/metric",
            dataset="basic_financials",
            extractor=financial_extractor,
            validator=financial_validator
        )

        records = runner.run(symbols)

        valid_records = sum(
            1 for record in records
            if record.get("quality", {}).get("is_valid", False)
        )

        invalid_records = len(records) - valid_records

        print("\n========== INGESTION SUMMARY ==========")
        print(f"Configured symbols: {len(symbols)}")
        print(f"Extracted records: {len(records)}")
        print(f"Valid records: {valid_records}")
        print(f"Invalid records: {invalid_records}")
        print("=======================================")

        # Show the number of metrics returned for each company
        print("\n========== METRICS SUMMARY ==========")

        for record in records:
            symbol = record["metadata"]["symbol"]
            metrics = record["data"].get("metric", {})

            print(f"{symbol}: {len(metrics)} metrics")

        print("=====================================")

    finally:
        client.close()


if __name__ == "__main__":
    main()
