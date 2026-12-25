import io
import os
import zlib
import pytest
from aspose_psd_foss import Image, Rectangle
from aspose_psd_foss.coreexceptions.invaliddataexception import InvalidDataException
from aspose_psd_foss.imageoptions.pngoptions import PngOptions
from aspose_psd_foss_test.helpers.psdtestfixturebase import PsdTestFixtureBase


class TestPngWriterTests(PsdTestFixtureBase):
    _next_offset = 0

    @pytest.mark.parametrize(
        "file_name",
        ["composite-raw.psd", "composite-rle.psb"]
    )
    def test_save_full_canvas_writes_rgb_rows_in_one_zlib_stream(self, file_name):
        image = Image.load(self.get_test_data_path(file_name))
        png = PngOptions()
        path = self.get_output_file_path(f"{file_name}.png")
        image.save(path, png)

        with open(path, "rb") as f:
            bytes_data = f.read()

        assert bytes_data[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        offset = 8
        assert self._read_chunk(bytes_data, offset, "IHDR") == bytes(
            [
                0,
                0,
                0,
                3,
                0,
                0,
                0,
                2,  # Width and height
                8,
                2,
                0,
                0,
                0,  # RGB8, standard compression and filtering, no interlacing
            ]
        )
        offset = self._next_offset

        data_stream = io.BytesIO()
        while offset < len(bytes_data) - 12:
            chunk = self._read_chunk(bytes_data, offset, "IDAT")
            data_stream.write(chunk)
            offset = self._next_offset

        assert self._read_chunk(bytes_data, offset, "IEND") == b""
        offset = self._next_offset
        assert offset == len(bytes_data)

        zlib_bytes = data_stream.getvalue()
        assert zlib_bytes[0] == 0x78
        assert (zlib_bytes[1] & 0x20) == 0, "A PNG cannot require a preset dictionary."
        assert int.from_bytes(zlib_bytes[:2], "big") % 31 == 0
        # Adler-32 check
        assert int.from_bytes(zlib_bytes[-4:], "big") == 0x505A08B2

        # Decompress the deflate stream (skip zlib header and Adler-32 footer)
        compressed = zlib_bytes[2:-4]
        rows = zlib.decompress(compressed, -15)
        assert rows == bytes(
            [
                0,
                255,
                10,
                20,
                15,
                250,
                25,
                30,
                35,
                245,
                0,
                240,
                235,
                40,
                150,
                45,
                230,
                225,
                125,
                50,
            ]
        )

    def test_save_row_length_overflows_rejects_area_before_writing(self):
        image = Image.load(self.get_test_data_path("composite-raw.psd"))
        png = PngOptions()
        stream = io.BytesIO()
        path = self.get_output_file_path(f"overflow.png")
        area = Rectangle(0, 0, 2**31 - 1, 1)

        with pytest.raises(InvalidDataException):
            image.save(path, png, area)
        with pytest.raises(InvalidDataException):
            image.save(stream, png, area)

        assert not os.path.exists(path)
        assert stream.getbuffer().nbytes == 0

    @classmethod
    def _read_chunk(cls, bytes_data: bytes, offset: int, expected_type: str) -> bytes:
        length = int.from_bytes(bytes_data[offset : offset + 4], "big", signed=False)
        assert 0 <= length <= len(bytes_data) - offset - 12
        chunk_type = bytes_data[offset + 4 : offset + 8].decode("ascii")
        assert chunk_type == expected_type

        crc = 0xFFFFFFFF
        for b in bytes_data[offset + 4 : offset + 8 + length]:
            crc ^= b
            for _ in range(8):
                crc = (crc >> 1) ^ (0xEDB88320 if (crc & 1) else 0)

        stored_crc = int.from_bytes(
            bytes_data[offset + 8 + length : offset + 12 + length], "big"
        )
        assert stored_crc == (~crc & 0xFFFFFFFF), expected_type

        payload = bytes_data[offset + 8 : offset + 8 + length]
        cls._next_offset = offset + 12 + length
        return payload


