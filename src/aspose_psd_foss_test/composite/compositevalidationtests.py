import io
import os
import pathlib
import struct
import base64
import pytest

from aspose_psd_foss.coreexceptions.invalidoperationexception import InvalidOperationException
from aspose_psd_foss.coreexceptions.notsupportedexception import NotSupportedException
from aspose_psd_foss.image import Image
from aspose_psd_foss.psdimage import PsdImage
from aspose_psd_foss.sections.psdheader import PsdHeader
from aspose_psd_foss.colormodes import ColorModes
from aspose_psd_foss.compressionmethod import CompressionMethod
from aspose_psd_foss.imageoptions.pngoptions import PngOptions
from aspose_psd_foss.bigendianwriter import BigEndianWriter

from aspose_psd_foss_test.helpers.psdtestfixturebase import PsdTestFixtureBase
from aspose_psd_foss_test.png.pngwritertests import InvalidDataException


class CompositeValidationTests(PsdTestFixtureBase):
    RGB32_COLOR_MODE_DATA_BASE64 = (
        "aGRydAAAAAM+a4UfAAAAAgAAAAcATABpAG4AZQBhAHIAAAACAAIAAAAAAP8A/wEBAAAAAAAAAABBgAAA"
        "AAAAAQAAAAA/gAAAaGRyYQAAAAYAAAAAQaAAAEHwAAAAAAAAAAAAAD+AAAAAAAAAAAA="
    )

    @pytest.mark.parametrize(
        "file_name",
        [
            "composite-raw.psd",
            "composite-rle.psd",
            "composite-raw.psb",
            "composite-rle.psb",
            "test.psd",
            "layered.psb",
        ],
    )
    def test_save_supported_composite_writes_png(self, file_name):
        image = Image.load(self.get_test_data_path(file_name))
        png = PngOptions()
        output = io.BytesIO()
        image.save(output, png)
        assert output.getvalue()[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])

    @pytest.mark.parametrize(
        "version", [PsdHeader.PSD_VERSION, PsdHeader.PSB_VERSION]
    )
    def test_save_with_merged_data_flag_accepts_composite(self, version):
        source = io.BytesIO(
            self.build_document(version, version_info=self.build_version_info(True))
        )
        image = Image.load(source)
        png = PngOptions()
        resources = image.parsed_resources
        assert len(resources) == 1
        assert resources[0].resource_id == 1057
        assert resources[0].data == bytes(
            [
                0,
                0,
                0,
                1,
                1,  # Version and merged data flag
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,  # Empty Unicode names
                0,
                0,
                0,
                1,  # File version
            ]
        )
        # should not raise
        image.save(io.BytesIO(), png)

    @pytest.mark.parametrize(
        "version", [PsdHeader.PSD_VERSION, PsdHeader.PSB_VERSION]
    )
    def test_save_false_merged_data_flag_rejects_composite(self, version):
        self.assert_export_fails(
            InvalidOperationException,
            self.build_document(version, version_info=self.build_version_info(False)),
        )

    @pytest.mark.parametrize("length", [0, 3, 4])
    def test_save_truncated_version_info_rejects_composite(self, length):
        self.assert_export_fails(
            InvalidDataException,
            self.build_document(version_info=bytes(length)),
        )

    @pytest.mark.parametrize("include_flag", [False, True])
    def test_save_empty_payload_rejects_composite(self, include_flag):
        info = self.build_version_info(True) if include_flag else None
        self.assert_export_fails(
            InvalidOperationException,
            self.build_document(version_info=info, payload=b""),
        )

    @pytest.mark.parametrize(
        "mode,depth,channels,reason",
        [
            (ColorModes.GRAYSCALE, 8, 1, "Grayscale"),
            (ColorModes.RGB, 16, 3, "16"),
            (ColorModes.RGB, 8, 4, "4 channels"),
            (ColorModes.RGB, 8, 2, "2 channels"),
        ],
    )
    def test_save_unsupported_header_reports_reason(self, mode, depth, channels, reason):
        self.assert_export_fails(
            NotSupportedException,
            self.build_document(mode=mode, depth=depth, channels=channels),
            reason,
        )

    @pytest.mark.parametrize(
        "version,original_mode,current_mode",
        [
            (PsdHeader.PSD_VERSION, ColorModes.LAB, ColorModes.RGB),
            (PsdHeader.PSB_VERSION, ColorModes.LAB, ColorModes.RGB),
            (PsdHeader.PSD_VERSION, ColorModes.RGB, ColorModes.LAB),
            (PsdHeader.PSB_VERSION, ColorModes.RGB, ColorModes.LAB),
        ],
    )
    def test_save_changed_color_mode_rejects_png_and_preserves_header_edit(
        self, version, original_mode, current_mode
    ):
        source = io.BytesIO(self.build_document(version, mode=original_mode))
        image = PsdImage.load(source)
        image.color_mode = current_mode
        self.assert_export_fails(
            NotSupportedException,
            image,
            "Lab",
            self.build_document(version, mode=current_mode),
        )

    def test_save_rgb32_with_hdr_data_reports_unsupported_depth(self):
        document = self.build_document(depth=32)
        source = io.BytesIO(document)
        image = Image.load(source)
        assert image.parsed_color_data.raw_data == base64.b64decode(
            CompositeValidationTests.RGB32_COLOR_MODE_DATA_BASE64
        )
        self.assert_export_fails(NotSupportedException, document, "32")

    @pytest.mark.parametrize(
        "compression",
        [CompressionMethod.ZIP_WITHOUT_PREDICTION, CompressionMethod.ZIP_WITH_PREDICTION],
    )
    def test_save_zip_composite_reports_compression(self, compression):
        self.assert_export_fails(
            NotSupportedException,
            build_zip_composite(compression),
            compression.name,
        )

    def test_save_unknown_compression_reports_stored_code(self):
        self.assert_export_fails(
            NotSupportedException,
            self.build_document(compression=CompressionMethod(42)),
            "42",
        )

    def assert_export_fails(self, exc_type, document, reason=None, expected_document=None):
        if isinstance(document, Image):
            image = document
            doc_bytes = expected_document
        else:
            source = io.BytesIO(document)
            image = Image.load(source)
            doc_bytes = document if expected_document is None else expected_document

        png = PngOptions()
        destination = io.BytesIO()
        destination.write(b"\x2A")  # write byte 42

        path = os.path.join(self._test_dir, pathlib.Path(os.urandom(8).hex()).as_posix())
        with pytest.raises(exc_type) as file_err:
            image.save(path, png)
        with pytest.raises(exc_type) as stream_err:
            image.save(destination, png, image.bounds)

        if reason is not None:
            assert reason in str(file_err.value)
            assert reason in str(stream_err.value)

        assert not os.path.exists(path)
        assert destination.tell() == 1
        assert destination.getvalue() == b"\x2A"

        saved = io.BytesIO()
        image.save(saved)
        assert saved.getvalue() == doc_bytes

    @classmethod
    def build_version_info(cls, has_real_merged_data: bool) -> bytes:
        stream = io.BytesIO()
        writer = BigEndianWriter(stream, leave_open=True)
        writer.write_int32(1)  # Resource version
        writer.write_byte(1 if has_real_merged_data else 0)
        writer.write_int16(0)  # Writer name length in UTF‑16 code units
        writer.write_int16(0)  # Reader name length in UTF‑16 code units
        writer.write_int16(1)  # File version
        return stream.getvalue()

    @classmethod
    def build_document(
        cls,
        version: int = PsdHeader.PSD_VERSION,
        version_info: bytes | None = None,
        payload: bytes | None = None,
        mode: ColorModes = ColorModes.RGB,
        depth: int = 8,
        channels: int = 3,
        compression: CompressionMethod = CompressionMethod.RAW,
    ) -> bytes:
        stream = io.BytesIO()
        writer = BigEndianWriter(stream, leave_open=True)

        # Header
        writer.write_bytes(PsdTestFixtureBase.build_header_bytes(version, channels, depth, mode))

        # Color data
        color_data = (
            base64.b64decode(CompositeValidationTests.RGB32_COLOR_MODE_DATA_BASE64)
            if mode == ColorModes.RGB and depth == 32
            else b""
        )
        writer.write_bytes(PsdTestFixtureBase.build_color_data_section(color_data))

        # Resources
        resources = (
            b""
            if version_info is None
            else PsdTestFixtureBase.build_resources_payload((1057, "", version_info))
        )
        writer.write_int32(len(resources))
        writer.write_bytes(resources)

        # Length field after resources
        if version == PsdHeader.PSB_VERSION:
            writer.write_int64(0)
        else:
            writer.write_int32(0)

        # Image data
        payload_bytes = payload if payload is not None else bytes([0] * (channels * depth // 8))
        writer.write_bytes(PsdTestFixtureBase.build_image_data_section(compression, payload_bytes))

        return stream.getvalue()

