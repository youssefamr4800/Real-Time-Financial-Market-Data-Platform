from datetime import datetime, timezone
import math


class QuoteValidator:

    REQUIRED_NUMERIC_FIELDS = ["c", "h", "l", "o", "pc"]

    def validate(self, record: dict) -> dict:
        errors = []

        metadata = record.get("metadata", {})
        quote = record.get("data", {})

        # 1. Validate symbol.
        symbol = metadata.get("symbol")

        if not isinstance(symbol, str) or not symbol.strip():
            errors.append("Missing or invalid symbol")

        # 2. Validate required numeric fields.
        for field in self.REQUIRED_NUMERIC_FIELDS:
            value = quote.get(field)

            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                errors.append(f"{field} must be a finite number")
            elif value <= 0:
                errors.append(f"{field} must be greater than zero")

        # 3. Validate high and low relationship.
        high = quote.get("h")
        low = quote.get("l")

        if (
            isinstance(high, (int, float))
            and not isinstance(high, bool)
            and math.isfinite(high)
            and isinstance(low, (int, float))
            and not isinstance(low, bool)
            and math.isfinite(low)
            and high < low
        ):
            errors.append("High price cannot be lower than low price")

        # 4. Validate percentage change if present.
        change_percent = quote.get("dp")

        if change_percent is not None:
            if (
                isinstance(change_percent, bool)
                or not isinstance(change_percent, (int, float))
                or not math.isfinite(change_percent)
            ):
                errors.append("dp must be a finite number")

        # 5. Validate Unix timestamp.
        timestamp = quote.get("t")

        if (
            isinstance(timestamp, bool)
            or not isinstance(timestamp, (int, float))
            or not math.isfinite(timestamp)
            or timestamp <= 0
        ):
            errors.append("Invalid quote timestamp")
        else:
            try:
                datetime.fromtimestamp(timestamp, tz=timezone.utc)
            except (ValueError, OverflowError, OSError):
                errors.append("Quote timestamp is outside the supported range")

        return {
            "is_valid": len(errors) == 0,
            "errors": errors
        }
