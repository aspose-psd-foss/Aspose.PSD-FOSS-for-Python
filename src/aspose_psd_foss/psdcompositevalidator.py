from typing import Optional

from aspose_psd_foss import CompressionMethod, PsdImage, ColorModes
from aspose_psd_foss.rawcompositereader import RawCompositeReader
from aspose_psd_foss.rlecompositereader import RleCompositeReader


# Assuming these exist in your Python codebase:
# from .psd_image import PsdImage
# from .enums import ColorModes, CompressionMethod
# from .readers import RawCompositeReader, RleCompositeReader


class PsdCompositeValidator:
    """Checks availability, format and integrity of the saved composite before export."""

    _VERSION_INFO_RESOURCE_ID: int = 1057
    _HAS_REAL_MERGED_DATA_OFFSET: int = 4

    @staticmethod
    def validate(image: PsdImage) -> Optional[RleCompositeReader]:
        """
        Checks that the document contains three saved 8-bit RGB channels.
        For Raw data, checks that all three planes fit. For RLE, checks the row lengths
        and decodes every row, including rows outside the requested area.

        :param image: The document whose saved image will be exported.
        :return: The validated RLE reader for reuse during export, or None for Raw data.
        """
        for resource in image.parsed_resources:
            if resource.resource_id != PsdCompositeValidator._VERSION_INFO_RESOURCE_ID:
                continue

            if len(resource.data) <= PsdCompositeValidator._HAS_REAL_MERGED_DATA_OFFSET:
                raise ValueError(
                    "Version Info (1057) is missing the hasRealMergedData flag."
                )

            if resource.data[PsdCompositeValidator._HAS_REAL_MERGED_DATA_OFFSET] == 0:
                raise RuntimeError(
                    "Version Info (1057) indicates that no merged image is available."
                )

        if not image.has_merged_image_data:
            raise RuntimeError("The Image Data section contains no composite data.")

        if image.header.original_color_mode != ColorModes.RGB:
            raise NotImplementedError(
                f"PNG export requires an RGB composite. Found {image.header.original_color_mode} at load time."
            )

        if image.color_mode != ColorModes.RGB:
            raise NotImplementedError(
                f"PNG export requires RGB color mode. Found {image.color_mode}."
            )

        if image.bits_per_channel != 8:
            raise NotImplementedError(
                f"PNG export requires 8 bits per channel. Found {image.bits_per_channel}."
            )

        if image.channels_count != 3:
            raise NotImplementedError(
                f"PNG export requires three RGB channels. Found {image.channels_count} channels."
            )

        if image.compression == CompressionMethod.RAW:
            RawCompositeReader.validate_layout(image)
            return None

        if image.compression == CompressionMethod.RLE:
            reader = RleCompositeReader(image)
            reader.validate_rows()
            return reader

        raise NotImplementedError(
            f"PNG export requires Raw or RLE compression. Found {image.compression}."
        )
