
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
import os

from src.ingestion.finnhub_client import FinnhubClient


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = PROJECT_ROOT / "data" / "raw" / "symbol_universe"
CONFIG_PATH = PROJECT_ROOT / "config" / "symbols.json"

ALLOWED_MICS = {"XNAS", "XNYS", "XASE", "TXSE"}

logger = logging.getLogger(__name__)


def run_symbol_universe_pipeline():

    load_dotenv()

    client = FinnhubClient(
        api_key=os.environ["FINNHUB_API_KEY"]
    )

    try:
        logger.info("Fetching US stock symbols from Finnhub")

        records = client.get(
            "stock/symbol",
            {"exchange": "US"}
        )

    finally:
        client.close()

    if not isinstance(records, list) or not records:
        raise ValueError("Finnhub returned an empty or invalid symbol catalog")

    fetched_at = datetime.now(timezone.utc)
    timestamp = fetched_at.strftime("%Y%m%dT%H%M%SZ")

    # Preserve the complete API response.
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    raw_path = RAW_DIR / f"us_symbols_{timestamp}.json"

    raw_data = {
        "metadata": {
            "source": "finnhub",
            "endpoint": "stock/symbol",
            "exchange": "US",
            "fetched_at": fetched_at.isoformat(),
            "record_count": len(records),
        },
        "data": records,
    }

    raw_path.write_text(
        json.dumps(raw_data, indent=2),
        encoding="utf-8"
    )

    # Filter the extraction universe.
    selected = [
        item for item in records
        if item.get("type") == "Common Stock"
        and item.get("mic") in ALLOWED_MICS
        and item.get("symbol")
    ]

    # Deduplicate by symbol while preserving the first record.
    unique_symbols = {}

    for item in selected:
        symbol = item["symbol"].strip().upper()

        if symbol:
            unique_symbols.setdefault(symbol, item)

    symbols = sorted(unique_symbols.keys())

    if not symbols:
        raise ValueError("No symbols passed the extraction filters")

    # Update existing configuration.
    config_data = {
        "symbols": symbols
    }

    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)

    temp_path = CONFIG_PATH.with_suffix(".json.tmp")

    temp_path.write_text(
        json.dumps(config_data, indent=4),
        encoding="utf-8"
    )

    temp_path.replace(CONFIG_PATH)

    logger.info("Symbol universe pipeline completed")

    print("\n========== SYMBOL UNIVERSE SUMMARY ==========")
    print(f"Raw API records:       {len(records):,}")
    print(f"Filtered records:      {len(selected):,}")
    print(f"Unique symbols:        {len(symbols):,}")
    print(f"Raw catalog:           {raw_path}")
    print(f"Configuration updated: {CONFIG_PATH}")


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

    run_symbol_universe_pipeline()
