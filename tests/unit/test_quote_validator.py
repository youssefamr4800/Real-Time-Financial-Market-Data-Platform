from src.validation.quote_validator import QuoteValidator


validator = QuoteValidator()

valid_record = {
    "metadata": {
        "symbol": "AAPL"
    },
    "data": {
        "c": 356.27,
        "d": 1.39,
        "dp": 0.3917,
        "h": 360.83,
        "l": 355.75,
        "o": 357.96,
        "pc": 354.88,
        "t": 1794603600
    }
}

invalid_record = {
    "metadata": {
        "symbol": "MSFT"
    },
    "data": {
        "c": 0,
        "d": 1.39,
        "dp": 0.3917,
        "h": 350,
        "l": 360,
        "o": 357,
        "pc": 354,
        "t": -100
    }
}

print("Valid record:")
print(validator.validate(valid_record))

print("\nInvalid record:")
print(validator.validate(invalid_record))
