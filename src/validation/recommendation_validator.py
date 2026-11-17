
class RecommendationValidator:

    REQUIRED_FIELDS = [
        "symbol",
        "period",
        "strongBuy",
        "buy",
        "hold",
        "sell",
        "strongSell"
    ]

    def validate(self, record: dict) -> dict:

        errors = []

        metadata = record.get("metadata", {})
        recommendations = record.get("data", [])

        requested_symbol = metadata.get("symbol")

        if not isinstance(requested_symbol, str) or not requested_symbol.strip():
            errors.append("Missing or invalid requested symbol")

        if not isinstance(recommendations, list):
            errors.append("Recommendations response must be a list")

        else:
            for index, item in enumerate(recommendations):

                if not isinstance(item, dict):
                    errors.append(
                        f"Record {index}: invalid recommendation item"
                    )
                    continue

                for field in self.REQUIRED_FIELDS:
                    if field not in item or item[field] is None:
                        errors.append(
                            f"Record {index}: missing required field {field}"
                        )

                if item.get("symbol") != requested_symbol:
                    errors.append(
                        f"Record {index}: symbol does not match requested symbol"
                    )

        return {
            "is_valid": len(errors) == 0,
            "errors": errors
        }
