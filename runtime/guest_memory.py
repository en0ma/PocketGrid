"""Bounded guest address space for the initial runtime ABI laboratory."""
class GuestMemory:
    def __init__(self, size):
        if type(size) is not int or not 0 <= size <= 64 * 1024 * 1024:
            raise ValueError("invalid guest memory size")
        self._data = bytearray(size)

    def _range(self, address, length):
        if type(address) is not int or type(length) is not int:
            raise ValueError("integer address and length required")
        if address < 0 or length < 0 or address > len(self._data) or length > len(self._data) - address:
            raise ValueError("guest memory bounds")
        return slice(address, address + length)

    def read(self, address, length):
        return bytes(self._data[self._range(address, length)])

    def write(self, address, data):
        if not isinstance(data, bytes):
            raise TypeError("bytes required")
        self._data[self._range(address, len(data))] = data

    def load_u64(self, address):
        return int.from_bytes(self.read(address, 8), "little")

    def store_u64(self, address, value):
        if type(value) is not int or not 0 <= value < 2**64:
            raise ValueError("invalid u64")
        self.write(address, value.to_bytes(8, "little"))

    def load_u32(self, address):
        return int.from_bytes(self.read(address, 4), "little")

    def store_u32(self, address, value):
        if type(value) is not int or not 0 <= value < 2**32:
            raise ValueError("invalid u32")
        self.write(address, value.to_bytes(4, "little"))

    def load_u16(self, address):
        return int.from_bytes(self.read(address, 2), "little")

    def store_u16(self, address, value):
        if type(value) is not int or not 0 <= value < 2**16:
            raise ValueError("invalid u16")
        self.write(address, value.to_bytes(2, "little"))
