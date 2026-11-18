
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Resolve the project root directory.
# config_loader.py -> utils -> src -> project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_symbols() -> list[str]:
    """
    Load stock symbols from config/symbols.json.

    Returns:
        list[str]: A normalized list of stock symbols.
    """

    config_path = PROJECT_ROOT / "config" / "symbols.json"

    try:
        with config_path.open("r", encoding="utf-8") as file:
            config = json.load(file)

        # Validate the configuration structure.
        if not isinstance(config, dict):
            raise ValueError("Configuration must be a JSON object")

        symbols = config.get("symbols")

        if not isinstance(symbols, list) or not symbols:
            raise ValueError(
                "The 'symbols' field must contain a non-empty list"
            )

        # Normalize and validate individual symbols.
        normalized_symbols = []

        for symbol in symbols:
            if not isinstance(symbol, str) or not symbol.strip():
                raise ValueError(
                    f"Invalid stock symbol: {symbol!r}"
                )

            normalized_symbols.append(symbol.strip().upper())

        # Prevent duplicate subscriptions.
        if len(normalized_symbols) != len(set(normalized_symbols)):
            raise ValueError("Duplicate stock symbols found")

        logger.info(
            "Successfully loaded %s stock symbols: %s",
            len(normalized_symbols),
            normalized_symbols
        )

        return normalized_symbols

    except FileNotFoundError:
        logger.exception(
            "Symbols configuration file not found: %s",
            config_path
        )
        raise

    except json.JSONDecodeError:
        logger.exception(
            "Invalid JSON in configuration file: %s",
            config_path
        )
        raise


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

    symbols = load_symbols()
    print("Loaded symbols:", symbols)
