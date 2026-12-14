"""Tiny reader/writer for Bedrock .mcstructure files (little-endian NBT).

Used by make_village_structures.py to build the End Village pieces in code.

    s = Structure((7, 6, 7))
    s.set(0, 0, 0, "minecraft:end_stone_bricks")
    s.add_entity("endx:end_villager", (3.5, 1, 3.5))
    s.save("house.mcstructure")
"""
import struct

# NBT tag ids
END, BYTE, SHORT, INT, LONG, FLOAT, DOUBLE, BYTE_ARRAY, STRING, LIST, COMPOUND, INT_ARRAY, LONG_ARRAY = range(13)

# Block palette version stamped into the file (1.21.60 = 1<<24 | 21<<16 | 60<<8).
BLOCK_VERSION = 18168865  # 1.21.60.33, same as Mojang samples


class Tag:
    """An NBT value with an explicit type (plain Python values are guessed)."""
    def __init__(self, kind, value, item_kind=None):
        self.kind, self.value, self.item_kind = kind, value, item_kind


def Byte(v): return Tag(BYTE, v)
def Int(v): return Tag(INT, v)
def Long(v): return Tag(LONG, v)
def Float(v): return Tag(FLOAT, v)
def List(kind, items): return Tag(LIST, items, kind)


def _kind(v):
    if isinstance(v, Tag):
        return v.kind
    if isinstance(v, bool):
        return BYTE
    if isinstance(v, int):
        return INT
    if isinstance(v, float):
        return FLOAT
    if isinstance(v, str):
        return STRING
    if isinstance(v, dict):
        return COMPOUND
    raise TypeError(f"can't guess NBT type for {v!r}")


def _payload(kind, v, out, item_kind=None):
    if isinstance(v, Tag):
        kind, item_kind, v = v.kind, v.item_kind, v.value
    if kind == BYTE:
        out += struct.pack("<b", int(v))
    elif kind == SHORT:
        out += struct.pack("<h", v)
    elif kind == INT:
        out += struct.pack("<i", v)
    elif kind == LONG:
        out += struct.pack("<q", v)
    elif kind == FLOAT:
        out += struct.pack("<f", v)
    elif kind == DOUBLE:
        out += struct.pack("<d", v)
    elif kind == STRING:
        b = v.encode("utf-8")
        out += struct.pack("<H", len(b)) + b
    elif kind == LIST:
        if item_kind is None:
            item_kind = _kind(v[0]) if v else END
        out += struct.pack("<bi", item_kind, len(v))
        for item in v:
            _payload(item_kind, item, out)
    elif kind == COMPOUND:
        for name, item in v.items():
            k = _kind(item)
            out += struct.pack("<b", k)
            _payload(STRING, name, out)
            _payload(k, item, out)
        out += struct.pack("<b", END)
    elif kind == INT_ARRAY:
        out += struct.pack(f"<i{len(v)}i", len(v), *v)
    else:
        raise ValueError(kind)


def dumps(root):
    out = bytearray()
    out += struct.pack("<b", COMPOUND)
    _payload(STRING, "", out)
    _payload(COMPOUND, root, out)
    return bytes(out)


def loads(data):
    """Parse NBT into plain Python values (for checking files)."""
    pos = 0

    def take(fmt):
        nonlocal pos
        vals = struct.unpack_from(fmt, data, pos)
        pos += struct.calcsize(fmt)
        return vals[0] if len(vals) == 1 else vals

    def read(kind):
        nonlocal pos
        if kind == BYTE: return take("<b")
        if kind == SHORT: return take("<h")
        if kind == INT: return take("<i")
        if kind == LONG: return take("<q")
        if kind == FLOAT: return take("<f")
        if kind == DOUBLE: return take("<d")
        if kind == STRING:
            n = take("<H"); s = data[pos:pos + n].decode("utf-8"); pos += n; return s
        if kind == BYTE_ARRAY:
            n = take("<i"); b = data[pos:pos + n]; pos += n; return list(b)
        if kind == INT_ARRAY:
            n = take("<i"); return list(struct.unpack_from(f"<{n}i", data, (pos := pos + 4 * n) - 4 * n))
        if kind == LONG_ARRAY:
            n = take("<i"); return list(struct.unpack_from(f"<{n}q", data, (pos := pos + 8 * n) - 8 * n))
        if kind == LIST:
            k, n = take("<bi"); return [read(k) for _ in range(n)]
        if kind == COMPOUND:
            d = {}
            while True:
                k = take("<b")
                if k == END:
                    return d
                name = read(STRING)
                d[name] = read(k)
        raise ValueError(kind)

    assert take("<b") == COMPOUND
    read(STRING)
    return read(COMPOUND)


class Structure:
    def __init__(self, size):
        self.size = size  # (x, y, z)
        sx, sy, sz = size
        self.blocks = [None] * (sx * sy * sz)  # None = structure void (leave world alone)
        self.entities = []
        self.block_data = {}  # (x, y, z) -> block entity NBT (e.g. a bed's colour)

    def _index(self, x, y, z):
        sx, sy, sz = self.size
        assert 0 <= x < sx and 0 <= y < sy and 0 <= z < sz, (x, y, z)
        return (x * sy + y) * sz + z

    def set(self, x, y, z, name, states=None):
        self.blocks[self._index(x, y, z)] = (name, tuple(sorted((states or {}).items())))

    def get(self, x, y, z):
        b = self.blocks[self._index(x, y, z)]
        return b[0] if b else None

    def fill(self, x1, y1, z1, x2, y2, z2, name, states=None):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    self.set(x, y, z, name, states)

    def set_block_entity(self, x, y, z, data):
        """Block entity data for the block at x, y, z, e.g. {"id": "Bed", "color": Byte(10)}."""
        self.block_data[(x, y, z)] = data

    def add_entity(self, identifier, pos, uid=None):
        """pos is relative to the structure's corner (x, y, z floats)."""
        self.entities.append((identifier, pos, uid))

    def to_nbt(self):
        palette, index_of, layer0 = [], {}, []
        for b in self.blocks:
            if b is None:
                layer0.append(-1)
                continue
            if b not in index_of:
                index_of[b] = len(palette)
                name, states = b
                palette.append({"name": name, "states": dict(states), "version": Int(BLOCK_VERSION)})
            layer0.append(index_of[b])
        entities = []
        for n, (ident, (x, y, z), uid) in enumerate(self.entities):
            entities.append({
                "identifier": ident,
                "definitions": List(STRING, [f"+{ident}"]),
                "Pos": List(FLOAT, [Float(x), Float(y), Float(z)]),
                "Rotation": List(FLOAT, [Float(0.0), Float(0.0)]),
                "Motion": List(FLOAT, [Float(0.0), Float(0.0), Float(0.0)]),
                "UniqueID": Long(uid if uid is not None else -(0x7E5D000000 + n)),
                "Persistent": Byte(1),
            })
        return {
            "format_version": Int(1),
            "size": List(INT, [Int(v) for v in self.size]),
            "structure_world_origin": List(INT, [Int(0), Int(0), Int(0)]),
            "structure": {
                "block_indices": List(LIST, [List(INT, layer0), List(INT, [-1] * len(layer0))]),
                "entities": List(COMPOUND, entities),
                "palette": {"default": {
                    "block_palette": List(COMPOUND, palette),
                    "block_position_data": {
                        str(self._index(x, y, z)): {"block_entity_data": {
                            **data, "isMovable": Byte(1), "x": Int(x), "y": Int(y), "z": Int(z)}}
                        for (x, y, z), data in self.block_data.items()
                    },
                }},
            },
        }

    def save(self, path):
        with open(path, "wb") as f:
            f.write(dumps(self.to_nbt()))
