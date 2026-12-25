from typing import Optional

from aspose_psd_foss.bigendianreader import BigEndianReader, SeekOrigin
from aspose_psd_foss.bigendianwriter import BigEndianWriter
from aspose_psd_foss.compressionmethod import CompressionMethod
from aspose_psd_foss.coreexceptions.psdloadexception import PsdLoadException
from aspose_psd_foss.psdsectionreader import PsdSectionReader
from aspose_psd_foss.sections.imagedatastructure import ImageDataStructure
from aspose_psd_foss.sections.psdimagedatainfo import PsdImageDataInfo


class ImageData:
    """
    Stores the PSD Image Data section as a compression header plus raw payload bytes.
    """

    def __init__(self, compression: CompressionMethod, raw_data: bytearray, *, structure: Optional[ImageDataStructure] = None):
        """
        Initializes a new instance of the ImageData class.

        :param compression: The PSD image compression method.
        :param raw_data: The raw image data payload after the compression field.
        :param structure: The parsed structural view of the payload.
        """
        if structure is None:
            structure = self._parse_structure(compression, raw_data, False, 0, 0)
        self._structure = structure
        self._compression = compression
        self._raw_data = raw_data

    @property
    def structure(self) -> ImageDataStructure:
        """Gets the parsed structural interpretation of the payload."""
        return self._structure

    @property
    def compression(self) -> CompressionMethod:
        """Gets the stored compression method."""
        return self._compression

    @property
    def raw_data(self) -> bytearray:
        """Gets the raw image data payload after the compression field."""
        return self._raw_data

    @staticmethod
    def load(reader: BigEndianReader, is_large_document: bool, height: int, channel_count: int) -> "ImageData":
        """
        Loads the final Image Data section from the reader.

        :param reader: The reader positioned at the compression field.
        :param is_large_document: true for PSB row-length sizing; otherwise, false.
        :param height: The document height used to interpret row-oriented compression payloads.
        :param channel_count: The document channel count used to interpret row-oriented compression payloads.
        :return: The loaded ImageData instance.
        """
        compression = CompressionMethod(reader.read_uint16())

        image_data_start = reader.position
        reader.seek(0, SeekOrigin.END)
        image_data_end = reader.position
        reader.seek(image_data_start, SeekOrigin.BEGIN)

        image_data_length = image_data_end - image_data_start
        raw_data = bytearray(PsdSectionReader.read_bytes(reader, image_data_length, "Image Data section"))
        structure = ImageData._parse_structure(compression, raw_data, is_large_document, height, channel_count)
        return ImageData(compression, raw_data, structure=structure)

    def save(self, writer: BigEndianWriter) -> None:
        """
        Writes the Image Data section to the writer.

        :param writer: The destination writer.
        """
        writer.write_uint16(int(self._compression))
        writer.write(self._raw_data)

    def to_public_info(self) -> PsdImageDataInfo:
        """
        Creates a read-only public summary of the parsed merged image data structure.

        :return: The public image data summary.
        """
        return PsdImageDataInfo(
            self._structure.kind,
            self._structure.row_length_field_size,
            self._structure.row_byte_counts,
            self._structure.compressed_payload_length,
            self._structure.uses_prediction,
        )

    @staticmethod
    def _parse_structure(compression: CompressionMethod, raw_data: bytearray, is_large_document: bool, height: int, channel_count: int) -> ImageDataStructure:
        """
        Builds a structural view over the raw image-data payload without decoding pixels.

        :param compression: The stored compression mode.
        :param raw_data: The raw image-data payload after the compression field.
        :param is_large_document: true for PSB row-length sizing; otherwise, false.
        :param height: The document height.
        :param channel_count: The document channel count.
        :return: The parsed structure descriptor.
        :raises PsdLoadException: Thrown when the payload cannot match the declared compression structure.
        """
        if compression == CompressionMethod.RAW:
            return ImageDataStructure.create_raw(len(raw_data))
        elif compression == CompressionMethod.RLE:
            return ImageData._parse_rle_structure(raw_data, is_large_document, height, channel_count)
        elif compression == CompressionMethod.ZIP_WITHOUT_PREDICTION:
            return ImageDataStructure.create_zip(len(raw_data), uses_prediction=False)
        elif compression == CompressionMethod.ZIP_WITH_PREDICTION:
            return ImageDataStructure.create_zip(len(raw_data), uses_prediction=True)
        else:
            return ImageDataStructure.create_unknown(len(raw_data))

    @staticmethod
    def _parse_rle_structure(raw_data: bytearray, is_large_document: bool, height: int, channel_count: int) -> ImageDataStructure:
        """
        Parses the RLE row-length table so the payload has a validated structural model.

        :param raw_data: The raw image-data payload after the compression field.
        :param is_large_document: true for PSB row-length sizing; otherwise, false.
        :param height: The document height.
        :param channel_count: The document channel count.
        :return: The parsed structure descriptor.
        :raises PsdLoadException: Thrown when the payload is shorter than the declared row-length table.
        """
        if height < 0 or channel_count < 0:
            raise PsdLoadException("PSD image dimensions are invalid for RLE image data.")

        row_count = height * channel_count
        row_length_field_size = 4 if is_large_document else 2
        table_length = row_count * row_length_field_size

        if len(raw_data) < table_length:
            raise PsdLoadException("PSD RLE image data is truncated before the row-length table completes.")

        if row_count == 0:
            return ImageDataStructure.create_rle([], row_length_field_size, 0)

        offset = 0
        row_byte_counts = []
        for _ in range(row_count):
            if is_large_document:
                row_byte_counts.append(ImageData._read_uint32_big_endian(raw_data, offset))
            else:
                row_byte_counts.append(ImageData._read_uint16_big_endian(raw_data, offset))
            offset += row_length_field_size

        return ImageDataStructure.create_rle(row_byte_counts, row_length_field_size, len(raw_data) - table_length)

    @staticmethod
    def _read_uint16_big_endian(buffer: bytearray, offset: int) -> int:
        """
        Reads a big-endian 16-bit unsigned integer from a byte span.

        :param buffer: The payload buffer.
        :param offset: The current read offset.
        :return: The decoded value.
        """
        return ((buffer[offset] << 8) | buffer[offset + 1]) & 0xFFFF

    @staticmethod
    def _read_uint32_big_endian(buffer: bytearray, offset: int) -> int:
        """
        Reads a big-endian 32-bit unsigned integer from a byte span.

        :param buffer: The payload buffer.
        :param offset: The current read offset.
        :return: The decoded value.
        """
        return (
            ((buffer[offset] & 0xFF) << 24)
            | ((buffer[offset + 1] & 0xFF) << 16)
            | ((buffer[offset + 2] & 0xFF) << 8)
            | (buffer[offset + 3] & 0xFF)
        ) & 0xFFFFFFFF
