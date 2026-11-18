
class GeneralNewsValidator:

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

        article = record.get("data")

        if not isinstance(article, dict):
            errors.append("General news record must contain an article dictionary")

        else:
            for field in self.REQUIRED_FIELDS:
                value = article.get(field)

                if value is None or value == "":
                    errors.append(f"Missing or empty required field: {field}")

            timestamp = article.get("datetime")

            if (
                not isinstance(timestamp, (int, float))
                or isinstance(timestamp, bool)
                or timestamp <= 0
            ):
                errors.append("Invalid article datetime timestamp")

        return {
            "is_valid": len(errors) == 0,
            "errors": errors
        }
