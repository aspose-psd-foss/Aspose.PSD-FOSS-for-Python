# Represents a parsed PSD image resource block without any ID‑specific semantics.
from aspose_psd_foss.bigendianreader import BigEndianReader
from aspose_psd_foss.coreexceptions.psdloadexception import PsdLoadException


class UnknownResource:
    """
    Represents a parsed PSD image resource block without any ID‑specific semantics.

    Args:
        resource_id: The PSD resource identifier.
        name: The decoded Pascal resource name.
        data: The raw resource payload.
    """

    def __init__(self, resource_id: int, name: str, data: bytes):
        self._resource_id = resource_id
        self._name = name
        self._data = data

    @property
    def resource_id(self) -> int:
        """Gets the PSD resource identifier."""
        return self._resource_id

    @property
    def name(self) -> str:
        """Gets the decoded Pascal resource name."""
        return self._name

    @property
    def data(self) -> bytes:
        """Gets the raw resource payload bytes."""
        return self._data

    @property
    def ResourceId(self) -> int:
        """Gets the PSD resource identifier (C#-style alias)."""
        return self._resource_id

    @property
    def Name(self) -> str:
        """Gets the decoded Pascal resource name (C#-style alias)."""
        return self._name

    @property
    def Data(self) -> bytes:
        """Gets the raw resource payload bytes (C#-style alias)."""
        return self._data

    @classmethod
    def load(cls, reader: BigEndianReader, section_end: int) -> "UnknownResource":
        """
        Loads one resource block from the reader, validating its envelope within the section.

        Args:
            reader: The reader positioned at the start of a resource block.
            section_end: The byte position of the end of the resources section.

        Returns:
            An UnknownResource instance.

        Raises:
            PsdLoadException: Thrown when the resource block is malformed.
        """
        start_pos = reader.position
        field = "signature"

        try:
            # Read and validate signature (4 bytes)
            field = "signature"
            if start_pos + 4 > section_end:
                raise PsdLoadException(
                    f"Malformed image resource block at offset {start_pos}: "
                    f"truncated {field}."
                )
            signature = reader.read_uint32()
            if signature != 0x3842494D:  # "8BIM"
                raise PsdLoadException(
                    f"Malformed image resource block at offset {start_pos}: "
                    f"invalid signature 0x{signature:08X}."
                )

            # Read resource ID (2 bytes)
            field = "header resource ID"
            if start_pos + 6 > section_end:
                raise PsdLoadException(
                    f"Malformed image resource block at offset {start_pos}: "
                    f"truncated {field}."
                )
            resource_id = reader.read_int16()

            # Read name length byte
            field = "name length"
            if start_pos + 7 > section_end:
                raise PsdLoadException(
                    f"Malformed image resource block at offset {start_pos}: "
                    f"truncated {field}."
                )
            name_length = reader.read_byte()

            # Validate and read name
            field = "name"
            if start_pos + 7 + name_length > section_end:
                raise PsdLoadException(
                    f"Malformed image resource block at offset {start_pos}: "
                    f"truncated {field} (length={name_length})."
                )
            name_bytes = reader.read_bytes(name_length)
            name = name_bytes.decode("ascii")

            # Read name padding
            field = "name padding"
            name_padding = (2 - ((name_length + 1) % 2)) % 2
            if name_padding > 0:
                if start_pos + 8 + name_length > section_end:
                    raise PsdLoadException(
                        f"Malformed image resource block at offset {start_pos}: "
                        f"truncated {field}."
                    )
                reader.read_bytes(name_padding)

            # Read data length (4 bytes)
            field = "payload length"
            if start_pos + 8 + name_length + name_padding + 4 > section_end:
                raise PsdLoadException(
                    f"Malformed image resource block at offset {start_pos}: "
                    f"truncated {field}."
                )
            data_length = reader.read_int32()

            # Validate data length is non-negative
            if data_length < 0:
                raise PsdLoadException(
                    f"Malformed image resource block at offset {start_pos}: "
                    f"negative payload length {data_length}."
                )

            # Validate and read payload
            field = "payload"
            payload_start = start_pos + 7 + name_length + name_padding + 4
            if payload_start + data_length > section_end:
                raise PsdLoadException(
                    f"Malformed image resource block at offset {start_pos}: "
                    f"truncated {field} (length={data_length})."
                )
            data = reader.read_bytes(data_length)

            # Read payload padding if needed
            field = "payload padding"
            if data_length % 2 != 0:
                if payload_start + data_length + 1 > section_end:
                    raise PsdLoadException(
                        f"Malformed image resource block at offset {start_pos}: "
                        f"truncated {field}."
                    )
                reader.read_bytes(1)

            return cls(resource_id, name, data)

        except PsdLoadException:
            raise
        except EOFError as ex:
            raise PsdLoadException(
                f"Malformed image resource block at offset {start_pos}: "
                f"truncated {field}."
            ) from ex

    @classmethod
    def Load(cls, reader: BigEndianReader, section_end: int) -> "UnknownResource":
        """C#-style alias for load()."""
        return cls.load(reader, section_end)

    def to_public_info(self):
        """
        Creates a public read‑only summary for this resource block.

        Returns:
            The public PsdResourceInfo summary with PsdResourceKind.Unknown.
        """
        from aspose_psd_foss.resources.psdresourceinfo import PsdResourceInfo
        from aspose_psd_foss.resources.psdresourcekind import PsdResourceKind
        return PsdResourceInfo(
            self.resource_id,
            self.name,
            PsdResourceKind.UNKNOWN,
            len(self.data),
            None,
            None,
        )
