"""Builds the generated parts of the Fishing Shack (ocean) add-on from the tables in tools/ocean/:
item pictures, items, blocks, entities, loot tables, recipes, names, and the generated script tables
(scripts/*_table.js). Hand-written files (the other scripts) are left alone.

Usage: python tools/make_ocean.py

Each feature has its own module in tools/ocean/ (listed in FEATURES). A feature module defines
    build(pack)        writes its files through the Pack (tools/ocean/common.py): pack.item, pack.icon,
                       pack.lang, pack.json, pack.text, blocks.add(pack, ...)
"""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean.common import Pack  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "OceanAddon"
BP, RP = ADDON / "behavior_pack", ADDON / "resource_pack"

VERSION = [1, 0, 0]
UUIDS = {"bp": "79ac19cf-458c-428b-bec5-1801fc7e215c", "bp_data": "0c52de92-8e15-4cca-b607-a5a1e6b36e7f",
         "bp_script": "980f036b-d0e5-410d-9192-3662f606c657", "rp": "00b31c9d-d265-4fd9-ab5c-8c5810bd9a7e",
         "rp_res": "6ce630b1-f553-4c47-bbd6-1ca7f8e1d29f"}
FEATURES = ["catches_gen", "shack_gen", "gear_gen", "boat_gen", "workers_gen", "dive_gen"]
FEATURES += ["friends_gen"]   # sea friends: seals, sea lions, dugongs, seagulls
FEATURES += ["restaurant_gen"]   # the Fish Restaurant: cooking stations, food, customers
FEATURES += ["farm_gen"]   # the Sea Garden: sea plants you plant, grow, pick and sell
FEATURES += ["aquarium_gen"]   # the Aquarium: tanks of your catches, visitors who pay, a slide for kids
FEATURES += ["rides_gen"]   # kids' rides at the Aquarium (tools/ocean/rides_gen.py)
FEATURES += ["buildings_gen"]   # upgrades of the cabin, the Lighthouse and the Fish Restaurant
FEATURES += ["boss_gen"]   # boss battles: Big Pinch the giant crab, Old Gnasher the giant shark, the Kraken
FEATURES += ["cafe_gen"]   # the Aquarium Café: treats for visitors, open only while a hired worker works there
FEATURES += ["waterpark_gen"]   # the Water Park: a Ferris wheel with sprinklers, a Dolphin Lagoon, guests who pay


def manifests(pack):
    pack.json(BP / "manifest.json", {"format_version": 2, "header": {
        "name": "Fishing Shack (Behavior)", "description": "Start at a fishing shack and catch every fish and sea creature!",
        "uuid": UUIDS["bp"], "version": VERSION, "min_engine_version": [1, 21, 100]},
        "modules": [
            {"type": "data", "uuid": UUIDS["bp_data"], "version": VERSION},
            {"type": "script", "language": "javascript", "uuid": UUIDS["bp_script"], "version": VERSION, "entry": "scripts/main.js"}],
        "dependencies": [{"uuid": UUIDS["rp"], "version": VERSION},
                         {"module_name": "@minecraft/server", "version": "2.11.0"},
                         {"module_name": "@minecraft/server-ui", "version": "2.0.0"}]})
    pack.json(RP / "manifest.json", {"format_version": 2, "header": {
        "name": "Fishing Shack (Resources)", "description": "Fish, sea creatures, the shack and the old boat",
        "uuid": UUIDS["rp"], "version": VERSION, "min_engine_version": [1, 21, 100]},
        "modules": [{"type": "resources", "uuid": UUIDS["rp_res"], "version": VERSION}]})


def main():
    pack = Pack(BP, RP)
    manifests(pack)
    built = []
    for name in FEATURES:
        if not (Path(__file__).resolve().parent / "ocean" / f"{name}.py").exists():
            continue
        mod = importlib.import_module(f"ocean.{name}")
        mod.build(pack)
        built.append(name)
    pack.finish()
    print("built features:", ", ".join(built) or "none")


if __name__ == "__main__":
    main()
