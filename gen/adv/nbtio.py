"""Type-preserving NBT read / write (gzip), for the world template (world_template.py).

A tag is (type id, value): compounds are dicts of name -> tag, lists are (9, (element type, [values])),
arrays are lists of ints. Used only on small files (level.dat, world_gen_settings.dat)."""
import gzip
import struct

_FMT = {1: "b", 2: "h", 3: "i", 4: "q", 5: "f", 6: "d"}
_ARR = {7: "b", 11: "i", 12: "q"}


def _read(b, i, t):
    if t in _FMT:
        n = struct.calcsize(_FMT[t])
        return struct.unpack(">" + _FMT[t], b[i:i + n])[0], i + n
    if t in _ARR:
        (n,) = struct.unpack(">i", b[i:i + 4])
        sz = struct.calcsize(_ARR[t])
        i += 4
        return list(struct.unpack(f">{n}{_ARR[t]}", b[i:i + n * sz])), i + n * sz
    if t == 8:
        (n,) = struct.unpack(">H", b[i:i + 2])
        return b[i + 2:i + 2 + n].decode("utf-8"), i + 2 + n
    if t == 9:
        et, n = struct.unpack(">bi", b[i:i + 5])
        i += 5
        out = []
        for _ in range(n):
            v, i = _read(b, i, et)
            out.append(v)
        return (et, out), i
    if t == 10:
        out = {}
        while True:
            ct = b[i]
            i += 1
            if ct == 0:
                return out, i
            (n,) = struct.unpack(">H", b[i:i + 2])
            name = b[i + 2:i + 2 + n].decode("utf-8")
            i += 2 + n
            v, i = _read(b, i, ct)
            out[name] = (ct, v)
    raise ValueError(f"tag {t}")


def _write(t, v, out):
    if t in _FMT:
        out.append(struct.pack(">" + _FMT[t], v))
    elif t in _ARR:
        out.append(struct.pack(f">i{len(v)}{_ARR[t]}", len(v), *v))
    elif t == 8:
        e = v.encode("utf-8")
        out.append(struct.pack(">H", len(e)) + e)
    elif t == 9:
        et, items = v
        out.append(struct.pack(">bi", et if items else 0, len(items)))
        for e in items:
            _write(et, e, out)
    elif t == 10:
        for name, (ct, cv) in v.items():
            e = name.encode("utf-8")
            out.append(struct.pack(">bH", ct, len(e)) + e)
            _write(ct, cv, out)
        out.append(b"\x00")
    else:
        raise ValueError(f"tag {t}")


def load(path):
    b = gzip.open(path).read()
    assert b[0] == 10
    (n,) = struct.unpack(">H", b[1:3])
    root, _ = _read(b, 3 + n, 10)
    return root


def dumps(root):
    out = [b"\x0a\x00\x00"]
    _write(10, root, out)
    return gzip.compress(b"".join(out), 6)
