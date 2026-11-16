class CompanyProfileExtractor:

    def __init__(self, client):
        self.client = client

    def extract(self, symbol: str) -> dict:
        return self.client.get(
            "stock/profile2",
            {"symbol": symbol}
        )


class BasicFinancialsExtractor:

    def __init__(self, client):
        self.client = client

    def extract(self, symbol: str) -> dict:
        return self.client.get(
            "stock/metric",
            {
                "symbol": symbol,
                "metric": "all"
            }
        )


class CompanyPeersExtractor:

    def __init__(self, client):
        self.client = client

    def extract(self, symbol: str) -> list:
        return self.client.get(
            "stock/peers",
            {"symbol": symbol}
        )
