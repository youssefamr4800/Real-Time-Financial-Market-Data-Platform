
class BasicFinancialsValidator:

    def validate(self, record: dict) -> dict:

        errors = []

        metadata = record.get("metadata", {})
        financials = record.get("data", {})

        symbol = metadata.get("symbol")

        if not isinstance(symbol, str) or not symbol.strip():
            errors.append("Missing or invalid symbol")

        if not isinstance(financials, dict) or not financials:
            errors.append("Basic financials response is empty")

        else:
            metrics = financials.get("metric")
            metric_type = financials.get("metricType")
            series = financials.get("series")

            if not isinstance(metrics, dict) or not metrics:
                errors.append("Missing or invalid metrics dictionary")

            if not isinstance(metric_type, str) or not metric_type.strip():
                errors.append("Missing or invalid metricType")

            if not isinstance(series, dict):
                errors.append("Missing or invalid series dictionary")

            else:
                for frequency in ["annual", "quarterly"]:
                    if frequency not in series:
                        errors.append(
                            f"Missing series frequency: {frequency}"
                        )

        return {
            "is_valid": len(errors) == 0,
            "errors": errors
        }
