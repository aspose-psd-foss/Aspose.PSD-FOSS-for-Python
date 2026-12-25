from aspose_psd_foss.coreexceptions.imageexception import ImageException


class ImageSaveException(ImageException):
    """The exception thrown when saving an image fails."""

    def __init__(self, message, inner_exception=None):
        """Initializes the exception with a description and optional underlying error."""
        super().__init__(message, inner_exception)
