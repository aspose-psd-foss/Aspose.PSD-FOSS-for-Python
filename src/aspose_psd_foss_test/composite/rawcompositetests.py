from io import BytesIO
import os
import pytest

from aspose_psd_foss.coreexceptions.argumentexception import ArgumentException
from aspose_psd_foss.coreexceptions.argumentoutofrangeexception import ArgumentOutOfRangeException
from aspose_psd_foss_test.composite.compositefixturetests import CompositeFixtureTests
from aspose_psd_foss_test.helpers.psdtestfixturebase import PsdTestFixtureBase
from aspose_psd_foss import Image, PsdImage
from aspose_psd_foss.imageoptions.pngoptions import PngOptions
from aspose_psd_foss.rectangle import Rectangle
from aspose_psd_foss.rawcompositereader import RawCompositeReader
from aspose_psd_foss.compressionmethod import CompressionMethod
from aspose_psd_foss.sections.psdheader import PsdHeader
from aspose_psd_foss_test.png.pngwritertests import InvalidDataException


class RawCompositeTests(PsdTestFixtureBase):
    @pytest.mark.parametrize(
        "file_name,trailing_length",
        [
            ("composite-raw.psd", 0),
            ("composite-raw.psd", 1),
            ("composite-raw.psd", 6),
            ("composite-raw.psb", 0),
            ("composite-raw.psb", 1),
            ("composite-raw.psb", 6),
        ],
    )
    def test_read_row_matches_expected_pixels_and_preserves_document(
        self, file_name, trailing_length
    ):
        document = open(self.get_test_data_path(file_name), "rb").read()
        original_length = len(document)
        document = bytearray(document)
        document.extend(b"\xAB" * trailing_length)
        source = BytesIO(document)
        image = Image.load(source)
        assert isinstance(image, PsdImage)

        png = PngOptions()
        # Save to a null stream (discard output)
        image.save(BytesIO(), png)

        row = bytearray(image.width * 3)

        for y in range(image.height - 1, -1, -1):
            RawCompositeReader.read_row(image, y, row)
            for x in range(image.width):
                pixel = (row[3 * x], row[3 * x + 1], row[3 * x + 2])
                expected = CompositeFixtureTests.EXPECTED_PIXELS[y][x]
                assert pixel == expected, f"Pixel ({x}, {y})"

        saved = BytesIO()
        image.save(saved)
        assert saved.getvalue() == bytes(document)

    @pytest.mark.parametrize(
        "file_name",
        [
            "composite-raw.psd",
            "composite-raw.psb",
        ],
    )
    def test_read_row_invalid_arguments_leave_buffer_unchanged(self, file_name):
        image = Image.load(self.get_test_data_path(file_name))
        assert isinstance(image, PsdImage)

        row = bytearray(image.width * 3)

        with pytest.raises(ArgumentOutOfRangeException):
            RawCompositeReader.read_row(image, -1, row)
        with pytest.raises(ArgumentOutOfRangeException):
            RawCompositeReader.read_row(image, image.height, row)
        with pytest.raises(ArgumentException):
            RawCompositeReader.read_row(
                image, 0, memoryview(row)[: len(row) - 1]
            )

        assert all(b == 0 for b in row)

    @pytest.mark.parametrize(
        "version,width,height,length",
        [
            (PsdHeader.PSD_VERSION, 3, 2, 17),
            (PsdHeader.PSB_VERSION, 3, 2, 17),
            (PsdHeader.PSD_VERSION, 30000, 30000, 3),
            (PsdHeader.PSB_VERSION, 300000, 300000, 3),
            (PsdHeader.PSB_VERSION, 15860, 270805, 12),  # Width × height = 2^32 + 4.
        ],
    )
    def test_save_invalid_raw_length_rejects_before_writing(
        self, version, width, height, length
    ):
        document = self.build_raw_document(version, width, height, length)
        source = BytesIO(document)
        image = Image.load(source)
        png = PngOptions()
        destination = BytesIO()
        path = os.path.join(self._test_dir, os.urandom(8).hex())
        area = Rectangle(0, 0, 1, 1)

        with pytest.raises(InvalidDataException):
            image.save(path, png)
        with pytest.raises(InvalidDataException):
            image.save(destination, png, area)

        assert not os.path.exists(path)
        assert destination.getbuffer().nbytes == 0

        saved = BytesIO()
        image.save(saved)
        assert saved.getvalue() == document

    @classmethod
    def build_raw_document(cls, version, width, height, length):
        stream = BytesIO()
        stream.write(PsdTestFixtureBase.build_header_bytes(version, width=width, height=height))
        stream.write(b"\x00" * 8)  # Empty color mode data and image resources.
        stream.write(
            b"\x00" * (8 if version == PsdHeader.PSB_VERSION else 4)
        )  # Layer and mask section length.
        stream.write(
            PsdTestFixtureBase.build_image_data_section(CompressionMethod.Raw, b"\x00" * length)
        )
        return stream.getvalue()
