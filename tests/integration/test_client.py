import os
from dotenv import load_dotenv
from src.ingestion.finnhub_client import FinnhubClient

load_dotenv()

api_key = os.getenv("FINNHUB_API_KEY")

client = FinnhubClient(api_key)

try:
    quote = client.get(
        "quote",
        {"symbol": "AAPL"}
    )

    print("AAPL Stock Quote:")
    print(quote)

finally:
    client.close()
