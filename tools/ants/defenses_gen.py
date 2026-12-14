"""Nest defenses: everything the generator makes for the Ant Shop's "Defenses" page (doors and walls).
The names and numbers are in defenses.py, the prices in shop.py; the script side is scripts/defenses.js.
Loaded by tools/make_ants.py.

    - four door blocks (ants:door_iron / _gold / _diamond / _laser). A door is two of them, one above the other.
      Block states, all set by the script:
          ants:mode   0 shut (but you can walk through: nobody is attacking)   1 slid open
                      2 LOCKED (solid: an enemy is in the tunnel)             3 broken
          ants:crack  0-3   how battered it looks (a laser door loses beams instead of getting cracks)
          ants:top    0 the lower half, 1 the upper half (it has the little window)
          ants:turn   0 the tunnel runs north-south, 1 east-west
    - three wall blocks (ants:wall_stone / _iron / _crystal)
    - the traps (scripts/traps.js): three goo puddles for the tunnel steps (ants:goo_sap / _honey / _silk),
      three acid tanks for the mound (ants:acid_squirter / _sprayer / _cannon), three stone pockets for the
      tunnel ceiling (ants:pebble_pocket / rock_pocket / boulder_pocket), and the particles ants:acid,
      ants:acid_splash and ants:pebble_<key> (the falling stones, one size per level), and three barbed wire
      blocks for the ring round the nest hole (ants:wire_barbed / _razor / _electric)
    - the pictures for the shop page, and scripts/defenses_table.js: the table again, for the scripts
"""
import json

from PIL import Image

from . import blocks, shop
from .defenses import (DOOR_KEY, WALLS_KEY, DOORS, WALLS, BITES, BITE_OTHER, BITE_KING,
                       STICKY_KEY, ACID_KEY, PEBBLE_KEY, STICKY, ACID, PEBBLES, WIRE_KEY, WIRE)
from .icons import grid
from .jobs_gen import NO_MINING, EMPTY_LOOT
from .model import hexc, shade, mix

PAGE = "defenses"                                     # the "page" of the two shop.py rows
STATES = {"ants:mode": [0, 1, 2, 3], "ants:crack": [0, 1, 2, 3], "ants:top": [0, 1], "ants:turn": [0, 1]}
PANEL = {"origin": [-8, 0, -1.5], "size": [16, 16, 3]}   # what stops a raider at a locked door
TAP = {"origin": [-8, 0, -2], "size": [16, 16, 4]}        # what you can tap
CLEAR = (0, 0, 0, 0)
LASER_FRAMES = 4                                      # pictures in the laser's shimmer...
LASER_TICKS = 3                                       # ...and game ticks each one is shown

# where the cracks run on a door's 14 x 16 face, one list per crack level (each level adds to the one before)
CRACKS = [
    [(3, 0), (3, 1), (4, 2), (4, 3), (5, 4), (6, 5), (6, 6), (7, 7), (5, 5), (8, 7)],
    [(13, 5), (12, 5), (11, 6), (10, 6), (9, 7), (8, 8), (8, 9), (7, 10), (9, 9), (10, 10), (11, 11), (6, 11)],
    [(2, 15), (2, 14), (3, 13), (4, 12), (4, 11), (5, 10), (1, 12), (0, 11), (6, 13), (7, 14), (11, 12), (12, 13),
     (12, 14), (13, 15), (10, 2), (11, 2), (10, 3), (11, 3), (2, 8), (2, 9), (3, 9)],
]


def _noise(*key):
    """The same "random" number from 0 to 1 every time for the same key."""
    h = 2166136261
    for part in key:
        for ch in str(part):
            h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return (h % 1000) / 1000.0


# ---------------------------------------------------------------- what a door's face looks like
def door_face(door, top, x, y):
    """The colour of one pixel of a door's 14 x 16 face (x 0-13 from the left, y 0-15 from the top)."""
    key = door["key"]
    main, dark, light, window = (hexc(door[k]) for k in ("main", "dark", "light_c", "window"))
    k = shade(main, int(_noise(key, top, x, y) * 10) - 5)
    if key == "iron":                    # plates with rivets, and a barred window up high
        if y % 8 == 7 or x in (0, 13):
            k = dark
        elif y % 8 == 0:
            k = light
        elif x in (2, 11) and y % 8 == 3:
            k = dark
        elif x in (2, 11) and y % 8 == 4:
            k = light
        if top and 3 <= x <= 10 and 2 <= y <= 6:
            k = dark if (x in (3, 10) or y in (2, 6)) else (shade(main, -30) if x in (5, 8) else window)
    elif key == "gold":                  # a criss-cross pattern in a bright frame, and a round window
        if x in (0, 13) or y in (0, 15):
            k = dark
        elif x in (1, 12) or y in (1, 14):
            k = light
        elif (x + y) % 6 == 0 or (x - y) % 6 == 0:
            k = shade(main, -28)
        if top:
            far = (x - 6.5) ** 2 + (y - 5.5) ** 2
            if far <= 8:
                k = hexc("9fc4ff") if (x, y) in ((5, 4), (6, 4), (5, 5)) else window
            elif far <= 13:
                k = dark
        elif (x - 6.5) ** 2 + (y - 7.5) ** 2 <= 4:
            k = light                     # a little sun on the lower half
    else:                                # diamond: cut-gem facets and sparkles
        fx, fy = x % 7, y % 8
        if x in (0, 13):
            k = dark
        elif fx + fy < 5:
            k = mix(main, light, 0.55)
        elif fx + fy > 9:
            k = mix(main, dark, 0.55)
        if _noise(key, "spark", top, x, y) > 0.95 and x not in (0, 13):
            k = hexc("ffffff")
        if top:
            far = abs(x - 6.5) + abs(y - 5.5)
            if far <= 3:
                k = window if far > 1 else light
            elif far <= 4:
                k = light
    return k


def _leaf(door, top):
    edge = hexc(door["dark"])

    def paint(face, x, y, w, h):
        if face in ("front", "back") and w == 14:
            return door_face(door, top, x if face == "front" else 13 - x, y)
        return shade(edge, int(_noise(door["key"], face, x, y) * 8))
    return paint


def _metal(door, part, emitters=()):
    """Posts, the bar over the top and what is left of a broken door: the door's dark colour, a little uneven.
    emitters: rows (from the top) where a laser door's posts have a glowing dot."""
    base, glow = hexc(door["dark"]), hexc(door.get("glow", "ffffff"))

    def paint(face, x, y, w, h):
        if emitters and face in ("front", "back") and y in emitters and 1 <= x <= 2:
            return glow
        k = shade(base, int(_noise(door["key"], part, face, x, y) * 14) - 4)
        return shade(k, 10) if face == "top" else k
    return paint


def _crack(level):
    marks = set(CRACKS[level])

    def paint(face, x, y, w, h):
        if face in ("front", "back") and w == 14:
            xx = x if face == "front" else 13 - x
            if (xx, y) in marks:
                return (26, 22, 20, 255)
        return CLEAR
    return paint


def _beam(door, n, frame):
    """A laser beam: bright, with lighter sparks that run along it (frame = which picture of the shimmer)."""
    beam, glow = hexc(door["beam"]), hexc(door["glow"])

    def paint(face, x, y, w, h):
        t = (x + y + n * 2 + frame) % LASER_FRAMES
        k = glow if t == 0 else shade(beam, 34) if t == 1 else beam
        return k[:3] + (235,)
    return paint


def door_boxes(door, frame=0):
    """Every little box of a door block, each on the bone that shows it (see `visible`)."""
    laser = door["key"] == "laser"
    rows = (2, 7, 12) if laser else ()             # (where the sideways beams leave the posts, counted from the top)
    post = _metal(door, "post", rows)
    out = [
        {"origin": (-8, 0, -2), "size": (1, 16, 4), "paint": post, "bone": "frame"},
        {"origin": (7, 0, -2), "size": (1, 16, 4), "paint": post, "bone": "frame"},
        {"origin": (-7, 15, -2), "size": (14, 1, 4), "paint": _metal(door, "cap"), "bone": "cap"},
    ]
    if laser:
        for n, y in enumerate((3, 8, 13)):         # three beams across...
            out.append({"origin": (-7, y, -0.5), "size": (14, 1, 1), "paint": _beam(door, n, frame), "bone": f"beam{n}"})
        for n, x in enumerate((-5, -0.5, 4)):      # ...and three up and down
            out.append({"origin": (x, 0, -0.5), "size": (1, 16, 1), "paint": _beam(door, n + 3, frame), "bone": f"beam{n + 3}"})
        dim = _metal(door, "stub")
        for y in (3, 8, 13):                       # switched off (open or broken): only the little nozzles are left
            out.append({"origin": (-7, y, -0.5), "size": (1, 1, 1), "paint": dim, "bone": "off"})
            out.append({"origin": (6, y, -0.5), "size": (1, 1, 1), "paint": dim, "bone": "off"})
        return out
    for top in (0, 1):
        out.append({"origin": (-7, 0, -1), "size": (14, 16, 2), "paint": _leaf(door, top), "bone": f"leaf{top}"})
    side = _leaf(door, 0)
    out.append({"origin": (-7, 0, -1), "size": (2, 16, 2), "paint": side, "bone": "open"})     # slid into the posts
    out.append({"origin": (5, 0, -1), "size": (2, 16, 2), "paint": side, "bone": "open"})
    for n in range(3):
        # (the same box as the door leaf, puffed up a little so the cracks lie just on top of it)
        out.append({"origin": (-7, 0, -1), "size": (14, 16, 2), "inflate": 0.2, "paint": _crack(n), "bone": f"crack{n + 1}"})
    bits = _metal(door, "bits")
    for origin, size in (((-7, 0, -1), (3, 6, 2)), ((4, 0, -1), (3, 4, 2)), ((-4, 0, -5), (3, 1, 3)), ((1, 0, 3), (2, 1, 2))):
        out.append({"origin": origin, "size": size, "paint": bits, "bone": "broken0"})          # stumps and rubble below
    for origin, size in (((-7, 11, -1), (2, 5, 2)), ((5, 13, -1), (2, 3, 2))):
        out.append({"origin": origin, "size": size, "paint": bits, "bone": "broken1"})          # splinters above
    return out


def visible(door):
    """bone -> when it shows (the block's states)."""
    mode, crack, top = "q.block_state('ants:mode')", "q.block_state('ants:crack')", "q.block_state('ants:top')"
    shut = f"({mode} == 0 || {mode} == 2)"
    out = {"cap": f"{top} == 1"}
    if door["key"] == "laser":
        # a battered laser door loses beams: 6 of them, then 5, 3, 2
        for n, last in enumerate((3, 0, 2, 1, 3, 1)):
            out[f"beam{n}"] = f"{shut} && {crack} <= {last}"
        out["off"] = f"({mode} == 1 || {mode} == 3)"
        return out
    for t in (0, 1):
        out[f"leaf{t}"] = f"{shut} && {top} == {t}"
        out[f"broken{t}"] = f"{mode} == 3 && {top} == {t}"
    out["open"] = f"{mode} == 1"
    for n in (1, 2, 3):
        out[f"crack{n}"] = f"{shut} && {crack} >= {n}"
    return out


def _geometry(short, boxes, width, height):
    bones = {}
    for b in boxes:
        cube = {"origin": [float(v) for v in b["origin"]], "size": [float(v) for v in b["size"]], "uv": b["uv"]}
        if "inflate" in b:
            cube["inflate"] = b["inflate"]
        bones.setdefault(b["bone"], []).append(cube)
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ants.block.{short}", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]},
        "bones": [{"name": name, "pivot": [0, 0, 0], "cubes": cubes} for name, cubes in bones.items()]}]}


# ---------------------------------------------------------------- what a wall block looks like
def wall_face(wall, x, y):
    """One pixel of a wall block's 16 x 16 side."""
    key = wall["key"]
    main, dark, light = (hexc(wall[k]) for k in ("main", "dark", "light_c"))
    k = shade(main, int(_noise(key, x, y) * 12) - 6)
    if key == "stone":                   # bricks
        row = y // 4
        if y % 4 == 3 or (x + (4 if row % 2 else 0)) % 8 == 7:
            k = dark
        elif y % 4 == 0:
            k = shade(k, 10)
    elif key == "iron":                  # four riveted plates
        if x % 8 in (0, 7) or y % 8 in (0, 7):
            k = dark if (x % 8 == 7 or y % 8 == 7) else light
        elif (x % 8, y % 8) in ((2, 2), (5, 2), (2, 5), (5, 5)):
            k = dark
    else:                                # crystal: slanted facets, sparkles, a grey metal rim (like Reinforced Crystal tools)
        band = (x + y) % 8
        if x in (0, 15) or y in (0, 15):
            k = hexc("7c828c") if (x == 15 or y == 15) else hexc("c4c9d1")
        elif band < 2:
            k = light
        elif band > 5:
            k = mix(main, dark, 0.6)
        if _noise(key, "spark", x, y) > 0.96 and 0 < x < 15 and 0 < y < 15:
            k = hexc("ffffff")
    return k


def wall_boxes(wall):
    def paint(face, x, y, w, h):
        k = wall_face(wall, x, y)
        return shade(k, 8) if face == "top" else shade(k, -14) if face == "bottom" else k
    return [{"origin": (-8, 0, -8), "size": (16, 16, 16), "paint": paint}]


# ---------------------------------------------------------------- the traps
def _blob(key, x, y, size=16, wobble=2.2):
    """Is pixel (x, y) inside a lumpy round puddle? (The same lumps every time for the same key.)"""
    import math
    cx = cy = (size - 1) / 2
    ang = math.atan2(y - cy, x - cx)
    edge = size / 2 - 0.6 - wobble * (0.5 + 0.5 * math.sin(ang * 3 + _noise(key, "a") * 6)) * (0.6 + 0.4 * _noise(key, int(ang * 3)))
    return (x - cx) ** 2 + (y - cy) ** 2 <= edge * edge


def goo_face(goo, x, y):
    """One pixel of a goo puddle seen from above (see-through outside the puddle)."""
    key = goo["key"]
    main, dark, shine = (hexc(goo[k]) for k in ("main", "dark", "shine"))
    if key == "silk":                                  # a spider web: spokes and rings
        import math
        cx = cy = 7.5
        d = math.hypot(x - cx, y - cy)
        ang = (math.degrees(math.atan2(y - cy, x - cx)) + 360) % 45
        if d > 7.9:
            return CLEAR
        if ang < 6 or ang > 39 or abs(d - 2.5) < 0.5 or abs(d - 5) < 0.5 or abs(d - 7.4) < 0.45:
            return shine if _noise(key, x, y) > 0.7 else main
        return CLEAR if _noise(key, "gap", x, y) > 0.25 else dark[:3] + (255,)
    if not _blob(key, x, y):
        return CLEAR
    k = shade(main, int(_noise(key, x, y) * 14) - 7)
    if not _blob(key, x, y, 16, 4.2):
        k = dark                                       # the edge is darker
    if (x - 5) ** 2 + (y - 5) ** 2 <= 2.5 or (x, y) in ((9, 4), (10, 4), (4, 9)):
        k = shine                                      # shiny spots
    return k


def goo_boxes(goo):
    def paint(face, x, y, w, h):
        if face in ("top", "bottom"):
            return goo_face(goo, x, y)
        return CLEAR
    return [{"origin": (-8, 0, -8), "size": (16, 0.5, 16), "paint": paint}]


def _tank(acid, part):
    main, dark, juice, glow = (hexc(acid[k]) for k in ("main", "dark", "acid", "glow"))

    def paint(face, x, y, w, h):
        key = acid["key"]
        if part == "acid":
            return glow if _noise(key, part, face, x, y) > 0.8 else juice
        if part == "nozzle":
            return glow if (face == "top") else shade(dark, int(_noise(key, part, x, y) * 10) - 5)
        k = shade(main, int(_noise(key, part, face, x, y) * 16) - 8)
        if face in ("top", "bottom"):
            return shade(k, -20)
        if y in (1, h - 2) or (key == "cannon" and x % 4 == 0):
            k = dark                                   # bands round the tank (and rivets on the cannon)
        if face == "front" and key != "squirter" and 2 <= y <= 3 and w // 2 - 2 <= x <= w // 2 + 1:
            k = juice                                  # a little window: how much acid is in it
        return k
    return paint


def acid_boxes(acid):
    """An acid tank: a pot, acid in its open top, and a nozzle pointing up."""
    w, h, nz, nh = {"squirter": (8, 6, 2, 4), "sprayer": (10, 8, 2, 5), "cannon": (12, 9, 4, 6)}[acid["key"]]
    out = [{"origin": (-w / 2, 0, -w / 2), "size": (w, h, w), "paint": _tank(acid, "pot")},
           {"origin": (-w / 2 + 1, h, -w / 2 + 1), "size": (w - 2, 0.5, w - 2), "paint": _tank(acid, "acid")},
           {"origin": (-nz / 2, h, -nz / 2), "size": (nz, nh, nz), "paint": _tank(acid, "nozzle")}]
    if acid["key"] == "cannon":                       # a ring round the cannon's wide mouth
        out.append({"origin": (-3, h + nh - 1, -3), "size": (6, 1, 6), "paint": _tank(acid, "pot")})
    return out


def pocket_face(peb, face, x, y):
    """One pixel of a stone pocket: tunnel-mud all round, and stones poking out underneath."""
    key = peb["key"]
    main, dark, stone = hexc(peb["main"]), hexc(peb["dark"]), hexc(peb["stone"])
    k = shade(main, int(_noise(key, face, x, y) * 18) - 9)
    if face == "bottom":
        far = (x - 7.5) ** 2 + (y - 7.5) ** 2
        lumps = {"pebble": 2.2, "rock": 3.0, "boulder": 4.2}[key]
        if far <= 36:
            # stones: round lumps on a grid, with a light top-left and a dark edge
            gx, gy = x % 5, y % 5
            r2 = (gx - 2) ** 2 + (gy - 2) ** 2
            if r2 <= lumps:
                k = shade(stone, 30 if gx + gy <= 2 else 0)
            elif r2 <= lumps + 2:
                k = shade(stone, -45)
            else:
                k = shade(dark, -20)
        elif far <= 48:
            k = dark
    elif _noise(key, "pebble", face, x, y) > 0.93:
        k = shade(stone, -10)                          # a stone or two in the mud
    return k


def pocket_boxes(peb):
    def paint(face, x, y, w, h):
        return pocket_face(peb, face, x, y)
    return [{"origin": (-8, 0, -8), "size": (16, 16, 16), "paint": paint}]


# the particles: the acid that flies, its splash, and the falling stones
ACID_PARTICLE = "ants:acid"
SPLASH_PARTICLE = "ants:acid_splash"


def pebble_particle_id(peb):
    return f"ants:pebble_{peb['key']}"


def _particle(identifier, texture, size, components):
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": identifier, "basic_render_parameters": {
            "material": "particles_alpha", "texture": texture}},
        "components": {
            "minecraft:emitter_lifetime_once": {"active_time": 0.1},
            **components,
            "minecraft:particle_appearance_billboard": {
                "size": [size, size], "facing_camera_mode": "lookat_xyz",
                "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}},
            "minecraft:particle_appearance_lighting": {}}}}


def particles():
    """identifier -> particle file content"""
    out = {
        ACID_PARTICLE: _particle(ACID_PARTICLE, "textures/ants/particles/acid", 0.14, {
            "minecraft:emitter_rate_instant": {"num_particles": 1},
            "minecraft:emitter_shape_point": {},
            "minecraft:particle_lifetime_expression": {"max_lifetime": 0.3}}),
        SPLASH_PARTICLE: _particle(SPLASH_PARTICLE, "textures/ants/particles/acid", 0.09, {
            "minecraft:emitter_rate_instant": {"num_particles": 8},
            "minecraft:emitter_shape_sphere": {"radius": 0.2, "direction": "outwards"},
            "minecraft:particle_initial_speed": "math.random(1.5, 3.0)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": 1},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.4, 0.7)"}}),
    }
    for peb in PEBBLES:
        pid = pebble_particle_id(peb)
        out[pid] = _particle(pid, "textures/ants/particles/pebble", peb["size"], {
            "minecraft:emitter_rate_instant": {"num_particles": 1},
            "minecraft:emitter_shape_point": {"direction": ["math.random(-0.2, 0.2)", -1, "math.random(-0.2, 0.2)"]},
            "minecraft:particle_initial_speed": "math.random(0.5, 1.5)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -16, 0]},
            "minecraft:particle_motion_collision": {"collision_radius": peb["size"] / 2, "coefficient_of_restitution": 0.3,
                                                    "collision_drag": 4, "expire_on_contact": False},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.8, 1.2)"}})
    return out


def acid_picture():
    img = Image.new("RGBA", (8, 8), CLEAR)
    px = img.load()
    juice, glow = hexc(ACID[1]["acid"]), hexc(ACID[1]["glow"])
    for y in range(8):
        for x in range(8):
            far = (x - 3.5) ** 2 + (y - 3.5) ** 2
            if far <= 12:
                px[x, y] = glow if far <= 3 and x < 4 and y < 4 else juice if far <= 8 else shade(juice, -50)
    return img


def pebble_picture():
    img = Image.new("RGBA", (8, 8), CLEAR)
    px = img.load()
    stone = hexc(PEBBLES[0]["stone"])
    for y in range(8):
        for x in range(8):
            far = (x - 3.5) ** 2 + (y - 3.5) ** 2 * 1.3
            if far <= 13:
                px[x, y] = shade(stone, 35) if x + y <= 4 else shade(stone, -40) if far > 8 else stone
    return img


# ---------------------------------------------------------------- pictures for the shop page
def goo_icon(goo):
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    for y in range(16):
        for x in range(16):
            px[x, y] = goo_face(goo, x, y)
    return img


def acid_icon(acid):
    """The tank from the side: pot, nozzle and a squirt of acid flying off."""
    main, dark, juice, glow = (hexc(acid[k]) for k in ("main", "dark", "acid", "glow"))
    w = {"squirter": 8, "sprayer": 10, "cannon": 12}[acid["key"]]
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    x0 = (16 - w) // 2
    for y in range(9, 16):
        for x in range(x0, x0 + w):
            px[x, y] = dark if y in (10, 14) or x in (x0, x0 + w - 1) else shade(main, int(_noise(acid["key"], x, y) * 16) - 8)
    nz = 4 if acid["key"] == "cannon" else 2
    for y in range(5, 9):
        for x in range(8 - nz // 2, 8 + nz // 2):
            px[x, y] = dark
    for x in range(8 - nz // 2, 8 + nz // 2):
        px[x, 4] = glow
    for n, (x, y) in enumerate(((9, 3), (10, 2), (11, 1), (12, 1), (13, 2))):
        px[x, y] = glow if n % 2 else juice
    return img


def _strand(wire, along):
    main, dark = hexc(wire["main"]), hexc(wire["dark"])

    def paint(face, x, y, w, h):
        n = x if along == "x" else (y if face in ("top", "bottom") else x)
        return dark if n % 2 else main                 # two wires twisted together
    return paint


def wire_boxes(wire):
    """Wire strands across the block both ways, at different heights so they look tangled, with barbs on them."""
    barb = hexc(wire["barb"])
    t = 0.6
    out = []
    for y in (3, 9):
        out.append({"origin": (-8, y, -t / 2), "size": (16, t, t), "paint": _strand(wire, "x")})
    for y in (6, 12):
        out.append({"origin": (-t / 2, y, -8), "size": (t, t, 16), "paint": _strand(wire, "z")})
    for y in (3, 9):                                   # barbs: little spikes sticking out of the strands
        for x in (-6, -2, 2, 6):
            out.append({"origin": (x - 0.25 + (1 if y == 9 else 0), y - 0.7, -0.25), "size": (0.5, 2, 0.5), "paint": barb})
    for y in (6, 12):
        for z in (-6, -2, 2, 6):
            out.append({"origin": (-0.25, y - 0.7, z - 0.25 + (1 if y == 12 else 0)), "size": (0.5, 2, 0.5), "paint": barb})
    return out


def wire_icon(wire):
    """Two strands of wire with barbs (and a spark on the electric one)."""
    main, dark, barb = hexc(wire["main"]), hexc(wire["dark"]), hexc(wire["barb"])
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    for row in (5, 11):
        for x in range(16):
            px[x, row] = dark if (x + row) % 2 else main
        for x in (2, 7, 12):
            bx = x + (2 if row == 11 else 0)
            if bx < 16:
                px[bx, row - 1] = px[bx, row + 1] = barb
                if bx + 1 < 16:
                    px[bx + 1, row - 2] = barb
                if bx - 1 >= 0:
                    px[bx - 1, row + 2] = barb
    if wire["key"] == "electric":
        for x, y in ((8, 0), (7, 1), (8, 2), (9, 3), (8, 4)):
            px[x, y] = hexc("ffffff") if y % 2 else barb
    return img


def pocket_icon(peb):
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    for y in range(16):
        for x in range(16):
            px[x, y] = pocket_face(peb, "bottom", x, y)
    return img


def door_icon(door):
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    post = hexc(door["dark"])
    for y in range(16):
        px[0, y] = px[15, y] = post
        for x in range(14):
            if door["key"] == "laser":
                if x in (2, 6, 7, 11) or y in (2, 7, 8, 13):
                    px[x + 1, y] = hexc(door["glow"] if (x + y) % 4 == 0 else door["beam"])
            else:
                px[x + 1, y] = door_face(door, 1, x, y)
    return img


def wall_icon(wall):
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    for y in range(16):
        for x in range(16):
            px[x, y] = wall_face(wall, x, y)
    return img


SHIELD = [
    "................",
    "..dddddddddddd..",
    ".dLLLLLLmmmmmmd.",
    ".dLwwLLLmmmmmmd.",
    ".dLwLLLLmmmmmmd.",
    ".dLLLLLLmmmmmmd.",
    ".dLLLLLLmmmmmmd.",
    ".dmmmmmmkkkkkkd.",
    ".dmmmmmmkkkkkkd.",
    ".dmmmmmmkkkkkkd.",
    "..dmmmmmkkkkkd..",
    "..dmmmmmkkkkkd..",
    "...dmmmmkkkkd...",
    "....ddmmkkdd....",
    "......dddd......",
    "................",
]
ICONS = {"defenses": lambda: grid(SHIELD, {"d": hexc("4a5563"), "L": hexc("e8f1fa"), "w": hexc("ffffff"), "m": hexc("9fb4c8"),
                                           "k": hexc("6f8499")})}
for _door in DOORS:
    ICONS[f"door_{_door['key']}"] = (lambda d=_door: door_icon(d))
for _wall in WALLS:
    ICONS[f"wall_{_wall['key']}"] = (lambda w=_wall: wall_icon(w))
# (a trap's picture is called after its block: textures/ants/items/goo_sap, acid_cannon, rock_pocket, ...)
for _goo in STICKY:
    ICONS[_goo["block"].split(":")[1]] = (lambda g=_goo: goo_icon(g))
for _acid in ACID:
    ICONS[_acid["block"].split(":")[1]] = (lambda a=_acid: acid_icon(a))
for _wire in WIRE:
    ICONS[_wire["block"].split(":")[1]] = (lambda w=_wire: wire_icon(w))
for _peb in PEBBLES:
    ICONS[_peb["block"].split(":")[1]] = (lambda p=_peb: pocket_icon(p))


# ---------------------------------------------------------------- writing it all
def _check_shop():
    by_key = {up["key"]: up for up in shop.UPGRADES}
    assert all(1 <= p["pockets"] <= 2 for p in PEBBLES), "defenses.py PEBBLES: pockets is 1 or 2 (the third step's ceiling has the lamp)"
    assert all(a["turrets"] in (1, 2) for a in ACID), "defenses.py ACID: turrets is 1 or 2"
    for key, rows, what in ((DOOR_KEY, DOORS, "DOORS"), (WALLS_KEY, WALLS, "WALLS"), (STICKY_KEY, STICKY, "STICKY"),
                            (ACID_KEY, ACID, "ACID"), (PEBBLE_KEY, PEBBLES, "PEBBLES"), (WIRE_KEY, WIRE, "WIRE")):
        assert key in by_key, f"shop.py UPGRADES needs a row called {key}"
        up = by_key[key]
        assert up["kind"] == "colony" and up.get("page") == PAGE, f"shop.py row {key}: kind colony, page {PAGE}"
        assert len(up["levels"]) == len(rows), f"shop.py row {key}: one level for every row of defenses.py {what}"
        prices = [level["price"] for level in up["levels"]]
        assert prices == sorted(prices) and prices[0] > 0, f"shop.py row {key}: every level costs more than the one before"
        for level, row in zip(up["levels"], rows):
            assert level["text"].startswith(row["name"]), f"shop.py row {key}: each level's text starts with its name ({row['name']})"


def write(BP, RP, write_json, write_text):
    _check_shop()
    flipbooks = []
    for door in DOORS:
        laser = door["key"] == "laser"
        boxes = door_boxes(door)
        image, width, height = blocks.texture(boxes)
        if laser:                                    # the laser shimmers: a few pictures, one above the other
            size = max(width, height)
            strip = Image.new("RGBA", (size, size * LASER_FRAMES), CLEAR)
            for frame in range(LASER_FRAMES):
                strip.paste(blocks.texture(door_boxes(door, frame), width)[0], (0, size * frame))
            image, width, height = strip, size, size
        short = blocks.add(
            BP, RP, write_json, door["block"], door["name"], boxes, image=image, sound="glass" if laser else "metal",
            category="none", collision=False, selection=TAP, light=door["light"], material="blend" if laser else "alpha_test",
            states=STATES,
            components={**NO_MINING, "minecraft:loot": EMPTY_LOOT, "minecraft:geometry": {
                "identifier": f"geometry.ants.block.{door['block'].split(':')[1]}", "bone_visibility": visible(door)}},
            permutations=[
                {"condition": "q.block_state('ants:mode') == 2", "components": {"minecraft:collision_box": PANEL}},
                {"condition": "q.block_state('ants:turn') == 1", "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}}},
            ])
        write_json(RP / f"models/blocks/{short}.geo.json", _geometry(short, boxes, width, height))
        if laser:
            flipbooks.append({"flipbook_texture": f"textures/ants/blocks/{short}", "atlas_tile": f"ants_{short}",
                              "ticks_per_frame": LASER_TICKS})
    for wall in WALLS:
        blocks.add(BP, RP, write_json, wall["block"], wall["name"].rstrip("s"), wall_boxes(wall), sound="stone", category="none",
                   light=wall["light"], material="opaque",
                   components={"minecraft:destructible_by_mining": {"seconds_to_destroy": float(wall["mine"])},
                               "minecraft:destructible_by_explosion": False, "minecraft:light_dampening": 15,
                               "minecraft:loot": EMPTY_LOOT})

    # the traps
    for goo in STICKY:
        blocks.add(BP, RP, write_json, goo["block"], goo["name"], goo_boxes(goo), sound="slime" if goo["key"] != "silk" else "cloth",
                   category="none", collision=False, selection={"origin": [-8, 0, -8], "size": [16, 1, 16]},
                   components={**NO_MINING, "minecraft:loot": EMPTY_LOOT})
    for acid in ACID:
        blocks.add(BP, RP, write_json, acid["block"], acid["name"], acid_boxes(acid), sound="metal", category="none",
                   light=acid["light"], components={**NO_MINING, "minecraft:loot": EMPTY_LOOT})
    for wire in WIRE:
        blocks.add(BP, RP, write_json, wire["block"], wire["name"], wire_boxes(wire), sound="metal", category="none",
                   collision=False, selection={"origin": [-8, 0, -8], "size": [16, 14, 16]}, light=wire["light"],
                   components={**NO_MINING, "minecraft:loot": EMPTY_LOOT})
    for peb in PEBBLES:
        blocks.add(BP, RP, write_json, peb["block"], peb["name"], pocket_boxes(peb), sound="gravel", category="none",
                   material="opaque",
                   components={**NO_MINING, "minecraft:light_dampening": 15, "minecraft:loot": EMPTY_LOOT})
    (RP / "textures/ants/particles").mkdir(parents=True, exist_ok=True)
    acid_picture().save(RP / "textures/ants/particles/acid.png")
    pebble_picture().save(RP / "textures/ants/particles/pebble.png")
    for pid, content in particles().items():
        write_json(RP / f"particles/{pid.replace(':', '_')}.particle.json", content)

    # the laser's shimmer joins the other wiggling textures (jobs_gen.py wrote the list a moment ago)
    path = RP / "textures/flipbook_textures.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    mine = {f["atlas_tile"] for f in flipbooks}
    write_json(path, [f for f in old if f.get("atlas_tile") not in mine] + flipbooks)

    def pick(rows, keys):
        return [{k: row[k] for k in keys} for row in rows]
    write_text(BP / "scripts/defenses_table.js",
               "// MADE BY tools/make_ants.py from tools/ants/defenses.py - change it there, not here.\n"
               f"export const DOOR_KEY = {json.dumps(DOOR_KEY)}; // the two Ant Shop upgrades (their prices are in shop.py)\n"
               f"export const WALLS_KEY = {json.dumps(WALLS_KEY)};\n"
               f"export const PAGE = {json.dumps(PAGE)};\n"
               f"export const DOORS = {json.dumps(pick(DOORS, ('key', 'name', 'block', 'hp', 'zap')), indent=2)};\n"
               f"export const WALLS = {json.dumps(pick(WALLS, ('key', 'name', 'block', 'slow', 'solid')), indent=2)};\n"
               f"export const BITES = {json.dumps(BITES, indent=2)};\n"
               f"export const BITE_OTHER = {json.dumps(BITE_OTHER)};\n"
               f"export const BITE_KING = {json.dumps(BITE_KING)};\n"
               "// the three traps (scripts/traps.js)\n"
               f"export const STICKY_KEY = {json.dumps(STICKY_KEY)};\n"
               f"export const ACID_KEY = {json.dumps(ACID_KEY)};\n"
               f"export const PEBBLE_KEY = {json.dumps(PEBBLE_KEY)};\n"
               f"export const STICKY = {json.dumps(pick(STICKY, ('key', 'name', 'block', 'slow', 'hold', 'rest')), indent=2)};\n"
               f"export const ACID = {json.dumps(pick(ACID, ('key', 'name', 'block', 'turrets', 'range', 'damage', 'every', 'poison', 'splash')), indent=2)};\n"
               f"export const PEBBLES = {json.dumps([{**{k: p[k] for k in ('key', 'name', 'block', 'pockets', 'damage', 'stun', 'every')}, 'particle': pebble_particle_id(p)} for p in PEBBLES], indent=2)};\n"
               f"export const ACID_PARTICLE = {json.dumps(ACID_PARTICLE)};\n"
               f"export const SPLASH_PARTICLE = {json.dumps(SPLASH_PARTICLE)};\n"
               f"export const WIRE_KEY = {json.dumps(WIRE_KEY)};\n"
               f"export const WIRE = {json.dumps(pick(WIRE, ('key', 'name', 'block', 'damage', 'every', 'slow', 'zap', 'zap_every', 'zap_throw')), indent=2)};\n")


# ---------------------------------------------------------------- pictures to look at (no game needed)
def _shows(rule, mode, crack, top):
    """Would a bone with this rule (from visible()) show for these block states?"""
    expr = rule.replace("q.block_state('ants:mode')", str(mode)).replace("q.block_state('ants:crack')", str(crack))
    expr = expr.replace("q.block_state('ants:top')", str(top)).replace("&&", " and ").replace("||", " or ")
    return bool(eval(expr))                            # (only ever our own rules)


def preview(out_dir):
    """defenses.png: every door (shut, cracked, open, broken), the three walls and the shop pictures. -> list of files"""
    from pathlib import Path
    from PIL import ImageDraw
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    k = 10                                             # screen pixels per block pixel
    looks = [("shut", 0, 0), ("cracked", 0, 2), ("badly cracked", 0, 3), ("open", 1, 0), ("broken", 3, 0)]
    cell_w, cell_h = 16 * k + 30, 32 * k + 50
    per_row = (cell_w * len(looks)) // 120
    icon_rows = -(-len(ICONS) // per_row)
    traps = [(g, goo_boxes(g)) for g in STICKY] + [(a, acid_boxes(a)) for a in ACID] + [(p, pocket_boxes(p)) for p in PEBBLES] + [(w, wire_boxes(w)) for w in WIRE]
    sheet = Image.new("RGBA", (cell_w * len(looks) + 20, cell_h * len(DOORS) + 16 * k + 140 + icon_rows * 130 + 3 * (16 * k + 40)),
                      (58, 46, 38, 255))
    d = ImageDraw.Draw(sheet)
    for r, door in enumerate(DOORS):
        rules = visible(door)
        for c, (name, mode, crack) in enumerate(looks):
            x0, y0 = 20 + c * cell_w, 30 + r * cell_h
            d.text((x0, y0 - 16), f"{door['name']}: {name}", fill=(255, 240, 220, 255))
            for top in (1, 0):
                oy = y0 + (0 if top else 16 * k)
                for b in sorted(door_boxes(door), key=lambda b: b["origin"][2] + b["size"][2]):     # nearest last
                    if not _shows(rules.get(b["bone"], "1"), mode, crack, top):
                        continue
                    (bx, by, _), (w, h, _), paint = b["origin"], b["size"], b["paint"]
                    for yy in range(int(h)):
                        for xx in range(int(w)):
                            colour = paint("front", xx, yy, int(w), int(h))
                            if colour[3] == 0:
                                continue
                            px, py = x0 + int((bx + 8 + xx) * k), oy + int((16 - by - h + yy) * k)
                            d.rectangle([px, py, px + k - 1, py + k - 1], fill=colour[:3] + (255,))
    y0 = 30 + len(DOORS) * cell_h
    for c, wall in enumerate(WALLS):
        d.text((20 + c * cell_w, y0 - 16), wall["name"], fill=(255, 240, 220, 255))
        sheet.paste(wall_icon(wall).resize((16 * k, 16 * k), Image.NEAREST), (20 + c * cell_w, y0))
    # the traps, from the front (side view of every box, nearest last)
    yt = y0 + 16 * k + 40
    for n, (row, boxes) in enumerate(traps):
        x0, y0t = 20 + (n % 5) * cell_w, yt + (n // 5) * (16 * k + 40)
        d.text((x0, y0t - 16), row["name"], fill=(255, 240, 220, 255))
        d.rectangle([x0, y0t, x0 + 16 * k - 1, y0t + 16 * k - 1], fill=(40, 32, 26, 255))
        for b in sorted(boxes, key=lambda b: b["origin"][2] + b["size"][2]):
            (bx, by, _), (w, h, _), paint = b["origin"], b["size"], b["paint"]
            face = "front" if h >= 1 else "top"
            hh = max(1, int(round(h))) if face == "front" else 1
            for yy in range(hh):
                for xx in range(int(w)):
                    colour = paint(face, xx, yy if face == "front" else 8, int(w), hh)
                    if colour[3] == 0:
                        continue
                    px, py = x0 + int((bx + 8 + xx) * k), y0t + int((16 - by - hh + yy) * k)
                    d.rectangle([px, py, px + k - 1, py + k - 1], fill=colour[:3] + (255,))
    y1 = yt + 3 * (16 * k + 40)
    d.text((20, y1 - 16), "the pictures in the Ant Shop", fill=(255, 240, 220, 255))
    for c, (name, draw) in enumerate(ICONS.items()):
        x, y = 20 + (c % per_row) * 120, y1 + (c // per_row) * 130
        d.rectangle([x, y, x + 103, y + 103], fill=(72, 74, 84, 255))
        big = draw().resize((96, 96), Image.NEAREST)
        sheet.paste(big, (x + 4, y + 4), big)
        d.text((x, y + 108), name, fill=(255, 240, 220, 255))
    sheet.save(out_dir / "defenses.png")
    return [out_dir / "defenses.png"]
