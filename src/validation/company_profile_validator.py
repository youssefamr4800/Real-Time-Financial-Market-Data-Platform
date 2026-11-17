class CompanyProfileValidator:

    REQUIRED_FIELDS = [
        "ticker",
        "name",
        "country",
        "exchange"
    ]

    def validate(self, record: dict) -> dict:

        errors = []

        metadata = record.get("metadata", {})
        profile = record.get("data", {})

        symbol = metadata.get("symbol")

        if not isinstance(symbol, str) or not symbol.strip():
            errors.append("Missing or invalid symbol")

        if not isinstance(profile, dict) or not profile:
            errors.append("Company profile is empty")

        else:
            for field in self.REQUIRED_FIELDS:
                value = profile.get(field)

                if not isinstance(value, str) or not value.strip():
                    errors.append(
                        f"Missing or invalid required field: {field}"
                    )

            if profile.get("ticker") != symbol:
                errors.append(
                    "Profile ticker does not match requested symbol"
                )

        return {
            "is_valid": len(errors) == 0,
            "errors": errors
        }
