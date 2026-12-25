import io
import pytest

from aspose_psd_foss_test.helpers.psdtestfixturebase import PsdTestFixtureBase
from aspose_psd_foss.bigendianreader import BigEndianReader


class PascalStringTests(PsdTestFixtureBase):

    def test_read_aligned2_consumes_padding(self):
        stream = io.BytesIO(bytes([0x00, 0x00, 0x7F]))
        reader = BigEndianReader(stream, leave_open=True)

        value = reader.read_pascal_string_aligned_to_2()

        assert value == ""
        assert reader.position == 2
        assert reader.read_byte() == 0x7F

    def test_read_aligned4_consumes_padding(self):
        stream = io.BytesIO(bytes([0x00, 0x00, 0x00, 0x00, 0x7F]))
        reader = BigEndianReader(stream, leave_open=True)

        value = reader.read_pascal_string_aligned_to_4()

        assert value == ""
        assert reader.position == 4
        assert reader.read_byte() == 0x7F
