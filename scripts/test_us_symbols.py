from collections import Counter
import os

from dotenv import load_dotenv
from src.ingestion.finnhub_client import FinnhubClient

load_dotenv()

client = FinnhubClient(os.environ["FINNHUB_API_KEY"])

try:
    symbols = client.get("stock/symbol", {"exchange": "US"})

    distribution = Counter(
        (item.get("type"), item.get("mic"))
        for item in symbols
    )

    allowed_mics = {"XNAS", "XNYS", "XASE", "TXSE"}

    selected = [
        item for item in symbols
        if item.get("type") == "Common Stock"
        and item.get("mic") in allowed_mics
    ]

    print("Proposed extraction universe:", len(selected))
    print("\nCommon stocks by exchange:")

    for mic in sorted(allowed_mics):
        print(
            f"{mic}: "
            f"{distribution.get(('Common Stock', mic), 0)}"
        )

finally:
    client.close()