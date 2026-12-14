"""Switch on the Beta APIs experiment in a test world's level.dat (little-endian NBT, kept type-exact).
Only for throw-away test worlds: tests need it for GameTest simulated players."""
import struct


# ---- level.dat: little-endian NBT, kept type-exact so we can switch on one experiment
def _read(data, pos, k):
    def take(fmt):
        nonlocal pos
        v = struct.unpack_from(fmt, data, pos)
        pos += struct.calcsize(fmt)
        return v[0]
    simple = {1: "<b", 2: "<h", 3: "<i", 4: "<q", 5: "<f", 6: "<d"}
    if k in simple:
        return take(simple[k]), pos
    if k == 8:
        n = take("<H")
        return data[pos:pos + n], pos + n
    if k in (7, 11, 12):
        n, size = take("<i"), {7: 1, 11: 4, 12: 8}[k]
        return data[pos:pos + n * size], pos + n * size
    if k == 9:
        item_kind, n = take("<b"), take("<i")
        items = []
        for _ in range(n):
            v, pos = _read(data, pos, item_kind)
            items.append(v)
        return (item_kind, items), pos
    if k == 10:
        entries = []
        while True:
            t = take("<b")
            if t == 0:
                return entries, pos
            name, pos = _read(data, pos, 8)
            v, pos = _read(data, pos, t)
            entries.append([t, name, v])
    raise ValueError(k)


def _write(out, k, v):
    simple = {1: "<b", 2: "<h", 3: "<i", 4: "<q", 5: "<f", 6: "<d"}
    if k in simple:
        out += struct.pack(simple[k], v)
    elif k == 8:
        out += struct.pack("<H", len(v)) + v
    elif k in (7, 11, 12):
        out += struct.pack("<i", len(v) // {7: 1, 11: 4, 12: 8}[k]) + v
    elif k == 9:
        item_kind, items = v
        out += struct.pack("<bi", item_kind, len(items))
        for it in items:
            _write(out, item_kind, it)
    elif k == 10:
        for t, name, val in v:
            out += struct.pack("<b", t)
            _write(out, 8, name)
            _write(out, t, val)
        out += b"\0"


def enable_beta_apis(level_dat):
    data = level_dat.read_bytes()
    version = struct.unpack_from("<i", data, 0)[0]
    name, pos = _read(data, 9, 8)
    root, _ = _read(data, pos, 10)
    ex = next((e for e in root if e[1] == b"experiments"), None)
    if ex is None:
        ex = [10, b"experiments", []]
        root.append(ex)
    for key in (b"gametest", b"experiments_ever_used", b"saved_with_toggled_experiments"):
        e = next((e for e in ex[2] if e[1] == key), None)
        if e:
            e[2] = 1
        else:
            ex[2].append([1, key, 1])
    body = bytearray(b"\x0a")
    _write(body, 8, name)
    _write(body, 10, root)
    level_dat.write_bytes(struct.pack("<ii", version, len(body)) + bytes(body))


def set_values(level_dat, values):
    """Change simple top-level numbers in level.dat, e.g. {"Generator": 2} for a flat world.
    Only changes entries that already exist (keeps their type)."""
    data = level_dat.read_bytes()
    version = struct.unpack_from("<i", data, 0)[0]
    name, pos = _read(data, 9, 8)
    root, _ = _read(data, pos, 10)
    for entry in root:
        key = entry[1].decode("utf-8", "replace")
        if key in values:
            entry[2] = values[key]
    body = bytearray(b"\x0a")
    _write(body, 8, name)
    _write(body, 10, root)
    level_dat.write_bytes(struct.pack("<ii", version, len(body)) + bytes(body))
