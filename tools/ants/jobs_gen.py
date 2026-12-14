"""Ant jobs (design/ant_jobs.md): everything the generator makes for guards, food gatherers,
nurses and cleaners. Loaded by tools/make_ants.py; the script side is scripts/jobs.js.

    - the coloured job band and the things an ant carries in its jaws (extra model bones)
    - the job / task component groups and events on ants:ant (JSON walks the ant, script decides
      what happens when it arrives)
    - the marker blocks ants walk to: trail mark, guard post, food pile, rubbish pile, the babies
      (egg pile, larvae, pupae) and tunnel mess
    - the nectar drop item, the job-menu pictures and the names

Numbers that change how the ants BEHAVE are in the tables just below; numbers about time, food and
points are in the J block at the top of scripts/jobs.js.
"""
import random

from PIL import Image

from . import blocks, entities, model
from .fruit import PLANT_BLOCKS          # fruit plants (fruit.py): gatherers pick them too
from .model import hexc, shade
from .icons import grid

# ---------------------------------------------------------------- things you can tune
# job number -> (name, band colour)
JOBS = {1: ("guard", "d23b2f"), 2: ("gather", "4caf50"), 3: ("nurse", "f29bc1"), 4: ("clean", "3d8bd9")}

# Plants a gatherer can "find food" on. All of them can be walked into.
PLANTS = [
    "short_grass", "tall_grass", "fern", "large_fern", "dandelion", "poppy", "blue_orchid", "allium", "azure_bluet",
    "red_tulip", "orange_tulip", "white_tulip", "pink_tulip", "oxeye_daisy", "cornflower", "lily_of_the_valley",
    "wildflowers", "pink_petals", "sweet_berry_bush", "wheat", "carrots", "potatoes", "beetroot", "brown_mushroom",
    "red_mushroom", "leaf_litter", "bush", "short_dry_grass",
]

# One row per step of a job: group name -> (ants:job, ants:task, blocks to walk to, how far to look
# sideways, how far to look up/down, how close counts as "there", seconds to stay (0 = none),
# "nearest" or "random", event when it arrives, event when the stay is over)
STEPS = {
    "ants:job_guard": (1, 1, ["ants:guard_post"], 16, 10, 1.0, 12.0, "random", None, None),
    "ants:task_fo_out": (2, 1, ["ants:trail_mark"], 16, 10, 1.5, 0, "nearest", "ants:ev_out", None),
    "ants:task_fo_search": (2, 2, ["minecraft:" + p for p in PLANTS] + ["ants:food_find"] + PLANT_BLOCKS, 10, 3, 1.5, 3.0, "random",
                            "ants:ev_work_on", "ants:ev_forage"),
    "ants:task_fo_back": (2, 3, ["ants:trail_mark"], 16, 6, 1.5, 0, "nearest", "ants:ev_back", None),
    "ants:task_fo_store": (2, 4, ["ants:food_pile"], 16, 10, 1.5, 0, "nearest", "ants:ev_deliver", None),
    "ants:task_nurse": (3, 1, ["ants:larva_hungry", "ants:pupa_ready"], 12, 4, 1.5, 2.0, "nearest",
                        "ants:ev_work_on", "ants:ev_tend"),
    "ants:task_cl_seek": (4, 1, ["ants:mess"], 16, 10, 1.2, 2.0, "nearest", "ants:ev_work_on", "ants:ev_mop"),
    "ants:task_cl_dump": (4, 2, ["ants:rubbish_pile"], 16, 10, 1.5, 0, "nearest", "ants:ev_dump", None),
}
MOVE_PRIORITY = 5        # the job walk; fighting (2) wins over it, pottering about (7) loses to it
MOVE_TICK_INTERVAL = 20  # how often (ticks) a working ant looks for its next block
GUARD_SEES = 12          # blocks: how far a guard notices strange ants and bugs
# True: guards bite EVERY wild ant that comes near, even wild ants of their own kind (real ants do: a
# stranger smells wrong). False: guards only add raiders and bugs; wild ants of OTHER kinds are still
# bitten, because every colony ant does that from 8 blocks.
GUARDS_BITE_ALL_WILD_ANTS = True
# ----------------------------------------------------------------------------------------

JOB_GROUPS = ["ants:job_follow"] + list(STEPS)
SCRIPT_EVENTS = ["ants:ev_out", "ants:ev_forage", "ants:ev_back", "ants:ev_deliver", "ants:ev_tend", "ants:ev_mop",
                 "ants:ev_dump"]
# what a working ant shows in its jaws: bone -> (flat colour, when it shows)
JAW_THINGS = {
    "carry_food": ("e2c46a", "q.property('ants:carry') == 1"),
    "carry_rubbish": ("6b5a48", "q.property('ants:carry') == 2"),
    "jaw_nectar": ("ffb52e", "q.property('ants:job') == 3"),
    "jaw_mop_stick": ("8a5a2b", "q.property('ants:job') == 4 && q.property('ants:carry') == 0"),
    "jaw_mop": ("5fae3c", "q.property('ants:job') == 4 && q.property('ants:carry') == 0"),
}
for _n, (_name, _colour) in JOBS.items():
    model.EXTRA_PARTS[f"band_{_name}"] = _colour
for _bone, (_colour, _) in JAW_THINGS.items():
    model.EXTRA_PARTS[_bone] = _colour


# ---------------------------------------------------------------- the ant model
def extra_bones(sp, bone, cube, d):
    """A coloured band round the back of the thorax for each job, and little things for the jaws."""
    for name, _ in JOBS.values():
        bone(f"band_{name}", "thorax", (0, d["HIP_Y"], d["t_back"] - 1.5), cubes=[
            cube((-d["tw"] / 2 - 0.5, d["t_bottom"] - 0.5, d["t_back"] - 2.5), (d["tw"] + 1, d["th"] + 1, 2), f"band_{name}")])
    jaw = sp["shape"]["mandible"]
    y = d["h_bottom"] + 0.2
    z = d["h_front"] - max(jaw, 2)          # just past the tips of the jaws
    pivot = (0, y + 1, z)
    bone("carry_food", "ant_head", pivot, cubes=[cube((-1.5, y, z - 1.5), (3, 2, 2), "carry_food")])
    bone("carry_rubbish", "ant_head", pivot, cubes=[cube((-1, y, z - 1.5), (2, 2, 2), "carry_rubbish")])
    bone("jaw_nectar", "ant_head", pivot, cubes=[cube((-1, y, z - 1.5), (2, 2, 2), "jaw_nectar")])
    # the mop: a twig held crossways with a blob of moss on one end
    bone("jaw_mop_stick", "ant_head", pivot, cubes=[cube((-3, y + 0.5, z - 0.5), (6, 1, 1), "jaw_mop_stick")])
    bone("jaw_mop", "ant_head", pivot, cubes=[cube((3, y - 0.5, z - 1.5), (2, 3, 3), "jaw_mop")])


def extend_render_controllers(controllers):
    for name, rc in controllers.items():
        if "part_visibility" not in rc or name.endswith("player_arm"):
            continue
        is_ant = name == "controller.render.ants.ant"
        for job, (jname, _) in JOBS.items():
            rc["part_visibility"].append({f"band_{jname}": f"q.property('ants:job') == {job}" if is_ant else False})
        for part, (_, when) in JAW_THINGS.items():
            rc["part_visibility"].append({part: when if is_ant else False})


def extend_animations(anims):
    # chewing / feeding / mopping: the head nods and the jaws work
    jaws = "math.sin(q.life_time * 900) * 12 + 12"
    anims["animation.ants.work"] = {"loop": True, "bones": {
        "ant_head": {"rotation": ["14 + math.sin(q.life_time * 720) * 10", 0, 0]},
        "mandible_r": {"rotation": [0, jaws, 0]}, "mandible_l": {"rotation": [0, "-(" + jaws + ")", 0]}}}


def extend_client(kind, d):
    if kind != "ant":
        return
    d["animations"]["ants_work"] = "animation.ants.work"
    d["scripts"]["animate"].append({"ants_work": "q.property('ants:working')"})


# ---------------------------------------------------------------- the ant's behavior
def move_to(blocks_, sideways, updown, close, stay, pick, on_reach, on_stay):
    c = {"priority": MOVE_PRIORITY, "tick_interval": MOVE_TICK_INTERVAL, "speed_multiplier": 1.0,
         "search_range": sideways, "search_height": updown, "goal_radius": close,
         "target_selection_method": pick, "target_blocks": blocks_}
    if stay:
        c["stay_duration"] = float(stay)
    if on_reach:
        c["on_reach"] = [{"event": on_reach, "target": "self"}]
    if on_stay:
        c["on_stay_completed"] = [{"event": on_stay, "target": "self"}]
    return c


def family(name):
    return {"test": "is_family", "subject": "other", "value": name}


def extend_ant(ent):
    props, groups, events, comps = ent["description"]["properties"], ent["component_groups"], ent["events"], ent["components"]
    props["ants:job"] = {"type": "int", "range": [0, 4], "default": 0, "client_sync": True}
    props["ants:task"] = {"type": "int", "range": [0, 4], "default": 0}
    props["ants:carry"] = {"type": "int", "range": [0, 2], "default": 0, "client_sync": True}
    props["ants:working"] = {"type": "bool", "default": False, "client_sync": True}

    # an ant with a job potters about close by when it has nothing to do (it must not wander out of the nest)
    comps["minecraft:behavior.random_stroll"] = {"priority": 7, "speed_multiplier": 0.8, "xz_dist": 4, "y_dist": 2, "interval": 80}
    comps["minecraft:behavior.look_at_player"]["priority"] = 8
    comps["minecraft:behavior.random_look_around"]["priority"] = 9

    groups.pop("ants:follow", None)          # the old placeholder; "Follow me" is job 0 now
    groups["ants:job_follow"] = {"minecraft:behavior.follow_owner": {
        "priority": 4, "speed_multiplier": 1.3, "start_distance": 6, "stop_distance": 2, "can_teleport": True}}
    for name, (job, task, targets, sideways, updown, close, stay, pick, on_reach, on_stay) in STEPS.items():
        groups[name] = {"minecraft:behavior.move_to_block": move_to(targets, sideways, updown, close, stay, pick, on_reach, on_stay)}
    # guards also bite strange ants and bug-sized monsters that come near the door.
    # (A different target component than the colony group's own, so the two never knock each other out.)
    groups["ants:job_guard"]["minecraft:follow_range"] = {"value": 16}
    groups["ants:job_guard"]["minecraft:behavior.nearest_prioritized_attackable_target"] = {
        "priority": 2, "must_see": True, "reselect_targets": True, "within_radius": float(GUARD_SEES),
        "entity_types": [{"priority": 0, "max_dist": GUARD_SEES, "filters": {"any_of": ([family("ant_wild")] if GUARDS_BITE_ALL_WILD_ANTS else []) + [
            family("ant_raider"), family("spider"), family("cavespider"),
            family("silverfish"), family("endermite")]}}]}

    def switch(group, **values):
        return {"sequence": [{"remove": {"component_groups": [g for g in JOB_GROUPS if g != group]}},
                             {"add": {"component_groups": [group]}},
                             {"set_property": {f"ants:{k}": v for k, v in values.items()}}]}

    events["ants:set_job_follow"] = switch("ants:job_follow", job=0, task=0, carry=0, working=False)
    events["ants:set_job_guard"] = switch("ants:job_guard", job=1, task=1, carry=0, working=False)
    events["ants:set_job_gather"] = switch("ants:task_fo_out", job=2, task=1, carry=0, working=False)
    events["ants:set_job_nurse"] = switch("ants:task_nurse", job=3, task=1, carry=0, working=False)
    events["ants:set_job_clean"] = switch("ants:task_cl_seek", job=4, task=1, carry=0, working=False)
    for name, row in STEPS.items():
        if name.startswith("ants:task_") and name != "ants:task_nurse":
            events["ants:go_" + name[len("ants:task_"):]] = switch(name, task=row[1], working=False)
    events["ants:ev_work_on"] = {"set_property": {"ants:working": True}}
    for name in SCRIPT_EVENTS:      # these only exist so that scripts/jobs.js hears them
        events[name] = {"set_property": {"ants:working": False}}
    # (the army ant's swarm and older code still say "follow" / "stay")
    events["ants:follow"] = {"sequence": [{"remove": {"component_groups": list(STEPS)}},
                                          {"add": {"component_groups": ["ants:job_follow"]}}]}
    events["ants:stay"] = {"remove": {"component_groups": ["ants:job_follow"]}}


# ---------------------------------------------------------------- block pictures
def _rng(*key):
    return random.Random("/".join(str(k) for k in key))


def speckled(base, spots, seed, top_light=14, alpha=255):
    """Painter: a base colour with random spots. spots = [(hex colour, chance 0-1), ...]"""
    base = hexc(base)

    def paint(face, x, y, w, h):
        r = _rng(seed, face, x, y)
        k = base
        roll = r.random()
        for colour, chance in spots:
            if roll < chance:
                k = hexc(colour)
                break
            roll -= chance
        if face == "top":
            k = shade(k, top_light)
        elif face == "bottom":
            k = shade(k, -20)
        elif y == h - 1:
            k = shade(k, -14)
        k = shade(k, r.randint(-5, 5))
        return k[:3] + (alpha,)
    return paint


def decal(dots, seed):
    """Painter for a flat mark lying on the floor: see-through except for the dots.
    dots = {(x, z): hex colour} on the 14x14 top face."""
    def paint(face, x, y, w, h):
        if face not in ("top", "bottom"):
            return (0, 0, 0, 0)
        if face == "bottom":
            x = w - 1 - x
        c = dots.get((x, y))
        if not c:
            return (0, 0, 0, 0)
        return shade(hexc(c), _rng(seed, x, y).randint(-8, 8))
    return paint


def dots_from(rows, palette):
    out = {}
    for z, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in palette:
                out[(x, z)] = palette[ch]
    return out


TRAIL = dots_from([
    "..............",
    "...........yy.",
    "..........yYy.",
    "..........y...",
    "........y.....",
    ".......yY.....",
    "......yy......",
    "..............",
    "....yy........",
    "...yYy........",
    "...y..........",
    ".y............",
    "yYy...........",
    ".y............",
], {"y": "f3e9a0", "Y": "fff7c2"})

MESS_LOOKS = [
    dots_from([
        "..............",
        "...b..........",
        "..bB....d.....",
        "........dd....",
        ".....h........",
        "....hHh...b...",
        ".....h...bB...",
        "..............",
        "..d...........",
        ".ddd....hh....",
        "..d....hHH....",
        "...........b..",
        ".....b........",
        "..............",
    ], {"b": "7a5230", "B": "5c3b1e", "h": "c9b27c", "H": "a8915e", "d": "8d8d86"}),
    dots_from([
        "..............",
        "......dd......",
        ".....dddd..b..",
        "....ddDdd.....",
        ".....ddd......",
        "..b...d.......",
        ".bB.......hh..",
        ".........hHh..",
        "..........h...",
        "....b.........",
        "...bBb....d...",
        "....b....ddd..",
        "..........d...",
        "..............",
    ], {"b": "7a5230", "B": "5c3b1e", "h": "c9b27c", "H": "a8915e", "d": "8d8d86", "D": "6f6f69"}),
    dots_from([
        "..............",
        "..hh.....b....",
        ".hHHh...bB....",
        "..hh..........",
        "..........d...",
        ".....b...ddd..",
        "....bBb...d...",
        ".....b........",
        "..d.......hh..",
        ".ddd.....hHh..",
        "..d...b.......",
        ".....bB.......",
        "..........b...",
        "..............",
    ], {"b": "7a5230", "B": "5c3b1e", "h": "d9c8a0", "H": "b8a374", "d": "8d8d86"}),
]

FLAT = [-7, 0, -7], [14, 2, 14]      # what you can tap on a flat mark
NO_MINING = {"minecraft:destructible_by_mining": False, "minecraft:destructible_by_explosion": False}
EMPTY_LOOT = "loot_tables/ants/empty.json"


def flat_box(painter):
    return [{"origin": (-7, 0, -7), "size": (14, 0.2, 14), "paint": painter}]


def pile_boxes(seed, base, spots, berry=None):
    """A mound in four layers (bones fill0..fill3), 2, 4, 7 and 10 pixels high."""
    layers = [((-6, 0, -6), (12, 2, 12)), ((-5, 2, -5), (10, 2, 10)), ((-4, 4, -4), (8, 3, 8)), ((-3, 7, -3), (6, 3, 6))]
    out = []
    for i, (origin, size) in enumerate(layers):
        out.append({"origin": origin, "size": size, "paint": speckled(base, spots, f"{seed}{i}"), "bone": f"fill{i}"})
    if berry:
        out.append({"origin": (-1, 10, -1), "size": (2, 2, 2), "paint": speckled(berry, [("7d1422", 0.2)], seed + "b"), "bone": "fill3"})
        out.append({"origin": (3, 2, 2), "size": (2, 2, 2), "paint": speckled(berry, [("7d1422", 0.2)], seed + "c"), "bone": "fill0"})
    return out


def grub(frame, fat, hungry):
    """A larva: a white grub with rings. frame 0/1 = the two pictures of the wiggle."""
    white, ring, tummy = hexc("f6f1e2"), hexc("d8cfb6"), hexc("f3e3a1")

    def paint(face, x, y, w, h):
        k = white
        along = y if face in ("top", "bottom") else (x if face in ("side_a", "side_b") else None)
        if along is not None and (along + frame) % 2 == 0:
            k = ring
        if not hungry and face in ("side_a", "side_b") and y >= h - 2:
            k = tummy
        if face == "bottom":
            k = shade(k, -18)
        return k

    def head(face, x, y, w, h):
        k = white
        if face == "front":
            k = shade(white, -6)
            if (x, y) in ((0, 0), (w - 1, 0)):
                k = hexc("2a221c")           # two little eyes
            if hungry and y >= h - 1 - frame and 0 < x < w - 1:
                k = hexc("b5483c")           # a hungry mouth that opens and shuts
        elif face == "top" and y % 2 == frame:
            k = ring
        return k
    if fat:
        return [{"origin": (-2, 0, -3), "size": (4, 4, 6), "paint": paint},
                {"origin": (-1.5, 0.5, -5), "size": (3, 3, 2), "paint": head}]
    return [{"origin": (-1.5, 0, -2), "size": (3, 3, 5), "paint": paint},
            {"origin": (-1.5, 1.5 + frame * 0, -4), "size": (3, 3, 2), "paint": head}]


def cocoon(frame, ready):
    silk, line, crack = hexc("c9a877"), hexc("e6d3a8"), hexc("3a2a1c")

    def paint(face, x, y, w, h):
        k = line if (x + y) % 3 == 0 or (x - y) % 3 == 0 and (x + y) % 2 == 0 else silk
        if ready and face == "top":
            mid = w // 2
            wiggle = (y + frame) % 2
            if x == mid - wiggle and 1 <= y <= h - 2:
                k = crack
            if frame and x == mid + 1 and y in (2, 3):
                k = crack
        if face == "bottom":
            k = shade(k, -18)
        elif y == h - 1 and face not in ("top",):
            k = shade(k, -12)
        return k
    return [{"origin": (-2, 0, -3.5), "size": (4, 4, 7), "paint": paint},
            {"origin": (-1, 0.5, -4.5), "size": (2, 3, 1), "paint": paint},
            {"origin": (-1, 0.5, 3.5), "size": (2, 3, 1), "paint": paint}]


def egg_boxes():
    white = speckled("f7f3e6", [("e6dfca", 0.15)], "egg", top_light=6)
    spots = [(-4, 0, -2), (-1, 0, -4), (1, 0, 0), (-3, 0, 2), (3, 0, -3)]
    out = [{"origin": o, "size": (2, 3, 2), "paint": white} for o in spots]
    out.append({"origin": (-1, 0, 3), "size": (3, 2, 2), "paint": white})   # one lying on its side
    return out


def post_boxes():
    stone = speckled("8f8f8a", [("a9a9a3", 0.2), ("6e6e69", 0.15)], "post")
    twig = speckled("7a5230", [("5c3b1e", 0.25)], "twig", top_light=4)
    flag = speckled("d23b2f", [("b02a20", 0.2)], "flag", top_light=0)
    ring = [(4, -1), (1, 3), (-4, 3), (-7, -1), (-4, -6), (1, -6)]
    out = [{"origin": (x, 0, z), "size": (3, 2 if i % 2 else 1, 3), "paint": stone} for i, (x, z) in enumerate(ring)]
    out.append({"origin": (-0.5, 0, -0.5), "size": (1, 7, 1), "paint": twig})
    out.append({"origin": (0.5, 4, -0.5), "size": (3, 3, 1), "paint": flag})
    return out


def find_boxes(kind):
    if kind == 0:    # cookie crumb
        return [{"origin": (-3, 0, -3), "size": (6, 3, 6), "paint": speckled("c98a4b", [("5a3312", 0.14), ("e0a868", 0.2)], "cookie")}]
    if kind == 1:    # a dead beetle
        shell = speckled("2f3a4a", [("44546b", 0.2)], "beetle")
        return [{"origin": (-2.5, 0, -3), "size": (5, 3, 6), "paint": shell},
                {"origin": (-1.5, 0.5, -5), "size": (3, 2, 2), "paint": speckled("1c232e", [], "beetle_head")}]
    if kind == 2:    # a fallen berry
        return [{"origin": (-3, 0, -3), "size": (6, 5, 6), "paint": speckled("c2283a", [("7d1422", 0.15), ("e0475a", 0.15)], "berry")},
                {"origin": (-0.5, 5, -0.5), "size": (1, 2, 1), "paint": speckled("4a7a2c", [], "stalk")}]
    return [{"origin": (-4, 0, -4), "size": (8, 2, 8), "paint": speckled("c9a45c", [("8a6a2e", 0.25), ("f0e0b0", 0.15)], "seeds")},
            {"origin": (-2, 2, -2), "size": (5, 2, 4), "paint": speckled("c9a45c", [("8a6a2e", 0.25), ("f0e0b0", 0.15)], "seeds2")}]


# ---------------------------------------------------------------- writing blocks
def _bones_geometry(short, boxes, width, height):
    """Like blocks.geometry, but boxes may name the bone they belong to (for bone_visibility)."""
    bones = {}
    for b in boxes:
        bones.setdefault(b.get("bone", "block"), []).append(
            {"origin": [float(v) for v in b["origin"]], "size": [float(v) for v in b["size"]], "uv": b["uv"]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ants.block.{short}", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]},
        "bones": [{"name": name, "pivot": [0, 0, 0], "cubes": cubes} for name, cubes in bones.items()]}]}


def _flipbook(frames_boxes):
    """Two paintings of the same boxes, one above the other, for a texture that wiggles.
    Returns (image, boxes with uv, frame size)."""
    first, width, height = blocks.texture(frames_boxes[0])
    size = max(width, height)
    strip = Image.new("RGBA", (size, size * len(frames_boxes)), (0, 0, 0, 0))
    strip.paste(first, (0, 0))
    for i, boxes in enumerate(frames_boxes[1:], start=1):
        img, _, _ = blocks.texture(boxes, width)
        strip.paste(img, (0, size * i))
    return strip, frames_boxes[0], size


def write(BP, RP, write_json, write_text):
    flipbooks = []

    def block(identifier, name, boxes, **kw):
        return blocks.add(BP, RP, write_json, identifier, name, boxes, **kw)

    def wiggly(identifier, name, frames, ticks, **kw):
        strip, boxes, size = _flipbook(frames)
        short = block(identifier, name, boxes, image=strip, **kw)
        write_json(RP / f"models/blocks/{short}.geo.json", _bones_geometry(short, boxes, size, size))
        flipbooks.append({"flipbook_texture": f"textures/ants/blocks/{short}", "atlas_tile": f"ants_{short}", "ticks_per_frame": ticks})

    write_json(BP / "loot_tables/ants/empty.json", {"pools": []})

    block("ants:trail_mark", "Ant Trail Mark", flat_box(decal(TRAIL, "trail")), collision=False,
          selection={"origin": FLAT[0], "size": FLAT[1]}, components={**NO_MINING, "minecraft:loot": EMPTY_LOOT})
    block("ants:guard_post", "Guard Post", post_boxes(), collision=False, sound="stone",
          selection={"origin": [-7, 0, -7], "size": [14, 7, 14]},
          components={"minecraft:destructible_by_mining": {"seconds_to_destroy": 0}})

    for identifier, name, boxes in (
            ("ants:food_pile", "Food Pile", pile_boxes("food", "c9a45c", [("8a6a2e", 0.22), ("f0e0b0", 0.14), ("6a8f3a", 0.05)], berry="c2283a")),
            ("ants:rubbish_pile", "Rubbish Pile", pile_boxes("rubbish", "6f6253", [("4a3d30", 0.22), ("a89878", 0.14), ("8d8d86", 0.08)]))):
        short = block(identifier, name, boxes, collision={"origin": [-8, 0, -8], "size": [16, 4, 16]},
                      selection={"origin": [-6, 0, -6], "size": [12, 10, 12]}, states={"ants:fill": [0, 1, 2, 3]},
                      components={**NO_MINING, "minecraft:loot": EMPTY_LOOT, "minecraft:geometry": {
                          "identifier": f"geometry.ants.block.{identifier.split(':')[1]}",
                          "bone_visibility": {f"fill{i}": f"q.block_state('ants:fill') >= {i}" for i in (1, 2, 3)}}})
        # (blocks.add wrote a one-bone model; the pile needs one bone per layer)
        img, width, height = blocks.texture(boxes)
        write_json(RP / f"models/blocks/{short}.geo.json", _bones_geometry(short, boxes, width, height))

    baby = {**NO_MINING, "minecraft:loot": EMPTY_LOOT}
    block("ants:egg_pile", "Ant Eggs", egg_boxes(), collision=False, components=baby, sound="honey_block")
    wiggly("ants:larva_hungry", "Hungry Ant Larva", [grub(0, False, True), grub(1, False, True)], 8,
           collision=False, components=baby, sound="honey_block")
    block("ants:larva", "Ant Larva", grub(0, True, False), collision=False, components=baby, sound="honey_block")
    block("ants:pupa", "Ant Cocoon", cocoon(0, False), collision=False, components=baby, sound="cloth")
    wiggly("ants:pupa_ready", "Wiggling Ant Cocoon", [cocoon(0, True), cocoon(1, True)], 6,
           collision=False, components=baby, sound="cloth")

    looks = [blocks.extra_texture(RP, f"mess_{i}", blocks.texture(flat_box(decal(MESS_LOOKS[i], f"mess{i}")))[0]) for i in (1, 2)]
    block("ants:mess", "Tunnel Mess", flat_box(decal(MESS_LOOKS[0], "mess0")), collision=False,
          selection={"origin": FLAT[0], "size": FLAT[1]}, states={"ants:look": [0, 1, 2]},
          components={"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.0}, "minecraft:loot": EMPTY_LOOT},
          permutations=[{"condition": f"q.block_state('ants:look') == {i + 1}", "components": {
              "minecraft:material_instances": {"*": {"texture": looks[i], "render_method": "alpha_test"}}}} for i in (0, 1)])

    find_looks = [blocks.texture(find_boxes(k)) for k in range(4)]
    for k in (1, 2, 3):
        blocks.extra_texture(RP, f"food_find_{k}", find_looks[k][0])
        write_json(RP / f"models/blocks/food_find_{k}.geo.json",
                   {**blocks.geometry(f"geometry.ants.block.food_find_{k}", find_boxes_uv(k), find_looks[k][1], find_looks[k][2])})
    block("ants:food_find", "Lucky Food Find", find_boxes(0), collision=False, states={"ants:kind": [0, 1, 2, 3]},
          components={"minecraft:destructible_by_mining": {"seconds_to_destroy": 0.6}, "minecraft:loot": EMPTY_LOOT},
          permutations=[{"condition": f"q.block_state('ants:kind') == {k}", "components": {
              "minecraft:geometry": f"geometry.ants.block.food_find_{k}",
              "minecraft:material_instances": {"*": {"texture": f"ants_food_find_{k}", "render_method": "alpha_test"}}}} for k in (1, 2, 3)])

    write_json(RP / "textures/flipbook_textures.json", flipbooks)
    write_json(BP / "items/nectar_drop.json", entities.item(
        "ants:nectar_drop", "Nectar Drop", "ants_nectar_drop", extra={"minecraft:max_stack_size": 64}))


def find_boxes_uv(kind):
    boxes = find_boxes(kind)
    blocks.texture(boxes)       # gives every box its "uv"
    return boxes


# ---------------------------------------------------------------- pictures for items and the job menu
def _pic(rows, palette):
    return lambda: grid(rows, {k: hexc(v) for k, v in palette.items()})


ICONS = {
    "nectar_drop": _pic([
        "................",
        ".......O........",
        ".......O........",
        "......OoO.......",
        "......OoO.......",
        ".....OoooO......",
        "....OowwooO.....",
        "...OoowoooooO...",
        "...OoooooooDO...",
        "...OoooooooDO...",
        "...OooooooDDO...",
        "....OoooDDDO....",
        ".....OOOOOO.....",
        "................",
        "................",
        "................",
    ], {"O": "a86a12", "o": "ffb52e", "w": "fff3c9", "D": "e0941a"}),
    "job_follow": _pic([
        "................",
        "..........aa....",
        ".........aaa....",
        ".........aa.....",
        "................",
        "......aa........",
        ".....aaa..aa....",
        ".....aa..aaa....",
        ".........aa.....",
        "..aa............",
        ".aaa..aa........",
        ".aa..aaa........",
        ".....aa.........",
        "................",
        "................",
        "................",
    ], {"a": "5a3312"}),
    "job_guard": _pic([
        "................",
        "..RRRRRRRRRRRR..",
        "..RrrrrrWrrrrR..",
        "..RrrrrrWrrrrR..",
        "..RrrrrrWrrrrR..",
        "..RWWWWWWWWWWR..",
        "..RrrrrrWrrrrR..",
        "..RrrrrrWrrrrR..",
        "...RrrrrWrrrR...",
        "...RrrrrWrrrR...",
        "....RrrrWrrR....",
        ".....RrrWrR.....",
        "......RRRR......",
        "................",
        "................",
        "................",
    ], {"R": "8f1f17", "r": "d23b2f", "W": "f3e3c0"}),
    "job_gather": _pic([
        "................",
        "..........gg....",
        ".........gGg....",
        "........gGg.....",
        "......SSSg......",
        ".....SssSS......",
        "....SsswssS.....",
        "....SsssssS.....",
        "...SssssssS.....",
        "...SsssssSS.....",
        "...SssssSS......",
        "....SSSSS.......",
        "................",
        "................",
        "................",
        "................",
    ], {"S": "7a5a1e", "s": "d9b25a", "w": "f6e3a6", "g": "2f7d32", "G": "4caf50"}),
    "job_nurse": _pic([
        "................",
        "................",
        "....PPPPPPP.....",
        "...PwwwwwwwP....",
        "..PwewwwwrwwP...",
        "..PwwwwwwrwwwP..",
        "..PwmwwwwrwwwP..",
        "..PwwwwwwrwwwP..",
        "...PwwwwwrwwP...",
        "....PPPPPPPP....",
        "................",
        "......h.h.......",
        ".....hhhhh......",
        "......hhh.......",
        ".......h........",
        "................",
    ], {"P": "c9bfa2", "w": "f6f1e2", "r": "d8cfb6", "e": "2a221c", "m": "b5483c", "h": "f29bc1"}),
    "job_clean": _pic([
        "................",
        "............TT..",
        "...........TT...",
        "..........TT....",
        ".........TT.....",
        "........TT......",
        ".......TT.......",
        "....GGGT........",
        "...GgggGG...b...",
        "..GggGgggG.bBb..",
        "..GgggggGG..b...",
        "..GGgGgggG......",
        "...GGGGGG..b....",
        "................",
        "................",
        "................",
    ], {"T": "8a5a2b", "G": "3d7d28", "g": "5fae3c", "b": "9fd4f5", "B": "e6f6ff"}),
}

LANG = [
    "item.ants:nectar_drop=Nectar Drop",
]
