"""Custom exceptions for MineLib parsing."""

from __future__ import annotations


class MineLibError(Exception):
    """Base exception for MineLib parsing errors."""

    pass


class ParseError(MineLibError):
    """Error during file parsing."""

    def __init__(self, message: str, line_number: int | None = None) -> None:
        self.line_number = line_number
        if line_number is not None:
            message = f"Line {line_number}: {message}"
        super().__init__(message)


class ValidationError(MineLibError):
    """Error during data validation."""

    pass


class FileFormatError(MineLibError):
    """Error due to invalid file format."""

    pass
