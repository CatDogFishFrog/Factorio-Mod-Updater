"""Semantic Versioning (MAJOR.MINOR.PATCH) comparison utilities."""


def parse_version(version_str: str) -> tuple[int, ...]:
    """Parses a version string like '1.2.3' into a tuple (1, 2, 3) for comparison."""
    return tuple(int(part) for part in version_str.split("."))


def is_newer(candidate: str, baseline: str) -> bool:
    """Returns True if candidate version is newer than baseline version."""
    return parse_version(candidate) > parse_version(baseline)
