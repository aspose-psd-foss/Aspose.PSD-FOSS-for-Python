from __future__ import annotations

from typing import TYPE_CHECKING, Union

class RawCompositeReader:
    """Reads interleaved RGB rows from the three consecutive planes of a Raw RGB8 composite."""

    @staticmethod
    def validate_layout(image) -> int:
        """
        Checks that the payload contains all three planes. Bytes after the blue plane are ignored.

        :param image: The Raw RGB8 document to check.
        :return: The number of bytes in one channel plane.
        """
        plane_length = image.width * image.height
        required_length = plane_length * 3
        composite_length = len(image.composite_data)

        if composite_length < required_length:
            raise ValueError(
                f"Raw RGB8 composite requires at least {required_length} bytes. Found {composite_length}."
            )

        return plane_length

    @staticmethod
    def read_row(
        image, y: int, destination: Union[bytearray, memoryview]
    ) -> None:
        """
        Copies a full row from the red, green and blue planes into consecutive RGB triplets.

        :param image: The Raw RGB8 document validated for export.
        :param y: The zero-based row index.
        :param destination: A mutable buffer with at least three bytes per pixel.
        """
        plane_length = RawCompositeReader.validate_layout(image)
        width = image.width

        if y < 0 or y >= image.height:
            raise IndexError(f"Row index {y} is out of range for height {image.height}.")

        row_bytes = width * 3
        if len(destination) < row_bytes:
            raise ValueError("The destination cannot hold a full RGB row.")

        data = memoryview(image.composite_data)
        offset = y * width

        destination[0:row_bytes:3] = data[offset : offset + width]
        destination[1:row_bytes:3] = data[plane_length + offset : plane_length + offset + width]
        destination[2:row_bytes:3] = data[2 * plane_length + offset : 2 * plane_length + offset + width]
