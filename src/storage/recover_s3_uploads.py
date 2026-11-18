
import logging
from pathlib import Path

from src.storage.s3_storage import S3Storage
from src.storage.upload_manifest import UploadManifest


logger = logging.getLogger(__name__)

S3_BUCKET_NAME = "financial-market-data-youssef-2026"


class S3UploadRecovery:

    def __init__(self):
        self.manifest = UploadManifest()

        self.storage = S3Storage(
            bucket_name=S3_BUCKET_NAME
        )

    def recover(self) -> None:

        pending_uploads = self.manifest.get_pending()

        if not pending_uploads:
            logger.info("No pending S3 uploads to recover.")
            return

        logger.info(
            "Found %d pending S3 uploads.",
            len(pending_uploads)
        )

        recovered_count = 0
        failed_count = 0

        for upload in pending_uploads:

            file_path = Path(upload["file_path"])
            object_key = upload["object_key"]

            logger.info(
                "Recovering upload: %s",
                object_key
            )

            # 1. Check whether the local file exists.
            if not file_path.is_file():

                logger.error(
                    "Local file does not exist: %s. "
                    "Keeping batch in manifest.",
                    file_path
                )

                failed_count += 1
                continue

            # 2. Attempt to upload the existing file.
            try:

                self.storage.upload_jsonl_file(
                    file_path=str(file_path),
                    object_key=object_key
                )

                # 3. Remove from manifest only after success.
                self.manifest.remove_pending(object_key)

                recovered_count += 1

                logger.info(
                    "Successfully recovered: %s",
                    object_key
                )

            except Exception:

                failed_count += 1

                logger.exception(
                    "Recovery failed for: %s. "
                    "Batch remains pending.",
                    object_key
                )

        # 4. Display recovery summary.
        logger.info("=" * 15 + " RECOVERY SUMMARY " + "=" * 15)
        logger.info("Total pending uploads: %d", len(pending_uploads))
        logger.info("Successfully recovered: %d", recovered_count)
        logger.info("Failed recoveries: %d", failed_count)
        logger.info(
            "Remaining pending uploads: %d",
            len(self.manifest.get_pending())
        )
        logger.info("=" * 50)


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

    recovery = S3UploadRecovery()
    recovery.recover()
