from __future__ import annotations


class ImageException(Exception):
    """The exception thrown when an image operation fails."""

    def __init__(self, message: str, inner_exception: Exception | None = None):
        """
        Initializes the exception with a description of the failure and optionally the underlying error.

        :param message: Description of the failure.
        :param inner_exception: The underlying exception that caused this error, if any.
        """
        super().__init__(message)
        self.inner_exception = inner_exception
