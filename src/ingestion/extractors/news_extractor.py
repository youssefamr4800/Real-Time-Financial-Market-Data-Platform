class CompanyNewsExtractor:

    def __init__(self, client):
        self.client = client

    def extract(
        self,
        symbol: str,
        from_date: str,
        to_date: str
    ) -> list:

        return self.client.get(
            "company-news",
            {
                "symbol": symbol,
                "from": from_date,
                "to": to_date
            }
        )


class GeneralNewsExtractor:

    def __init__(self, client):
        self.client = client

    def extract(self, category: str = "general") -> list:
        return self.client.get(
            "news",
            {"category": category}
        )
