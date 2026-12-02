
import json
import logging
import os
import signal
import threading

from datetime import datetime, timezone

import websocket
from dotenv import load_dotenv

from src.streaming.kafka_producer import KafkaProducer
from src.utils.config_loader import load_symbols


load_dotenv()

logger = logging.getLogger(__name__)

API_KEY = os.getenv("FINNHUB_API_KEY")

if not API_KEY:
    raise ValueError("FINNHUB_API_KEY is missing from environment variables")

WEBSOCKET_URL = f"wss://ws.finnhub.io?token={API_KEY}"

# Reconnection configuration
INITIAL_RETRY_DELAY = 1
MAX_RETRY_DELAY = 30


def normalize_trade(trade: dict) -> dict:
    """
    Convert a Finnhub trade event into our standardized data structure.
    """

    return {
        "metadata": {
            "source": "finnhub",
            "endpoint": "websocket",
            "symbol": trade["s"],
            "ingestion_timestamp": datetime.now(timezone.utc).isoformat(),
            "event_timestamp": datetime.fromtimestamp(
                trade["t"] / 1000,
                tz=timezone.utc
            ).isoformat()
        },
        "data": {
            "symbol": trade["s"],
            "price": trade["p"],
            "volume": trade["v"],
            "trade_conditions": trade.get("c", []),
            "trade_timestamp": trade["t"]
        }
    }


class FinnhubWebSocketIngestion:

    def __init__(self):
        self.symbols = load_symbols()
        self.kafka_producer = KafkaProducer()

        self.shutdown_event = threading.Event()
        self.ws = None

        self.retry_delay = INITIAL_RETRY_DELAY

    def on_open(self, ws):
        """
        Called whenever a WebSocket connection is established.
        Subscribe to all configured stock symbols.
        """

        logger.info("Connected to Finnhub WebSocket")

        # Reset backoff after a successful connection.
        self.retry_delay = INITIAL_RETRY_DELAY

        for symbol in self.symbols:

            if self.shutdown_event.is_set():
                break

            subscription = {
                "type": "subscribe",
                "symbol": symbol
            }

            ws.send(json.dumps(subscription))
            logger.info("Subscribed to %s", symbol)

    def on_message(self, ws, message):
        """
        Process incoming WebSocket messages and publish trades to Kafka.
        """

        if self.shutdown_event.is_set():
            return

        try:
            payload = json.loads(message)

            if payload.get("type") != "trade":
                logger.debug("Received WebSocket event: %s", payload)
                return

            trades = payload.get("data", [])

            logger.info(
                "WebSocket message received | Trades: %d",
                len(trades)
            )

            logger.debug(
                "WebSocket payload: %s",
                json.dumps(payload)
            )

            for raw_trade in trades:

                normalized_trade = normalize_trade(raw_trade)

                self.kafka_producer.publish(normalized_trade)

                logger.info(
                    "Trade queued for Kafka | Symbol: %s | Price: %s | Volume: %s",
                    normalized_trade["data"]["symbol"],
                    normalized_trade["data"]["price"],
                    normalized_trade["data"]["volume"]
                )

                logger.debug(
                    "Raw Finnhub trade: %s",
                    json.dumps(raw_trade)
                )

        except (json.JSONDecodeError, KeyError, TypeError, ValueError):
            logger.exception("Failed to process WebSocket message")

        except Exception:
            logger.exception(
                "Unexpected error while publishing trade to Kafka"
            )

    def on_error(self, ws, error):

        if self.shutdown_event.is_set():
            logger.debug("WebSocket error during shutdown: %s", error)
            return

        logger.error("Finnhub WebSocket error: %s", error)

    def on_close(self, ws, close_status_code, close_msg):

        logger.warning(
            "Finnhub WebSocket disconnected | Code: %s | Reason: %s",
            close_status_code,
            close_msg
        )

    def create_websocket(self):
        """
        Create a new WebSocket connection.

        Callbacks are registered again for every reconnection.
        """

        return websocket.WebSocketApp(
            WEBSOCKET_URL,
            on_open=self.on_open,
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close
        )

    def run(self):
        """
        Maintain a persistent WebSocket connection.

        Reconnect using exponential backoff when the connection drops.
        """

        logger.info("Starting Finnhub WebSocket ingestion")
        logger.info("Symbols to subscribe: %s", self.symbols)

        try:

            while not self.shutdown_event.is_set():

                self.ws = self.create_websocket()

                try:
                    logger.info("Connecting to Finnhub...")

                    self.ws.run_forever()

                except KeyboardInterrupt:
                    logger.info("Shutdown requested by user")
                    self.shutdown_event.set()
                    break

                except Exception:
                    logger.exception(
                        "Unexpected WebSocket connection failure"
                    )

                finally:
                    self.ws = None

                if self.shutdown_event.is_set():
                    break

                logger.warning(
                    "Reconnecting in %s seconds...",
                    self.retry_delay
                )

                # Wait can be interrupted immediately by shutdown.
                if self.shutdown_event.wait(self.retry_delay):
                    break

                self.retry_delay = min(
                    self.retry_delay * 2,
                    MAX_RETRY_DELAY
                )

        finally:
            self.shutdown()

    def shutdown(self):
        """
        Stop WebSocket ingestion and flush pending Kafka messages.
        """

        if not self.shutdown_event.is_set():
            self.shutdown_event.set()

        logger.info("Cleaning up ingestion resources")

        if self.ws is not None:
            logger.info("Closing Finnhub WebSocket...")
            self.ws.close()

        logger.info("Flushing pending Kafka messages...")

        remaining = self.kafka_producer.flush()

        if remaining == 0:
            logger.info("All pending Kafka messages delivered")
        else:
            logger.warning(
                "%s Kafka messages could not be delivered",
                remaining
            )

        logger.info("Finnhub ingestion stopped")


def main():

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

    ingestion = FinnhubWebSocketIngestion()

    # Handle Ctrl+C and termination signals.
    def handle_shutdown(signum, frame):

        logger.info("Shutdown signal received: %s", signum)

        ingestion.shutdown_event.set()

        if ingestion.ws is not None:
            ingestion.ws.close()

    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)

    ingestion.run()


if __name__ == "__main__":
    main()
