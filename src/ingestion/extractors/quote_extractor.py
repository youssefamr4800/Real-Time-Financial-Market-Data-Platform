class QuoteExtractor:

    def __init__(self, client):
        self.client = client

    def extract(self, symbol: str) -> dict:
        return self.client.get(
            "quote",
            {"symbol": symbol}
        )

    def extract_many(self, symbols: list[str]) -> list[dict]:
        results = []

        for symbol in symbols:
            quote = self.extract(symbol)
            results.append(quote)

        return results
