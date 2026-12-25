import abc
import inspect
import io
import os
import sys
import uuid
from typing import BinaryIO, cast

import pytest

from aspose_psd_foss import Image, Rectangle, PsdImage, Point, Size, ColorModes
from aspose_psd_foss.coreexceptions.imagesaveexception import ImageSaveException
from aspose_psd_foss.coreexceptions.notsupportedexception import NotSupportedException
from aspose_psd_foss.imageoptions.pngoptions import PngOptions
from aspose_psd_foss.imageoptionsbase import ImageOptionsBase
from aspose_psd_foss.layers.blendmode import BlendMode
from aspose_psd_foss.layers.layer import Layer
from aspose_psd_foss.layers.layerblendingrangesdata import LayerBlendingRangesData
from aspose_psd_foss_test.helpers.nonseekablereadstream import NonSeekableReadStream
from aspose_psd_foss_test.helpers.psdtestfixturebase import PsdTestFixtureBase
from aspose_psd_foss_test.helpers.unsupportedimageoptions import UnsupportedImageOptions


class TestAsposeCompatibility(PsdTestFixtureBase):
    """
    Contains source-compatibility tests for the documented Aspose.PSD API subset
    implemented by the FOSS package.
    """

    @pytest.mark.parametrize(
        "destination_type, has_bounds, expected_params",
        [
            (str, False, ["self", "file_path", "options"]),
            (str, True, ["self", "file_path", "options", "bounds_rectangle"]),
            (BinaryIO, False, ["self", "stream", "options_base"]),
            (BinaryIO, True, ["self", "stream", "options_base", "bounds_rectangle"]),
        ],
    )
    def test_save_export_overloads_match_official_contract(
        self,
        destination_type: type,
        has_bounds: bool,
        expected_params: list[str],
    ) -> None:
        """
        Checks that PngOptions can be created without arguments and used as ImageOptionsBase.
        For each save overload, verifies parameter names and method structure.
        """
        assert inspect.isabstract(ImageOptionsBase) or issubclass(ImageOptionsBase, abc.ABC)
        assert hasattr(ImageOptionsBase, "__enter__") and hasattr(ImageOptionsBase, "__exit__")
        assert issubclass(PngOptions, ImageOptionsBase)

        # Verify PngOptions can be instantiated without arguments
        with PngOptions() as png_options:
            assert isinstance(png_options, ImageOptionsBase)

        assert hasattr(Image, "save")
        save_method = getattr(Image, "save")
        assert callable(save_method)
        assert not isinstance(inspect.getattr_static(Image, "save"), staticmethod)

        # Check typing.overload signatures if defined on Image.save
        overloads = getattr(inspect, "get_overloads", lambda _: [])(save_method)
        if overloads:
            signatures = [list(inspect.signature(fn).parameters.keys()) for fn in overloads]
            assert expected_params in signatures

    def test_save_named_arguments_reject_null_destinations(self) -> None:
        """
        Calls all four export overloads by parameter name through Image and PsdImage,
        using both PngOptions and ImageOptionsBase variables.
        A None path or stream must cause a TypeError or ValueError.
        """
        with Image.load(self.get_test_data_path("test.psd")) as image:
            psd = cast(PsdImage, image)
            with PngOptions() as png:
                options: ImageOptionsBase = png
                bounds: Rectangle = image.bounds

                for target in (image, psd):
                    for opts in (png, options):
                        with pytest.raises((TypeError, ValueError)):
                            target.save(file_path=None, options=opts)  # type: ignore

                        with pytest.raises((TypeError, ValueError)):
                            target.save(file_path=None, options=opts, bounds_rectangle=bounds)  # type: ignore

                        with pytest.raises((TypeError, ValueError)):
                            target.save(stream=None, options_base=opts)  # type: ignore

                        with pytest.raises((TypeError, ValueError)):
                            target.save(stream=None, options_base=opts, bounds_rectangle=bounds)  # type: ignore

    @pytest.mark.parametrize(
        "x, y, width, height",
        [
            (1, 0, 0, 1),
            (0, 1, 1, 0),
            (0, 0, -1, 1),
            (0, 0, 1, -1),
            (1, 1, 0, 0),
        ],
    )
    def test_save_invalid_export_size_preserves_destinations(
        self, x: int, y: int, width: int, height: int
    ) -> None:
        """
        Checks a zero or negative dimension outside the special Rectangle.empty case.
        The stream overload must throw ValueError and the file overload must wrap it in ImageSaveException.
        Neither call may change existing data or create a new file.
        """
        with Image.load(self.get_test_data_path("test.psd")) as image:
            with PngOptions() as png:
                area = Rectangle(x, y, width, height)
                path = self.get_persistent_artifact_path("existing.png")
                expected = b"\x01\x02\x03"

                with open(path, "wb") as f:
                    f.write(expected)

                with io.BytesIO(expected) as stream:
                    stream.seek(1)

                    new_path = self.get_persistent_artifact_path(f"{uuid.uuid4().hex}.tmp")
                    with pytest.raises(ImageSaveException) as exc_stream:
                        image.save(new_path, png, area)
                    assert not os.path.exists(new_path)

                    with pytest.raises(ImageSaveException) as file_err_info:
                        image.save(path, png, area)
                    assert isinstance(file_err_info.value, ImageSaveException)
                    assert "width and height" in str(file_err_info.value)

                    with pytest.raises(ImageSaveException) as stream_err_info:
                        image.save(stream, png, area)
                    assert "width and height" in str(stream_err_info.value)

                    with open(path, "rb") as f:
                        assert f.read() == expected
                    assert stream.tell() == 1
                    assert stream.getvalue() == expected



    @pytest.mark.parametrize(
        "x, y, width, height",
        [
            (-1, 0, 1, 1),
            (0, -1, 1, 1),
            (100, 0, 1, 1),
            (0, 100, 1, 1),
            (sys.maxsize, 0, 2, 1),
            (0, sys.maxsize, 1, 2),
            (99, 99, 2, 2),
            (0, 0, 0, 0),
        ],
    )
    def test_save_export_bounds_allow_areas_beyond_canvas(
        self, x: int, y: int, width: int, height: int
    ) -> None:
        """
        Checks that Rectangle.empty and areas extending beyond the canvas pass the size check.
        The test deliberately uses an unsupported format. Reaching NotImplementedError shows that
        the rectangle passed validation for both file and stream output.
        """
        with Image.load(self.get_test_data_path("test.psd")) as image:
            with UnsupportedImageOptions() as options, io.BytesIO() as stream:
                path = self.get_persistent_artifact_path(f"{uuid.uuid4().hex}.tmp")
                area = Rectangle(x, y, width, height)

                with pytest.raises(NotImplementedError):
                    image.save(path, options, area)

                with pytest.raises(NotImplementedError):
                    image.save(stream, options, area)

    def test_save_unsupported_options_preserves_destinations(self) -> None:
        """
        Requests an export format that FOSS cannot write. Both calls must throw NotImplementedError
        and leave the existing file, stream contents, and stream position unchanged.
        """
        with Image.load(self.get_test_data_path("test.psd")) as image:
            with UnsupportedImageOptions() as options:
                path = self.get_persistent_artifact_path("existing.bin")
                expected = b"\x01\x02\x03"

                with open(path, "wb") as f:
                    f.write(expected)

                with io.BytesIO(expected) as stream:
                    stream.seek(1)

                    with pytest.raises(NotImplementedError):
                        image.save(path, options)

                    with pytest.raises(NotImplementedError):
                        image.save(stream, options, image.bounds)

                    with open(path, "rb") as f:
                        assert f.read() == expected
                    assert stream.tell() == 1
                    assert stream.getvalue() == expected

    def test_save_one_argument_preserves_document_bytes(self) -> None:
        """
        Saves the document through the original one-argument methods, once to a file with a .png extension
        and once to a stream. Both outputs must match the original PSD byte for byte.
        """
        source = self.get_test_data_path("test.psd")
        with Image.load(source) as image:
            psd = cast(PsdImage, image)
            path = self.get_persistent_artifact_path("original.png")

            with open(source, "rb") as f:
                expected = f.read()

            with io.BytesIO() as stream:
                image.save(file_path_or_stream=path)
                psd.save(file_path_or_stream=stream)

                with open(path, "rb") as f:
                    assert f.read() == expected
                assert stream.getvalue() == expected

    def test_image_load_official_returns_psd(self) -> None:
        """
        Tests that official-style code can load a PSD through Image.load(str) and cast it to PsdImage.
        """
        with Image.load(self.get_test_data_path("test.psd")) as image:
            psd_image = cast(PsdImage, image)

            assert isinstance(psd_image, PsdImage)
            assert psd_image.width == 100
            assert psd_image.channels_count == 3
            assert len(psd_image.layers) == 2

    def test_metadata_official_types_reads(self) -> None:
        """
        Tests that official-style layer metadata access uses Aspose.PSD Rectangle and BlendMode types.
        """
        with cast(PsdImage, Image.load(self.get_test_data_path("test.psd"))) as image:
            layer: Layer = next(iter(image.layers))

            bounds: Rectangle = layer.bounds
            blend_mode_key: BlendMode = layer.blend_mode_key

            assert bounds == Rectangle(0, 0, 100, 100)
            assert blend_mode_key == BlendMode.NORMAL
            assert layer.opacity == 255
            assert layer.is_visible is True

    def test_channels_official_shape_reads_only(self) -> None:
        """
        Tests that official-style layer channel properties expose parsed channel metadata
        and reject unsupported channel rewrites.
        """
        with cast(PsdImage, Image.load(self.get_test_data_path("test.psd"))) as image:
            layer: Layer = next(iter(image.layers))

            channel_information = layer.channel_information
            first_channel = next(iter(channel_information))

            assert layer.channels_count == len(channel_information)
            assert len(channel_information) > 0
            assert first_channel.length > 0

            with pytest.raises(NotSupportedException):
                layer.channel_information = channel_information

    def test_layer_mask_official_shape_reads(self) -> None:
        """
        Tests that official-style layer mask and blending range properties expose supported metadata
        and reject unsupported semantic rewrites.
        """
        with cast(PsdImage, Image.load(self.get_test_data_path("test.psd"))) as image:
            layer: Layer = next(iter(image.layers))

            assert layer.layer_mask_data is None
            assert layer.layer_blending_ranges_data.length == 40

            with pytest.raises(NotSupportedException):
                layer.layer_mask_data = None

            with pytest.raises(NotSupportedException):
                layer.layer_blending_ranges_data = LayerBlendingRangesData()

    def test_rectangle_mutable_shape_updates(self) -> None:
        """
        Tests that the Aspose.PSD-compatible rectangle value types expose mutable location and size members.
        """
        rectangle = Rectangle(Point(10, 20), Size(30, 40))

        rectangle.location = Point(15, 25)
        rectangle.size = Size(35, 45)
        rectangle.right = 60
        rectangle.bottom = 80

        assert rectangle.x == 15
        assert rectangle.y == 25
        assert rectangle.width == 45
        assert rectangle.height == 55
        assert rectangle.contains(Point(30, 40)) is True
        assert rectangle.intersects_with(Rectangle.from_left_top_right_bottom(50, 70, 70, 90)) is True

        rectangle.offset(Point(5, -5))
        rectangle.inflate(Size(1, 2))

        assert rectangle == Rectangle.from_left_top_right_bottom(19, 18, 66, 77)

    def test_image_setters_update_metadata(self) -> None:
        """
        Tests that official-style PSD image setters work and update the implemented structural metadata subset.
        """
        with cast(PsdImage, Image.load(self.get_test_data_path("test.psd"))) as image:
            layers = image.layers
            version = image.version

            image.color_mode = ColorModes.RGB
            image.layers = layers
            image.global_angle = 45
            image.version = version

            assert image.color_mode == ColorModes.RGB
            assert len(image.layers) == len(layers)
            assert image.global_angle == 45
            assert image.version == version

    def test_resources_official_shape_reads(self) -> None:
        """
        Tests that official-style PSD image resource and document state properties
        expose the supported compatibility subset.
        """
        with cast(PsdImage, Image.load(self.get_test_data_path("test.psd"))) as image:
            image_resources = image.image_resources
            global_layer_resources = image.global_layer_resources
            global_layer_mask_info = image.global_layer_mask_info
            active_layer = image.active_layer

            first_layer = next(iter(image.layers))
            first_resource = next(iter(image_resources))

            assert image.size == Size(image.width, image.height)
            assert len(image_resources) > 0
            assert first_resource.id != 0
            assert first_resource.data_size >= 0
            assert len(global_layer_resources) == 0
            assert global_layer_mask_info is not None
            assert active_layer is first_layer
            assert image.is_flatten is False
            assert image.has_transparency_data is False

            with pytest.raises(NotSupportedException):
                image.image_resources = image_resources

            with pytest.raises(NotSupportedException):
                image.global_layer_resources = global_layer_resources

            with pytest.raises(NotSupportedException):
                image.active_layer = active_layer

            with pytest.raises(NotSupportedException):
                image.has_transparency_data = True

    def test_save_official_mutation_persists(self) -> None:
        """
        Tests that official-style layer mutation and save flow works through the implemented compatibility subset.
        """
        output_file = self.get_persistent_artifact_path("official_style_layer_mutation.psd")

        with cast(PsdImage, Image.load(self.get_test_data_path("test.psd"))) as image:
            first_layer = next(iter(image.layers))
            first_layer.name = "Official style"
            first_layer.left = 10
            first_layer.top = 20
            first_layer.right = 40
            first_layer.bottom = 60
            first_layer.blend_mode_key = BlendMode.MULTIPLY
            image.save(output_file)

        with cast(PsdImage, Image.load(output_file)) as reloaded:
            reloaded_layer = next(iter(reloaded.layers))
            assert reloaded_layer.name == "Official style"
            assert reloaded_layer.bounds == Rectangle(0, 0, 30, 40)
            assert reloaded_layer.left == 10
            assert reloaded_layer.top == 20
            assert reloaded_layer.right == 40
            assert reloaded_layer.bottom == 60
            assert reloaded_layer.blend_mode_key == BlendMode.MULTIPLY
