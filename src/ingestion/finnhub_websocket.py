
import os
import json
import logging
from datetime import datetime, timezone

import websocket
from dotenv import load_dotenv


# --------------------------------------------------
# Configuration
# --------------------------------------------------

load_dotenv()

API_KEY = os.getenv("FINNHUB_API_KEY")

if not API_KEY:
    raise ValueError("FINNHUB_API_KEY is missing")

WEBSOCKET_URL = f"wss://ws.finnhub.io?token={API_KEY}"

SYMBOLS = ["AAPL"]


# --------------------------------------------------
# Logging
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# Trade Normalization
# --------------------------------------------------

def normalize_trade(trade: dict) -> dict:
    """
    Convert a raw Finnhub trade into our standard
    ingestion record structure.
    """

    trade_timestamp = trade["t"]

    event_timestamp = datetime.fromtimestamp(
        trade_timestamp / 1000,
        tz=timezone.utc
    ).isoformat()

    ingestion_timestamp = datetime.now(
        timezone.utc
    ).isoformat()

    return {
        "metadata": {
            "source": "finnhub",
            "endpoint": "websocket",
            "symbol": trade["s"],
            "ingestion_timestamp": ingestion_timestamp,
            "event_timestamp": event_timestamp
        },
        "data": {
            "symbol": trade["s"],
            "price": trade["p"],
            "volume": trade["v"],
            "trade_conditions": trade.get("c", []),
            "trade_timestamp": trade_timestamp
        }
    }


# --------------------------------------------------
# WebSocket Callbacks
# --------------------------------------------------

def on_open(ws):
    logger.info("Connected to Finnhub WebSocket!")

    for symbol in SYMBOLS:
        subscription = {
            "type": "subscribe",
            "symbol": symbol
        }

        ws.send(json.dumps(subscription))

        logger.info("Subscribed to %s", symbol)


def on_message(ws, message):
    try:
        payload = json.loads(message)

        event_type = payload.get("type")

        if event_type == "trade":

            trades = payload.get("data", [])

            for trade in trades:
                normalized_trade = normalize_trade(trade)

                logger.info(
                    "Normalized trade: %s",
                    json.dumps(normalized_trade)
                )

        else:
            logger.info("Received event: %s", payload)

    except (json.JSONDecodeError, KeyError, TypeError, ValueError):
        logger.exception("Failed to process WebSocket message")


def on_error(ws, error):
    logger.error("WebSocket error: %s", error)


def on_close(ws, close_status_code, close_msg):
    logger.info(
        "Connection closed: %s - %s",
        close_status_code,
        close_msg
    )


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    logger.info("Starting Finnhub WebSocket ingestion")
    logger.info("Configured symbols: %s", SYMBOLS)

    ws = websocket.WebSocketApp(
        WEBSOCKET_URL,
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )

    try:
        ws.run_forever()
    except KeyboardInterrupt:
        logger.info("Stopping WebSocket ingestion")
    finally:
        ws.close()


if __name__ == "__main__":
    main()
