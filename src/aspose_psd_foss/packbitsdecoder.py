class InvalidDataError(Exception):
    """Raised when a PackBits packet is malformed or exceeds expected bounds."""
    pass


class PackBitsDecoder:
    """Decodes PackBits packets within a single PSD or PSB channel row."""

    @classmethod
    def decode_row(cls, source, destination):
        """
        Consumes the entire compressed row and fills exactly one channel row.

        :param source: Bytes assigned to this row by the RLE length table (bytes, bytearray, or memoryview).
        :param destination: One byte per pixel in the uncompressed row (bytearray or memoryview).
        """
        src = memoryview(source)
        dst = memoryview(destination)

        src_pos = 0
        dst_pos = 0

        while src_pos < len(src):
            control = src[src_pos]
            src_pos += 1

            if control == 128:
                continue  # No‑op, also valid after the last pixel.

            literal = control < 128
            count = control + 1 if literal else 257 - control
            input_len = count if literal else 1

            if src_pos + input_len > len(src):
                raise InvalidDataError("A PackBits packet extends beyond the compressed row.")

            if dst_pos + count > len(dst):
                raise InvalidDataError("A PackBits packet exceeds the image width.")

            if literal:
                dst[dst_pos:dst_pos + count] = src[src_pos:src_pos + count]
            else:
                dst[dst_pos:dst_pos + count] = bytes([src[src_pos]]) * count

            src_pos += input_len
            dst_pos += count

        if dst_pos != len(dst):
            raise InvalidDataError("The decoded PackBits row is shorter than the image width.")
