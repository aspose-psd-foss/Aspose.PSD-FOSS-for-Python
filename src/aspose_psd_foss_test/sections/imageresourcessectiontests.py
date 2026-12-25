import io
from pathlib import Path

import pytest

from aspose_psd_foss import BigEndianBitConverter
from aspose_psd_foss_test.helpers.psdtestfixturebase import PsdTestFixtureBase
from aspose_psd_foss.resources.imageresourceids import ImageResourceIds
from aspose_psd_foss.resources.unknownresource import UnknownResource
from aspose_psd_foss.bigendianreader import BigEndianReader
from aspose_psd_foss.psdimage import PsdImage
from aspose_psd_foss.coreexceptions.psdloadexception import PsdLoadException
from aspose_psd_foss.resources.psdresourcekind import PsdResourceKind
from aspose_psd_foss.sections.imageresourcessection import ImageResourcesSection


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
        while reader.position < len(resources_payload):
            resource = UnknownResource.load(reader, len(resources_payload))
            assert resource is not None
            resources.append(resource)

        assert len(resources) == 3
        assert resources[0].resource_id == ImageResourceIds.GLOBAL_ANGLE
        assert resources[0].data == bytes([0x00, 0x00, 0x00, 0x2D])
        assert resources[0].name == "glba"
        assert resources[1].resource_id == ImageResourceIds.ICC_PROFILE
        assert resources[1].data == bytes([0x49, 0x43, 0x43, 0x50])
        assert resources[1].name == "icc"
        assert resources[2].resource_id == ImageResourceIds.ICC_UNTAGGED_PROFILE
        assert resources[2].data == bytes([0x01])
        assert resources[2].name == ""

    def test_save_resources_preserves_raw(self):
        test_file = Path(self.get_test_data_path("test.psd"))
        original_bytes = test_file.read_bytes()
        output_file = Path(self.get_persistent_artifact_path("resources_roundtrip_test.psd"))

        image = PsdImage.load(test_file)
        image.save(output_file)
        self.log_artifact_directory(str(output_file.absolute()))

        saved_bytes = output_file.read_bytes()
        original_section = self.extract_image_resources_section(original_bytes)
        saved_section = self.extract_image_resources_section(saved_bytes)

        assert saved_section == original_section

        reloaded = PsdImage.load(output_file)
        assert reloaded.has_image_resources is True
        assert reloaded.resource_count == 26

    def test_load_resourcesfixture_reads(self):
        image = PsdImage.load(self.get_test_data_path("resources.psd"))

        assert image.resource_count == 28
        assert image.resources[0].kind == PsdResourceKind.UNKNOWN
        assert image.has_image_resources is True
        assert len(image.layers) == 3

    def test_save_resourcesfixture_raw(self):
        test_file = Path(self.get_test_data_path("resources.psd"))
        original_bytes = test_file.read_bytes()
        output_file = Path(self.get_persistent_artifact_path("resources_fixture_roundtrip_test.psd"))

        image = PsdImage.load(test_file)
        image.save(output_file)
        self.log_artifact_directory(str(output_file.absolute()))

        saved_bytes = output_file.read_bytes()
        assert self.extract_image_resources_section(saved_bytes) == self.extract_image_resources_section(original_bytes)

    @pytest.mark.parametrize("available_bytes,reason", [
        (1, "signature"),
        (2, "signature"),
        (3, "signature"),
        (4, "header"),
        (5, "header"),
    ])
    def test_load_resources_truncatedheader_throws(self, available_bytes, reason):
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        block = bytearray(block)
        block = block[:available_bytes]
        self.AssertMalformedBlock(block, len(block), 0, reason)

    def test_load_resources_invalidsignature_throws(self):
        block = bytearray(self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1]))))
        block[0] = 0
        self.AssertMalformedBlock(block, len(block), 0, "signature")

    def test_load_resources_missingnamelength_throws(self):
        block = bytearray(self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1]))))
        block = block[:6]
        self.AssertMalformedBlock(block, len(block), 0, "name length")

    def test_load_resources_namecrossessection_throws(self):
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        self.AssertMalformedBlock(block, 9, 0, "name")

    def test_load_resources_missingnamepadding_throws(self):
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        self.AssertMalformedBlock(block, 11, 0, "name padding")

    @pytest.mark.parametrize("length_bytes", [1, 2, 3])
    def test_load_resources_truncatedlength_throws(self, length_bytes):
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        self.AssertMalformedBlock(block, 12 + length_bytes, 0, "payload length")

    def test_load_resources_negativelength_throws(self):
        block = bytearray(self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1]))))
        self.write_uint32_big_endian(block, 12, 0xFFFFFFFF)
        self.AssertMalformedBlock(block, len(block), 0, "negative payload length")

    def test_load_resources_payloadcrossessection_throws(self):
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        self.AssertMalformedBlock(block, 12, 0, "payload length")
        self.AssertMalformedBlock(block, 16, 0, "payload")

    def test_load_resources_physicallytruncatedpayload_throws(self):
        block = bytearray(self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1, 2, 3, 4]))))
        block = block[:18]
        self.AssertMalformedBlock(block, 20, 0, "payload")

    def test_load_resources_missingpayloadpadding_throws(self):
        block = bytearray(self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "x", bytes([1]))))
        block = block[:-1]
        self.AssertMalformedBlock(block, len(block), 0, "payload padding")

    def test_load_resources_secondblockoffset_throws(self):
        first = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, "glba", bytes([1])))
        second = bytearray(self.build_resources_payload((ImageResourceIds.ICC_PROFILE, "icc", bytes([2]))))
        second[0] = 0
        section = bytearray(4 + len(first) + len(second))
        self.write_uint32_big_endian(section, 0, len(first) + len(second))
        section[4:4 + len(first)] = first
        section[4 + len(first):] = second

        stream = io.BytesIO(section)
        reader = BigEndianReader(stream, leave_open=True)
        with pytest.raises(PsdLoadException) as exc_info:
            ImageResourcesSection.load(reader)
        message = str(exc_info.value)
        assert f"offset {len(first)}" in message
        assert "signature" in message

    def test_load_resources_maximumlengthname_readsblock(self):
        name = "n" * 255
        block = self.build_resources_payload((ImageResourceIds.GLOBAL_ANGLE, name, bytes([1])))
        stream = io.BytesIO(block)
        reader = BigEndianReader(stream, leave_open=True)

        resource = UnknownResource.load(reader, len(block))

        assert resource.name == name
        assert resource.data == bytes([1])
        assert reader.position == len(block)

    @pytest.mark.parametrize("file_name", ["test.psd", "basic.psb"])
    def test_load_malformedresourceindocument_throws(self, file_name):
        document = bytearray((Path(self.get_test_data_path(file_name)).read_bytes()))
        color_mode_length = BigEndianBitConverter.to_int32(document, 26)
        section_length_offset = 30 + color_mode_length
        section_length = BigEndianBitConverter.to_int32(document, section_length_offset)
        block_offset = section_length_offset + 4
        assert section_length >= 4
        assert document[block_offset] == ord("8")
        assert document[block_offset + 1] == ord("B")
        document[block_offset] = 0

        stream = io.BytesIO(document)
        with pytest.raises(PsdLoadException) as exc_info:
            PsdImage.load(stream)
        message = str(exc_info.value)
        assert "offset 0" in message
        assert "signature" in message

    @pytest.mark.parametrize("file_name", ["resources.psd", "basic.psb"])
    def test_save_resources_byteexact(self, file_name):
        self.assert_byte_exact_round_trip(file_name)

    @classmethod
    def AssertMalformedBlock(cls, bytes_block, section_end, block_offset, reason):
        stream = io.BytesIO(bytes_block)
        reader = BigEndianReader(stream, leave_open=True)
        stream.seek(block_offset, io.SEEK_SET)
        with pytest.raises(PsdLoadException) as exc_info:
            UnknownResource.load(reader, section_end)
        message = str(exc_info.value)
        assert f"offset {block_offset}" in message
        assert reason in message
