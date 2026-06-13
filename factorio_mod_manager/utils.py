"""Internal utilities for the factorio_mod_manager library."""
import hashlib
from datetime import datetime
from typing import Optional

from factorio_mod_manager.exceptions import ModProcessingError


def parse_version(version_str: str) -> tuple[int, ...]:
    """Parses a version string like '1.2.3' into a tuple (1, 2, 3) for comparison."""
    return tuple(int(part) for part in version_str.split("."))


def is_newer(candidate: str, baseline: str) -> bool:
    """Returns True if candidate version is newer than baseline version."""
    return parse_version(candidate) > parse_version(baseline)


def parse_datetime(date_str: Optional[str]) -> Optional[datetime]:
    return datetime.fromisoformat(date_str.replace("Z", "+00:00")) if date_str else None


def calculate_sha1(file_path: str) -> str:
    """Calculates SHA-1 hash of a file."""
    sha1 = hashlib.sha1()
    try:
        with open(file_path, 'rb') as f:
            while True:
                data = f.read(65536)
                if not data:
                    break
                sha1.update(data)
    except IOError as error:
        raise ModProcessingError(f"Error reading file {file_path}: {error.strerror}")
    return sha1.hexdigest()
