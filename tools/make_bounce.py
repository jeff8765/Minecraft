"""Builds the Trampoline Park add-on (BounceAddon). EVERYTHING in BounceAddon/behavior_pack and resource_pack is made
here: never change it there.

    python tools/make_bounce.py [--check]          (--check: also list water words that are left over)

It is the Water Park's engine with other things to buy:
    tools/park/, ParkAddon/behavior_pack/scripts/   the engine (guests, dollars, stars, desk, robbers, parties), the
                                                    cafeteria, the safety things and the parking lot: used as they are
    tools/bounce/core.py       our words, stars, guests' clothes and jumping poses, laid over the engine's tables
    tools/bounce/parts.py      our blocks, items, mobs, particles
    tools/bounce/things.py     the trampolines (plans, prices, what guests do there)
    tools/bounce/decor.py      the Sock Shop and the decorations
    tools/bounce/scripts/*.js  what our things do (they go to scripts/brains/)

In all these files names begin with "park:" like the engine's. The last step (own_names) turns every "park" name into a
"bounce" name and the Water Park's words into ours (core.WORDS), so both add-ons can be in one world.
"""
import argparse
import json
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bounce import core  # noqa: E402

core.install()                                                      # (before the other modules read the tables)
from bounce import decor, parts, things as rides  # noqa: E402
from park import core_gen, more_models, party, pools_models, winter_gen  # noqa: E402
from park.common import Pack  # noqa: E402
from park.plan import Table  # noqa: E402
from park.things import cafeteria, more, parking, partyroom, pools, security, starter  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "BounceAddon"
ENGINE = ROOT / "ParkAddon" / "behavior_pack" / "scripts"
OURS = ROOT / "tools" / "bounce" / "scripts"
STAGE = ROOT / "_work" / "bounce_stage"
VERSION = [1, 0, 0]
UUIDS = {"bp": "6c0f2f0e-3c55-4a0c-9d0a-7a1b5b0e9c11", "bp_data": "0d2b9f64-6f7e-4b7a-8a35-3c1f6de2a912",
         "bp_script": "b7a4d1c8-91f3-4e0e-a6b2-58d0c7f3e413", "rp": "f1e83a57-2d46-4f9b-b0c4-9e6a2d7b5814",
         "rp_res": "48c6e7b2-a05d-4d31-8f7e-1b9c3a6f0d15"}
NAMES = [                                                           # the engine's names -> ours
    (r'startsWith\("park:"\)', 'startsWith("bounce:")'), (r"ev\.id\.slice\(5\)", "ev.id.slice(7)"),
    (r"\bpark:(?=[a-z])", "bounce:"), (r"\bpark_(?!table\b)(?=[a-z])", "bounce_"), (r"\bparkopen", "bounceopen"), (r"\bparkwinter", "bouncewinter"),
    (r"\b(geometry|animation|controller\.render|controller\.animation|action)\.park\.", r"\1.bounce."), (r"\b(textures|loot_tables)/park/", r"\1/bounce/"),
    (r"\[park\]", "[bounce]"), (r"(?m)^park\.", "bounce."), (r"MADE BY tools/make_park\.py", "MADE BY tools/make_bounce.py"),
]
NOT_OURS = re.compile(r"water|swim|splash|\bpool|\bslide|whale|dolphin|seahorse|beach|lifeguard|\bwet\b", re.I)


def manifests(pack):
    head = lambda name, what, uuid: {"name": name, "description": what, "uuid": uuid, "version": VERSION, "min_engine_version": [1, 21, 100]}
    pack.json(pack.bp / "manifest.json", {"format_version": 2, "header": head(
        "Trampoline Park (Behavior)", "Build and run your own trampoline park! Buy rides with dollars; guests pay to bounce.", UUIDS["bp"]),
        "modules": [{"type": "data", "uuid": UUIDS["bp_data"], "version": VERSION},
                    {"type": "script", "language": "javascript", "uuid": UUIDS["bp_script"], "version": VERSION, "entry": "scripts/main.js"}],
        "dependencies": [{"uuid": UUIDS["rp"], "version": VERSION}, {"module_name": "@minecraft/server", "version": "2.11.0"},
                         {"module_name": "@minecraft/server-ui", "version": "2.0.0"}]})
    pack.json(pack.rp / "manifest.json", {"format_version": 2, "header": head(
        "Trampoline Park (Resources)", "Trampolines, foam, kangaroos and guests for the trampoline park", UUIDS["rp"]),
        "modules": [{"type": "resources", "uuid": UUIDS["rp_res"], "version": VERSION}]})


def copy_scripts(bp, brains, own):
    (bp / "scripts/brains").mkdir(parents=True)
    for f in ENGINE.glob("*.js"):
        if not f.name.endswith("_table.js") and f.name != "brains_index.js":
            shutil.copy2(f, bp / "scripts" / f.name)
    for b in brains:
        shutil.copy2(ENGINE / b, bp / "scripts" / b)
    for f in own:
        shutil.copy2(f, bp / "scripts/brains" / f.name)


def own_names(root):
    for path in [p for p in root.rglob("*") if p.is_file() and p.suffix in (".json", ".js", ".lang")]:
        text = path.read_bytes().decode("utf-8")
        new = text
        for pattern, to in NAMES:
            new = re.sub(pattern, to, new)
        for a, b in core.WORDS:
            new = new.replace(a, b)
        if new != text:
            path.write_bytes(new.encode("utf-8"))
    for folder in sorted((p for p in root.rglob("park") if p.is_dir()), key=lambda p: -len(p.parts)):
        folder.rename(folder.with_name("bounce"))


def sync(src, dest):
    """Make dest the same as src. A file whose content is the same is left alone, time and all: then the test servers and the
    game need not copy it again."""
    here = {p.relative_to(src) for p in src.rglob("*") if p.is_file()}
    for p in {p.relative_to(dest) for p in dest.rglob("*") if p.is_file()} - here:
        (dest / p).unlink()
    for folder in {(dest / p).parent for p in here}:
        folder.mkdir(parents=True, exist_ok=True)

    def one(p):
        new, to = (src / p).read_bytes(), dest / p
        if not to.exists() or to.read_bytes() != new:
            to.write_bytes(new)
            return 1
        return 0
    with ThreadPoolExecutor(8) as ex:
        return sum(ex.map(one, here))


def left_over(root):
    """Lines players may read that still talk about water."""
    out = []
    for path in [*root.rglob("*_table.js"), *root.rglob("*.lang"), *root.rglob("scripts/*.js"), *root.rglob("scripts/brains/*.js")]:
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for words in re.findall(r'"(?:[^"\\]|\\.)*"|`[^`]*`|=.*$' if path.suffix != ".lang" else r"=.*$", line.split("//")[0] if path.suffix == ".js" else line):
                if NOT_OURS.search(words) and " " in words.strip() and "minecraft:" not in words:
                    out.append(f"{path.name}:{n}: {words[:150]}")
    return sorted(set(out))


def build_food(pack):
    """The Cafeteria's add-ons: their counters, treats and pictures come from modules whose other things we do not sell."""
    starter.build(pack), pools_models.build_food(pack), more_models.build_food(pack)
    icons = {f"kit_{t['key']}": t["_icon"] for m in (starter, pools, more) for t in m.THINGS}
    for a in cafeteria.ADDONS:
        name = a["icon"].split("/")[-1]
        if name in icons:
            pack.icon(name, icons[name])


def check_blocks(root):
    """Is every block and picture that the tables name in the packs? (a missing one leaves a hole in a building, without a word)"""
    have = {json.loads(p.read_bytes())["minecraft:block"]["description"]["identifier"] for p in (root / "behavior_pack/blocks").glob("*.json")}
    text = "".join((root / f"behavior_pack/scripts/{n}_table.js").read_text(encoding="utf-8") for n in ("things", "cafeteria"))
    used = set(re.findall(r'\{"(?:k": "[a-z]+", ")?id": "(bounce:[a-z0-9_]+)"', text.split("export const THINGS")[0] + text.split("WING_SPECS")[1].split("\n")[0]))
    assert used and not used - have, f"blocks that do not exist: {used - have}"
    gone = [a["icon"] for a in cafeteria.ADDONS if not (root / "resource_pack" / (a["icon"].replace("/park/", "/bounce/") + ".png")).exists()]
    assert not gone, f"pictures that do not exist: {gone}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    shutil.rmtree(STAGE, ignore_errors=True)
    bp, rp = STAGE / "behavior_pack", STAGE / "resource_pack"
    pack = Pack(bp, rp)
    engine = [cafeteria, security, parking]
    for t in cafeteria.THINGS:
        t["rev"] += 1                                                 # (until 2026-12-28 our add-ons had no counters: build them again)
    things = [*core.checkins(), *rides.THINGS, *cafeteria.THINGS, *security.THINGS, *parking.THINGS, *partyroom.THINGS, *decor.THINGS]
    brains = [b for m in engine for b in getattr(m, "BRAINS", [])]
    own = sorted(OURS.glob("*.js"))
    copy_scripts(bp, brains, own)
    manifests(pack)
    table = Table()
    for t in things:
        table.add(t)
    core_gen.build(pack, table, things)
    party.build(pack)
    pack.text(bp / "scripts/winter_table.js", winter_gen.table_js(things))
    for m in engine:
        if hasattr(m, "build"):
            m.build(pack)
        if hasattr(m, "table_js"):
            pack.text(bp / f"scripts/{m.__name__.split('.')[-1]}_table.js", m.table_js())
    build_food(pack)
    parts.build(pack)
    pack.text(bp / "scripts/bounce_table.js", rides.table_js())
    pack.text(bp / "scripts/brains_index.js", "// MADE BY tools/make_bounce.py: the brain files.\n"
              + "".join(f'import "./{b}";\n' for b in [*brains, *(f"brains/{f.name}" for f in own)]))
    pack.finish()
    own_names(STAGE)
    check_blocks(STAGE)
    for name in ("behavior_pack", "resource_pack"):
        (ADDON / name).mkdir(parents=True, exist_ok=True)
        print(f"{name}: {sync(STAGE / name, ADDON / name)} files changed")
    print(f"{len(things)} things:", ", ".join(t["key"] for t in things))
    print("points one of everything gives before each star:", core.reach(things))
    if args.check:
        print("\n".join(left_over(ADDON)) or "no water words left")


if __name__ == "__main__":
    main()
