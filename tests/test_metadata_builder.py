
from src.utils.metadata_builder import MetadataBuilder


builder = MetadataBuilder(
    source="finnhub",
    endpoint="quote"
)

aapl_metadata = builder.build(
    symbol="AAPL",
    event_timestamp="2026-11-16T02:20:00+00:00"
)

msft_metadata = builder.build(
    symbol="MSFT"
)

print("AAPL:", aapl_metadata)
print("MSFT:", msft_metadata)

print(
    "Same batch ID:",
    aapl_metadata["batch_id"] == msft_metadata["batch_id"]
)

print(
    "Different timestamps:",
    aapl_metadata["ingestion_timestamp"]
    != msft_metadata["ingestion_timestamp"]
)

another_builder = MetadataBuilder(
    source="finnhub",
    endpoint="quote"
)

print(
    "Different batch IDs:",
    builder.batch_id != another_builder.batch_id
)
