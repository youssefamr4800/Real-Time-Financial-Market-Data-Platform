import logging

from src.warehouse.redshift_client import RedshiftClient
from src.warehouse.bronze_loader import BronzeLoader


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

def main():
    redshift = RedshiftClient()
    loader = BronzeLoader(redshift)

    datasets = [
        "stock_quotes",
        "company_profiles",
        "basic_financials",
        "earnings",
        "recommendations",
        "company_peers",
        "company_news",
        "general_news",
        "stock_trades",
    ]

    summaries = []

    for dataset in datasets:
        summary = loader.load_dataset(dataset)
        summaries.append(summary)

    print("\n========== BRONZE INGESTION SUMMARY ==========")

    for summary in summaries:
        print(
            f"{summary['dataset']}: "
            f"loaded={summary['loaded']}, "
            f"skipped={summary['skipped']}, "
            f"failed={summary['failed']}"
        )


if __name__ == "__main__":
    main()

