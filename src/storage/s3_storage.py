
import json
import logging

from src.storage.s3_client import create_s3_client


logger = logging.getLogger(__name__)


class S3Storage:

    def __init__(self, bucket_name: str):
        self.bucket_name = bucket_name
        self.s3 = create_s3_client()

    def upload_json(
        self,
        data: dict,
        object_key: str
    ) -> None:
        """
        Upload a single Python dictionary as a JSON object to S3.
        """

        json_content = json.dumps(
            data,
            ensure_ascii=False,
            indent=4
        )

        self.s3.put_object(
            Bucket=self.bucket_name,
            Key=object_key,
            Body=json_content.encode("utf-8"),
            ContentType="application/json"
        )

        logger.info(
            "Successfully uploaded JSON object to S3: s3://%s/%s",
            self.bucket_name,
            object_key
        )

    def upload_jsonl(
        self,
        records: list[dict],
        object_key: str
    ) -> None:
        """
        Upload multiple Python dictionaries as a JSONL object to S3.
        Each dictionary becomes one line.
        """

        jsonl_content = "\n".join(
            json.dumps(record, ensure_ascii=False)
            for record in records
        )

        if records:
            jsonl_content += "\n"

        self.s3.put_object(
            Bucket=self.bucket_name,
            Key=object_key,
            Body=jsonl_content.encode("utf-8"),
            ContentType="application/x-ndjson"
        )

        logger.info(
            "Successfully uploaded JSONL batch to S3: "
            "s3://%s/%s (%d records)",
            self.bucket_name,
            object_key,
            len(records)
        )

    def upload_jsonl_file(
        self,
        file_path: str,
        object_key: str
    ) -> None:
        """
        Upload an existing local JSONL file to S3.
        Useful for recovering failed uploads.
        """

        self.s3.upload_file(
            Filename=file_path,
            Bucket=self.bucket_name,
            Key=object_key,
            ExtraArgs={
                "ContentType": "application/x-ndjson"
            }
        )

        logger.info(
            "Successfully uploaded local JSONL file to S3: "
            "s3://%s/%s",
            self.bucket_name,
            object_key
        )


if __name__ == "__main__":

    logging.basicConfig(level=logging.INFO)

    storage = S3Storage(
        bucket_name="financial-market-data-youssef-2026"
    )

    # Test uploading an existing local JSONL batch.
    storage.upload_jsonl_file(
        file_path=(
            "data/raw/stock_quotes/"
            "batch_72b40eee-2309-4163-8b1a-fccfc22c1616.jsonl"
        ),
        object_key=(
            "raw/stock_quotes/"
            "batch_72b40eee-2309-4163-8b1a-fccfc22c1616.jsonl"
        )
    )
