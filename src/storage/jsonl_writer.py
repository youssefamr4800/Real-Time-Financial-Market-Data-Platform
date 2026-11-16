import json
from pathlib import Path


class JSONLWriter:

    def write_records(self, file_path: str, records: list[dict]) -> None:
        path = Path(file_path)

        # Create the parent directory if it doesn't exist.
        path.parent.mkdir(parents=True, exist_ok=True)

        # Append records, writing one JSON object per line.
        with path.open("a", encoding="utf-8") as file:
            for record in records:
                json_line = json.dumps(record, ensure_ascii=False)
                file.write(json_line + "\n")