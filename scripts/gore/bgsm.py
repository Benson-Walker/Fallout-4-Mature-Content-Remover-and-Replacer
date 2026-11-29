"""Read and make-invisible Fallout 4 material files (.bgsm).

Only what the gore blanking needs: the shared header and the first texture path
(diffuse). Field order follows ousnius' Material Editor (MIT,
github.com/ousnius/Material-Editor, MaterialLib/BaseMaterialFile.cs and BGSM.cs):

  "BGSM" | u32 version | u32 tile flags | f32 u/v offset, u/v scale | f32 alpha |
  u8 + u32 + u32 alpha blend | u8 alpha test ref | bool alpha test |
  10 bools (zwrite, ztest, ssr, wet ssr, decal, two-sided, decal no fade,
  non-occluder, refraction, refraction falloff) | f32 refraction power |
  version < 10: bool env mapping + f32 env mask scale, else bool depth bias |
  bool greyscale-to-palette | version >= 6: u8 mask writes |
  then strings (u32 length incl. trailing NUL, bytes): diffuse texture first.
Fallout 4's own materials are version 2.
"""

import struct

ALPHA_OFFSET = 28          # f32 alpha
ALPHA_TEST_REF_OFFSET = 41  # u8
ALPHA_TEST_OFFSET = 42      # bool


def header_size(version):
    size = 4 + 4 + 4 + 16 + 4          # magic, version, tile flags, uv, alpha
    size += 1 + 4 + 4                  # alpha blend mode
    size += 1 + 1                      # alpha test ref, alpha test
    size += 10 + 4                     # 10 bools + refraction power
    size += (1 + 4) if version < 10 else 1
    size += 1                          # greyscale to palette
    if version >= 6:
        size += 1                      # mask writes
    return size


def read_string(data, pos):
    (n,) = struct.unpack_from("<I", data, pos)
    raw = data[pos + 4:pos + 4 + n]
    if len(raw) != n:
        raise ValueError("string runs past the end of the file")
    return raw.rstrip(b"\0").decode("latin-1"), pos + 4 + n


def encode_string(s):
    raw = s.encode("latin-1") + b"\0"
    return struct.pack("<I", len(raw)) + raw


def parse(data):
    """Basic facts about a BGSM: version, alpha, alpha test, diffuse path, where it sits."""
    if data[:4] != b"BGSM":
        raise ValueError("not a BGSM file")
    (version,) = struct.unpack_from("<I", data, 4)
    hs = header_size(version)
    if len(data) < hs + 4:
        raise ValueError("file too short")
    diffuse, end = read_string(data, hs)
    return {
        "version": version,
        "alpha": struct.unpack_from("<f", data, ALPHA_OFFSET)[0],
        "alpha_test_ref": data[ALPHA_TEST_REF_OFFSET],
        "alpha_test": bool(data[ALPHA_TEST_OFFSET]),
        "diffuse": diffuse,
        "diffuse_span": (hs, end),
    }


def with_diffuse(data, texture):
    """Same material with a different diffuse texture path; every other byte kept."""
    info = parse(data)
    s, e = info["diffuse_span"]
    return bytes(data[:s]) + encode_string(texture) + bytes(data[e:])


def make_invisible(data, invisible_texture):
    """Same material, but alpha-tested away: alpha 0, alpha test on (ref 255) and a fully
    transparent diffuse texture. Every other field (normal map etc.) is kept as it was."""
    info = parse(data)
    out = bytearray(data[:info["diffuse_span"][0]])
    struct.pack_into("<f", out, ALPHA_OFFSET, 0.0)
    out[ALPHA_TEST_REF_OFFSET] = 255
    out[ALPHA_TEST_OFFSET] = 1
    out += encode_string(invisible_texture)
    out += data[info["diffuse_span"][1]:]
    return bytes(out)


def transparent_dds(size=4):
    """A size x size fully transparent, uncompressed 32-bit DDS (A8R8G8B8)."""
    DDSD_CAPS, DDSD_HEIGHT, DDSD_WIDTH, DDSD_PITCH, DDSD_PIXELFORMAT = 0x1, 0x2, 0x4, 0x8, 0x1000
    DDPF_ALPHAPIXELS, DDPF_RGB = 0x1, 0x40
    DDSCAPS_TEXTURE = 0x1000
    flags = DDSD_CAPS | DDSD_HEIGHT | DDSD_WIDTH | DDSD_PITCH | DDSD_PIXELFORMAT
    pixfmt = struct.pack("<II4sIIIII", 32, DDPF_RGB | DDPF_ALPHAPIXELS, b"\0\0\0\0", 32,
                         0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    header = struct.pack("<IIIIIII", 124, flags, size, size, size * 4, 0, 0)
    header += b"\0" * 44                      # reserved
    header += pixfmt
    header += struct.pack("<IIIII", DDSCAPS_TEXTURE, 0, 0, 0, 0)
    return b"DDS " + header + b"\0" * (size * size * 4)
