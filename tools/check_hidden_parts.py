"""Finds body parts a model shows by mistake. In Bedrock a render controller that hides a bone does NOT hide the bones
hanging from it (the first-person player shows an arm of a hidden body), so each of those must be hidden by name too:
the Water Park's guests all carried a sandwich, a fish and a soup whose plate alone was hidden (2026-12-21).

Usage: python tools/check_hidden_parts.py [add-on folder ...]     (all of them if left out)
"""
import fnmatch
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def always_hidden(value):
    return value is False or str(value).strip() in ("false", "0", "0.0")


def check(addon):
    rp = addon / "resource_pack"
    geos, ctrls, bad = {}, {}, []
    for f in rp.glob("models/**/*.json"):
        for g in json.loads(f.read_text(encoding="utf-8-sig")).get("minecraft:geometry", []):
            geos[g["description"]["identifier"]] = {b["name"]: b for b in g.get("bones", [])}
    for f in rp.glob("render_controllers/**/*.json"):
        ctrls.update(json.loads(f.read_text(encoding="utf-8-sig")).get("render_controllers", {}))
    for f in list(rp.glob("entity/**/*.json")) + list(rp.glob("attachables/**/*.json")):
        root = json.loads(f.read_text(encoding="utf-8-sig"))
        d = (root.get("minecraft:client_entity") or root.get("minecraft:attachable") or {}).get("description", {})
        for rc in d.get("render_controllers", []):
            show = ctrls.get(rc if isinstance(rc, str) else next(iter(rc)), {}).get("part_visibility", [])
            for geo in set(d.get("geometry", {}).values()):
                bones = geos.get(geo, {})
                rule = {}
                for row in show:
                    for pat, val in row.items():
                        for n in bones:
                            if fnmatch.fnmatchcase(n.lower(), pat.lower()):
                                rule[n] = (pat, val)
                for n, b in bones.items():
                    if not b.get("cubes") or rule.get(n, ("*", True))[0] != "*":
                        continue
                    up = b.get("parent")
                    while up in bones:
                        pat, val = rule.get(up, ("*", True))
                        if pat != "*" and val is not True:
                            bad.append((f.name, geo, n, up, "never shown" if always_hidden(val) else "sometimes hidden"))
                            break
                        up = bones[up].get("parent")
    return bad


def main():
    addons = [Path(a) for a in sys.argv[1:]] or sorted(p for p in ROOT.iterdir() if (p / "resource_pack").is_dir())
    total = 0
    for a in addons:
        bad = check(a)
        total += len(bad)
        print(f"{a.name}: {len(bad)} parts shown though the part they hang from is hidden")
        for f, geo, n, up, how in bad:
            print(f"   {f}: {n} hangs from {up} ({how})")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
