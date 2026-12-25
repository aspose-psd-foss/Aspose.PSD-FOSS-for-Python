from __future__ import annotations

from typing import TYPE_CHECKING, Union

from aspose_psd_foss.packbitsdecoder import PackBitsDecoder


class RleCompositeReader:
    """Reads planar RGB8 PackBits data using a row index and one reusable channel buffer."""

    def __init__(self, image) -> None:
        """
        Checks the parsed length table before allocating the row index and decode buffer.

        :param image: The RGB8 RLE document to read.
        """
        structure = image.composite_structure
        counts = structure.row_byte_counts
        field_size = structure.row_length_field_size
        expected_field_size = 4 if image.is_psb else 2

        if len(counts) != 3 * image.height or field_size != expected_field_size:
            raise ValueError("The RLE row table does not match the RGB8 document header.")

        # The header limits height to 300,000. Individual PSB counts can exceed Int32.MaxValue.
        table_length = len(counts) * field_size
        end = table_length
        composite_length = len(image.composite_data)

        for count in counts:
            end += count
            if end > composite_length:
                raise ValueError("An RLE row extends beyond the Image Data section.")

        if end != composite_length:
            raise ValueError("The RLE row table leaves unassigned bytes after the last row.")

        self._image = image
        self._composite_view: memoryview = memoryview(image.composite_data)
        self._offsets: list[int] = [0] * (len(counts) + 1)
        self._offsets[0] = table_length

        for i, count in enumerate(counts):
            self._offsets[i + 1] = self._offsets[i] + int(count)

        self._channel_row: bytearray = bytearray(image.width)

    def validate_rows(self) -> None:
        """Checks every row in all three planes, including rows outside a requested export area."""
        for i in range(len(self._offsets) - 1):
            self._decode_channel_row(i)

    def read_row(self, y: int, destination: Union[bytearray, memoryview]) -> None:
        """
        Interleaves the red, green and blue samples of a canvas row into RGB triplets.

        :param y: The zero-based canvas row.
        :param destination: A mutable buffer with at least three bytes per pixel.
        """
        if y < 0 or y >= self._image.height:
            raise IndexError(f"Row index {y} is out of range for height {self._image.height}.")

        if len(destination) < self._image.width * 3:
            raise ValueError("The destination cannot hold a full RGB row.")

        height = self._image.height
        for channel in range(3):
            self._decode_channel_row(channel * height + y)
            # Slice assignment in Python interleaves channels in C-speed without a per-pixel loop
            destination[channel : self._image.width * 3 : 3] = self._channel_row

    def _decode_channel_row(self, index: int) -> None:
        """
        Decodes one table entry into the reusable channel buffer.

        :param index: The row index across the consecutive R, G and B planes.
        """
        start = self._offsets[index]
        end = self._offsets[index + 1]
        PackBitsDecoder.decode_row(self._composite_view[start:end], self._channel_row)
