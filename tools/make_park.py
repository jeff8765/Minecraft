"""Builds the generated parts of the Water Park add-on (ParkAddon) from the tables in tools/park/: blocks, items,
pictures, the guests, particles, names, and the script tables (scripts/park_table.js, scripts/things_table.js).
Hand-written files (the other scripts) are left alone.

Usage: python tools/make_park.py

The things you can buy live in tools/park/things/<name>.py (listed in THINGS_FROM). Each module gives
    THINGS = [thing(...), ...]   (how a thing is written: tools/park/plan.py)
    build(pack)                  optional: its own blocks, items, mobs and models
    table_js()                   optional: text for its own scripts/<name>_table.js
    BRAINS = ["brains/x.js"]     optional: its hand-written script files (imported through scripts/brains_index.js)

    python tools/make_park.py --things starter,slides --addon _work/park_slides
builds a private copy with only those modules (so one module can be worked on and tested while others change).
It reuses pieces of the Fishing Shack's generator (tools/ocean/: the people, the water drops).
"""
import argparse
import importlib
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import core_gen, party, winter_gen  # noqa: E402
from park.common import Pack  # noqa: E402
from park.plan import Table  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "ParkAddon"
BP, RP = ADDON / "behavior_pack", ADDON / "resource_pack"

VERSION = [1, 0, 0]
UUIDS = {"bp": "d27475c3-854e-4a97-9507-23e575b8ca03", "bp_data": "dda9d073-1fab-498d-9653-ef54aa6dbdb5",
         "bp_script": "39e5ea2c-85ac-4094-9309-328cd807762b", "rp": "3b8130bf-f130-458a-9288-e4be45df679e",
         "rp_res": "0e0d60e3-ab8b-4a74-84e1-a48c05296126"}
# The shop lists things in this order (inside each page: by price).
THINGS_FROM = ["starter", "slides", "pools", "big", "kids", "coasters", "cafeteria", "security", "thrill", "lightspeed", "more", "deepsea", "tower", "tubes", "parking", "hotel", "partyroom",
               "winter_hills", "winter_play", "winter_ice", "winter_sky", "winter_town", "winter_food", "shops"]


def manifests(pack, BP, RP):
    pack.json(BP / "manifest.json", {"format_version": 2, "header": {
        "name": "Water Park (Behavior)", "description": "Build and run your own water park! Buy rides with dollars; guests pay to play.",
        "uuid": UUIDS["bp"], "version": VERSION, "min_engine_version": [1, 21, 100]},
        "modules": [
            {"type": "data", "uuid": UUIDS["bp_data"], "version": VERSION},
            {"type": "script", "language": "javascript", "uuid": UUIDS["bp_script"], "version": VERSION, "entry": "scripts/main.js"}],
        "dependencies": [{"uuid": UUIDS["rp"], "version": VERSION},
                         {"module_name": "@minecraft/server", "version": "2.11.0"},
                         {"module_name": "@minecraft/server-ui", "version": "2.0.0"}]})
    pack.json(RP / "manifest.json", {"format_version": 2, "header": {
        "name": "Water Park (Resources)", "description": "Rides, pools, guests and everything else for the water park",
        "uuid": UUIDS["rp"], "version": VERSION, "min_engine_version": [1, 21, 100]},
        "modules": [{"type": "resources", "uuid": UUIDS["rp_res"], "version": VERSION}]})


def load_things(names):
    mods = []
    for name in names:
        if (Path(__file__).resolve().parent / "park" / "things" / f"{name}.py").exists():
            mods.append((name, importlib.import_module(f"park.things.{name}")))
        else:
            raise SystemExit(f"no tools/park/things/{name}.py")
    return mods


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--things", default=",".join(THINGS_FROM), help="the things modules to build, e.g. starter,slides")
    ap.add_argument("--addon", default=None, help="build a private copy here instead of ParkAddon (a folder under _work/)")
    args = ap.parse_args()
    bp, rp = BP, RP
    if args.addon:
        # a private copy (for working on one module while others are being changed): the hand-written scripts are
        # copied from ParkAddon each time, everything else is generated fresh
        out = Path(args.addon).resolve()
        if (ROOT / "_work").resolve() not in out.parents:
            raise SystemExit("--addon must be a folder under _work/")
        shutil.rmtree(out, ignore_errors=True)
        bp, rp = out / "behavior_pack", out / "resource_pack"
        shutil.copytree(BP / "scripts", bp / "scripts")
    pack = Pack(bp, rp)
    manifests(pack, bp, rp)
    mods = load_things([n for n in args.things.split(",") if n])
    table, things = Table(), []
    for _, mod in mods:
        for t in mod.THINGS:
            table.add(t)
            things.append(t)
    core_gen.build(pack, table, things)
    party.build(pack)
    pack.text(bp / "scripts/winter_table.js", winter_gen.table_js(things))
    brains = []
    for name, mod in mods:
        if hasattr(mod, "build"):
            mod.build(pack)
        if hasattr(mod, "table_js"):
            pack.text(bp / f"scripts/{name}_table.js", mod.table_js())
        brains += list(getattr(mod, "BRAINS", []))
    for b in brains:
        assert (bp / "scripts" / b).exists(), f"no scripts/{b}"
    pack.text(bp / "scripts/brains_index.js", "// MADE BY tools/make_park.py: the brain files of the things modules that were built.\n"
              + "".join(f'import "./{b}";\n' for b in brains))
    pack.finish()
    print("things:", ", ".join(t["key"] for t in things))


if __name__ == "__main__":
    main()
