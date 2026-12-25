import os
import pathlib

import pytest
from aspose_psd_foss_test.helpers.psdtestfixturebase import PsdTestFixtureBase
from aspose_psd_foss.psdimage import PsdImage



class TestPsdImageSaveTests(PsdTestFixtureBase):
    def test_save_round_trip_loads_again(self):
        test_file = self.get_test_data_path("test.psd")
        output_file = self.get_persistent_artifact_path("roundtrip_test.psd")

        image1 = PsdImage.load(test_file)
        original_length = len(image1.layers)
        original_layer_name = (
            image1.layers[0].name if original_length > 0 else ""
        )

        image1.save(output_file)
        self.log_artifact_directory(output_file)

        image2 = PsdImage.load(output_file)

        assert image2.width == image1.width
        assert image2.height == image1.height
        assert image2.channels == image1.channels
        assert image2.bits_per_channel == image1.bits_per_channel
        assert len(image2.layers) == original_length
        if len(image2.layers) > 0:
            assert image2.layers[0].name == original_layer_name

    def test_save_round_trip_is_byte_exact(self):
        test_file = self.get_test_data_path("test.psd")
        output_file = self.get_persistent_artifact_path(
            "roundtrip_byteexact_test.psd"
        )

        original_bytes = pathlib.Path(test_file).read_bytes()

        image = PsdImage.load(test_file)
        image.save(output_file)
        self.log_artifact_directory(output_file)

        saved_bytes = pathlib.Path(output_file).read_bytes()

        assert len(saved_bytes) == len(original_bytes), (
            "Round-trip output file length must match original file length."
        )

        for i, (orig, saved) in enumerate(zip(original_bytes, saved_bytes)):
            assert saved == orig, (
                f"Byte mismatch at position {i}: expected {orig:02X}, "
                f"got {saved:02X}"
            )

    def test_save_changes_layer_name(self):
        test_file =self.get_test_data_path("test.psd")

        output_file = self.get_persistent_artifact_path("layer_name_test.psd")

        image = PsdImage.load(test_file)

        assert len(image.layers) > 0

        original_name = image.layers[0].name
        image.layers[0].name = "Test Layer Name"

        image.save(output_file)
        self.log_artifact_directory(output_file)

        reloaded = PsdImage.load(output_file)

        assert reloaded.layers[0].name == "Test Layer Name"

    def test_save_changes_layer_visibility(self):
        test_file = self.get_test_data_path("test.psd")
        output_file = self.get_persistent_artifact_path("layer_visible_test.psd")

        image = PsdImage.load(test_file)

        assert len(image.layers) > 0

        original_visible = image.layers[0].is_visible
        image.layers[0].is_visible = not original_visible

        image.save(output_file)
        self.log_artifact_directory(output_file)

        reloaded = PsdImage.load(output_file)

        assert reloaded.layers[0].is_visible == (not original_visible)

    def test_save_changes_layer_opacity(self):
        test_file = self.get_test_data_path("test.psd")
        output_file = self.get_persistent_artifact_path("layer_opacity_test.psd")

        image = PsdImage.load(test_file)

        assert len(image.layers) > 0

        original_opacity = image.layers[0].opacity
        new_opacity = max(0, original_opacity - 50)
        image.layers[0].opacity = new_opacity

        image.save(output_file)
        self.log_artifact_directory(output_file)

        reloaded = PsdImage.load(output_file)

        assert reloaded.layers[0].opacity == new_opacity

    def test_save_mutation_preserves_flags(self):
        test_file =self.get_test_data_path("test.psd")

        output_file = self.get_persistent_artifact_path(
            "preserve_flags_and_blend.psd"
        )

        image = PsdImage.load(test_file)
        image.layers[0].name = "Renamed"
        image.save(output_file)
        self.log_artifact_directory(output_file)

        reloaded = PsdImage.load(output_file)
        assert reloaded.layers[0].raw_blend_mode_key == "norm"
        assert reloaded.layers[0].is_visible is True
