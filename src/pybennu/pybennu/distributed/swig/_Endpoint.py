"""Pure-Python Endpoint, matching the C++ bennu Endpoint (src/bennu/distributed/Utils.hpp).

The RADIO/DISH group for an endpoint is a hash of its string, and the Python and C++ sides must
compute the same one. C++ uses std::hash<std::string>, which in libstdc++ on 64-bit Linux is
_Hash_bytes (MurmurHash64A, seed 0xc70f6907). It is reimplemented here, so pybennu needs no
compiled extension. The function names are the ones SWIG used to generate, so callers are unchanged.
"""

_MASK = (1 << 64) - 1
_MUL = 0xC6A4A7935BD1E995
_SEED = 0xC70F6907


def _shift_mix(v):
    return v ^ (v >> 47)


def _std_hash(data):
    """libstdc++ std::_Hash_bytes(data, len(data), 0xc70f6907) for 64-bit size_t."""
    n = len(data)
    h = (_SEED ^ (n * _MUL)) & _MASK
    aligned = n & ~7
    for i in range(0, aligned, 8):
        k = int.from_bytes(data[i : i + 8], "little")
        h ^= (_shift_mix((k * _MUL) & _MASK) * _MUL) & _MASK
        h = (h * _MUL) & _MASK
    if n & 7:
        h ^= int.from_bytes(data[aligned:], "little")
        h = (h * _MUL) & _MASK
    h = (_shift_mix(h) * _MUL) & _MASK
    return _shift_mix(h)


class Endpoint:
    def __init__(self):
        self.str = ""

    def hash(self):
        s = (
            self.str.encode()
        )  # C++ offsets are bytes, and SWIG passed the string as UTF-8
        pos = s.find(b";")
        if pos != -1:
            # drop the interface specifier ("udp://eth0;239.0.0.1:40000" -> "udp://239.0.0.1:40000")
            # exactly as the C++ erase(start, pos - (start - 1)) does, malformed input included:
            # find("/") == npos wraps start to 1, a start past the end throws, and a "/" after the
            # ";" makes the unsigned count wrap, which erases to the end.
            slash = s.find(b"/")
            start = slash + 2 if slash != -1 else 1
            if start > len(s):
                raise ValueError(f"malformed endpoint {self.str!r}")
            end = pos + 1 if pos + 1 >= start else len(s)
            s = s[:start] + s[end:]
        # ZMQ RADIO/DISH groups are at most 15 characters: unpadded hex minus its last digit
        return format(_std_hash(s), "x")[:-1]


def new_Endpoint():
    return Endpoint()


def Endpoint_str_set(ep, value):
    ep.str = value


def Endpoint_str_get(ep):
    return ep.str


def Endpoint_hash(ep):
    return ep.hash()
