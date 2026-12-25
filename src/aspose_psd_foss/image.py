from __future__ import annotations
import io
import os
from typing import Union, cast, Callable, Optional
from abc import ABC, abstractmethod

from aspose_psd_foss.rectangle import Rectangle


class Image(ABC):
    """
    Abstract base class for image objects.
    Concrete image implementations should inherit from this class
    and implement the required interface.
    """

    @staticmethod
    def load(source: Union[str, io.BytesIO, io.BufferedIOBase]) -> "Image":
        from aspose_psd_foss.imageloader import ImageLoader

        """
        Loads a new image from the specified file path or stream.

        :param source: The file path (str) or stream (io.BytesIO) to load image from.
        :return: The loaded image.
        """
        if isinstance(source, str):
            return ImageLoader.load_from_path(source)
        elif isinstance(source, (io.BytesIO, io.BufferedIOBase)):
            return ImageLoader.load_from_stream(source)

        raise TypeError(f"Unsupported type {type(source)}")

    @property
    @abstractmethod
    def width(self) -> int:
        """Gets the image width in pixels."""
        pass

    @property
    @abstractmethod
    def height(self) -> int:
        """Gets the image height in pixels."""
        pass

    @property
    def bounds(self) -> Rectangle:
        """Gets the image bounds."""
        return Rectangle(0, 0, self.width, self.height)

    def save(
        self,
        file_path_or_stream: Union[str, io.BytesIO, io.BufferedIOBase],
        options: Optional[object] = None,
        bounds: Optional[Rectangle] = None
    ) -> None:
        """
        Saves the image data to the specified file path or stream.
        
        This is a unified save method that selects the appropriate implementation
        based on the provided arguments.
        
        Overloads:
        - save(filePath) - saves to file without options
        - save(stream) - saves to stream without options
        - save(filePath, options) - saves to file with export options
        - save(filePath, options, bounds) - saves to file with export options and bounds
        - save(stream, options) - saves to stream with export options
        - save(stream, options, bounds) - saves to stream with export options and bounds
        
        :param file_path_or_stream: The destination file path or stream.
        :param options: The export options (e.g., PngOptions), or None for default save.
        :param bounds: The area to export, or None/Rectangle.Empty for the whole image.
        """
        if bounds is None:
            bounds = Rectangle.Empty
        
        # Check if options is provided (save with options path)
        if options is not None:
            # Save with options - use the options-based path
            if isinstance(file_path_or_stream, str):
                self.save_with_options_to_file(file_path_or_stream, options, bounds)
            elif isinstance(file_path_or_stream, (io.BytesIO, io.BufferedIOBase)):
                self.save_with_options_to_stream(file_path_or_stream, options, bounds)
            else:
                raise TypeError(f"Unsupported type {type(file_path_or_stream)}")
        else:
            # Save without options - use the original save method
            if isinstance(file_path_or_stream, str):
                self.save_to_file(file_path_or_stream)
            elif isinstance(file_path_or_stream, (io.BytesIO, io.BufferedIOBase)):
                self.save_to_stream(file_path_or_stream)
            else:
                raise TypeError(f"Unsupported type {type(file_path_or_stream)}")

    def save_to_file(self, file_path: str) -> None:
        """Saves the image to a file path without options."""
        self.save(file_path)  # Call the abstract save method

    def save_to_stream(self, stream: Union[io.BytesIO, io.BufferedIOBase]) -> None:
        """Saves the image to a stream without options."""
        self.save(stream)  # Call the abstract save method

    def save_with_options_to_file(
        self,
        file_path: str,
        options: object,
        bounds: Rectangle
    ) -> None:
        """Saves to a file with export options."""
        if file_path is None:
            raise ValueError("file_path must not be None")
        if len(file_path) == 0:
            raise ValueError("The destination path is empty.")
        if options is None:
            raise ValueError("options must not be None")
        
        from aspose_psd_foss.coreexceptions.imagesaveexception import ImageSaveException
        
        try:
            self.validate_export_bounds(bounds)
        except ValueError as error:
            raise ImageSaveException("Image export failed.") from error

        write = self.prepare_export(options, bounds)
        with open(file_path, "wb") as stream:
            write(stream)

    def save_with_options_to_stream(
        self,
        stream: Union[io.BytesIO, io.BufferedIOBase],
        options: object,
        bounds: Rectangle
    ) -> None:
        """Saves to a stream with export options."""
        if stream is None:
            raise ValueError("stream must not be None")
        if options is None:
            raise ValueError("options must not be None")
        if not hasattr(stream, "write"):
            raise ValueError("The destination stream must be writable.")
        
        self.validate_export_bounds(bounds)

        write = self.prepare_export(options, bounds)
        write(stream)

    def prepare_export(
        self,
        options: object,
        bounds: Rectangle
    ) -> Callable[[io.BytesIO], None]:
        """Prepares the requested area for export without writing any data."""
        raise NotImplementedError(f"Export with {type(options).__name__} is not supported by {type(self).__name__}.")

    def validate_export_bounds(self, bounds: Rectangle) -> None:
        """Checks the export dimensions. The area may extend beyond the canvas."""
        if not bounds.is_empty and (bounds.width <= 0 or bounds.height <= 0):
            raise ValueError("The export width and height must be positive.")
