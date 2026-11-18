
import json
from pathlib import Path


MANIFEST_PATH = Path("data/state/pending_s3_uploads.json")


class UploadManifest:

    def __init__(self):
        self.manifest_path = MANIFEST_PATH
        self.manifest_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        if not self.manifest_path.exists():
            self._save([])

    def _load(self) -> list[dict]:
        with self.manifest_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _save(self, pending_uploads: list[dict]) -> None:
        temp_path = self.manifest_path.with_suffix(".tmp")

        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(
                pending_uploads,
                file,
                ensure_ascii=False,
                indent=4
            )

        temp_path.replace(self.manifest_path)

    def add_pending(
        self,
        file_path: str,
        object_key: str,
        dataset: str
    ) -> None:

        pending_uploads = self._load()

        # Avoid registering the same batch twice.
        already_registered = any(
            item["object_key"] == object_key
            for item in pending_uploads
        )

        if already_registered:
            return

        pending_uploads.append({
            "file_path": file_path,
            "object_key": object_key,
            "dataset": dataset
        })

        self._save(pending_uploads)

    def remove_pending(self, object_key: str) -> None:

        pending_uploads = self._load()

        pending_uploads = [
            item for item in pending_uploads
            if item["object_key"] != object_key
        ]

        self._save(pending_uploads)

    def get_pending(self) -> list[dict]:
        return self._load()
