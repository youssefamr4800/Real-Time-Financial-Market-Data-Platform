
import os
import requests

from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FINNHUB_API_KEY")
BASE_URL = "https://finnhub.io/api/v1"

if not API_KEY:
    raise ValueError("FINNHUB_API_KEY is missing from .env")


def test_endpoint(name, endpoint, params):
    try:
        response = requests.get(
            f"{BASE_URL}/{endpoint}",
            params={**params, "token": API_KEY},
            timeout=20
        )

        print(f"\n{'=' * 45}")
        print(f"Endpoint: {name}")
        print(f"HTTP Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()

            if isinstance(data, dict):
                print("Response keys:", list(data.keys()))
            elif isinstance(data, list):
                print("Number of records:", len(data))
                if data:
                    print("First record:", data[0])
            else:
                print("Response:", data)

        else:
            print("Error:", response.text[:300])

    except requests.RequestException as error:
        print(f"Request failed: {error}")


tests = [
    (
        "Stock Quote",
        "quote",
        {"symbol": "AAPL"}
    ),
    (
        "Company Profile",
        "stock/profile2",
        {"symbol": "AAPL"}
    ),
    (
        "Basic Financials",
        "stock/metric",
        {"symbol": "AAPL", "metric": "all"}
    ),
    (
        "Earnings",
        "stock/earnings",
        {"symbol": "AAPL"}
    ),
    (
        "Recommendations",
        "stock/recommendation",
        {"symbol": "AAPL"}
    ),
    (
        "Company Peers",
        "stock/peers",
        {"symbol": "AAPL"}
    ),
    (
        "General News",
        "news",
        {"category": "general"}
    )
]


if __name__ == "__main__":
    for test in tests:
        test_endpoint(*test)
