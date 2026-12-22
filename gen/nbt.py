"""Minimal NBT writer (gzip) for structure templates."""
import gzip
import struct


class Byte(int):
    pass


def _name(s):
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def _tag_id(v):
    if isinstance(v, Byte):
        return 1
    if isinstance(v, bool):
        return 1
    if isinstance(v, int):
        return 3
    if isinstance(v, float):
        return 5
    if isinstance(v, str):
        return 8
    if isinstance(v, list):
        return 9
    if isinstance(v, dict):
        return 10
    raise TypeError(type(v))


def _payload(v, out):
    t = _tag_id(v)
    if t == 1:
        out.append(struct.pack(">b", int(v)))
    elif t == 3:
        out.append(struct.pack(">i", v))
    elif t == 5:
        out.append(struct.pack(">f", v))
    elif t == 8:
        out.append(_name(v))
    elif t == 9:
        if not v:
            out.append(struct.pack(">bi", 0, 0))
        else:
            et = _tag_id(v[0])
            out.append(struct.pack(">bi", et, len(v)))
            for e in v:
                _payload(e, out)
    elif t == 10:
        for k, e in v.items():
            out.append(struct.pack(">b", _tag_id(e)))
            out.append(_name(k))
            _payload(e, out)
        out.append(b"\x00")


def dumps(root):
    out = [b"\x0a", _name("")]
    _payload(root, out)
    return gzip.compress(b"".join(out), 6)


def structure(size, palette, blocks, data_version=4189):
    """palette: list of (name, props dict); blocks: list of (x,y,z,state)."""
    pal = []
    for name, props in palette:
        d = {"Name": name}
        if props:
            d["Properties"] = {k: str(v) for k, v in props.items()}
        pal.append(d)
    return dumps({
        "DataVersion": data_version,
        "size": list(size),
        "palette": pal,
        "blocks": [{"pos": [x, y, z], "state": s} for (x, y, z, s) in blocks],
        "entities": [],
    })
