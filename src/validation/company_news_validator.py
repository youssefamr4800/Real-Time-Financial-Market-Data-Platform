
class CompanyNewsValidator:

    REQUIRED_FIELDS = [
        "id",
        "category",
        "datetime",
        "headline",
        "source",
        "summary",
        "url"
    ]

    def validate(self, record: dict) -> dict:

        errors = []

        metadata = record.get("metadata", {})
        articles = record.get("data", [])

        requested_symbol = metadata.get("symbol")

        if not isinstance(requested_symbol, str) or not requested_symbol.strip():
            errors.append("Missing or invalid requested symbol")

        if not isinstance(articles, list):
            errors.append("Company news response must be a list")

        else:
            for index, article in enumerate(articles):

                if not isinstance(article, dict):
                    errors.append(
                        f"Article {index}: invalid article structure"
                    )
                    continue

                for field in self.REQUIRED_FIELDS:
                    if field not in article or article[field] is None:
                        errors.append(
                            f"Article {index}: missing required field {field}"
                        )

                related = article.get("related")

                if isinstance(related, str) and related:
                    related_symbols = related.split(",")

                    if requested_symbol not in related_symbols:
                        errors.append(
                            f"Article {index}: requested symbol not found in related"
                        )

        return {
            "is_valid": len(errors) == 0,
            "errors": errors
        }
