
import os
from dotenv import load_dotenv

from src.ingestion.finnhub_client import FinnhubClient
from src.ingestion.extractors.quote_extractor import QuoteExtractor


load_dotenv()

client = FinnhubClient(os.getenv("FINNHUB_API_KEY"))

try:
    extractor = QuoteExtractor(client)

    quote = extractor.extract("AAPL")

    print("Extracted AAPL quote:")
    print(quote)

finally:
    client.close()
