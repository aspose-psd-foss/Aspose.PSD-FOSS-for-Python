import sys
from typing import Optional, Any

from ..psdcompositevalidator import PsdCompositeValidator
from ..psdimage import PsdImage
from ..rawcompositereader import RawCompositeReader
from ..rlecompositereader import RleCompositeReader
from ..sections.imagedatakind import ImageDataKind
from ..rectangle import Rectangle

from .pngchunkwriter import PngChunkWriter
from .pngidatstream import PngIdatStream
from .zlibwriter import ZlibWriter


class PngCompositeWriter:
    def __init__(self, image: PsdImage, area: Rectangle):
        if area.width * 3 + 1 > 2**31 - 1:
            from aspose_psd_foss.coreexceptions.invaliddataexception import InvalidDataException
            raise InvalidDataException("The PNG scanline size exceeds the supported range.")

        self._image: PsdImage = image
        self._area: Rectangle = area
        self._rle: Optional[RleCompositeReader] = PsdCompositeValidator.validate(image)
        self._row: bytearray = bytearray(image.width * 3)

    def write(self, destination):
        PngChunkWriter.write_header(destination, self._area.width, self._area.height)
        with PngIdatStream(destination) as chunks, ZlibWriter(chunks) as data:
            self._write_rows(data)

        PngChunkWriter.write_end(destination)

    def _write_rows(self, data: ZlibWriter):
        left = max(0, self._area.x)
        right = min(self._image.width, self._area.x + self._area.width)
        row_length = 1 + 3 * self._area.width

        for y in range(self._area.height):
            source_y = self._area.y + y
            if right <= left or source_y < 0 or source_y >= self._image.height:
                data.write_zeros(row_length)
                continue

            if self._rle is None:
                RawCompositeReader.read_row(self._image, source_y, self._row)
            else:
                self._rle.read_row(source_y, self._row)

            prefix = 1 + 3 * (left - self._area.x)
            length = 3 * (right - left)

            data.write_zeros(prefix)
            start = 3 * left
            data.write(self._row[start:start + length])
            data.write_zeros(row_length - prefix - length)
