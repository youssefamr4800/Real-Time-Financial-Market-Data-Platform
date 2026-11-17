import os
import json
import requests
from datetime import date, timedelta
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FINNHUB_API_KEY")
BASE_URL = "https://finnhub.io/api/v1"

if not API_KEY:
    raise ValueError("FINNHUB_API_KEY is missing")


def get_data(endpoint, params):
    response = requests.get(
        f"{BASE_URL}/{endpoint}",
        params={**params, "token": API_KEY},
        timeout=20
    )
    response.raise_for_status()
    return response.json()


# 1. Stock quote
quote = get_data("quote", {"symbol": "AAPL"})
print("\n--- STOCK QUOTE ---")
print(json.dumps(quote, indent=2))

# 2. Basic financials
financials = get_data(
    "stock/metric",
    {"symbol": "AAPL", "metric": "all"}
)

print("\n--- FINANCIAL METRICS ---")
for key, value in list(financials.get("metric", {}).items())[:15]:
    print(f"{key}: {value}")

print("\n--- FINANCIAL SERIES STRUCTURE ---")
print("Keys:", list(financials.get("series", {}).keys()))

# Inspect historical financial series
print("\n--- FINANCIAL SERIES DETAILS ---")

for frequency, metrics in financials.get("series", {}).items():
    print(f"\nFrequency: {frequency}")
    print("Available metrics:", list(metrics.keys())[:10])

    for metric_name, records in list(metrics.items())[:3]:
        print(f"\nMetric: {metric_name}")
        print("Sample:", records[:2] if isinstance(records, list) else records)


# 3. Earnings
earnings = get_data("stock/earnings", {"symbol": "AAPL"})
print("\n--- EARNINGS ---")
print(json.dumps(earnings[:2], indent=2))

# 4. Company news (last 7 days)
today = date.today()
start_date = today - timedelta(days=7)

news = get_data(
    "company-news",
    {
        "symbol": "AAPL",
        "from": start_date.isoformat(),
        "to": today.isoformat()
    }
)


# Inspect financial metrics quality
metrics = financials.get("metric", {})

total_metrics = len(metrics)
null_metrics = sum(value is None for value in metrics.values())

print("\n--- METRICS DATA QUALITY ---")
print("Total metrics:", total_metrics)
print("Null metrics:", null_metrics)
print("Non-null metrics:", total_metrics - null_metrics)

# Inspect news quality
print("\n--- NEWS DATA QUALITY ---")

if news:
    print("First article timestamp:", news[0].get("datetime"))
    print("Last article timestamp:", news[-1].get("datetime"))

    required_fields = ["id", "datetime", "headline", "source", "url"]

    for field in required_fields:
        missing = sum(not article.get(field) for article in news)
        print(f"Missing {field}: {missing}")

    unique_ids = len({article.get("id") for article in news})
    print("Unique article IDs:", unique_ids)


print("\n--- COMPANY NEWS ---")
print("Number of articles:", len(news))
print(json.dumps(news[:2], indent=2))
