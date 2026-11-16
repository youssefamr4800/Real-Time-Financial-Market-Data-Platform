class EarningsExtractor:

    def __init__(self, client):
        self.client = client

    def extract(self, symbol: str) -> list:
        return self.client.get(
            "stock/earnings",
            {"symbol": symbol}
        )


class RecommendationExtractor:

    def __init__(self, client):
        self.client = client

    def extract(self, symbol: str) -> list:
        return self.client.get(
            "stock/recommendation",
            {"symbol": symbol}
        )
