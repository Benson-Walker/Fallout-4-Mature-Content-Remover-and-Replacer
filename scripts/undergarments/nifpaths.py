"""Find and swap material paths inside a Fallout 4 .nif without rebuilding it.

A .nif keeps its strings (names, material paths) in its header as
<uint32 length><bytes>, with no trailing zero. A material path can be swapped for
another of EXACTLY the same length by overwriting those bytes in place: no sizes or
offsets change, so the rest of the file stays valid. That's all this module does.
"""

import re
import struct

BGSM_RX = re.compile(rb"[ -~]{4,260}?\.bgsm", re.IGNORECASE)


def norm(p):
    p = p.replace("\\", "/").lower().strip("/")
    return p[len("materials/"):] if p.startswith("materials/") else p


def length_prefixed_strings(data):
    """[(offset of the length field, text)] for every length-prefixed string ending in .bgsm.

    A length's low byte can itself be a printable character, so the true start is searched
    for around each match: the start whose preceding uint32 equals the string's length."""
    found = {}
    for m in BGSM_RX.finditer(data):
        end = m.end()
        for start in range(max(4, m.start() - 4), end - 4):
            (n,) = struct.unpack_from("<I", data, start - 4)
            if n == end - start and all(32 <= b < 127 for b in data[start:end]):
                found.setdefault(start - 4, data[start:end].decode("latin-1"))
                break
    return sorted(found.items())


def materials_in(data):
    """Normalised material paths a model uses (relative to Materials/)."""
    return sorted({norm(s) for _, s in length_prefixed_strings(data)})


def material_paths(data):
    """{normalised path: path as written (case kept, forward slashes, no Materials/ prefix)}."""
    out = {}
    for _, s in length_prefixed_strings(data):
        p = s.replace("\\", "/").strip("/")
        if p.lower().startswith("materials/"):
            p = p[len("materials/"):]
        out.setdefault(norm(s), p)
    return out


def same_length_name(path, tag="_W"):
    """A sibling path of identical length: the last len(tag) letters of the file stem become tag.
    e.g. Clothes/Undershirt/UndershirtJeans.bgsm -> Clothes/Undershirt/UndershirtJea_W.bgsm"""
    sep = max(path.rfind("/"), path.rfind("\\"))
    folder, name = path[:sep + 1], path[sep + 1:]
    stem, dot, ext = name.rpartition(".")
    if not dot or len(stem) <= len(tag):
        raise ValueError(f"file name too short to tag: {path!r}")
    return folder + stem[:-len(tag)] + tag + "." + ext


def swap_material(data, old, new):
    """Replace every length-prefixed occurrence of material `old` with `new` (same length).
    Matching ignores case, slash direction and a leading Materials/. The original's prefix
    and slash style are kept. Returns (bytes, count)."""
    target = norm(old)
    new_rel = new.replace("\\", "/").strip("/")
    if new_rel.lower().startswith("materials/"):
        new_rel = new_rel[len("materials/"):]
    if len(new_rel) != len(target):
        raise ValueError(f"new path must be the same length as the old one ({len(target)}), got {len(new_rel)}")
    out = bytearray(data)
    count = 0
    for off, s in length_prefixed_strings(data):
        if norm(s) != target:
            continue
        prefix = s[:len(s) - len(target)]
        rel = new_rel.replace("/", "\\") if "\\" in s else new_rel
        replacement = (prefix + rel).encode("latin-1")
        out[off + 4:off + 4 + len(s)] = replacement
        count += 1
    return bytes(out), count
