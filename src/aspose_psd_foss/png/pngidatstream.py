import io
from aspose_psd_foss.png.pngchunkwriter import PngChunkWriter


class PngIdatStream(io.IOBase):
    def __init__(self, destination):
        self._destination = destination

    def readable(self):
        return False

    def writable(self):
        return getattr(self._destination, "writable", lambda: False)()

    def seekable(self):
        return False

    @property
    def length(self):
        raise io.UnsupportedOperation("length not supported")

    @property
    def position(self):
        raise io.UnsupportedOperation("position not supported")

    @position.setter
    def position(self, value):
        raise io.UnsupportedOperation("position not supported")

    def write(self, b):
        PngChunkWriter.write_data(self._destination, b)
        try:
            return len(b)
        except TypeError:
            return 0

    def flush(self):
        self._destination.flush()

    def read(self, n=-1):
        raise io.UnsupportedOperation("read not supported")

    def seek(self, offset, whence=io.SEEK_SET):
        raise io.UnsupportedOperation("seek not supported")

    def truncate(self, size=None):
        raise io.UnsupportedOperation("set length not supported")
