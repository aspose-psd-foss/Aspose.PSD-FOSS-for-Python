import io
import os
import struct
import pytest

from aspose_psd_foss.coreexceptions.argumentexception import ArgumentException
from aspose_psd_foss.coreexceptions.argumentoutofrangeexception import ArgumentOutOfRangeException
from aspose_psd_foss_test.composite.compositefixturetests import CompositeFixtureTests
from aspose_psd_foss_test.helpers.psdtestfixturebase import PsdTestFixtureBase
from aspose_psd_foss.image import Image
from aspose_psd_foss.psdimage import PsdImage
from aspose_psd_foss.rlecompositereader import RleCompositeReader
from aspose_psd_foss.imageoptions.pngoptions import PngOptions
from aspose_psd_foss.rectangle import Rectangle
from aspose_psd_foss.sections.psdheader import PsdHeader
from aspose_psd_foss.compressionmethod import CompressionMethod
from aspose_psd_foss.coreexceptions.psdloadexception import PsdLoadException
from aspose_psd_foss_test.png.pngwritertests import InvalidDataException


class RleCompositeTests(PsdTestFixtureBase):
    @pytest.mark.parametrize("file_name", ["composite-rle.psd", "composite-rle.psb"])
    def test_read_row_matches_expected_pixels_and_preserves_document(self, file_name):
        document = self._read_all_bytes(self.get_test_data_path(file_name))
        source = io.BytesIO(document)
        image = Image.load(source)
        assert isinstance(image, PsdImage)
        reader = RleCompositeReader(image)
        row = bytearray(image.width * 3)
        for y in range(image.height - 1, -1, -1):
            reader.read_row(y, row)
            for x in range(image.width):
                pixel = (row[3 * x], row[3 * x + 1], row[3 * x + 2])
                assert pixel == CompositeFixtureTests.EXPECTED_PIXELS[y][x], f"Pixel ({x}, {y})"
        saved = io.BytesIO()
        image.save(saved)
        assert saved.getvalue() == document

    @pytest.mark.parametrize("version", [PsdHeader.PSD_VERSION, PsdHeader.PSB_VERSION])
    def test_read_row_mixed_packets_decodes_all_channels(self, version):
        width = 1 + 128 + 2 + 128
        packets = bytearray()
        counts = [0, 0, 0]
        expected = bytearray(3 * width)
        for channel in range(3):
            start = len(packets)
            packets.extend([128, 0, channel, 128, 127])
            for i in range(128):
                packets.append((i + channel) & 0xFF)
            packets.extend([255, 200 + channel, 129, 210 + channel, 128])
            counts[channel] = len(packets) - start
            for x in range(width):
                if x == 0:
                    sample = 0
                elif x <= 128:
                    sample = x - 1
                elif x <= 130:
                    sample = 200
                else:
                    sample = 210
                expected[3 * x + channel] = (sample + channel) & 0xFF
        document = self.build_document(version, width, 1, counts, bytes(packets))
        source = io.BytesIO(document)
        image = Image.load(source)
        assert isinstance(image, PsdImage)
        png = PngOptions()
        image.save(io.BytesIO(), png)  # trigger any lazy processing
        row = bytearray(len(expected))
        RleCompositeReader(image).read_row(0, row)
        assert row == expected

    def test_read_row_psb_large_count_preserves_high_bits(self):
        data = bytearray(65536 + 4)
        data[:65534] = b'\x80' * 65534
        data[65534:65540] = bytes([0, 11, 0, 22, 0, 33])
        document = self.build_document(PsdHeader.PSB_VERSION, 1, 1, [65536, 2, 2], bytes(data))
        source = io.BytesIO(document)
        image = Image.load(source)
        assert isinstance(image, PsdImage)
        row = bytearray(3)
        RleCompositeReader(image).read_row(0, row)
        assert row == bytearray([11, 22, 33])

    def test_read_row_wide_psb_decodes_all_literal_packets(self):
        width = 65536
        row_length = width + width // 128
        data = bytearray(3 * row_length)
        for offset in range(0, len(data), 129):
            data[offset] = 127
            for i in range(128):
                data[offset + 1 + i] = i
        counts = [row_length, row_length, row_length]
        document = self.build_document(PsdHeader.PSB_VERSION, width, 1, counts, bytes(data))
        source = io.BytesIO(document)
        image = Image.load(source)
        assert isinstance(image, PsdImage)
        row = bytearray(3 * width)
        RleCompositeReader(image).read_row(0, row)
        expected = bytearray(len(row))
        for x in range(width):
            expected[3 * x:3 * x + 3] = bytes([x % 128] * 3)
        assert row == expected

    @pytest.mark.parametrize("file_name", ["composite-rle.psd", "composite-rle.psb"])
    def test_read_row_invalid_arguments_leave_buffer_unchanged(self, file_name):
        image = Image.load(self.get_test_data_path(file_name))
        assert isinstance(image, PsdImage)
        reader = RleCompositeReader(image)
        row = bytearray(image.width * 3)
        with pytest.raises(ArgumentOutOfRangeException):
            reader.read_row(-1, row)
        with pytest.raises(ArgumentOutOfRangeException):
            reader.read_row(image.height, row)
        with pytest.raises(ArgumentException):
            reader.read_row(0, memoryview(row)[1:])
        assert all(b == 0 for b in row)

    @pytest.mark.parametrize("version", [PsdHeader.PSD_VERSION, PsdHeader.PSB_VERSION])
    def test_load_truncated_table_throws_psd_load_exception(self, version):
        document = self.build_document(version, 3, 1, [2, 2, 2], b"")
        source = io.BytesIO(document[:-1])
        with pytest.raises(PsdLoadException):
            Image.load(source)

    @classmethod
    def invalid_documents(cls):
        cases = []
        for version in (PsdHeader.PSD_VERSION, PsdHeader.PSB_VERSION):
            fmt = "PSD" if version == PsdHeader.PSD_VERSION else "PSB"
            valid = bytes([254, 11, 254, 22, 254, 33])
            test_cases = [
                ("MissingByte", [2, 2, 2], valid[:5]),
                ("ExtraByte", [2, 2, 2], valid + bytes([128])),
                ("ShiftedBoundary", [1, 3, 2], valid),
                ("EmptyRow", [0, 2, 2], bytes([254, 22, 254, 33])),
                ("TruncatedLiteral", [3, 2, 2], bytes([2, 1, 2, 254, 22, 254, 33])),
                ("TruncatedRepeat", [1, 2, 2], bytes([254, 254, 22, 254, 33])),
                ("ShortRow", [2, 2, 2], bytes([255, 11, 254, 22, 254, 33])),
                ("LongRepeat", [2, 2, 2], bytes([253, 11, 254, 22, 254, 33])),
                ("LongLiteral", [5, 2, 2], bytes([3, 1, 2, 3, 4, 254, 22, 254, 33])),
                ("PacketAfterWidth", [4, 2, 2], bytes([254, 11, 0, 7, 254, 22, 254, 33])),
                ("OutsideCrop", [2, 2, 2, 2, 2, 2], bytes([254, 1, 254, 2, 254, 3, 254, 4, 254, 5, 255, 6])),
            ]
            for name, counts, data in test_cases:
                document = cls.build_document(version, 3, len(counts) // 3, counts, data)
                cases.append(pytest.param(document, id=f"Save_InvalidRle_{fmt}_{name}"))
        oversized = cls.build_document(PsdHeader.PSB_VERSION, 3, 1, [0x80000000, 2, 2], bytes(4))
        cases.append(pytest.param(oversized, id="Save_InvalidRle_PSB_CountAboveInt32"))
        return cases

    def test_save_invalid_rle_rejects_before_writing(self):
        document = self.invalid_documents()
        source = io.BytesIO(document)
        image = Image.load(source)
        png = PngOptions()
        path = os.path.join(self._test_dir, os.path.basename(os.urandom(8).hex()))
        expected = bytes([1, 2, 3])
        with open(path, "wb") as f:
            f.write(expected)
        destination = io.BytesIO(expected)
        destination.seek(1)
        with pytest.raises(InvalidDataException):
            image.save(path, png)
        with pytest.raises(InvalidDataException):
            image.save(destination, png, Rectangle(0, 0, 1, 1))
        with open(path, "rb") as f:
            assert f.read() == expected
        assert destination.tell() == 1
        assert destination.getvalue() == expected
        saved = io.BytesIO()
        image.save(saved)
        assert saved.getvalue() == document

    @classmethod
    def build_document(cls, version, width, height, counts, data):
        stream = io.BytesIO()
        stream.write(PsdTestFixtureBase.build_header_bytes(version, width=width, height=height))
        stream.write((0).to_bytes(4, "big"))  # Color mode data length
        stream.write((0).to_bytes(4, "big"))  # Image resources length
        if version == PsdHeader.PSB_VERSION:
            stream.write((0).to_bytes(8, "big"))
        else:
            stream.write((0).to_bytes(4, "big"))
        stream.write(struct.pack(">H", CompressionMethod.RLE))
        for count in counts:
            if version == PsdHeader.PSB_VERSION:
                stream.write(struct.pack(">Q", count))
            else:
                stream.write(struct.pack(">H", count))
        stream.write(data)
        return stream.getvalue()

    @classmethod
    def _read_all_bytes(cls, path):
        with open(path, "rb") as f:
            return f.read()

