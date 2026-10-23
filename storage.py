
import json
from pathlib import Path
from threading import RLock


BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "db"

_lock = RLock()


class FileStore:
    """Save and read application data using JSON files."""

    @staticmethod
    def _path(collection):
        DB_DIR.mkdir(parents=True, exist_ok=True)
        return DB_DIR / f"{collection}.json"

    @classmethod
    def read(cls, collection):
        path = cls._path(collection)

        with _lock:
            if not path.exists():
                return []

            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, list):
                raise ValueError(f"Invalid data in {path.name}")

            return data

    @classmethod
    def write(cls, collection, records):
        path = cls._path(collection)

        with _lock:
            temp_path = path.with_suffix(".tmp")

            with temp_path.open("w", encoding="utf-8") as file:
                json.dump(records, file, indent=2, ensure_ascii=False)

            temp_path.replace(path)
