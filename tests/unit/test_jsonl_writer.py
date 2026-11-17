from src.storage.jsonl_writer import JSONLWriter

writer = JSONLWriter()

records = [
    {
        "metadata": {
            "source": "finnhub",
            "endpoint": "quote",
            "symbol": "AAPL",
            "batch_id": "test-batch-001"
        },
        "data": {
            "c": 356.27,
            "d": 1.39
        }
    },
    {
        "metadata": {
            "source": "finnhub",
            "endpoint": "quote",
            "symbol": "MSFT",
            "batch_id": "test-batch-001"
        },
        "data": {
            "c": 510.12,
            "d": 2.15
        }
    }
]

writer.write_records("data/raw/quotes.jsonl", records)