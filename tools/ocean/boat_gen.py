"""The Old Boat Port and every boat: everything the generator makes for them.

    the Old Boat Port item (ocean:old_boat_port) + its recipes: 5 planks (any wood) + 2 fence gates (one recipe per
        kind of gate: the game has no item tag for gates), shape  G G / PPP / P P
    the Boat Port Post block (ocean:boat_port): the mooring post at the land end of the dock; tap it for the menu
        (call the boat back, the Boat Shop, change which boat waits here)
    the boats (BOATS below): the Old Boat that comes with every port, and the ones you buy in the Boat Shop.
        Each gets its entity (behavior), model + skin + animations (tools/ocean/boat_models.py) and a shop picture.
    scripts/boats_table.js: the BOATS table for boat.js

The script side is OceanAddon/behavior_pack/scripts/boat.js; notes and numbers to tweak: OceanAddon/design/boat.md.
"""
import json

from PIL import Image

from . import blocks
from .boat_models import MODELS, OLD_BOAT_GLOW, OLD_BOAT_SHOW, old_boat
from .common import grid, hexc, shade

ITEM, BLOCK, BOAT = "ocean:old_boat_port", "ocean:boat_port", "ocean:old_boat"
ENTITY_FORMAT = "1.21.40"
RIDERS = ["player", "ocean_worker"]   # who may sit in a boat (ocean_worker = the shack's workers)

# Speed on water is set by minecraft:underwater_movement. Measured with a simulated player driving (blocks/s;
# tools/test_ocean_boat.py part 7 measures every boat): speeds in between are worked out from these.
MEASURED = [(0.02, 1.77), (0.0328, 2.89), (0.045, 3.96), (0.0664, 5.81), (0.0775, 6.78), (0.1, 9.03),
            (0.1194, 10.43), (0.1547, 13.51)]   # the last two: the New Canoe with the Faster Engine
# On land every boat only creeps (so a stranded boat can be wiggled back into the water): 0.012 = 0.5 blocks/s.
LAND_SPEED = 0.012

# ---- THE boat table. Change a row, run python tools/make_ocean.py.
#   speed   blocks/s on water (the game's own boat does about 8)          price  Sand Dollars in the Boat Shop
#   seats   [side, up, forward] in blocks from the middle; seat 0 steers   steady no bobbing on waves
#   back / front / half   how far the boat reaches behind / in front of / to the side of its middle (blocks):
#           it waits `back + 0.2` past the end of the dock, and needs water that far round it
#   width / height        its collision box
#   perk    "motor" (putt-putt + smoke while moving), "rescue" (pulls players out of the water onto a free seat),
#           "net" (catches net creatures while moving at sea, every `net` seconds of moving)
_RAFT_SEATS = [[-0.55, 0.0, 0.6], [0.55, 0.0, 0.6], [-0.55, 0.0, -0.55], [0.55, 0.0, -0.55]]
_FISHING_SEATS = [[0.0, 0.0, -1.15], [-0.6, 0.0, 1.6], [0.6, 0.0, 1.6], [-0.6, 0.0, 0.7], [0.6, 0.0, 0.7],
                  [0.0, 0.0, -0.1]]
BOATS = [
    dict(key="old_boat", name="Old Boat", price=0, speed=3.96, water=0.045, width=1.5, height=0.6,
         back=1.25, front=1.5, half=0.7, moor=1.5,
         # "Fix Up the Old Boat" levels 1-6: its speed at each level (blocks/s), and its net at level 6 (seconds)
         levels=[3.96, 5.0, 5.0, 5.75, 5.75, 6.5], level_net=30,
         seats=[[0.0, 0.0, 0.7], [0.33, 0.0, -0.05], [-0.33, 0.0, -0.05], [0.0, 0.0, -0.8]],
         blurb="Slow and steady, seats four. Every Boat Port comes with one."),
    dict(key="raft", name="Flotation Raft", price=30, speed=2.0, width=2.4, height=0.5, back=1.4, front=1.4,
         half=1.45, steady=True, seats=_RAFT_SEATS,
         blurb="Logs and barrels tied together. Very slow but super steady: a great fishing spot. Seats four."),
    dict(key="old_canoe", name="Old Canoe", price=40, speed=3.0, width=0.9, height=0.5, back=1.75, front=1.75,
         half=0.45, seats=[[0.0, -0.1, 0.6], [0.0, -0.1, -0.6]],
         blurb="A patched old canoe with one paddle. Seats two."),
    dict(key="rescue_raft", name="Raft with Rescue Ring", price=120, speed=3.0, width=2.4, height=0.5, back=1.4,
         front=1.4, half=1.45, steady=True, seats=_RAFT_SEATS, perk="rescue",
         blurb="Throws its life ring to anyone splashing in the water close by and pulls them aboard. Seats four."),
    dict(key="new_canoe", name="New Canoe", price=250, speed=7.0, width=0.9, height=0.5, back=1.9, front=1.9,
         half=0.45, seats=[[0.0, -0.1, 0.6], [0.0, -0.1, -0.6]],
         blurb="Shiny red and fast, with two paddles. Seats two."),
    dict(key="motor_raft", name="Raft with Motor", price=400, speed=6.0, width=2.4, height=0.5, back=1.8,
         front=1.4, half=1.45, steady=True, perk="motor",
         seats=[[0.0, 0.0, -0.7], [-0.55, 0.0, 0.6], [0.55, 0.0, 0.6], [0.55, 0.0, -0.1]],
         blurb="A raft with a little outboard motor: putt-putt-putt! Seats four."),
    dict(key="old_fishing_boat", name="Old Fishing Boat", price=700, speed=3.0, width=2.2, height=0.9, back=2.4,
         front=3.2, half=1.4, seats=_FISHING_SEATS, perk="net", net=40,
         blurb="A big old boat with a wheelhouse. Its torn net catches sea creatures while you sail. Seats six."),
    dict(key="new_fishing_boat", name="New Fishing Boat", price=1500, speed=6.0, width=2.2, height=0.9, back=2.4,
         front=3.2, half=1.4, seats=_FISHING_SEATS, perk="net", net=20,
         blurb="Freshly painted, with a radio mast, lights and a big new net that catches more. Seats six."),
]
for _b in BOATS:
    _b.setdefault("id", f"ocean:{_b['key']}")
    _b.setdefault("moor", round(_b["back"] + 0.2, 2))
    _b.setdefault("steady", False)
    _b.setdefault("perk", None)
    _b.setdefault("net", 0)
    _b.setdefault("levels", [_b["speed"]])
    _b.setdefault("level_net", 0)
assert BOATS[0]["id"] == BOAT


def water_value(speed):
    """underwater_movement for a speed in blocks/s (straight lines between the measured points)."""
    pts = MEASURED
    for (u0, s0), (u1, s1) in zip(pts, pts[1:]):
        if speed <= s1 or (u1, s1) == pts[-1]:
            return round(u0 + (u1 - u0) * (speed - s0) / (s1 - s0), 4)


# ---- Boat Upgrades: bought at any Boat Port Post ("Boat Upgrades" page), shared by everyone and every boat, paid from
# the shack's money jar and saved with the shack's upgrades (state.js upgradeLevel(key)).
#   engine  every boat goes `faster[level - 1]` times as fast on water (each boat gets one component group per level:
#           ocean:engine_0 .. ocean:engine_3, switched by the entity events of the same names; boat.js fires them)
#   finder  fishing from a boat counts as `luck` more Luck of the Sea; a sonar ping when the captain stops over
#           deep or warm water
#   nets    the fishing boats' nets catch `more[level - 1]` times as often (their `net` seconds divided)
#   fixup   only the Old Boat (every Old Boat in the world): levels 2-6 (`base` 1 = the Old Boat as it comes); what
#           each level looks like: boat_models.old_boat; its speeds: BOATS[0]["levels"]
BOAT_UPGRADES = [
    dict(key="boat_fixup", short="fixup", name="Fix Up the Old Boat", icon="textures/ocean/items/boat_old_boat_l2",
         prices=[80, 200, 400, 700, 1200], base=1,
         says=["Level 2: the Old Boat gets a little rusty motor with a propeller. Faster: 5 blocks a second!",
               "Level 3: a lamp on the post that lights up at night (and lights up the water round the boat).",
               "Level 4: the propeller is cleaned up - shiny metal! A bit faster again.",
               "Level 5: the whole boat is cleaned and freshly varnished, with a white stripe.",
               "Level 6: two steel propellers - the fastest Old Boat - and a clean net that dunks into the water "
               "and catches sea creatures while you sail!"]),
    dict(key="boat_engine", short="engine", name="Faster Engine", icon="textures/ocean/items/boat_engine",
         prices=[200, 500, 1000], faster=[1.2, 1.4, 1.6],
         says=["Every boat goes 20% faster on the water.",
               "Every boat goes 40% faster on the water.",
               "Every boat goes 60% faster on the water: zoom!"]),
    dict(key="boat_finder", short="finder", name="Fish Finder", icon="textures/ocean/items/fish_finder",
         prices=[500], luck=1,
         says=["Every boat gets a Fish Finder: fishing from a boat is luckier (rare fish bite more), and it goes "
               "ping! when you stop over deep or warm water."]),
    dict(key="boat_nets", short="nets", name="Bigger Nets", icon="textures/ocean/items/fishing_net",
         prices=[400, 900], more=[1.5, 2.0],
         says=["The fishing boats' nets catch 1.5 times as often.",
               "The fishing boats' nets catch twice as often."]),
]
ENGINE = next(u for u in BOAT_UPGRADES if u["short"] == "engine")

# The Boat Port grows with the Old Boat: every Old Boat level (Fix Up the Old Boat, 2-6) also makes every Boat Port
# better, the shack's own one too. `says` = what the port gets (the menu and the chat); what is built: boat.js
# PORT_STEPS (one step per level, each keeps everything from the levels before).
PORT_LEVELS = [
    dict(level=2, says="the sunken boards are mended, and a second lantern shines at the end of the dock."),
    dict(level=3, says="a tall lamp post that turns itself on at night."),
    dict(level=4, says="fresh new boards, and clean smooth stilts."),
    dict(level=5, says="a wooden gate over the way onto the dock."),
    dict(level=6, says="a shiny steel walkway down the middle, and a harbour bell on the gate that you can ring."),
]


def engine_values(row, level=1):
    """underwater_movement for each Faster Engine level (0 = no upgrade) at one of the boat's own levels (only the
    Old Boat has more than one): the boat's own value, scaled by how much more the measured curve needs for the faster
    speed (so each boat keeps its own small difference). The engine multiplies the level's speed."""
    base = row.get("water") or water_value(row["speed"])
    speed = row["levels"][level - 1]
    return [round(base * water_value(speed * f) / water_value(row["speed"]), 4) for f in [1.0] + ENGINE["faster"]]


def speed_values(row):
    """[[underwater_movement for engine 0..3] for each boat level 1..n]"""
    return [engine_values(row, level) for level in range(1, len(row["levels"]) + 1)]


# Every wooden fence gate in the game (the recipe takes two of the same kind).
GATES = ["fence_gate", "spruce_fence_gate", "birch_fence_gate", "jungle_fence_gate", "acacia_fence_gate",
         "dark_oak_fence_gate", "mangrove_fence_gate", "cherry_fence_gate", "pale_oak_fence_gate",
         "bamboo_fence_gate", "crimson_fence_gate", "warped_fence_gate"]


# ================================================================ the item and its recipes
def draw_icon():
    rows = [
        "................",
        "..cc............",
        "..pp............",
        ".sSSs...........",
        ".sAAs...........",
        "..pp............",
        ".rrrr...........",
        "..pp.........L..",
        "..pp.........|..",
        "DDDDDDDDDD...|..",
        "dddddddddd.BBBBB",
        ".l..l..l...bnnnb",
        "wlwwlwwlwwwwbbbw",
        "wwvwwwwwvwwwwvww",
        "vwwwwvwwwwwvwwwv",
        "................",
    ]
    return grid(rows, {
        "c": "5a4632", "p": "6e543a", "s": "3d2c1c", "S": "c9a46a", "A": "2b4f7a", "r": "c8b07a",
        "D": "8a6a44", "d": "5e4429", "l": "4a3622", "B": "7a5a36", "b": "5a3f24", "n": "9a7a4e",
        "L": "ffd65a", "|": "3a3a3a", "w": "3f76c4", "v": "7fb0e8",
    })


def item(pack):
    pack.item(ITEM, "Old Boat Port", icon=draw_icon(), stack=16, components={
        # lets a tap on the water itself count as using the item on that block
        "minecraft:liquid_clipped": {"value": True},
    })
    for gate in GATES:
        pack.json(pack.bp / f"recipes/old_boat_port_{gate}.json", {"format_version": "1.20.10", "minecraft:recipe_shaped": {
            "description": {"identifier": f"ocean:old_boat_port_from_{gate}"},
            "tags": ["crafting_table"],
            "pattern": ["G G", "PPP", "P P"],
            "key": {"G": {"item": f"minecraft:{gate}"}, "P": {"tag": "minecraft:planks"}},
            "unlock": {"context": "AlwaysUnlocked"},
            "result": {"item": ITEM, "count": 1}}})


# ================================================================ the mooring post (block)
def _post_wood(face, x, y, w, h):
    base = hexc("5f4a33")
    k = shade(base, -12) if (x + y * 3) % 7 == 0 else base
    if face in ("top", "bottom"):
        k = shade(base, 10) if (x - w // 2) ** 2 + (y - h // 2) ** 2 in (1, 2) else shade(base, -6)
    if x in (0, w - 1):
        k = shade(k, -14)
    return k


def _rope(face, x, y, w, h):
    base = hexc("c8b07a")
    return shade(base, -28) if (x + y) % 3 == 0 else base


def _ring(face, x, y, w, h):
    return hexc("6b6f73") if (x + y) % 2 else hexc("8d9296")


def _sign(face, x, y, w, h):
    frame, board = hexc("3d2c1c"), hexc("c9a46a")
    if face != "front":
        return frame
    if x in (0, w - 1) or y in (0, h - 1):
        return frame
    # a tiny blue boat on the sign
    if y == h - 2 and 2 <= x <= w - 3:
        return hexc("2b4f7a")
    if y == h - 3 and x in (2, w - 3):
        return hexc("2b4f7a")
    return board


def post_boxes():
    return [
        {"origin": (-2, 0, -2), "size": (4, 13, 4), "paint": _post_wood},
        {"origin": (-3, 13, -3), "size": (6, 1, 6), "paint": _post_wood},
        {"origin": (-3, 5, -3), "size": (6, 2, 6), "paint": _rope},
        {"origin": (-1, 2, -3), "size": (2, 2, 1), "paint": _ring},
        {"origin": (-4, 8, -4), "size": (8, 4, 1), "paint": _sign},
    ]


def block(pack):
    blocks.add(pack, BLOCK, "Boat Port Post", post_boxes(), turn=True, category="none", components={
        # breaking the post gives the Old Boat Port back (the dock's planks stay)
        "minecraft:loot": "loot_tables/blocks/boat_port.json",
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 1.0},
        # boat.js: tapping the post opens the menu
        "ocean:boat_port_post": {},
    })
    pack.json(pack.bp / "loot_tables/blocks/boat_port.json", {"pools": [{"rolls": 1, "entries": [
        {"type": "item", "name": ITEM, "weight": 1}]}]})


# ================================================================ the boats (entities)
def boat_behavior(row):
    seats = [{"position": seat, "min_rider_count": 0, "max_rider_count": len(row["seats"])} for seat in row["seats"]]
    # speed on water: one group per (boat level, Faster Engine level), ocean:speed_<level>_<engine>, each with its own
    # underwater_movement (the base value below is level 1 / engine 0, for boats that never got an event);
    # boat.js fires the event of the same name on every boat
    speeds = speed_values(row)
    names = [(f"ocean:speed_{lv + 1}_{e}", v) for lv, row_v in enumerate(speeds) for e, v in enumerate(row_v)]
    groups = {g: {"minecraft:underwater_movement": {"value": v}} for g, v in names}
    events = {g: {"remove": {"component_groups": [o for o in groups if o != g]}, "add": {"component_groups": [g]}}
              for g in groups}
    description = {"identifier": row["id"], "is_spawnable": False, "is_summonable": True}
    if len(row["levels"]) > 1:
        # the Old Boat's level (which parts and skin show) and whether its lamp is lit; set by boat.js
        description["properties"] = {
            "ocean:level": {"type": "int", "range": [1, len(row["levels"])], "default": 1, "client_sync": True},
            "ocean:lamp": {"type": "bool", "default": False, "client_sync": True}}
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": description,
        "component_groups": groups,
        "events": events,
        "components": {
            "minecraft:type_family": {"family": ["ocean_boat", row["key"], "inanimate"]},
            "minecraft:collision_box": {"width": row["width"], "height": row["height"]},
            "minecraft:physics": {},
            "minecraft:buoyant": {"liquid_blocks": ["minecraft:water", "minecraft:flowing_water"],
                                  "simulate_waves": not row["steady"], "base_buoyancy": 1.0, "apply_gravity": True},
            "minecraft:movement": {"value": LAND_SPEED},
            "minecraft:underwater_movement": {"value": speeds[0][0]},
            "minecraft:movement.basic": {},
            # the captain (seat 0) steers: the boat turns the way they look and goes when they press forward
            "minecraft:input_ground_controlled": {},
            "minecraft:rideable": {"seat_count": len(seats), "family_types": RIDERS, "controlling_seat": 0,
                                   "interact_text": "action.interact.ride.boat", "pull_in_entities": False,
                                   "crouching_skip_interact": True, "seats": seats},
            "minecraft:health": {"value": 20, "max": 20},
            # nobody can break it by accident (punches, arrows, fire, lava...); only falling out of the world counts
            "minecraft:damage_sensor": {"triggers": [{"cause": "void", "deals_damage": "yes"},
                                                     {"cause": "all", "deals_damage": "no"}]},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": False},
            "minecraft:conditional_bandwidth_optimization": {},
        }}}


def boat_model(row):
    """-> (geometry json, skin image, model) for one boat."""
    model = MODELS[row["key"]]()
    boxes = [cb for _, cb in model["cubes"]]
    need = max(2 * (int(b["size"][0] + 0.999) + int(b["size"][2] + 0.999)) for b in boxes)
    image, width, height = blocks.texture(boxes, width=128 if need <= 128 else 256)
    bones = []
    for name, (parent, pivot) in model["bones"].items():
        bone = {"name": name, "pivot": [float(v) for v in pivot],
                "cubes": [{"origin": [float(v) for v in cb["origin"]], "size": [float(v) for v in cb["size"]],
                           "uv": cb["uv"]} for b, cb in model["cubes"] if b == name]}
        if parent:
            bone["parent"] = parent
        bones.append(bone)
    if row["key"] == "old_boat":
        # the clean skin (Fix Up level 5+): the same boxes in the same places on the texture, painted fresh
        clean = old_boat(clean=True)
        image2 = Image.new("RGBA", image.size, (0, 0, 0, 0))
        px = image2.load()
        for (_, wb), (_, cb) in zip(model["cubes"], clean["cubes"]):
            assert wb["size"] == cb["size"]
            for face, (fx, fy, fw, fh) in blocks.faces(wb).items():
                for yy in range(fh):
                    for xx in range(fw):
                        px[fx + xx, fy + yy] = cb["paint"](face, xx, yy, fw, fh)
        model["clean_image"] = image2
    big = max(row["back"], row["front"]) * 2 + 1
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ocean.{row['key']}", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": big, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1, 0]},
        "bones": bones}]}
    return geo, image, model


def shows(expr, level, lamp):
    """Work out one of boat_models.OLD_BOAT_SHOW's Molang conditions in Python (for the pictures)."""
    e = (expr.replace("!q.property('ocean:lamp')", str(not lamp)).replace("q.property('ocean:lamp')", str(lamp))
         .replace("q.property('ocean:level')", str(level)).replace("&&", " and "))
    return eval(e)


def hidden(model, level=1, lamp=False):
    """The bones not shown at this Old Boat level (none for other boats)."""
    return {bone for bone, expr in model.get("show", {}).items() if not shows(expr, level, lamp)}


def shop_picture(geo, image, hide=(), size=64, view="three_quarter"):
    """A picture of the boat for the Boat Shop (drawn with the ant add-on's model renderer); `hide`: bone names."""
    from ants import bosses_gen
    g = geo["minecraft:geometry"][0]
    bones = [{"name": b["name"], "parent": b.get("parent"), "pivot": b["pivot"], "rotation": [0, 0, 0],
              "cubes": b["cubes"] if b["name"] not in hide else []} for b in g["bones"]]
    span = max(max(abs(c["origin"][2]), abs(c["origin"][2] + c["size"][2])) for b in bones for c in b["cubes"])
    pic = bosses_gen.render(bones, image, view=view, size=(256, 256), zoom=100.0 / span, ground=0.62)
    px = pic.load()
    for y in range(pic.height):
        for x in range(pic.width):
            r, g, b, _ = px[x, y]
            if (r, g, b) in ((196, 214, 190), (120, 140, 110)) or (g * 2 < r and g * 2 < b):
                px[x, y] = (0, 0, 0, 0)            # the background, and the renderer's pink for holes (nets)
    box = pic.getbbox()
    pic = pic.crop(box)
    side = max(pic.size)
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.paste(pic, ((side - pic.width) // 2, (side - pic.height) // 2))
    return sq.resize((size, size), Image.LANCZOS)


def lit(image):
    """The skin with the glowing lamp's glass (alpha 0 for the glowing material) made solid, for pictures only."""
    img = image.copy()
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 0 and r > 200 and g > 180:
                px[x, y] = (r, g, b, 255)
    return img


def old_boat_pictures(geo, model):
    """{level: picture} of the Old Boat at every Fix Up level (the lamp lit from level 3)."""
    out = {}
    for level in range(1, 7):
        skin = model["clean_image"] if level >= 5 else model["image"]
        out[level] = shop_picture(geo, lit(skin), hide=hidden(model, level, lamp=level >= 3))
    return out


def boat_client(pack, row, geo, image, model):
    key = row["key"]
    pack.json(pack.rp / f"models/entity/{key}.geo.json", geo)
    folder = pack.rp / "textures/ocean/entity"
    folder.mkdir(parents=True, exist_ok=True)
    image.save(folder / f"{key}.png")
    anims = {name: f"animation.ocean.{key}.{name}" for name in model["anims"]}
    materials = {"default": "entity_alphatest"}
    textures = {"default": f"textures/ocean/entity/{key}"}
    controller = "controller.render.ocean.boat"
    if "clean_image" in model:
        # the Old Boat: a second (clean) skin, and the lit lamp glows (entity_emissive_alpha: alpha 0 = full bright)
        model["clean_image"].save(folder / f"{key}_clean.png")
        textures["clean"] = f"textures/ocean/entity/{key}_clean"
        materials["glow"] = "entity_emissive_alpha"
        controller = "controller.render.ocean.old_boat"
    pack.json(pack.rp / f"entity/{key}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {
        "description": {
            "identifier": row["id"],
            "materials": materials,
            "textures": textures,
            "geometry": {"default": f"geometry.ocean.{key}"},
            "render_controllers": [controller],
            "animations": anims,
            "scripts": {"pre_animation": ["v.row = math.clamp(q.ground_speed / 3.0, 0, 1);",
                                          "v.run = q.ground_speed > 0.4 ? 1 : 0;"],
                        "animate": list(anims)}}}})
    return {f"animation.ocean.{key}.{name}": {"loop": True, "bones": bones} for name, bones in model["anims"].items()}


def boats_js(rows):
    keep = ["key", "id", "name", "price", "speed", "moor", "back", "front", "half", "perk", "net", "blurb"]
    keep += ["levels", "level_net"]
    table = [dict({k: r[k] for k in keep}, seats=len(r["seats"]), icon=f"textures/ocean/items/boat_{r['key']}",
                  water=speed_values(r)) for r in rows]
    return ("// Generated by tools/make_ocean.py from tools/ocean/boat_gen.py - change the table there.\n"
            "// Every boat: key, entity id, name, Boat Shop price (Sand Dollars), speed (blocks/s), seats,\n"
            "// moor (how far past the dock end it waits), back/front/half (its size in blocks), perk, net (seconds),\n"
            "// levels: its speed at each of its own levels (only the Old Boat has more than one: Fix Up the Old Boat),\n"
            "// level_net: the Old Boat's net at its top level (seconds),\n"
            "// water[level - 1][engine]: its minecraft:underwater_movement (event ocean:speed_<level>_<engine>).\n"
            f"export const BOATS = {json.dumps(table, indent=2)};\n"
            "export const BOAT_BY_ID = Object.fromEntries(BOATS.map((b) => [b.id, b]));\n"
            "export const BOAT_BY_KEY = Object.fromEntries(BOATS.map((b) => [b.key, b]));\n"
            "// Boat Upgrades (Boat Port Post menu): key (saved with the shack's upgrades), short (cheat name), prices per\n"
            "// level, says (what each level does); engine: faster (speed x), finder: luck, nets: more (catches x).\n"
            f"export const BOAT_UPGRADES = {json.dumps(BOAT_UPGRADES, indent=2)};\n"
            "export const BOAT_UPGRADE = Object.fromEntries(BOAT_UPGRADES.map((u) => [u.short, u]));\n"
            "// What every Boat Port gets at each Old Boat level (2-6): boat.js PORT_STEPS builds it.\n"
            f"export const PORT_LEVELS = {json.dumps(PORT_LEVELS, indent=2)};\n")


def draw_engine_icon():
    """Faster Engine: a little red outboard motor with speed lines."""
    rows = [
        "................",
        "......RRRRR.....",
        ".....RrrrrrR....",
        ".....RrWWrrR....",
        "-....RrrrrrR....",
        "---..RRRRRRR....",
        "......gGGGg.....",
        "-.....gGGGg.....",
        "---....gGg......",
        ".......gGg......",
        "-......gGg......",
        "---....gGg......",
        "......ppgpp.....",
        ".....p.gGg.p....",
        "......ppgpp.....",
        "................",
    ]
    return grid(rows, {"R": "8e1b1b", "r": "d23b2b", "W": "f4f4f4", "g": "3a3a3a", "G": "6b6f73", "p": "e3c04a",
                       "-": "9fd3ff"})


def draw_finder_icon():
    """Fish Finder: a round green sonar screen with rings, a sweep line and a fish blip."""
    rows = [
        "................",
        ".....kkkkkk.....",
        "...kkddddddkk...",
        "..kddddddddddk..",
        "..kdddLdddddddk.",
        ".kddLddddddddddk",
        ".kdLddddLLddddk.",
        ".kdLdddL##LdFdk.",
        ".kdLdddL##LFFFk.",
        ".kdLddddLLddFdk.",
        ".kddLddddddddddk",
        "..kdddLddddddk..",
        "..kddddddddddk..",
        "...kkddddddkk...",
        ".....kkkkkk.....",
        "......ssss......",
    ]
    return grid(rows, {"k": "2b2f33", "d": "0f3d22", "L": "3fbf6a", "#": "9cff9c", "F": "ffd65a", "s": "6b6f73"})


def build(pack):
    item(pack)
    block(pack)
    pack.icon("boat_engine", draw_engine_icon())
    pack.icon("fish_finder", draw_finder_icon())
    animations = {}
    for row in BOATS:
        pack.json(pack.bp / f"entities/{row['key']}.json", boat_behavior(row))
        geo, image, model = boat_model(row)
        animations.update(boat_client(pack, row, geo, image, model))
        if "clean_image" in model:
            model["image"] = image
            pics = old_boat_pictures(geo, model)
            pack.icon(f"boat_{row['key']}", pics[1])
            for level in range(2, 7):
                pack.icon(f"boat_{row['key']}_l{level}", pics[level])
        else:
            pack.icon(f"boat_{row['key']}", shop_picture(geo, image))
        pack.lang(f"entity.{row['id']}.name", row["name"])
    pack.json(pack.rp / "animations/ocean_boats.animation.json", {"format_version": "1.8.0", "animations": animations})
    pack.json(pack.rp / "render_controllers/ocean_boats.render_controllers.json", {
        "format_version": "1.8.0", "render_controllers": {"controller.render.ocean.boat": {
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": ["Texture.default"]},
            # the Old Boat: which parts show at its Fix Up level, the clean skin from level 5, the lit lamp glows
            "controller.render.ocean.old_boat": {
                "geometry": "Geometry.default",
                "arrays": {"textures": {"Array.skins": ["Texture.default", "Texture.clean"]}},
                "textures": ["Array.skins[q.property('ocean:level') >= 5 ? 1 : 0]"],
                "materials": [{"*": "Material.default"}] + [{bone: "Material.glow"} for bone in OLD_BOAT_GLOW],
                "part_visibility": [{"*": True}] + [{bone: expr} for bone, expr in OLD_BOAT_SHOW.items()]}}})
    pack.text(pack.bp / "scripts/boats_table.js", boats_js(BOATS))
