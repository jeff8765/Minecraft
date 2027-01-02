"""The version number of an add-on goes up by itself whenever something in it changed.
A console or tablet that joins a world keeps the packs it downloaded before, and only looks at their name and version: with the same number it never
gets the new pictures and models (2026-12-30: a Switch could not see that its player had become a hamster).
    python tools/pack_version.py AntAddon AntColony        writes the number into the manifests of an add-on that is built already (the deploy scripts do this)"""
import hashlib
import json
import re
import sys
from pathlib import Path

FILE = Path(__file__).resolve().parent / "pack_versions.json"


def version(name, stage, start=(1, 0, 0)):
    """stage: a folder with behavior_pack and resource_pack. -> [1, 0, n], one more than last time if any file (but the manifests) is different"""
    all_ = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}
    h = hashlib.sha256()
    for p in sorted((p for pack in ("behavior_pack", "resource_pack") for p in (Path(stage) / pack).rglob("*") if p.is_file() and p.name != "manifest.json"), key=lambda p: p.relative_to(stage).as_posix()):
        h.update(p.relative_to(stage).as_posix().encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest())
    old = all_.get(name, {"version": list(start), "hash": ""})
    if old["hash"] != h.hexdigest():
        v = old["version"]
        all_[name] = {"version": [v[0], v[1], v[2] + 1], "hash": h.hexdigest()}
        FILE.write_text(json.dumps(all_, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        return all_[name]["version"]
    return old["version"]


def stamp(name, addon):
    v = version(name, addon)
    for pack in ("behavior_pack", "resource_pack"):
        path = Path(addon) / pack / "manifest.json"
        old = path.read_bytes()
        new = re.sub(rb'("version"\s*:\s*)\[[\s\d,]*\]', lambda m: m[1] + json.dumps(v).encode(), old)
        assert json.loads(new)["header"]["version"] == v
        if json.loads(new) != json.loads(old):
            path.write_bytes(new)
    return v


if __name__ == "__main__":
    print(sys.argv[2], "version", ".".join(map(str, stamp(sys.argv[2], FILE.parent.parent / sys.argv[1]))))
