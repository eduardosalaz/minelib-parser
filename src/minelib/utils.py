"""Utility functions for MineLib parsing."""

from __future__ import annotations

import math
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, TextIO

if TYPE_CHECKING:
    from typing import Union

    FileSource = Union[str, Path, TextIO]


def parse_float(value: str) -> float:
    """Parse a float value, handling infinity representations.

    Args:
        value: String representation of a float.

    Returns:
        Parsed float value.

    Examples:
        >>> parse_float("3.14")
        3.14
        >>> parse_float("infinity")
        inf
        >>> parse_float("-inf")
        -inf
    """
    value = value.strip().lower()
    if value in ("infinity", "inf", "+infinity", "+inf"):
        return math.inf
    if value in ("-infinity", "-inf"):
        return -math.inf
    return float(value)


def is_comment_or_empty(line: str) -> bool:
    """Check if a line is a comment or empty.

    Args:
        line: Input line (already stripped).

    Returns:
        True if line should be skipped.
    """
    return not line or line.startswith("%")


def parse_key_value(line: str) -> tuple[str, str] | None:
    """Parse a key: value line.

    Args:
        line: Input line.

    Returns:
        Tuple of (key, value) or None if not a key-value line.
    """
    if ":" not in line:
        return None
    key, value = line.split(":", 1)
    key = key.strip().upper().replace(" ", "_")
    value = value.strip()
    return (key, value)


@contextmanager
def open_source(source: FileSource) -> Iterator[TextIO]:
    """Context manager that handles both file paths and file-like objects.

    This allows parsers to accept either a file path or an already-open
    file handle (like StringIO for in-memory data).

    Args:
        source: File path (str or Path) or file-like object.

    Yields:
        File-like object for reading.

    Example:
        >>> with open_source("data.txt") as f:
        ...     content = f.read()
        >>> with open_source(StringIO("inline data")) as f:
        ...     content = f.read()
    """
    if isinstance(source, (str, Path)):
        with open(source) as f:
            yield f
    else:
        yield source


def read_next_data_line(f: TextIO) -> str | None:
    """Read the next non-comment, non-empty line from a file.

    Args:
        f: File handle.

    Returns:
        Stripped line content, or None if EOF reached.
    """
    while True:
        line = f.readline()
        if not line:  # EOF
            return None
        line = line.strip()
        if not is_comment_or_empty(line):
            return line

