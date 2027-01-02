"""Builds the Hamster Habitat add-on (HamsterAddon). EVERYTHING in HamsterAddon/behavior_pack and resource_pack is made here:
never change it there.

    python tools/make_hamster.py

    tools/hamster/rules.py     money, hamsters, robbers, safety things: the numbers and the words
    tools/hamster/rooms.py     the rooms and tubes          tools/hamster/foods.py     what hamsters eat
    tools/hamster/mobs.py      the creatures                tools/hamster/parts.py     blocks, items, pictures
    tools/hamster/scripts/     what everything does
From the Water Park come the helpers (tools/park/common.py, blocks.py, people.py) and four scripts (ENGINE below). Their files say
"park"; the last step (own_names) turns that into "hamster", so all the add-ons can be in one world.
"""
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pack_version  # noqa: E402
from hamster import foods, me, mobs, parts, render, rooms, rules, toys  # noqa: E402
from park.common import Pack  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "HamsterAddon"
ENGINE = ROOT / "ParkAddon" / "behavior_pack" / "scripts"
OURS = ROOT / "tools" / "hamster" / "scripts"
STAGE = ROOT / "_work" / "hamster_stage"
UUIDS = {"bp": "a3c1d7e2-5b84-4f0e-9a6d-2e7f1c0b8d31", "bp_data": "5e9f2b16-7c3a-4d58-8b1e-94a0d6c2f732", "bp_script": "c80b4a6f-1d2e-4793-b5fa-6d3e9c7a0833",
         "rp": "17d6e3b9-a0c4-4b2f-8e75-f3b8a1d5c634", "rp_res": "e24a9c05-6f1b-4c8d-a3d7-0b5e8f2c1935"}
NAMES = [(r'startsWith\("park:"\)', 'startsWith("hamster:")'), (r"ev\.id\.slice\(5\)", "ev.id.slice(8)"), (r"\bpark:(?=[a-z])", "hamster:"), (r"\bpark_(?!table\b)(?=[a-z])", "hamster_"), (r"\bparkland\b", "hamsterland"),
         (r"\b(geometry|animation|controller\.render|controller\.animation|action)\.park\.", r"\1.hamster."), (r"\b(textures|loot_tables)/park/", r"\1/hamster/"), (r"\[park\]", "[hamster]"), (r"\bwater_park\b", "hamster_habitat")]


def manifests(pack, VERSION):
    head = lambda name, what, uuid: {"name": name, "description": what, "uuid": uuid, "version": VERSION, "min_engine_version": [1, 21, 100]}
    pack.json(pack.bp / "manifest.json", {"format_version": 2, "header": head("Hamster Habitat (Behavior)", "Build a giant hamster home out of rooms and tubes, look after your hamsters, and keep the robbers out!", UUIDS["bp"]),
        "modules": [{"type": "data", "uuid": UUIDS["bp_data"], "version": VERSION}, {"type": "script", "language": "javascript", "uuid": UUIDS["bp_script"], "version": VERSION, "entry": "scripts/main.js"}],
        "dependencies": [{"uuid": UUIDS["rp"], "version": VERSION}, {"module_name": "@minecraft/server", "version": "2.11.0"}, {"module_name": "@minecraft/server-ui", "version": "2.0.0"}]})
    pack.json(pack.rp / "manifest.json", {"format_version": 2, "header": head("Hamster Habitat (Resources)", "Hamsters, tubes, snacks and robbers for the Hamster Habitat", UUIDS["rp"]),
        "modules": [{"type": "resources", "uuid": UUIDS["rp_res"], "version": VERSION}]})


def cut(text, start, end):
    """Take out everything from the words `start` up to the words `end`."""
    a, b = text.index(start), text.index(end)
    assert a < b
    return text[:a] + text[b:]


def engine_scripts(out):
    for name in ("util.js", "ui.js", "commands.js"):
        shutil.copy2(ENGINE / name, out / name)
    land = (ENGINE / "land.js").read_text(encoding="utf-8")
    land = cut(land, "/** While somebody is near the park", "// ------------------------------------------------------------------------------- looking")
    for a, b in ((r'import { PARK } from "./park_table.js";', 'import { RULES as PARK } from "./table.js";'), ('import { WINTER } from "./winter_table.js";\n', ""), ("So much room for a water park", "So much room for hamsters"),
                 ("You already have a park. Its land stays as it is.", "You already have a habitat. Its land stays as it is."), ("Room to build.", "Room to build (made from the Water Park's land.js by tools/make_hamster.py).")):
        assert a in land, f"the Water Park's land.js has changed: {a}"
        land = land.replace(a, b)
    (out / "land.js").write_text(land, encoding="utf-8")


def table_js():
    palette, room_rows, (hall,), toy_rows = rooms.table([toys.hall()], toys.TOYS)
    seen = {f"hamster:{k}" for k in ("home_kit", "handbook", "sponge", "hammer", "blaster", "glass")}
    parts_ = {"RULES": {**rules.RULES, "PACK": foods.PACK, "SIZE": rooms.SIZE, "HIGH": rooms.HIGH, "STEP": rooms.STEP, "UP": rooms.UP}, "PALETTE": palette, "ROOMS": room_rows, "HALL": hall, "TOYS": toy_rows, "PHONE": rules.PHONE, "PLAY": rules.PLAY, "TEXTS": rules.TEXTS, "TUBES": rooms.TUBES, "GROW": rooms.GROW,
              "HAMSTERS": [{k: v for k, v in h.items() if k in ("key", "name", "price", "bonus", "what")} for h in rules.HAMSTERS], "GUARDS": [{k: v for k, v in g.items() if k not in ("main", "belly", "pattern")} for g in rules.GUARDS],
              "LOOK": {lk["key"]: i for i, lk in enumerate(mobs.LOOKS)}, "POSES": {p: i for i, p in enumerate(rules.POSES)}, "MAN_POSES": {p: i for i, p in enumerate(rules.MAN_POSES)}, "NAMES": rules.NAMES,
              "ODD": rules.ODD, "ANOMALIES": [{**{k: a[k] for k in ("key", "tell", "name", "like", "what") if k in a}, "icon": {"color": f"look_{a['key']}", "name": "odd_name", "item": f"odd_{a['key']}"}[a["tell"]], "item": rules.ODD_ITEMS.index(a["key"]) + 1 if a["tell"] == "item" else 0} for a in rules.ANOMALIES],
              "ROBBERS": [{**{k: v for k, v in r.items() if k != "looks"}, "looks": [next(i for i, m in enumerate(mobs.MEN) if m["key"] == n) for n in r["looks"]]} for r in rules.ROBBERS], "UNSEEN": mobs.UNSEEN, "CALL": rules.CALL, "SPIRAL": rules.SPIRAL,
              "SAY": rules.SAY, "SAFETY": rules.SAFETY, "DOORS": rules.DOORS, "FOODS": foods.FOODS, "FOOD_GROUPS": [dict(key=k, name=n, what=w, meal=k in foods.MEAL) for k, n, w in foods.GROUPS], "VANILLA": {f"minecraft:{k}": v for k, v in foods.VANILLA.items()},
              "ITEMS": sorted(seen)}
    return "// MADE BY tools/make_hamster.py from tools/hamster/*.py: change it there.\n" + "".join(f"export const {k} = {json.dumps(v, separators=(',', ':'))};\n" for k, v in parts_.items())


def own_names(root):
    for path in [p for p in root.rglob("*") if p.is_file() and p.suffix in (".json", ".js", ".lang")]:
        text = path.read_bytes().decode("utf-8")
        new = text
        for pattern, to in NAMES:
            new = re.sub(pattern, to, new)
        if new != text:
            path.write_bytes(new.encode("utf-8"))
    for folder in sorted((p for p in root.rglob("park") if p.is_dir()), key=lambda p: -len(p.parts)):
        folder.rename(folder.with_name("hamster"))


def sync(src, dest):
    """Make dest the same as src; a file that did not change keeps its time (so nothing has to copy it again)."""
    here = {p.relative_to(src) for p in src.rglob("*") if p.is_file()}
    for p in {p.relative_to(dest) for p in dest.rglob("*") if p.is_file()} - here:
        (dest / p).unlink()
    n = 0
    for p in here:
        new, to = (src / p).read_bytes(), dest / p
        if not to.exists() or to.read_bytes() != new:
            to.parent.mkdir(parents=True, exist_ok=True)
            to.write_bytes(new)
            n += 1
    return n


def check(root):
    """Is every block, picture and item the scripts name really in the packs?"""
    have = {json.loads(p.read_bytes())["minecraft:block"]["description"]["identifier"] for p in (root / "behavior_pack/blocks").glob("*.json")}
    used = {(b if isinstance(b, str) else b["id"]) for r in [*rooms.ROOMS, toys.hall(), *toys.TOYS] for b, *_ in r["blocks"]} | {b for t in rooms.TUBES for x in (t["glass"], t["floor"], t["slab"]) for b in ([x] if isinstance(x, str) else x)}
    gone = {u for u in used if u.startswith("hamster:")} - have
    assert not gone, f"blocks that do not exist: {gone}"
    text = "".join(p.read_text(encoding="utf-8") for p in (root / "behavior_pack/scripts").glob("*.js"))
    for pic in set(re.findall(r'textures/hamster/items/([a-z0-9_]+)"', text)):
        assert (root / f"resource_pack/textures/hamster/items/{pic}.png").exists(), f"no picture {pic}"


def main():
    rooms.check(), foods.check(), toys.check()
    shutil.rmtree(STAGE, ignore_errors=True)
    pack = Pack(STAGE / "behavior_pack", STAGE / "resource_pack")
    out = pack.bp / "scripts"
    out.mkdir(parents=True)
    engine_scripts(out)
    for f in OURS.glob("*.js"):
        assert not (out / f.name).exists(), f.name
        shutil.copy2(f, out / f.name)
    pack.text(out / "table.js", table_js())
    foods.build(pack), mobs.build(pack), me.build(pack), parts.build(pack)
    icon = render.hamster_picture(0, size=128, model=mobs.hamster_model(), bg=(143, 211, 255, 255))
    for root in (pack.bp, pack.rp):
        icon.save(root / "pack_icon.png")
    pack.finish()
    own_names(STAGE)
    check(STAGE)
    number = pack_version.version("HamsterHabitat", STAGE)
    manifests(pack, number)
    print("version", ".".join(map(str, number)))
    for name in ("behavior_pack", "resource_pack"):
        (ADDON / name).mkdir(parents=True, exist_ok=True)
        print(f"{name}: {sync(STAGE / name, ADDON / name)} files changed")
    print(f"{len(rooms.ROOMS)} rooms, {len(toys.TOYS)} toys, {len(rooms.TUBES)} tubes, {len(rules.HAMSTERS)} hamsters, {len(rules.ANOMALIES)} anomalies, {len(foods.FOODS)} foods, {len(rules.SAFETY)} safety things")


if __name__ == "__main__":
    main()
