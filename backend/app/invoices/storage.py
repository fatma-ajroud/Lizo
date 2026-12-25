"""Keep files outside the database: in a folder now, in S3 or similar later."""

from contextlib import suppress
from pathlib import Path

from obstore.store import LocalStore, ObjectStore


class Storage:
    """Hides which kind of store is used from the rest of the code."""

    def __init__(self, store: ObjectStore) -> None:
        self._store = store

    def put(self, key: str, data: bytes) -> None:
        self._store.put(key, data)

    def get(self, key: str) -> bytes:
        """Raises FileNotFoundError if there is no such file."""
        return bytes(self._store.get(key).bytes())

    def delete(self, key: str) -> None:
        with suppress(FileNotFoundError):  # already gone is what we wanted
            self._store.delete(key)


def local_storage(directory: Path) -> Storage:
    return Storage(LocalStore(directory, mkdir=True))
