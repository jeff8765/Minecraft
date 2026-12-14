"""Read Minecraft's .brarchive files (the game's own JSON, packed).

    python tools/brarchive.py list <file.brarchive>
    python tools/brarchive.py get  <file.brarchive> <name> [out_file]
    python tools/brarchive.py all  <file.brarchive> <out_dir>
    python tools/brarchive.py find <packs_dir> <name>      (which packs hold <name>, newest last)

Layout: 8-byte magic, u32 entry count, u32 version, then per entry 1 byte name length,
247 bytes name, u32 offset, u32 size; the data follows the table.
"""
import struct
import sys
from pathlib import Path


def entries(path):
    data = Path(path).read_bytes()
    count = struct.unpack_from("<I", data, 8)[0]
    base = 16 + count * 256
    out = {}
    for i in range(count):
        at = 16 + i * 256
        n = data[at]
        name = data[at + 1:at + 1 + n].decode("utf-8")
        off, size = struct.unpack_from("<II", data, at + 248)
        out[name] = data[base + off:base + off + size]
    return out


def main(argv):
    mode = argv[1]
    if mode == "list":
        for name, blob in entries(argv[2]).items():
            print(f"{len(blob):8d}  {name}")
    elif mode == "get":
        blob = entries(argv[2])[argv[3]]
        if len(argv) > 4:
            Path(argv[4]).parent.mkdir(parents=True, exist_ok=True)
            Path(argv[4]).write_bytes(blob)
        else:
            sys.stdout.write(blob.decode("utf-8"))
    elif mode == "all":
        out = Path(argv[3])
        for name, blob in entries(argv[2]).items():
            (out / name).parent.mkdir(parents=True, exist_ok=True)
            (out / name).write_bytes(blob)
    elif mode == "find":
        for arc in sorted(Path(argv[2]).rglob("*.brarchive")):
            if argv[3] in entries(arc):
                print(arc)


if __name__ == "__main__":
    main(sys.argv)
