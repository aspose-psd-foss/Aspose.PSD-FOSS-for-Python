import io
import pathlib
import pytest

from aspose_psd_foss.bigendianreader import BigEndianReader
from aspose_psd_foss.coreexceptions.psdloadexception import PsdLoadException
from aspose_psd_foss.psdimage import PsdImage
from aspose_psd_foss.resources.imageresourceids import ImageResourceIds
from aspose_psd_foss.resources.psdresourcekind import PsdResourceKind
from aspose_psd_foss.resources.unknownresource import UnknownResource
from aspose_psd_foss.sections.imageresourcessection import ImageResourcesSection
from aspose_psd_foss_test.psdtestfixturebase import PsdTestFixtureBase


class TestImageResourcesSection(PsdTestFixtureBase):
    def test_load_resources_reads_blocks(self):
        resources_payload = self.build_resources_payload(
            (ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([0x00, 0x00, 0x00, 0x2D])),
            (ImageResourceIds.ICC_PROFILE, "icc", bytes([0x49, 0x43, 0x43, 0x50])),
            (ImageResourceIds.ICC_UNTAGGED_PROFILE, "", bytes([0x01])),
        )
        stream = io.BytesIO(resources_payload)
        reader = BigEndianReader(stream, leave_open=True)

        resources = []
        stream_length = len(stream.getvalue())
        while reader.position < stream_length:
            resource = UnknownResource.load(reader, stream_length)
            assert resource is not None
            resources.append(resource)

        assert len(resources) == 3
        assert resources[0].resource_id == ImageResourceIds.GLOBAL_ANGLE
        assert resources[0].data == bytes([0x00, 0x00, 0x00, 0x2D])
        assert resources[1].resource_id == ImageResourceIds.ICC_PROFILE
        assert resources[1].data == bytes([0x49, 0x43, 0x43, 0x50])
        assert resources[2].resource_id == ImageResourceIds.ICC_UNTAGGED_PROFILE
        assert resources[2].data == bytes([0x01])

    def test_save_resources_preserves_raw(self):
        test_file = pathlib.Path(self.get_test_data_path("test.psd")) #pathlib.Path(self.test_context.current_dir) / "testdata" / "test.psd"
        original_bytes = test_file.read_bytes()
        output_file = pathlib.Path(
            self.get_persistent_artifact_path("resources_roundtrip_test.psd")
        )

        image = PsdImage.load(str(test_file))
        image.save(str(output_file))
        self.log_artifact_directory(str(output_file))

        saved_bytes = output_file.read_bytes()
        original_section = self.extract_image_resources_section(original_bytes)
        saved_section = self.extract_image_resources_section(saved_bytes)

        assert saved_section == original_section

        reloaded = PsdImage.load(str(output_file))
        assert reloaded.has_image_resources is True
        assert reloaded.resource_count == 26

    def test_load_resourcesfixture_reads(self):
        image = PsdImage.load(self.get_test_data_path("resources.psd"))

        assert image.resource_count == 28
        assert image.resources[0].kind == PsdResourceKind.UNKNOWN
        assert image.has_image_resources is True
        assert len(image.layers) == 3

    def test_save_resourcesfixture_raw(self):
        test_file = pathlib.Path(self.get_test_data_path("resources.psd"))
        original_bytes = test_file.read_bytes()
        output_file = pathlib.Path(
            self.get_persistent_artifact_path(
                "resources_fixture_roundtrip_test.psd"
            )
        )

        image = PsdImage.load(str(test_file))
        image.save(str(output_file))
        self.log_artifact_directory(str(output_file))

        saved_bytes = output_file.read_bytes()
        assert (
            self.extract_image_resources_section(saved_bytes)
            == self.extract_image_resources_section(original_bytes)
        )

    def test_load_resources_truncated_header_throws(self):
        """Rejects a truncated resource signature or resource ID at the block offset."""
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        for available_bytes, reason in [(1, "signature"), (2, "signature"), (3, "signature"), (4, "header"), (5, "header")]:
            test_block = bytearray(block)
            test_block = test_block[:available_bytes]
            with pytest.raises(PsdLoadException) as exc_info:
                stream = io.BytesIO(test_block)
                reader = BigEndianReader(stream, leave_open=True)
                UnknownResource.load(reader, available_bytes)
            assert reason in str(exc_info.value)

    def test_load_resources_invalid_signature_throws(self):
        """Rejects a complete but invalid signature without another damaged field."""
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        block = bytearray(block)
        block[0] = 0  # Invalid signature
        with pytest.raises(PsdLoadException) as exc_info:
            stream = io.BytesIO(block)
            reader = BigEndianReader(stream, leave_open=True)
            UnknownResource.load(reader, len(block))
        assert "signature" in str(exc_info.value)

    def test_load_resources_missing_name_length_throws(self):
        """Rejects a missing Pascal name length byte after a complete resource ID."""
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        block = block[:6]  # Truncate to 6 bytes (before name length)
        with pytest.raises(PsdLoadException) as exc_info:
            stream = io.BytesIO(block)
            reader = BigEndianReader(stream, leave_open=True)
            UnknownResource.load(reader, 6)
        assert "name length" in str(exc_info.value)

    def test_load_resources_name_crosses_section_throws(self):
        """Rejects a Pascal name that crosses the logical section boundary."""
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        with pytest.raises(PsdLoadException) as exc_info:
            stream = io.BytesIO(block)
            reader = BigEndianReader(stream, leave_open=True)
            UnknownResource.load(reader, 9)  # Truncate section at 9 bytes
        assert "name" in str(exc_info.value)

    def test_load_resources_missing_name_padding_throws(self):
        """Rejects missing 2-byte alignment after an even-length Pascal name."""
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        with pytest.raises(PsdLoadException) as exc_info:
            stream = io.BytesIO(block)
            reader = BigEndianReader(stream, leave_open=True)
            UnknownResource.load(reader, 11)  # Truncate section at 11 bytes (missing padding)
        assert "name padding" in str(exc_info.value)

    def test_load_resources_truncated_length_throws(self):
        """Rejects a payload length field that crosses the section boundary."""
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        for length_bytes in [1, 2, 3]:
            with pytest.raises(PsdLoadException) as exc_info:
                stream = io.BytesIO(block)
                reader = BigEndianReader(stream, leave_open=True)
                UnknownResource.load(reader, 12 + length_bytes)
            assert "payload length" in str(exc_info.value)

    def test_load_resources_negative_length_throws(self):
        """Rejects a negative signed big-endian payload length."""
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        # Write 0xFFFFFFFF (which is -1 as signed int32) at offset 12
        block = bytearray(block)
        self.write_uint32_big_endian(block, 12, 0xFFFFFFFF)
        with pytest.raises(PsdLoadException) as exc_info:
            stream = io.BytesIO(block)
            reader = BigEndianReader(stream, leave_open=True)
            UnknownResource.load(reader, len(block))
        assert "negative" in str(exc_info.value)

    def test_load_resources_payload_crosses_section_throws(self):
        """Rejects a declared payload length beyond the logical section boundary."""
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        # First test: section ends before payload
        with pytest.raises(PsdLoadException) as exc_info:
            stream = io.BytesIO(block)
            reader = BigEndianReader(stream, leave_open=True)
            UnknownResource.load(reader, 12)  # Section ends before payload length
        assert "payload length" in str(exc_info.value)
        # Second test: section ends before full payload
        with pytest.raises(PsdLoadException) as exc_info:
            stream = io.BytesIO(block)
            reader = BigEndianReader(stream, leave_open=True)
            UnknownResource.load(reader, 16)  # Section ends before payload
        assert "payload" in str(exc_info.value)

    def test_load_resources_physically_truncated_payload_throws(self):
        """Rejects a physically truncated payload even when the declared section end is larger."""
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1, 2, 3, 4])))
        block = block[:18]  # Truncate physically to 18 bytes
        with pytest.raises(PsdLoadException) as exc_info:
            stream = io.BytesIO(block)
            reader = BigEndianReader(stream, leave_open=True)
            UnknownResource.load(reader, 20)  # Section claims 20 bytes
        assert "payload" in str(exc_info.value)

    def test_load_resources_missing_payload_padding_throws(self):
        """Rejects a missing alignment byte after a one-byte payload."""
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "x", bytes([1])))
        block = block[:-1]  # Remove the padding byte
        with pytest.raises(PsdLoadException) as exc_info:
            stream = io.BytesIO(block)
            reader = BigEndianReader(stream, leave_open=True)
            UnknownResource.load(reader, len(block))
        assert "payload padding" in str(exc_info.value)

    def test_load_resources_second_block_offset_throws(self):
        """Reports the start of the second block after a valid first block."""
        first = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        second = self.build_resources_payload((ImageResourceIds.ICC_PROFILE, "icc", bytes([2])))
        # Corrupt the second block's signature
        second = bytearray(second)
        second[0] = 0  # Invalid signature

        # Build a section with both blocks
        first_len = len(first)
        section = bytearray(4 + first_len + len(second))
        self.write_uint32_big_endian(section, 0, first_len + len(second))
        section[4:4 + first_len] = first
        section[4 + first_len:] = second

        with pytest.raises(PsdLoadException) as exc_info:
            stream = io.BytesIO(section)
            reader = BigEndianReader(stream, leave_open=True)
            ImageResourcesSection.load(reader)
        assert f"offset {first_len}" in str(exc_info.value)
        assert "signature" in str(exc_info.value)

    def test_load_resources_maximum_length_name_reads_block(self):
        """Accepts the maximum-length Pascal resource name without crossing the section boundary."""
        name = "n" * 255  # Maximum Pascal string length
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, name, bytes([1])))
        stream = io.BytesIO(block)
        reader = BigEndianReader(stream, leave_open=True)

        resource = UnknownResource.load(reader, len(block))

        assert resource.name == name
        assert resource.data == bytes([1])
        assert reader.position == len(block)

    def test_load_malformed_resource_in_document_throws(self):
        """Rejects a malformed resource block through the public PSD and PSB load paths."""
        for file_name in ["test.psd", "basic.psb"]:
            test_file = pathlib.Path(self.get_test_data_path(file_name))
            document = bytearray(test_file.read_bytes())
            
            # Find the resources section
            header_length = 26
            color_mode_length = self.to_int32(document, header_length)
            resources_length_offset = header_length + 4 + color_mode_length
            resources_payload_length = self.to_int32(document, resources_length_offset)
            
            # Corrupt the first resource signature
            block_offset = resources_length_offset + 4
            assert document[block_offset] == ord('8')
            assert document[block_offset + 1] == ord('B')
            document[block_offset] = 0  # Corrupt signature

            # Write to a temp file and load from there
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.psd', delete=False) as tmp:
                tmp.write(bytes(document))
                tmp_path = tmp.name

            try:
                with pytest.raises(PsdLoadException) as exc_info:
                    PsdImage.load(tmp_path)
                assert "offset 0" in str(exc_info.value)
                assert "signature" in str(exc_info.value)
            finally:
                pathlib.Path(tmp_path).unlink()

    def test_save_resources_byte_exact(self):
        """Preserves the full PSD and PSB bytes when saving without mutation."""
        for file_name in ["resources.psd", "basic.psb"]:
            self.assert_byte_exact_round_trip(file_name)

    def to_int32(self, data: bytes, offset: int) -> int:
        """Converts 4 bytes at offset to int32 (big-endian)."""
        return (data[offset] << 24) | (data[offset + 1] << 16) | (data[offset + 2] << 8) | data[offset + 3]
