import io
import struct
import zlib
from typing import BinaryIO


class ZlibWriter:
    _MODULUS = 65521
    _ZEROS = bytes(8192)

    def __init__(self, output: BinaryIO):
        """
        Starts a zlib stream using Deflate and a 32 KiB window without a preset dictionary.
        The destination remains open after the trailer is written.
        """
        self._output = output
        # Write zlib header (0x78, 0x9C)
        self._output.write(b'\x78\x9C')
        # Raw deflate (no zlib header/footer) compressor
        self._deflate = zlib.compressobj(level=zlib.Z_BEST_COMPRESSION, wbits=-15)
        self._sum = 1  # Adler‑32 first sum
        self._running_sum = 0  # Adler‑32 second sum
        self._disposed = False

    def write(self, data: bytes):
        """
        Compresses the input and includes each uncompressed byte in the Adler‑32 checksum.
        """
        if self._disposed:
            raise RuntimeError("Cannot write to a disposed ZlibWriter.")
        # Compress and forward to the underlying stream
        compressed = self._deflate.compress(data)
        if compressed:
            self._output.write(compressed)

        # Update Adler‑32 sums in blocks of up to 5552 bytes
        view = memoryview(data)
        offset = 0
        length = len(data)
        while offset < length:
            block_len = min(5552, length - offset)
            block = view[offset:offset + block_len]
            for b in block:
                self._sum = (self._sum + b) % self._MODULUS
                self._running_sum = (self._running_sum + self._sum) % self._MODULUS
            offset += block_len

    def write_zeros(self, count: int):
        """
        Compresses zero bytes for the filter and black pixels in fixed-size blocks.
        Updates Adler‑32 for the entire run without visiting each zero individually.
        """
        if self._disposed:
            raise RuntimeError("Cannot write to a disposed ZlibWriter.")
        # Each zero adds the unchanged first sum to the second sum.
        self._running_sum = (self._running_sum + self._sum * count) % self._MODULUS

        remaining = count
        while remaining > 0:
            length = min(remaining, len(self._ZEROS))
            chunk = self._ZEROS[:length]
            compressed = self._deflate.compress(chunk)
            if compressed:
                self._output.write(compressed)
            remaining -= length

    def dispose(self):
        """
        Finishes Deflate before appending the big‑endian checksum of all uncompressed bytes.
        """
        if self._disposed:
            return
        self._disposed = True

        # Flush remaining compressed data
        flushed = self._deflate.flush()
        if flushed:
            self._output.write(flushed)

        # Build Adler‑32 trailer: high 16 bits = running sum, low 16 bits = sum
        checksum = (self._running_sum << 16) | self._sum
        self._output.write(struct.pack('>I', checksum))

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.dispose()

    def __del__(self):
        self.dispose()

