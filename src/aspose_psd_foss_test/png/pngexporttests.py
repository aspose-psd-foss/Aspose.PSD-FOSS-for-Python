import inspect
import io
import os
import struct
import zlib
from enum import IntEnum
from pathlib import Path
from typing import cast

import pytest
from aspose_psd_foss.compressionmethod import CompressionMethod
from aspose_psd_foss.image import Image
from aspose_psd_foss.imageoptions.pngoptions import PngOptions
from aspose_psd_foss.psdimage import PsdImage
from aspose_psd_foss.rectangle import Rectangle
from aspose_psd_foss_test.composite.compositefixturetests import CompositeFixtureTests
from aspose_psd_foss_test.helpers.psdtestfixturebase import PsdTestFixtureBase


class ColorComponents(IntEnum):
    Grey = 1
    GreyAlpha = 2
    RedGreenBlue = 3
    RedGreenBlueAlpha = 4


class ImageResult:
    def __init__(self, width: int, height: int, comp: ColorComponents, data: bytes):
        self.width = width
        self.height = height
        self.comp = comp
        self.data = data

    @classmethod
    def from_stream(cls, stream) -> "ImageResult":
        raw = stream.read()
        if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Not a valid PNG file")

        pos = 8
        width = height = bit_depth = color_type = 0
        idat_chunks = []

        while pos < len(raw):
            length, chunk_type = struct.unpack(">I4s", raw[pos : pos + 8])
            chunk_data = raw[pos + 8 : pos + 8 + length]
            pos += 12 + length

            if chunk_type == b"IHDR":
                width, height, bit_depth, color_type, _, _, interlace = struct.unpack(
                    ">IIBBBBB", chunk_data
                )
                if bit_depth != 8:
                    raise NotImplementedError(f"Unsupported bit depth: {bit_depth}")
                if interlace != 0:
                    raise NotImplementedError("Interlaced PNG is not supported")
            elif chunk_type == b"IDAT":
                idat_chunks.append(chunk_data)
            elif chunk_type == b"IEND":
                break

        png_color_map = {
            0: ColorComponents.Grey,
            2: ColorComponents.RedGreenBlue,
            4: ColorComponents.GreyAlpha,
            6: ColorComponents.RedGreenBlueAlpha,
        }
        if color_type not in png_color_map:
            raise NotImplementedError(f"Unsupported PNG color type: {color_type}")

        comp = png_color_map[color_type]
        channels = int(comp)
        stride = width * channels

        decompressed = zlib.decompress(b"".join(idat_chunks))

        out = bytearray(height * stride)
        in_pos = 0

        for y in range(height):
            filter_type = decompressed[in_pos]
            in_pos += 1
            row = decompressed[in_pos : in_pos + stride]
            in_pos += stride

            row_offset = y * stride
            prev_offset = (y - 1) * stride

            for x in range(stride):
                a = out[row_offset + x - channels] if x >= channels else 0
                b = out[prev_offset + x] if y > 0 else 0
                c = out[prev_offset + x - channels] if (y > 0 and x >= channels) else 0

                val = row[x]
                if filter_type == 0:
                    recon = val
                elif filter_type == 1:
                    recon = val + a
                elif filter_type == 2:
                    recon = val + b
                elif filter_type == 3:
                    recon = val + ((a + b) >> 1)
                elif filter_type == 4:
                    p = a + b - c
                    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                    pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                    recon = val + pr
                else:
                    raise ValueError(f"Unknown PNG filter type: {filter_type}")

                out[row_offset + x] = recon & 0xFF

        return cls(width=width, height=height, comp=comp, data=bytes(out))


class TestPngExport(PsdTestFixtureBase):
    Documents = [
        "composite-raw.psd",
        "composite-rle.psd",
        "composite-raw.psb",
        "composite-rle.psb",
    ]

    Areas = [
        None,
        Rectangle.Empty,
        Rectangle(1, 1, 2, 1),
        Rectangle(-1, 0, 3, 2),
        Rectangle(0, -1, 3, 2),
        Rectangle(-1, -1, 5, 4),
        Rectangle(2, 1, 2, 2),
        Rectangle(3, 0, 1, 2),
        Rectangle(0, 2, 3, 1),
        Rectangle(-4, -3, 2, 2),
        Rectangle(int(2**31 - 1), 0, 2, 1),
        Rectangle(0, int(2**31 - 1), 1, 2),
    ]

    @pytest.mark.parametrize("file_name", Documents)
    @pytest.mark.parametrize("area", Areas)
    @pytest.mark.parametrize("to_file", [True, False])
    def test_save_requested_area_matches_reference_pixels(
        self, file_name, area, to_file
    ):
        with Image.load(self.get_test_data_path(file_name)) as image:
            with PngOptions() as options:
                if to_file:
                    path = self.get_output_file_path(f"{file_name}")

                    if area is not None:
                        image.save(path, options, area)
                    else:
                        image.save(path, options)
                    with open(path, "rb") as file:
                        decoded = ImageResult.from_stream(file)
                else:
                    decoded = self ._export_to_stream(image, options, area)

                self._assert_reference_pixels(decoded, area)

    @pytest.mark.parametrize("file_name", ["composite-raw.psd", "composite-raw.psb"])
    @pytest.mark.parametrize("extra_bytes", [1, 6])
    def test_save_raw_with_trailing_bytes_preserves_pixels(
        self, file_name, extra_bytes
    ):
        document = bytearray(
            Path(self.get_test_data_path(file_name)).read_bytes()
        )
        with PngOptions() as options:
            with io.BytesIO(document) as original:
                original.seek(0)
                with Image.load(original) as image:
                    before = self._export_to_stream(image, options)
                    self._assert_reference_pixels(before, None)

            length = len(document)
            document.extend(b"\xAB" * extra_bytes)
            with io.BytesIO(document) as extended:
                extended.seek(0)
                with Image.load(extended) as modified:
                    after = self._export_to_stream(modified, options)
                    self._assert_same_pixels(before, after)

    @pytest.mark.parametrize("file_name", ["test.psd", "layered.psb"])
    def test_save_layered_document_decodes_entire_canvas(self, file_name):
        with Image.load(self.get_test_data_path(file_name)) as image:
            with PngOptions() as options:
                decoded = self._export_to_stream(image, options)
                assert decoded.width == image.width
                assert decoded.height == image.height
                assert decoded.comp == ColorComponents.RedGreenBlue
                assert len(decoded.data) == image.width * image.height * 3

    @pytest.mark.parametrize("file_name", ["test.psd", "layered.psb"])
    def test_save_repeated_png_export_preserves_pixels_and_document_bytes(
        self, file_name
    ):
        original = Path(self.get_test_data_path(file_name)).read_bytes()
        with io.BytesIO(original) as source:
            with Image.load(source) as image:
                with PngOptions() as options:
                    first = self._export_to_stream(image, options)
                    second = self._export_to_stream(image, options)
                    self._assert_same_pixels(first, second)

                saved = io.BytesIO()
                image.save(saved)
                assert saved.getvalue() == original

    @pytest.mark.parametrize("file_name", ["test.psd", "layered.psb"])
    def test_save_png_after_visibility_change_preserves_layer_edit_and_composite(
        self, file_name
    ):
        with PsdImage.load(self.get_test_data_path(file_name)) as img:
            image = cast(PsdImage, img)
            with PngOptions() as options:
                layer = image.layers[0]
                layer_name = layer.name
                new_visibility = not layer.is_visible
                original_compression = image.compression
                original_payload = image.composite_data

                before = self._export_to_stream(image, options)
                layer.is_visible = new_visibility
                after = self._export_to_stream(image, options)
                self._assert_same_pixels(before, after)

                saved = io.BytesIO()
                image.save(saved)
                saved.seek(0)
                with PsdImage.load(saved) as reloaded:
                    saved_layer = reloaded.layers[0]
                    assert saved_layer.name == layer_name
                    assert saved_layer.is_visible == new_visibility
                    assert reloaded.compression == original_compression
                    assert reloaded.composite_data == original_payload

    @classmethod
    def _assert_same_pixels(cls, before: ImageResult, after: ImageResult):
        assert after.width == before.width
        assert after.height == before.height
        assert after.comp == before.comp
        assert after.data == before.data

    @classmethod
    def _export_to_stream(
        cls, image: Image, options: PngOptions, area: Rectangle | None = None
    ) -> ImageResult:
        stream = io.BytesIO()
        if area is not None:
            image.save(stream, options, area)
        else:
            image.save(stream, options)
        stream.seek(0)
        return ImageResult.from_stream(stream)

    @classmethod
    def _assert_reference_pixels(
            cls, decoded: ImageResult, area: Rectangle | None
    ) -> None:
        black = (0, 0, 0)
        colors = CompositeFixtureTests.EXPECTED_PIXELS
        width = len(colors[0])
        height = len(colors)

        region = area if area is not None else Rectangle.empty()
        if region.is_empty:
            region = Rectangle(0, 0, width, height)

        assert decoded.width == region.width
        assert decoded.height == region.height
        assert decoded.comp == ColorComponents.RedGreenBlue

        for y in range(region.height):
            for x in range(region.width):
                source_x = region.x + x
                source_y = region.y + y

                if 0 <= source_x < width and 0 <= source_y < height:
                    expected = tuple(colors[source_y][source_x])
                else:
                    expected = black

                idx = (y * region.width + x) * 3
                actual = (
                    decoded.data[idx],
                    decoded.data[idx + 1],
                    decoded.data[idx + 2],
                )
                assert (
                        actual == expected
                ), f"PNG pixel ({x}, {y}), canvas ({source_x}, {source_y})"
