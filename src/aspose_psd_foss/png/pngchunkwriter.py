import io

def _create_crc_table() -> list[int]:
    table = [0] * 256
    for i in range(256):
        value = i
        for _ in range(8):
            if (value & 1) == 0:
                value >>= 1
            else:
                value = (value >> 1) ^ 0xEDB88320
        table[i] = value & 0xFFFFFFFF
    return table


class PngChunkWriter:
    SIGNATURE = bytes([137, 80, 78, 71, 13, 10, 26, 10])
    CRC_TABLE = _create_crc_table()

    @classmethod
    def write_header(cls, stream: io.BufferedIOBase, width: int, height: int) -> None:
        stream.write(cls.SIGNATURE)
        header = bytearray(13)
        header[0:4] = width.to_bytes(4, byteorder='big')
        header[4:8] = height.to_bytes(4, byteorder='big')
        header[8] = 8  # Bits per channel
        header[9] = 2  # Truecolor without alpha
        cls.write_chunk(stream, 0x49484452, header)  # IHDR

    @classmethod
    def write_data(cls, stream: io.BufferedIOBase, data: bytes) -> None:
        cls.write_chunk(stream, 0x49444154, data)  # IDAT

    @classmethod
    def write_end(cls, stream: io.BufferedIOBase) -> None:
        cls.write_chunk(stream, 0x49454E44, b'')  # IEND

    @classmethod
    def write_chunk(cls, stream: io.BufferedIOBase, type_val: int, data: bytes) -> None:
        length = len(data)
        header = bytearray(8)
        header[0:4] = length.to_bytes(4, byteorder='big')
        header[4:8] = type_val.to_bytes(4, byteorder='big')
        stream.write(header)
        if length:
            stream.write(data)
        crc = cls.update_crc(0xFFFFFFFF, header[4:8])
        crc = cls.update_crc(crc, data)
        crc = (~crc) & 0xFFFFFFFF
        stream.write(crc.to_bytes(4, byteorder='big'))

    @classmethod
    def update_crc(cls, crc: int, data: bytes) -> int:
        for b in data:
            crc = cls.CRC_TABLE[(crc ^ b) & 0xFF] ^ (crc >> 8)
            crc &= 0xFFFFFFFF
        return crc

    @classmethod
    def create_crc_table(cls) -> list[int]:
        return _create_crc_table()

