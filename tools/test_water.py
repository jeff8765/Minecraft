"""Checks End Lakes (teal End Water) in a local Bedrock Dedicated Server.

Part 1 generates End terrain in a few spots (seed 20261031) and checks that:
- the add-on loads with no content-log errors or warnings from the lake files
- lakes appear on the outer islands (how many, how big) and never on the main island (and the
  lake rules use the same "outside x/z 600" test as the Voidwood groves)
- no lake leaks: every water block is still (not flowing) and has water or a solid block on all
  four sides and underneath, and each lake holds exactly the water it was built with
- no magma or bubble columns under the water (the normal game adds those under deep water)
- no lake is on or inside an Endstone Mountain (one test area is a whole mountain range)
- scooping a "bucket" out of every lake doesn't start a leak, and the lake fills back up

Part 2 is a little lab: it builds a flat slab of End stone high in the sky and asks the game to
place lakes on it, to check things that depend on luck in real terrain:
- every lake design fits, holds its water and sits one block below the ground
- a lake is refused when anything else is in its way (a tree, moss, Void Stone, a village
  block, another lake...), even one block, even deep down under the water
- in the worst spots (thin ground, a cliff edge, a pit next to it) water still can't get out
- nothing is built at y = 250, where a lake rule sends a lake to say "not here"
- a village house, lamp post or street placed right next to a lake afterwards doesn't let water out
Last, it asks the End Finder for a lake (/function end_lake) and checks the spot it picks.

It can't see colours. The teal comes from the resource pack (biomes/the_end.client_biome.json
and fogs/the_end_fog_setting.json); this test only checks those files are in place and readable.

Usage: python tools/test_water.py [path-to-server-folder] [port]
(Default server folder is ./server_water, port 19250, world "WaterTest".)
Picture legend: ~ water  : Glimmer Sand  . End stone  , End moss  # Void Stone  L log  * leaves
"""
import json
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bds import Server, ROOT  # noqa: E402
import mcstructure  # noqa: E402

ADDON = ROOT / "EndAddon"
HELPER = ROOT / "tools" / "test_water_pack"
E = "execute in the_end run "

SIZE = 160  # 10 x 10 chunks (the server allows at most 100 chunks per ticking area, and 10 areas)
MAIN = [("main_nw", -160, -160), ("main_ne", 0, -160), ("main_sw", -160, 0), ("main_se", 0, 0)]
OUTER = [("plains", 672, 672), ("west", -1248, -64), ("north", -64, -1248), ("south", -64, 1104),
         ("peak", -1136, -168), ("sw", -1040, 896)]
# "plains" is End Plains (grass). "peak" is a whole Endstone Mountain range (its middle is PEAK,
# the same in every world; a range reaches PEAK_CLEAR blocks from it, and no lake water may be that close). The others are a mix.
PEAK, PEAK_CLEAR = (-1056, -87), 80
HAVE_MOUNTAINS = (ADDON / "behavior_pack/feature_rules/end_mountain_rule.json").exists()

# Solid blocks that hold water in just as well as Glimmer Sand does (if a village wall or a
# lamp post ends up on a lake's shore). Anything else next to lake water counts as a leak.
SOLID = {"minecraft:end_stone", "minecraft:end_bricks", "minecraft:purpur_block", "minecraft:purpur_pillar",
         "endx:endurn_bricks", "endx:endurn_block", "endx:voidwood_planks", "endx:voidwood_log",
         "endx:end_moss", "endx:end_grass", "endx:void_stone", "endx:villager_heart", "endx:golem_heart",
         "minecraft:obsidian"}
PLAINS = ["endx:end_grass", "endx:end_grass_tuft", "endx:tall_end_grass", "endx:starbloom"]
HAVE_PLAINS = (ADDON / "behavior_pack/blocks/end_grass.json").exists()
MINE = ("lake", "glimmer", "water", "the_end.client_biome", "fog_the_end", "the_end_fog", "magma")


class WaterServer(Server):
    """A test server that loads a frozen copy of the add-on plus the water test helper pack."""

    def __init__(self, server_dir, addon, world, port):
        super().__init__(server_dir, world=world, port=port, test_pack=False)
        self.addon = Path(addon)

    def setup(self):
        packs = self.dir / "behavior_packs"
        for pack, kind in [("behavior_pack", "behavior_packs"), ("resource_pack", "resource_packs")]:
            dest = self.dir / kind / f"EndAdventures_{pack[:1].upper()}P"
            shutil.rmtree(dest, ignore_errors=True)
            shutil.copytree(self.addon / pack, dest)
        shutil.rmtree(packs / "EndAdventures_TEST", ignore_errors=True)
        helper = packs / "EndAdventures_WATERTEST"
        shutil.rmtree(helper, ignore_errors=True)
        shutil.copytree(HELPER, helper)
        world = self.dir / "worlds" / self.world
        shutil.rmtree(world, ignore_errors=True)
        world.mkdir(parents=True)
        for pack, fname, extra in [("behavior_pack", "world_behavior_packs.json", [HELPER]),
                                   ("resource_pack", "world_resource_packs.json", [])]:
            mans = [json.loads((p / "manifest.json").read_text()) for p in [self.addon / pack] + extra]
            (world / fname).write_text(json.dumps(
                [{"pack_id": m["header"]["uuid"], "version": m["header"]["version"]} for m in mans]))
        props = (self.dir / "server.properties").read_text()
        settings = {
            "level-name": self.world, "level-seed": self.seed, "server-port": str(self.port),
            "server-portv6": str(self.port + 1), "enable-lan-visibility": "false",
            "content-log-console-output-enabled": "true", "content-log-file-enabled": "true", "online-mode": "true",
        }
        for k, v in settings.items():
            props = re.sub(rf"^{k}=.*$", f"{k}={v}", props, flags=re.M)
        (self.dir / "server.properties").write_text(props)

    def ask(self, event, message, timeout=180):
        """Ask the helper pack something; returns {tag: [words...]} from its "@@" lines."""
        got = {}
        for line in self.script(f"endxwater:{event}", message, timeout=timeout):
            tag, _, rest = line.partition(" ")
            if tag == "ERR":
                raise RuntimeError(f"helper error for {event} {message}: {rest}")
            got.setdefault(tag, []).extend(rest.split())
        if "END" not in got:
            raise RuntimeError(f"no answer from the helper pack for {event} {message}")
        return got

    def rows(self, event, message):
        """Like ask(), but keeps the lines whole (for pictures)."""
        return [l for l in self.script(f"endxwater:{event}", message, timeout=120) if l != "END"]

    def run(self, command):
        ok, text = self.cmd(E + command)
        assert ok or "0 blocks filled" in text, f"{command}: {text}"  # a fill that changes nothing is fine
        return text

    def wait_loaded(self, areas, size=SIZE):
        points = []
        for _, x, z in areas:
            for px, pz in [(x, z), (x + size - 1, z), (x, z + size - 1), (x + size - 1, z + size - 1), (x + size // 2, z + size // 2)]:
                points += [px, pz]
        end = time.time() + 400
        while time.time() < end:
            time.sleep(5)
            got = self.ask("loaded", " ".join(map(str, points))).get("LOADED", ["0", "1"])
            if got[0] == got[1]:
                return
        raise RuntimeError("The End did not finish loading")

    def generate(self, areas):
        for name, x, z in areas:
            self.run(f"tickingarea add {x} 0 {z} {x + SIZE - 1} 255 {z + SIZE - 1} {name}")
        self.wait_loaded(areas)
        time.sleep(30)  # let trees, villages and lakes finish placing


def box(area):
    _, x, z = area
    return f"{x} {z} {x + SIZE - 1} {z + SIZE - 1}"


def count_blocks(s, where, types):
    got = s.ask("count", f"{where} {' '.join(types)}").get("COUNT", [])
    return {got[i]: int(got[i + 1]) for i in range(0, len(got), 2)}


def water_in(s, where):
    """[(x, y, z, flowing, depth, sides)] for every water block in the box "x1 z1 x2 z2", and a
    list of odd things: blocks that aren't water but have water inside them (like bubbles).
    sides says what's east, west, south, north and below the block: 0 water, 1 Glimmer Sand,
    2 another solid block (see SOLID), 3 air, 4 not loaded, 5 something that isn't solid."""
    got = s.ask("water", where)
    not_solid = set()  # places next to water where there's a block that might let water through
    for word in got.get("N", []):
        kind, x, y, z = word.split(",")
        if kind not in SOLID:
            not_solid.add((int(x), int(y), int(z)))
    step = [(1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0)]
    blocks = []
    for word in got.get("W", []):
        x, y, z, flowing, depth, sides = word.split(",")
        x, y, z = int(x), int(y), int(z)
        sides = "".join("5" if c == "2" and (x + dx, y + dy, z + dz) in not_solid else c
                        for c, (dx, dy, dz) in zip(sides, step))
        blocks.append((x, y, z, int(flowing), int(depth), sides))
    return blocks, got.get("ODD", [])


def leaky(b):
    """Is this water block moving, or next to something water could run out through?"""
    return bool(b[3] or b[4] or set(b[5]) - set("012"))


def sand_in(s, where):
    return [tuple(map(int, w.split(","))) for w in s.ask("sand", where).get("S", [])]


def group_lakes(water):
    """Splits water blocks into lakes: columns of water that touch (corners count) are one lake."""
    columns = {}
    for b in water:
        columns.setdefault((b[0], b[2]), []).append(b)
    lakes, todo = [], set(columns)
    while todo:
        stack, cells = [todo.pop()], []
        while stack:
            c = stack.pop()
            cells.append(c)
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    n = (c[0] + dx, c[1] + dz)
                    if n in todo:
                        todo.remove(n)
                        stack.append(n)
        lakes.append({c: columns[c] for c in cells})
    return lakes


def designs():
    """What the generator built: {design name: (blocks of water, how far the bowl's bottom is
    below the top of the ground)}. The second number is read from the lake rule."""
    found = {}
    for f in sorted((ADDON / "behavior_pack/structures/endx").glob("lake_*.mcstructure")):
        nbt = mcstructure.loads(f.read_bytes())["structure"]
        palette = nbt["palette"]["default"]["block_palette"]
        water = [i for i, b in enumerate(palette) if b["name"] == "minecraft:water"]
        name = f.stem.replace("lake_", "")
        rule = json.loads((ADDON / f"behavior_pack/feature_rules/end_lake_{name.split('_')[0]}_rule.json").read_text())
        sink = int(re.search(r"- (\d+) : 250", rule["minecraft:feature_rules"]["distribution"]["y"]).group(1))
        found[name] = (sum(1 for i in nbt["block_indices"][0] if i in water), sink)
    return found


def check_pack_files(problems):
    """The colour files can't be tested in a server, so at least check they're where the game looks."""
    rp = ADDON / "resource_pack"
    biome = json.loads((rp / "biomes/the_end.client_biome.json").read_text())
    comp = biome["minecraft:client_biome"]["components"]
    water = comp["minecraft:water_appearance"]
    fog = json.loads((rp / "fogs/the_end_fog_setting.json").read_text())["minecraft:fog_settings"]
    print(f"client biome: {biome['minecraft:client_biome']['description']['identifier']}, "
          f"water surface_color {water['surface_color']}, opacity {water.get('surface_opacity')}")
    print(f"fog: {fog['description']['identifier']}, under-water colour {fog['distance']['water']['fog_color']}")
    if biome["minecraft:client_biome"]["description"]["identifier"] != "minecraft:the_end":
        problems.append("client biome file is not for minecraft:the_end")
    if comp["minecraft:fog_appearance"]["fog_identifier"] != fog["description"]["identifier"]:
        problems.append("the End's fog name and our fog file don't match")
    if not (rp / "textures/blocks/glimmer_sand.png").exists():
        problems.append("missing textures/blocks/glimmer_sand.png")
    for f, word in [("textures/terrain_texture.json", "endx_glimmer_sand"), ("blocks.json", "endx:glimmer_sand"),
                    ("texts/en_US.lang", "tile.endx:glimmer_sand.name")]:
        if word not in (rp / f).read_text(encoding="utf-8"):
            problems.append(f"{f} has no {word}")


def short(words):
    """endx:voidwood_leaves=19 -> leaves 19"""
    return ", ".join(f"{w.split('=')[0].split(':')[1].replace('voidwood_', '').replace('void_', '')} {w.split('=')[1]}"
                     for w in words)


# ---------------------------------------------------------------- part 1: real terrain

def look_at_terrain(s, problems):
    sizes = {}
    for name, (water, _) in designs().items():
        sizes.setdefault(water, []).append(name)

    print("\n=== MAIN ISLAND (must have no lakes) ===")
    # The rules: each must start with the same "outside x/z 600" test as the Voidwood groves.
    rules = {f.stem: json.loads(f.read_text())["minecraft:feature_rules"]
             for f in sorted((ADDON / "behavior_pack/feature_rules").glob("end_lake_*_rule.json"))}
    grove = json.loads((ADDON / "behavior_pack/feature_rules/voidwood_grove_rule.json").read_text())
    outside = "(math.abs(variable.worldx) > 600 || math.abs(variable.worldz) > 600)"
    tries = 0.0
    for name, rule in rules.items():
        y = rule["distribution"]["y"]
        chance = rule["distribution"]["scatter_chance"]
        tries += len(MAIN) * 100 * chance["numerator"] / chance["denominator"]
        if f"{outside} && " not in y or ": 250" not in y:
            problems.append(f"{name}: the y line doesn't have the main-island test")
        if HAVE_MOUNTAINS and "t.endx_no_mountain && " not in y:
            problems.append(f"{name}: the y line doesn't have the mountain test")
    if outside not in grove["minecraft:feature_rules"]["distribution"]["y"]:
        problems.append("the Voidwood grove rule no longer uses the main-island test the lakes copy")
    print(f"{len(rules)} lake rules, all with the main-island test; in these {len(MAIN) * 100} chunks they get about {tries:.0f} tries")
    for area in MAIN:
        n = count_blocks(s, box(area), ["minecraft:water", "minecraft:flowing_water", "endx:glimmer_sand", "minecraft:end_stone"])
        print(f"{area[0]:8s} water {n['minecraft:water'] + n['minecraft:flowing_water']}, "
              f"glimmer sand {n['endx:glimmer_sand']}, end stone {n['minecraft:end_stone']}")
        if n["minecraft:water"] + n["minecraft:flowing_water"] + n["endx:glimmer_sand"]:
            problems.append(f"lake blocks on the main island ({area[0]})")
        if not n["minecraft:end_stone"]:
            problems.append(f"main island did not generate ({area[0]})")

    print("\n=== LAKES ON THE OUTER ISLANDS (each area is 160 x 160 blocks = 100 chunks) ===")
    all_lakes = []
    for area in OUTER:
        (water, odd), sand = water_in(s, box(area)), sand_in(s, box(area))
        lakes = group_lakes(water)
        n = count_blocks(s, box(area), ["minecraft:end_stone", "minecraft:magma", "minecraft:bubble_column"])
        print(f"{area[0]:6s} {len(lakes)} lakes, {len(water)} water blocks, {len(sand)} Glimmer Sand, "
              f"{n['minecraft:end_stone']} End stone, {n['minecraft:magma']} magma")
        if n["minecraft:magma"] + n["minecraft:bubble_column"] or odd:
            # the normal game grows magma under deep water; our pack switches that off in The End
            problems.append(f"{area[0]}: {n['minecraft:magma']} magma blocks, {n['minecraft:bubble_column']} bubble columns {' '.join(odd[:3])}")
        _, ax, az = area

        def near_edge(x, z, d):
            return x < ax + d or x > ax + SIZE - 1 - d or z < az + d or z > az + SIZE - 1 - d

        used_sand = set()
        for cols in lakes:
            blocks = [b for col in cols.values() for b in col]
            xs, ys, zs = [b[0] for b in blocks], [b[1] for b in blocks], [b[2] for b in blocks]
            lake = {
                "area": area[0], "x": (min(xs) + max(xs)) // 2, "z": (min(zs) + max(zs)) // 2,
                "top": max(ys), "bottom": min(ys), "x1": min(xs), "x2": max(xs), "z1": min(zs), "z2": max(zs),
                "surface": len(cols), "water": len(blocks), "bad": [],
                "design": "/".join(sizes.get(len(blocks), ["?"])),
                # at the edge of the generated area we can't see the whole lake, so don't judge it
                "cut_off": near_edge(min(xs), min(zs), 4) or near_edge(max(xs), max(zs), 4),
            }
            near = [p for p in sand if lake["x1"] - 3 <= p[0] <= lake["x2"] + 3 and lake["z1"] - 3 <= p[2] <= lake["z2"] + 3
                    and lake["bottom"] - 1 <= p[1] <= lake["top"]]
            used_sand.update(near)
            lake["sand"] = len(near)
            all_lakes.append(lake)
            if lake["cut_off"]:
                continue
            # 1. leaks
            flowing = [b for b in blocks if b[3] or b[4]]
            open_sides = [b for b in blocks if set(b[5]) - set("012")]
            uneven = [c for c, col in cols.items() if max(b[1] for b in col) != lake["top"]
                      or len(col) != max(b[1] for b in col) - min(b[1] for b in col) + 1]
            lake["touched"] = len([b for b in blocks if "2" in b[5]])
            if flowing:
                lake["bad"].append(f"{len(flowing)} flowing water blocks")
            if open_sides:
                lake["bad"].append(f"{len(open_sides)} water blocks not sealed, e.g. {open_sides[0]}")
            if uneven:
                lake["bad"].append(f"{len(uneven)} columns where the water isn't level")
            if len(blocks) not in sizes and not lake["touched"]:
                lake["bad"].append(f"holds {len(blocks)} water blocks, which is none of the designs {sorted(sizes)}")
            # 2. the bowl should be inside the island. A cave dug next to a lake later on can
            #    uncover a bit of the bowl (it still holds water); most of it showing is a problem.
            showing = [p for p in near if p[3] & 1 or (p[3] & 2 and p[1] < lake["top"])]
            lake["showing"] = len(showing)
            lake["raised_rim"] = len([p for p in near if p[3] & 2 and p[1] == lake["top"]])
            lake["rim"] = len([p for p in near if p[1] == lake["top"]])
            if len(showing) > len(near) // 4:
                lake["bad"].append(f"{len(showing)} of {len(near)} Glimmer Sand blocks hang in the air, e.g. {showing[0][:3]}")
            # 3. where it is
            if abs(lake["x"]) <= 612 and abs(lake["z"]) <= 612:
                lake["bad"].append("too close to the main island")
            # 4. what's above the lake. Trees that grow next to a lake afterwards can hang leaves and
            #    vines over it, or stand on its beach (a tree puts a moss block under its trunk).
            #    End stone can't arrive afterwards, so End stone just above the water or beach
            #    would mean the lake wasn't built whole.
            over = s.ask("over", f"{lake['x1'] - 3} {lake['z1'] - 3} {lake['x2'] + 3} {lake['z2'] + 3} {lake['top']}")
            lake["over"] = over.get("LOW", []) + over.get("HIGH", [])
            wrong = [w for w in over.get("LOW", []) if w.startswith("minecraft:end_stone")]
            if wrong:
                lake["bad"].append(f"End stone is left in the space the lake cleared: {' '.join(wrong)}")
            #    End stone higher up means the lake is under rock: built inside a mountain, whose
            #    rock the game's height map doesn't see.
            roof = [w for w in over.get("HIGH", []) if w.startswith("minecraft:end_stone")]
            if roof:
                lake["bad"].append(f"the lake is buried under End stone (inside a mountain?): {' '.join(roof)}")
            if HAVE_MOUNTAINS and max(abs(lake["x"] - PEAK[0]), abs(lake["z"] - PEAK[1])) < 200:
                far = min(((x - PEAK[0]) ** 2 + (z - PEAK[1]) ** 2) ** 0.5 for x, z in cols)
                lake["from_peak"] = far
                if far < PEAK_CLEAR:
                    lake["bad"].append(f"on the mountain: only {far:.0f} blocks from the middle of the range")
        orphans = [p for p in sand if p not in used_sand and not near_edge(p[0], p[2], 12)]
        if orphans:
            problems.append(f"{len(orphans)} Glimmer Sand blocks in {area[0]} that aren't part of a lake, e.g. {orphans[0][:3]}")

    if HAVE_MOUNTAINS:
        # is the mountain really there? (rock well above the islands' normal height)
        x, z = PEAK
        rock = s.ask("box", f"{x - 3} 85 {z - 3} {x + 3} 140 {z + 3}").get("BOX", [])
        close = sorted(l["from_peak"] for l in all_lakes if "from_peak" in l)
        print(f"\nmountain at x={x} z={z}: {' '.join(rock) or 'NO ROCK'} above y=85 in its middle; nearest lake water "
              f"{f'{close[0]:.0f} blocks away' if close else 'not in these areas'} (must be {PEAK_CLEAR} or more)")
        if not any(w.startswith("minecraft:end_stone") for w in rock):
            problems.append("the test mountain didn't generate, so the mountain check proves nothing")

    whole = [l for l in all_lakes if not l["cut_off"]]
    print(f"\n{len(all_lakes)} lakes in {len(OUTER) * 100} chunks "
          f"({len(all_lakes) - len(whole)} at the edge of a test area, counted but not inspected)")
    print("(top = blocks of water on the surface; raised rim = beach blocks standing above the ground next to")
    print(" them; in a cave = bowl blocks a cave has uncovered; touched = water blocks next to someone else's block)")
    print(f"{'area':6s} {'x':>6s} {'y':>4s} {'z':>6s} {'size':>6s} {'top':>4s} {'water':>6s} {'deep':>5s} {'sand':>5s} "
          f"{'raised rim':>11s} {'in a cave':>10s} {'touched':>8s}  {'design':17s} above it")
    for l in all_lakes:
        size = f"{l['x2'] - l['x1'] + 1}x{l['z2'] - l['z1'] + 1}"
        note = "(edge of test area)" if l["cut_off"] else short(l.get("over", [])) or "-"
        rim = "" if l["cut_off"] else f"{l['raised_rim']}/{l['rim']}"
        print(f"{l['area']:6s} {l['x']:6d} {l['top']:4d} {l['z']:6d} {size:>6s} {l['surface']:4d} {l['water']:6d} "
              f"{l['top'] - l['bottom'] + 1:5d} {l['sand']:5d} {rim:>11s} {l.get('showing', ''):>10} {l.get('touched', ''):>8}  "
              f"{l['design']:17s} {note}")
        for b in l["bad"]:
            print(f"       PROBLEM: {b}")
            problems.append(f"lake at {l['x']} {l['top']} {l['z']}: {b}")
    if not whole:
        problems.append("no whole lakes generated in the test areas")

    # Pictures of one lake of each size
    shown = set()
    for l in whole:
        kind = l["design"].split("_")[0]
        if kind in shown:
            continue
        shown.add(kind)
        print(f"\n--- {kind} lake at x={l['x']} y={l['top']} z={l['z']} (from above, then a side view through the middle) ---")
        for row in s.rows("map", f"{l['x1'] - 6} {l['z1'] - 6} {l['x2'] + 6} {l['z2'] + 6} {l['top'] + 30}"):
            print("  " + row)
        for row in s.rows("slice", f"{l['x1'] - 6} {l['x2'] + 6} {l['z']} {l['bottom'] - 4} {l['top'] + 4}"):
            print("  " + row)

    # Bucket test: scoop one block out of each lake, wait, and look again.
    print("\n=== BUCKET TEST (scoop one block of water from every lake, then wait) ===")
    before = {a[0]: len(water_in(s, box(a))[0]) for a in OUTER}
    scooped = 0
    for l in whole:
        scooped += s.ask("scoop", f"{l['x']} {l['top']} {l['z']}").get("SCOOP", [""])[0] == "ok"
    time.sleep(20)
    leaks = 0
    for area in OUTER:
        water, _ = water_in(s, box(area))
        _, ax, az = area
        inside = [b for b in water if ax + 4 <= b[0] <= ax + SIZE - 5 and az + 4 <= b[2] <= az + SIZE - 5]
        bad = [b for b in inside if leaky(b)]
        leaks += len(bad)
        print(f"{area[0]:6s} water blocks before {before[area[0]]}, after {len(water)}, flowing or unsealed {len(bad)}")
        if len(water) != before[area[0]]:
            problems.append(f"{area[0]}: water changed after scooping ({before[area[0]]} -> {len(water)} blocks)")
    print(f"scooped {scooped} lakes; {leaks} flowing or unsealed water blocks afterwards")
    if leaks:
        problems.append(f"{leaks} flowing or unsealed water blocks after the bucket test")
    return all_lakes


# ---------------------------------------------------------------- part 2: the lab

# A flat slab of End stone high above the main island (inside the "main_se" area, which is
# already loaded). Lakes are placed in the middle of it.
LAB = dict(x1=40, x2=71, z1=40, z2=71, bottom=200, top=209)
MID = (56, 56)
LAB_BOX = "24 24 87 87"  # the slab and a wide margin around it


def new_slab(s, bottom=LAB["bottom"]):
    s.run(f"fill {LAB['x1'] - 8} 190 {LAB['z1'] - 8} {LAB['x2'] + 8} 199 {LAB['z2'] + 8} air")
    s.run(f"fill {LAB['x1'] - 8} 200 {LAB['z1'] - 8} {LAB['x2'] + 8} 205 {LAB['z2'] + 8} air")
    s.run(f"fill {LAB['x1'] - 8} 206 {LAB['z1'] - 8} {LAB['x2'] + 8} 216 {LAB['z2'] + 8} air")
    s.run(f"fill {LAB['x1']} {bottom} {LAB['z1']} {LAB['x2']} {LAB['top']} {LAB['z2']} end_stone")


def place(s, design, sink, x=MID[0], z=MID[1]):
    """Ask the game to put a lake where a lake rule would: its bottom `sink` below the top of the ground."""
    got = s.ask("place", f"endx:end_lake_{design} {x} {LAB['top'] + 1 - sink} {z}").get("PLACE", ["no"])
    return got[0] == "yes", " ".join(got[1:])[:90]


def lab(s, problems):
    built = designs()
    print("\n=== LAB 1: every lake design on flat ground ===")
    for design, (want, sink) in built.items():
        new_slab(s)
        ok, why = place(s, design, sink)
        time.sleep(1)
        water, odd = water_in(s, LAB_BOX)
        tops = {b[1] for b in water}
        bad = [b for b in water if leaky(b) or set(b[5]) - set("01")]
        fine = ok and len(water) == want and not bad and not odd and max(tops) == LAB["top"] - 1
        print(f"{design:9s} placed {'yes' if ok else 'NO ' + why}, {len(water)} water blocks (built with {want}), "
              f"water top {LAB['top'] - max(tops) if tops else '?'} below the ground, "
              f"{len(bad)} not sealed by water or Glimmer Sand  {'ok' if fine else 'PROBLEM'}")
        if not fine:
            problems.append(f"lab: design {design} did not come out right on flat ground")

    design = "medium_1"
    want, sink = built[design]
    floor = LAB["top"] + 1 - sink   # the bowl's bottom layer (its End stone coat)
    ground = ["endx:end_moss", "endx:void_stone", "endx:endurn_bricks", "endx:voidwood_planks", "minecraft:end_bricks",
              "minecraft:purpur_block", "minecraft:obsidian", "endx:voidwood_log", "endx:glimmer_sand", "minecraft:water"]
    standing = ["endx:voidwood_log", "endx:voidwood_leaves", "minecraft:chorus_plant", "endx:void_crystal",
                "minecraft:purpur_block", "endx:endurn_bricks"]
    spots = [(b, y, where) for b in ground for y, where in [(LAB["top"], "top of the ground"), (LAB["top"] - 2, "where water goes"),
                                                            (floor, "under the bowl")]]
    spots += [(b, LAB["top"] + 1, "standing on the ground") for b in standing]
    print(f"\n=== LAB 2: one block in the way (the {design} lake must be refused every time) ===")
    refused = 0
    for block, y, where in spots:
        new_slab(s)
        s.run(f"setblock {MID[0]} {y} {MID[1]} {block}")
        ok, _ = place(s, design, sink)
        n = count_blocks(s, LAB_BOX, ["minecraft:water", "endx:glimmer_sand", block])
        extra = n["minecraft:water"] + n["endx:glimmer_sand"] - (1 if block in ("minecraft:water", "endx:glimmer_sand") else 0)
        if ok or extra or n[block] < 1:
            print(f"  PROBLEM: {block} {where}: lake placed={ok}, lake blocks={extra}, {block} left={n[block]}")
            problems.append(f"lab: a lake was built over {block} ({where})")
        else:
            refused += 1
    print(f"refused {refused} of {len(spots)}: {len(ground)} kinds of block in 3 places each "
          f"(top of the ground, where the water goes, under the bowl) and {len(standing)} kinds standing on the ground")
    # a ring of Void Stone around the middle, where the beach goes
    new_slab(s)
    s.run(f"fill {MID[0] - 4} {LAB['top'] - 1} {MID[1] - 4} {MID[0] + 4} {LAB['top'] - 1} {MID[1] + 4} endx:void_stone")
    s.run(f"fill {MID[0] - 3} {LAB['top'] - 1} {MID[1] - 3} {MID[0] + 3} {LAB['top'] - 1} {MID[1] + 3} end_stone")
    ok, _ = place(s, design, sink)
    n = count_blocks(s, LAB_BOX, ["minecraft:water", "endx:void_stone"])
    print(f"ring of Void Stone where the beach goes: lake {'PLACED (problem)' if ok else 'refused'}, {n['endx:void_stone']} of 32 Void Stone left")
    if ok or n["minecraft:water"] or n["endx:void_stone"] != 32:
        problems.append("lab: a lake was built into a ring of Void Stone")

    if HAVE_PLAINS:
        # End Plains are the one thing a lake may replace besides bare End stone: a meadow lake.
        new_slab(s)
        s.run(f"fill {LAB['x1']} {LAB['top']} {LAB['z1']} {LAB['x2']} {LAB['top']} {LAB['z2']} endx:end_grass")
        s.run(f"fill {LAB['x1']} {LAB['top'] + 1} {LAB['z1']} {LAB['x2']} {LAB['top'] + 1} {LAB['z2']} endx:end_grass_tuft")
        ok, why = place(s, design, sink)
        time.sleep(1)
        water, _ = water_in(s, LAB_BOX)
        over = s.ask("over", f"{LAB['x1']} {LAB['z1']} {LAB['x2']} {LAB['z2']} {LAB['top'] - 1}")
        left = over.get("LOW", []) + over.get("HIGH", [])
        bad = [b for b in water if leaky(b)]
        print(f"meadow (End Grass with a tuft on every block): lake {'placed' if ok else 'REFUSED ' + why}, {len(water)} water blocks, "
              f"{len(bad)} flowing or unsealed, left above the lake: {short(left) or 'nothing'}")
        if not ok or len(water) != want or bad or left:
            problems.append("lab: a lake on End Grass did not come out right")

    print("\n=== LAB 3: worst spots (water must stay in whatever happens) ===")
    # These spots are ones the lake rules avoid in real terrain (they want flat ground all around),
    # so "placed" is fine here. What matters is that no water gets out.
    cases = [
        ("thin ground (4 blocks thick)", dict(bottom=LAB["top"] - 3), MID, None),
        ("cliff edge (middle 3 blocks from the edge)", {}, (LAB["x1"] + 3, MID[1]), None),
        ("pit right next to the middle", {}, MID, f"fill {MID[0] + 2} {LAB['bottom']} {MID[1] - 2} {MID[0] + 4} {LAB['top']} {MID[1] + 2} air"),
        ("big cave under the middle", {}, MID, f"fill {MID[0] - 6} {floor - 4} {MID[1] - 6} {MID[0] + 6} {floor + 1} {MID[1] + 6} air"),
    ]
    for label, slab, (x, z), dig in cases:
        for design in ("medium_1", "large_1"):
            new_slab(s, **slab)
            if dig:
                s.run(dig)
            ok, why = place(s, design, built[design][1], x, z)
            time.sleep(4)
            water, odd = water_in(s, LAB_BOX)
            bad = [b for b in water if leaky(b)]
            low = [b for b in water if b[1] < LAB["top"] - 6]
            print(f"{label:44s} {design:9s} {'placed' if ok else 'refused':8s} {len(water):4d} water blocks, "
                  f"{len(bad)} flowing or unsealed, {len(low)} far below the lake")
            if bad or low or odd or len(water) not in (0, built[design][0]):
                problems.append(f"lab: water got out ({label}, {design})")

    # How a lake rule says "not here": it sends the lake up to y = 250, into the empty sky.
    # Nothing must get built up there.
    got = s.ask("place", f"endx:end_lake_{design} {MID[0]} 250 {MID[1]}").get("PLACE", ["no"])
    n = count_blocks(s, LAB_BOX, ["minecraft:water", "endx:glimmer_sand"])
    print(f"{'in the empty sky at y = 250':44s} {design:9s} {'PLACED (problem)' if got[0] == 'yes' else 'refused'}")
    if got[0] == "yes" or sum(n.values()):
        problems.append("lab: a lake was built in the empty sky at y = 250")


def village_lab(s, problems):
    """A village piece can be placed after a lake, right next to it. The game doesn't check the
    hidden End stone foundation under a village piece, so a piece may sit on a lake's shore.
    That's fine as long as the water stays in. Tries a house, a lamp post and a street, with the
    middle of the piece on the shore or just past it, and its floor above, level with and below
    the beach (when below, the ground drops away just past the lake)."""
    print("\n=== LAB 4: village pieces placed right next to a lake afterwards ===")
    built = designs()
    beach = LAB["top"] - 1
    for piece in ("end_village_voidwood_cottage_south", "end_village_lamp_random", "end_village_street_east"):
        placed = leaks = tried = on_shore = 0
        for floor in (1, 0, -1, -2):
            for x in (MID[0] + 5, MID[0] + 7):
                new_slab(s)
                if floor < 1:
                    s.run(f"fill {MID[0] + 6} {beach + floor + 1} {LAB['z1']} {LAB['x2']} {LAB['top']} {LAB['z2']} air")
                ok, _ = place(s, "medium_1", built["medium_1"][1])
                got = s.ask("place", f"endx:{piece} {x} {beach + floor} {MID[1]}").get("PLACE", ["no"])
                if "registry" in " ".join(got):
                    continue  # the village doesn't have a piece with this name (any more)
                tried += 1
                placed += got[0] == "yes"
                time.sleep(3)
                water, _ = water_in(s, LAB_BOX)
                bad = [b for b in water if leaky(b)]
                on_shore += any("2" in b[5] for b in water)
                if not ok or bad:
                    leaks += 1
                    problems.append(f"lab: water got out after {piece} was placed (floor {floor:+d} from the beach, x={x})")
        print(f"{piece:36s} " + (f"{tried} tries: placed {placed} times ({on_shore} touching the water's edge), leaks {leaks}"
                                 if tried else "not in the pack, skipped"))


def finder(s, problems):
    print("\n=== END FINDER (/function end_lake) ===")
    s.run("tickingarea remove main_ne")  # the finder needs a free ticking area of its own
    time.sleep(1)
    start = len(s.log)
    s.send("scriptevent endx:find lake")
    found, end = None, time.time() + 420
    while time.time() < end and not found:
        time.sleep(2)
        for line in s.log[start:]:
            m = re.search(r"\[EndFinder\] FOUND lake at (-?\d+) (-?\d+) (-?\d+)", line)
            if m:
                found = tuple(map(int, m.groups()))
            if "No an End lake found" in line or "Search failed" in line:
                end = 0
    if not found:
        print("the finder did not find a lake")
        problems.append("the End Finder did not find a lake")
        return
    x, y, z = found
    time.sleep(2)
    s.run(f"tickingarea add {x - 16} 0 {z - 16} {x + 16} 255 {z + 16} found_lake")
    s.wait_loaded([("found_lake", x - 16, z - 16)], size=32)
    n = count_blocks(s, f"{x - 6} {z - 6} {x + 6} {z + 6}", ["endx:glimmer_sand", "minecraft:water"])
    here = s.ask("box", f"{x} {y - 1} {z} {x} {y + 1} {z}").get("BOX", [])
    print(f"the finder says: lake at {x} {y} {z}; within 6 blocks there are {n['minecraft:water']} water and "
          f"{n['endx:glimmer_sand']} Glimmer Sand blocks; you would stand on {' '.join(here) or 'nothing'}")
    if not n["minecraft:water"] or len(here) != 1 or here[0].startswith(("minecraft:water", "not_loaded")):
        problems.append(f"the End Finder's lake spot {found} is not a dry spot next to a lake")


def main():
    server_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "server_water"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 19250
    problems = []
    print("=== PACK FILES ===")
    check_pack_files(problems)
    with tempfile.TemporaryDirectory() as tmp:
        # Use a frozen copy of the add-on, in case someone edits it while the test runs.
        addon = Path(tmp) / "EndAddon"
        shutil.copytree(ADDON, addon)
        with WaterServer(server_dir, addon, "WaterTest", port) as s:
            time.sleep(3)
            print("Generating The End (this takes a few minutes)...")
            s.generate(MAIN + OUTER)
            lakes = look_at_terrain(s, problems)
            lab(s, problems)
            village_lab(s, problems)
            finder(s, problems)

            print("\n=== CONTENT LOG ===")
            errors = [e for e in s.pack_errors() if "[EndFinder]" not in e]  # the finder's own messages aren't errors
            mine = [e for e in errors if any(w in e.lower() for w in MINE)]
            print(f"{len(mine)} errors/warnings about the lake files, {len(errors) - len(mine)} about other things")
            for e in mine:
                print("  LAKES:", e[:300])
            for e in [e for e in errors if e not in mine][:10]:
                print("  (not lakes):", e[:300])
            if mine:
                problems.append(f"{len(mine)} content-log errors/warnings about the lake files")

    whole = [l for l in lakes if not l["cut_off"]]
    print("\n=== SUMMARY ===")
    print(f"lakes: {len(lakes)} in {len(OUTER) * 100} chunks of outer islands "
          f"(about 1 per {len(OUTER) * 100 // max(1, len(lakes))} chunks)")
    for kind in ("small", "medium", "large"):
        some = [l for l in whole if l["design"].startswith(kind)]
        if some:
            print(f"  {kind:6s} {len(some):2d} lakes, {min(l['surface'] for l in some)}-{max(l['surface'] for l in some)} blocks of water on top")
    if whole:
        rim, raised = sum(l["rim"] for l in whole), sum(l["raised_rim"] for l in whole)
        print(f"  beach blocks standing above the ground next to them: {raised} of {rim}")
        print(f"  lakes with a bit of the bowl uncovered by a cave: {sum(1 for l in whole if l['showing'])}")
        print(f"  lakes touched by someone else's blocks (like a village wall): {sum(1 for l in whole if l['touched'])}")
    if problems:
        print(f"\nFAILED: {len(problems)} problems")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print("\nPASSED: lakes generate, stay off the main island, hold their water and don't cut into anything.")
    print("(Not checked here: the teal colour. Look at a lake in the game.)")


if __name__ == "__main__":
    main()
