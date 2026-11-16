
import os
from dotenv import load_dotenv

from src.ingestion.finnhub_client import FinnhubClient

from src.ingestion.extractors.quote_extractor import QuoteExtractor

from src.ingestion.extractors.company_extractor import (
    CompanyProfileExtractor,
    BasicFinancialsExtractor,
    CompanyPeersExtractor
)

from src.ingestion.extractors.financial_extractor import (
    EarningsExtractor,
    RecommendationExtractor
)

from src.ingestion.extractors.news_extractor import (
    CompanyNewsExtractor,
    GeneralNewsExtractor
)


load_dotenv()

client = FinnhubClient(os.getenv("FINNHUB_API_KEY"))

try:
    # Initialize extractors using the same client
    quote_extractor = QuoteExtractor(client)
    profile_extractor = CompanyProfileExtractor(client)
    metrics_extractor = BasicFinancialsExtractor(client)
    peers_extractor = CompanyPeersExtractor(client)
    earnings_extractor = EarningsExtractor(client)
    recommendation_extractor = RecommendationExtractor(client)
    company_news_extractor = CompanyNewsExtractor(client)
    general_news_extractor = GeneralNewsExtractor(client)

    symbol = "AAPL"

    # Extract data
    quote = quote_extractor.extract(symbol)
    profile = profile_extractor.extract(symbol)
    metrics = metrics_extractor.extract(symbol)
    peers = peers_extractor.extract(symbol)
    earnings = earnings_extractor.extract(symbol)
    recommendations = recommendation_extractor.extract(symbol)

    print("Quote:", quote)
    print("Company:", profile.get("name"))
    print("Number of financial metrics:", len(metrics.get("metric", {})))
    print("Peers:", peers)
    print("Earnings records:", len(earnings))
    print("Recommendation records:", len(recommendations))

    # News extraction example
    company_news = company_news_extractor.extract(
        symbol,
        "2026-11-09",
        "2026-11-16"
    )

    general_news = general_news_extractor.extract()

    print("Company news records:", len(company_news))
    print("General news records:", len(general_news))

finally:
    client.close()
