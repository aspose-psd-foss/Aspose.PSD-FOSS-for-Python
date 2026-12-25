import base64
import io

import pytest

from aspose_psd_foss import ColorModes
from aspose_psd_foss.compressionmethod import CompressionMethod
from aspose_psd_foss.image import Image
from aspose_psd_foss.psdimage import PsdImage
from aspose_psd_foss.sections.imagedatakind import ImageDataKind
from aspose_psd_foss.sections.psdheader import PsdHeader
from aspose_psd_foss_test.helpers.psdtestfixturebase import PsdTestFixtureBase


class CompositeFixtureTests(PsdTestFixtureBase):
    """
    Checks the 3 × 2 test images used for PNG export. Each file stores the same six colors,
    so the tests can compare different file formats and compression methods.
    """

    # The top row is red, green and blue. The bottom row is yellow, purple and orange.
    # All 18 channel values are distinct so tests can detect swapped rows, columns or channels.
    EXPECTED_PIXELS = (
        ((255, 10, 20), (15, 250, 25), (30, 35, 245)),
        ((240, 235, 40), (150, 45, 230), (225, 125, 50))
    )

    @pytest.mark.parametrize(
        "file_name, version, compression",
        [
            ("composite-raw.psd", PsdHeader.PSD_VERSION, CompressionMethod.RAW),
            ("composite-raw.psb", PsdHeader.PSB_VERSION, CompressionMethod.RAW),
            ("composite-rle.psd", PsdHeader.PSD_VERSION, CompressionMethod.RLE),
            ("composite-rle.psb", PsdHeader.PSB_VERSION, CompressionMethod.RLE),
            ("composite-zip.psd", PsdHeader.PSD_VERSION, CompressionMethod.RAW),
            ("composite-zip-prediction.psd", PsdHeader.PSD_VERSION, CompressionMethod.RAW),
        ]
    )
    def test_load_compositefixture_has_expected_image_data(
        self, file_name, version, compression
    ):
        """
        Checks the canvas size, the three 8-bit RGB channels and the compression of the saved image.
        For Raw, checks the number of pixel bytes. For RLE, checks each compressed row length
        and whether the file uses two bytes per length in PSD or four in PSB.
        """
        with Image.load(self.get_test_data_path(file_name)) as image:
            psd = image  # type: PsdImage

            assert psd.header.version == version
            assert psd.width == len(self.EXPECTED_PIXELS[0])
            assert psd.height == len(self.EXPECTED_PIXELS)
            assert psd.color_mode == ColorModes.RGB
            assert psd.channels_count == 3
            assert psd.bits_per_channel == 8
            assert psd.compression == compression
            assert not psd.uses_prediction

            data = psd.image_data_info
            if compression == CompressionMethod.RAW:
                assert (
                    data.compressed_payload_length
                    == 3 * (len(self.EXPECTED_PIXELS) * len(self.EXPECTED_PIXELS[0]))
                )
            elif compression == CompressionMethod.RLE:
                expected_row_length_field_size = (
                    2 if version == PsdHeader.PSD_VERSION else 4
                )
                assert data.row_length_field_size == expected_row_length_field_size
                assert data.row_byte_counts == [4, 5, 4, 4, 5, 4]
                assert data.compressed_payload_length == 26

    @pytest.mark.parametrize(
        "compression",
        [
            CompressionMethod.ZIP_WITHOUT_PREDICTION,
            CompressionMethod.ZIP_WITH_PREDICTION,
        ],
    )
    def test_load_synthetic_zip_composite_reports_compression(self, compression):
        """
        Loads a PSD with ZIP compression in the final Image Data section. Checks that the reader
        reports the correct compression method, byte count and use of prediction.
        """
        stream = io.BytesIO(self.build_zip_composite(compression))
        with Image.load(stream) as image:
            psd = image  # type: PsdImage

            assert psd.compression == compression
            assert psd.image_data_info.kind == ImageDataKind.Zip
            assert psd.image_data_info.compressed_payload_length == 27
            assert psd.uses_prediction == (compression == CompressionMethod.ZIP_WITH_PREDICTION)

    @pytest.mark.parametrize(
        "file_name",
        [
            "composite-raw.psd",
            "composite-raw.psb",
            "composite-zip.psd",
            "composite-zip-prediction.psd",
        ],
    )
    def test_raw_fixture_matches_expected_pixels(self, file_name):
        """
        Reads the last 18 bytes of each test file directly. The six red values must come first,
        followed by the six green values and then the six blue values in the same pixel order.
        """
        with open(self.get_test_data_path(file_name), "rb") as stream:
            stream.seek(
                -3 * (len(self.EXPECTED_PIXELS) * len(self.EXPECTED_PIXELS[0])),
                io.SEEK_END,
            )
            for row in self.EXPECTED_PIXELS:
                for pixel in row:
                    assert stream.read(1)[0] == pixel[0]  # R
            for row in self.EXPECTED_PIXELS:
                for pixel in row:
                    assert stream.read(1)[0] == pixel[1]  # G
            for row in self.EXPECTED_PIXELS:
                for pixel in row:
                    assert stream.read(1)[0] == pixel[2]  # B

    @classmethod
    def build_zip_composite(cls, compression):
        """
        Builds a PSD in memory with ZIP compression applied to the saved image itself.
        Photoshop 2025 rejected these files, so they are used only to test how FOSS handles ZIP.
        """
        if compression == CompressionMethod.ZIP_WITHOUT_PREDICTION:
            payload = "eJz7zy/3YdpDrl/Kr3VrRSS/ajwzAgBXeQiy"
        elif compression == CompressionMethod.ZIP_WITH_PREDICTION:
            payload = "eJz7L8D/YZk31wfN104BIqx3NPb5AABOGQfH"
        else:
            raise ValueError(f"Unsupported compression: {compression}")

        stream = io.BytesIO()
        stream.write(cls.build_header_bytes(PsdHeader.PSD_VERSION, width=3, height=2))
        stream.write(b"\x00" * 12)  # Empty color data, resources and layer/mask sections.
        stream.write(
            cls.build_image_data_section(
                compression,
                base64.b64decode(payload),
            )
        )
        return stream.getvalue()
