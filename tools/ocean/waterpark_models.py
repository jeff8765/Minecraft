"""The Water Park's looks: the Ferris wheel (its frame and the turning wheel, with bulbs that light up), the gondolas
(two seats, a sprinkler over each seat, eight colours), the dolphins (three of them: two grown-ups and a baby), the
hoops, the Water Slide's chute, the invisible slide seat, the Big Splash Bucket, the park's guests, the Water Park
Desk and the splash nozzle (blocks), the sprinkler's water drop and the Shack Desk's picture of the park.
What they DO is in scripts/waterpark.js; waterpark_gen.py writes their game files; tools/preview_ocean_waterpark.py
draws them.

Model space: 16 pixels = 1 block, y up, a mob's front toward -z. Bones may be turned (a "rotation" [x, y, z] in
degrees, the game's way: +z dips a +x end down, -x lifts a -z end up). A mob that faces the plan's +z has the model's
x along the plan's x and the model's z along the plan's -z.
Bold, simple, bright shapes: they are for a child. All of it is our own design.
"""
import math

from PIL import Image

from . import blocks
from . import restaurant_models as rm
from . import aquarium_models as am
from . import waterpark_plan as P
from .common import hexc, shade, mix, grid, outline

WHITE, BLACK = hexc("fbfbf4"), hexc("1d1d24")
YELLOW, ORANGE, RED = hexc("ffd23f"), hexc("ff8a2a"), hexc("e8463c")
AQUA, BLUE, NAVY = hexc("3fd0d4"), hexc("2f7fd0"), hexc("1f3f7a")
GLOW_A, GLOW_B = (255, 236, 140, 0), (255, 140, 200, 0)    # bulbs: alpha 0 = full bright (entity_emissive_alpha)


def flat(c):
    return lambda face, x, y, w, h: c


def edged(c, edge=-26):
    def paint(face, x, y, w, h):
        return shade(c, edge) if (x in (0, w - 1) or y in (0, h - 1)) and min(w, h) > 2 else c
    return paint


def stripes(a, b, every=2, across=False):
    def paint(face, x, y, w, h):
        k = (y if across else x) // every
        return a if k % 2 == 0 else b
    return paint


def cube(origin, size, paint):
    return {"origin": tuple(float(v) for v in origin), "size": tuple(float(v) for v in size), "paint": paint}


def bone(name, parent=None, pivot=(0, 0, 0), rotation=(0, 0, 0), cubes=()):
    return {"name": name, "parent": parent, "pivot": [float(v) for v in pivot],
            "rotation": [float(v) for v in rotation], "cubes": list(cubes)}


def geometry(identifier, bones, bounds, width=None):
    """-> (geometry json, texture). bounds: (visible width, height, y offset) in blocks. Bones keep their rotation."""
    cubes = [c for b in bones for c in b["cubes"]]
    if cubes:
        image, w, h = blocks.texture(cubes, width=width)
    else:
        image, w, h = Image.new("RGBA", (16, 16), (0, 0, 0, 0)), 16, 16
    out = []
    for b in bones:
        jb = {"name": b["name"], "pivot": b["pivot"]}
        if b["parent"]:
            jb["parent"] = b["parent"]
        if any(b["rotation"]):
            jb["rotation"] = b["rotation"]
        if b["cubes"]:
            jb["cubes"] = [{"origin": list(c["origin"]), "size": list(c["size"]), "uv": c["uv"]} for c in b["cubes"]]
        out.append(jb)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": w, "texture_height": h,
                        "visible_bounds_width": bounds[0], "visible_bounds_height": bounds[1],
                        "visible_bounds_offset": [0, bounds[2], 0]},
        "bones": out}]}
    return geo, image


# ================================================================ the Ferris wheel (ocean:park_wheel)
# Its origin is the middle of the axle. The frame (two A-shaped stands, one either side of the wheel) does not
# turn; the bone "wheel" turns round the axle by ocean:angle (degrees; the script sets it every tick).
W = P.WHEEL
R16 = W["radius"] * 16
AXLE16 = (W["axle"] - 1.0) * 16                # from the axle down to the deck's top
RIMS = (-17.0, 17.0)                           # the two rims (model z); the gondolas hang between them
LEG_Z = W["legs"] * 16
FOOT = W["foot"] * 16
WHEEL_COLOURS = [AQUA, WHITE]                  # the rim's pieces, turn about
SPOKE = hexc("f4f4ee")
FRAME_C = hexc("e8eef2")


def sun(face, x, y, w, h):
    """The hub: a smiling sun on its two flat faces, yellow all round."""
    if face in ("front", "back"):
        cx, cy = (w - 1) / 2, (h - 1) / 2
        d = math.hypot(x - cx, y - cy)
        if d > w / 2 - 0.6:
            return ORANGE
        if (y == int(cy - 2) and x in (int(cx - 3), int(cx + 3))):
            return BLACK                                            # eyes
        if y == int(cy + 3) and abs(x - cx) <= 3 or (y == int(cy + 2) and abs(x - cx) in (3.5, 4, 4.5)):
            return hexc("b4532a")                                   # a smile
        if y == int(cy + 1) and abs(abs(x - cx) - 5) < 1:
            return hexc("ff9f9f")                                   # rosy cheeks
        return YELLOW
    return shade(YELLOW, -10) if (x + y) % 4 else ORANGE


def wheel_bones():
    b = [bone("root"), bone("frame", "root")]
    theta = math.degrees(math.atan2(FOOT, AXLE16))
    L = math.hypot(FOOT, AXLE16)
    brace_y = -AXLE16 * 0.62
    brace_w = 2 * FOOT * 0.62
    for side, z in (("a", -LEG_Z), ("b", LEG_Z)):
        # (a leg hangs down from the axle and is turned out to its foot: -theta puts the foot toward +x)
        b.append(bone(f"leg_{side}1", "frame", (0, 0, z), (0, 0, -theta), [cube((-2.5, -L, z - 2.5), (5, L, 5), edged(FRAME_C, -18))]))
        b.append(bone(f"leg_{side}2", "frame", (0, 0, z), (0, 0, theta), [cube((-2.5, -L, z - 2.5), (5, L, 5), edged(FRAME_C, -18))]))
        b.append(bone(f"brace_{side}", "frame", (0, 0, z), cubes=[
            cube((-brace_w / 2, brace_y - 1.5, z - 1.5), (brace_w, 3, 3), edged(FRAME_C, -18)),
            cube((-FOOT - 7, -AXLE16, z - 7), (14, 2, 14), flat(hexc("9aa4ab"))),
            cube((FOOT - 7, -AXLE16, z - 7), (14, 2, 14), flat(hexc("9aa4ab")))]))
    b.append(bone("axle", "frame", cubes=[cube((-3, -3, -LEG_Z - 4), (6, 6, 2 * LEG_Z + 8), flat(hexc("8a949b")))]))
    b.append(bone("wheel", "root"))
    b.append(bone("hub", "wheel", cubes=[cube((-10, -10, -21), (20, 20, 42), sun)]))
    for p, z in enumerate(RIMS):
        for k in range(8):
            b.append(bone(f"spoke_{p}_{k}", "wheel", (0, 0, 0), (0, 0, 45 * k),
                          [cube((-1.5, 10, z - 1.5), (3, R16 - 10, 3), edged(SPOKE, -14))]))
        seg = 2 * R16 * math.tan(math.radians(11.25)) + 1.5
        for k in range(16):
            c = WHEEL_COLOURS[k % 2]
            b.append(bone(f"rim_{p}_{k}", "wheel", (0, 0, 0), (0, 0, 22.5 * k),
                          [cube((-seg / 2, R16 - 2.5, z - 2.5), (seg, 5, 5), edged(c, -22))]))
            # a bulb on the outside of the rim, in the middle of each piece (lit by the Wheel Lights)
            b.append(bone(f"bulb_{'a' if k % 2 else 'b'}{p}_{k}", f"rim_{p}_{k}", (0, 0, 0), cubes=[
                cube((-1.5, R16 + 2.5, z - 1.5), (3, 3, 3), flat(GLOW_A if k % 2 else GLOW_B))]))
    for k in range(8):
        b.append(bone(f"pin_{k}", "wheel", (0, 0, 0), (0, 0, 45 * k),
                      [cube((-2, R16 - 2, RIMS[0] - 2), (4, 4, RIMS[1] - RIMS[0] + 4), flat(hexc("c9cfd4")))]))
    return b


def wheel_bulbs():
    """The bulb bones' names, in two sets that blink in turn: (set a, set b)."""
    names = [bb["name"] for bb in wheel_bones() if bb["name"].startswith("bulb_")]
    return [n for n in names if n.startswith("bulb_a")], [n for n in names if n.startswith("bulb_b")]


WHEEL_BOUNDS = (2 * (W["radius"] + 3), W["radius"] + W["axle"] + 3, (W["radius"] - W["axle"]) / 2)


def wheel_anims():
    return {"turn": {"loop": True, "bones": {"wheel": {"rotation": [0, 0, "q.property('ocean:angle')"]}}}}


# ================================================================ a gondola (ocean:park_gondola)
# Its origin is the middle of its floor; it hangs from the wheel's pin by the hook on its roof, HANG above the floor.
# Two seats side by side on a bench at the back; the riders look out of the front (-z). Over each seat, under the
# roof, a sprinkler head (the script sprays water out of it).
GONDOLA_COLOURS = ["e8463c", "ff8a2a", "ffd23f", "8ee05a", "3fd0d4", "2f7fd0", "9a6ae0", "ff6fb5"]
HANG16 = W["hang"] * 16
GONDOLA_SEATS = [[-0.4, 0.32, -0.22], [0.4, 0.32, -0.22]]   # (seat x, y, z: +z = its front; a little under the bench)
GONDOLA_KID = 0.44                              # a kid visitor (moved along by the script) sits this far up
NOZZLES = [(-6.4, 35.0, 4.0), (6.4, 35.0, 4.0)]  # the sprinkler heads (model pixels): where the water comes out


def gondola_bones(colour):
    body = hexc(colour)
    light = mix(body, WHITE, 0.55)
    dark = shade(body, -40)
    roof_a, roof_b = body, WHITE
    b = [bone("root")]
    b.append(bone("cabin", "root", cubes=[
        cube((-14, 0, -12), (28, 2, 24), edged(dark, -10)),                       # floor
        cube((-14, 2, -12), (28, 6, 2), edged(body)),                              # the low front
        cube((-14, 2, 10), (28, 10, 2), edged(body)),                              # the back
        cube((-14, 2, -10), (2, 9, 20), edged(body)),                              # the sides
        cube((12, 2, -10), (2, 9, 20), edged(body)),
        cube((-12, 2, 2), (24, 5, 8), edged(light, -16)),                          # the bench...
        cube((-12, 7, 8), (24, 8, 2), edged(light, -16)),                          # ...and its back
        cube((-13, 8, -11), (26, 1.5, 1.5), flat(hexc("c9cfd4"))),                 # a bar to hold on to
        *[cube((x, 11, z), (2, 28, 2), flat(hexc("dfe4e8"))) for x in (-14, 12) for z in (-12, 10)],   # corner posts
        cube((-15, 39, -13), (30, 2, 26), stripes(roof_a, roof_b, 3)),             # the roof: stripes
        cube((-11, 41, -9), (22, 2, 18), stripes(roof_a, roof_b, 3)),
        cube((-6, 43, -4), (12, 1, 8), flat(roof_b)),
        cube((-1.5, 44, -1.5), (3, 3, 3), flat(hexc("9aa4ab"))),                   # the hook up to the pin
        cube((-3, HANG16 - 2, -3), (6, 2, 6), flat(hexc("9aa4ab"))),
    ]))
    # the sprinklers: a pipe down from the roof and a round shower head over each seat
    nz = []
    for x, y, z in NOZZLES:
        nz += [cube((x - 1, y + 1, z - 1), (2, 3, 2), flat(hexc("b8c0c6"))),
               cube((x - 2.5, y, z - 2.5), (5, 1, 5), lambda f, xx, yy, w, h: hexc("6fc8ff") if f == "bottom" and (xx + yy) % 2 == 0 else hexc("d9dee2"))]
    b.append(bone("sprinklers", "root", cubes=nz))
    # the Wheel Lights: little bulbs along the roof's edge
    bulbs = [cube((x, 38, z), (2, 1.5, 1.5), flat(GLOW_A if (x // 8) % 2 else GLOW_B)) for x in (-12, -4, 4, 10) for z in (-13.5, 11.9)]
    b.append(bone("lights", "root", cubes=bulbs))
    return b


GONDOLA_BOUNDS = (3, 3.5, 1.5)


# ================================================================ a dolphin (ocean:park_dolphin)
# Its origin is under its belly, in the middle. "pitch" (the whole dolphin) tips nose up or down with the mob's own
# up/down turn (the script sets it from the loop); the tail beats. ocean:kind picks the skin; kind 2 is a baby (smaller).
DOLPHIN_SKINS = [("6f8fb0", "e2ebf2", "4f6f90"),      # Bubbles: blue-grey, a pale belly
                 ("a7a2c8", "f2eefa", "7f7aa8"),      # Pearl: lilac-grey
                 ("7fb6e6", "eaf4fc", "5f96c6")]      # Little Fin: a light blue baby
DOLPHIN_NAMES = ["Bubbles", "Pearl", "Little Fin"]
BABY_SIZE = 0.62
DOLPHIN_SEAT = [0.0, 0.55, 0.1]                       # on its back, just behind the fin
DOLPHIN_KID = 0.75                                    # seconds Little Fin swims behind its mum (Pearl)


def dolphin_bones(skin):
    back, belly, fin = (hexc(c) for c in skin)

    def body(face, x, y, w, h):
        if face == "bottom":
            return belly
        if face == "top":
            return back if (x + 2 * y) % 9 else shade(back, 10)
        if face in ("side_a", "side_b", "front", "back"):
            return belly if y >= h - max(2, h // 3) else back
        return back

    def head(face, x, y, w, h):
        k = body(face, x, y, w, h)
        if face in ("side_a", "side_b") and y == 2 and x == (1 if face == "side_a" else w - 2):
            return BLACK                                                  # an eye
        if face in ("side_a", "side_b") and y == h - 2:
            return shade(belly, -30)                                       # a smile line
        return k

    b = [bone("root"), bone("size", "root"),
         bone("pitch", "size", (0, 5, 0))]
    b.append(bone("body", "pitch", cubes=[
        cube((-5, 0, -10), (10, 10, 22), body),
        cube((-4, 1, -15), (8, 8, 5), head),                               # the head (the round forehead)
        cube((-2, 1, -20), (4, 3, 5), edged(belly, -20)),                  # the beak
        cube((-1, 10, -2), (2, 3, 6), flat(fin)), cube((-1, 13, 1), (2, 2, 4), flat(fin)),   # the fin on its back
    ]))
    b.append(bone("fin_l", "body", (5, 2, -6), (0, -25, 20), [cube((5, 1.5, -8), (5, 1, 5), flat(fin))]))
    b.append(bone("fin_r", "body", (-5, 2, -6), (0, 25, -20), [cube((-10, 1.5, -8), (5, 1, 5), flat(fin))]))
    b.append(bone("tail", "body", (0, 5, 12), cubes=[cube((-3, 2, 12), (6, 6, 8), body)]))
    b.append(bone("fluke", "tail", (0, 5, 20), cubes=[cube((-8, 4, 19), (16, 2, 6), edged(fin, -14))]))
    return b


DOLPHIN_BOUNDS = (3, 2.5, 0.5)


def dolphin_anims():
    return {
        "grow": {"loop": True, "bones": {"size": {"scale": ["v.size", "v.size", "v.size"]}}},
        "pitch": {"loop": True, "bones": {"pitch": {"rotation": ["q.target_x_rotation", 0, 0]}}},
        "swim": {"loop": True, "bones": {
            "tail": {"rotation": ["math.sin(q.life_time * 420) * 12", 0, 0]},
            "fluke": {"rotation": ["math.sin(q.life_time * 420 - 50) * 20", 0, 0]},
            "fin_l": {"rotation": [0, 0, "math.sin(q.life_time * 210) * 8"]},
            "fin_r": {"rotation": [0, 0, "-math.sin(q.life_time * 210) * 8"]}}},
    }


# ================================================================ a hoop (ocean:park_hoop)
# Its origin is on the water's top, under the hoop; the ring stands across the dolphins' way (in the model's y-z
# plane: they leap along the model's x), held up by a post with a float.
HOOP_MID = P.HOOP["middle"] * 16
HOOP_R = P.HOOP["radius"] * 16


def hoop_bones():
    b = [bone("root"), bone("ring", "root", (0, HOOP_MID, 0))]
    seg = 2 * HOOP_R * math.tan(math.radians(11.25)) + 1.2
    for k in range(16):
        c = ORANGE if k % 2 == 0 else WHITE
        b.append(bone(f"hoop_{k}", "ring", (0, HOOP_MID, 0), (22.5 * k, 0, 0),
                      [cube((-2, HOOP_MID + HOOP_R - 2, -seg / 2), (4, 4, seg), edged(c, -20))]))
    b.append(bone("post", "root", cubes=[
        cube((-1.5, -40, -1.5), (3, HOOP_MID - HOOP_R + 40, 3), stripes(RED, WHITE, 6, across=True)),
        cube((-4, -2, -4), (8, 4, 8), stripes(RED, WHITE, 2, across=True))]))
    return b


HOOP_BOUNDS = (5, 7, 2)


# ================================================================ the Water Slide's chute (ocean:park_slide)
# Its origin is the top of the chute (SLIDE_X, 6, 56 in the plan) and it faces the plan's +z, so the chute (which goes
# toward the plan's -z) runs along the model's +z. A piece every half block, each turned to its slope.
C0Z, C0Y = P.CHUTE["start_z"], P.CHUTE["top"]


def chute_bones():
    b = [bone("root")]
    floor = lambda f, x, y, w, h: WHITE if f == "top" and x in (w // 2 - 1, w // 2) else (hexc("7fe0ff") if f == "top" else shade(hexc("3fb6e8"), -10))
    rail = edged(BLUE, -24)
    for i, (z0, h0, z1, h1) in enumerate(P.chute_segments()):
        mz0, my0 = (C0Z - z0) * 16, (h0 - C0Y) * 16
        length = math.hypot((z0 - z1) * 16, (h0 - h1) * 16)
        slope = math.degrees(math.atan2((h0 - h1), (z0 - z1)))
        b.append(bone(f"piece_{i}", "root", (0, my0, mz0), (-slope, 0, 0), [
            cube((-9, my0 - 2, mz0), (18, 2, length + 0.6), floor),
            cube((-11, my0 - 2, mz0), (2, 7, length + 0.6), rail),
            cube((9, my0 - 2, mz0), (2, 7, length + 0.6), rail)]))
    legs = []
    for z in (54.0, 52.0):
        h = P.chute_height(z)
        top = (h - C0Y) * 16 - 2
        bottom = (1.0 - C0Y) * 16
        mz = (C0Z - z) * 16
        legs += [cube((x, bottom, mz - 1.5), (3, top - bottom, 3), flat(hexc("dfe4e8"))) for x in (-10, 7)]
    b.append(bone("legs", "root", cubes=legs))
    return b


CHUTE_BOUNDS = (20, 10, -3)


def seat_bones():
    return [bone("root")]


SEAT_SEAT = [0.0, -0.2, 0.0]                    # a slider's seat: the seat mob is ON the chute (as the rides' seat)


# ================================================================ the Big Splash Bucket (ocean:park_bucket)
# Its origin is the hinge, under the frame's cross beam. "bucket" tips over by ocean:tip (0 upright .. 1 tipped out).
TIP = 125


def bucket_bones():
    wood = hexc("e8463c")
    hoop = YELLOW

    def side(face, x, y, w, h):
        if y in (2, 3, h - 4, h - 3):
            return hoop
        return wood if x % 6 else shade(wood, -18)

    water = lambda f, x, y, w, h: hexc("6fc8ff") if (x + y) % 5 else hexc("bfe8ff")
    b = [bone("root"),
         bone("straps", "root", cubes=[cube((-21, -6, -1.5), (3, 6, 3), flat(hexc("9aa4ab"))), cube((18, -6, -1.5), (3, 6, 3), flat(hexc("9aa4ab")))]),
         bone("bucket", "root", (0, -5, 0), cubes=[
             cube((-18, -6, -2), (36, 3, 4), flat(hexc("9aa4ab"))),            # the bar it hangs from
             cube((-17, -36, -17), (34, 2, 34), edged(shade(wood, -20))),      # the bottom
             cube((-17, -34, -17), (34, 28, 2), side), cube((-17, -34, 15), (34, 28, 2), side),
             cube((-17, -34, -15), (2, 28, 30), side), cube((15, -34, -15), (2, 28, 30), side),
             cube((-15, -12, -15), (30, 1, 30), water)])]
    return b


BUCKET_BOUNDS = (5, 5, -1.5)


def bucket_anims():
    return {"tip": {"loop": True, "bones": {"bucket": {"rotation": [f"q.property('ocean:tip') * {TIP}", 0, 0]}}}}


# ================================================================ the park's guests (ocean:park_guest)
# The aquarium's visitors (the restaurant's people: same bones, skins and poses) under their own id, so the aquarium's
# sweep (which takes away visitors it does not know) leaves them alone; and one pose more: riding (sitting in a
# gondola, waving).
GUEST_ID = "ocean:park_guest"
POSES = dict(am.POSES, ride=7)


def guest_anims():
    out = am.visitor_anims()
    seated = rm.customer_anims()["seated"]["bones"]
    ride = {k: dict(v) for k, v in seated.items()}
    ride["seat"] = {"position": [0, f"{rm.SIT_DROP} * v.size", rm.SEAT_FORWARD]}

    def wave(t):
        return (-165 + 18 * math.sin(2 * math.pi * t / 0.6), 0, -18)
    ride["arm_r"] = {"rotation": wave}
    ride["arm_l"] = {"rotation": (-40, 0, 6)}
    ride["head"] = {"rotation": lambda t: (-6, 25 * math.sin(2 * math.pi * t / 4.0), 0)}
    out["ride"] = {"length": 4.2, "step": 0.1, "bones": ride}
    return out


def guest_controller():
    p = "q.property('ocean:pose')"
    states = {name: {"animations": [name], "blend_transition": 0.2,
                     "transitions": [{other: f"{p} == {POSES[other]}"} for other in POSES if other != name]}
              for name in POSES}
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.ocean.park_guest": {
        "initial_state": "stand", "states": states}}}


def guest_render_controller():
    rc = am.visitor_render_controller()
    body = rc["render_controllers"]["controller.render.ocean.visitor"]
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.ocean.park_guest": body}}


def guest_client():
    a = "animation.ocean.park_guest."
    kids = " || ".join(f"q.property('ocean:look') == {i}" for i in am.KIDS) or "false"
    anims = {name: a + name for name in guest_anims()}
    anims["moves"] = "controller.animation.ocean.park_guest"
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": GUEST_ID,
        "materials": {"default": "entity_alphatest"},
        "textures": {f"look{i}": f"textures/ocean/entity/park_guest_{i}" for i in range(len(am.LOOKS))},
        "geometry": {"default": "geometry.ocean.park_guest"},
        "render_controllers": ["controller.render.ocean.park_guest"],
        "animations": anims,
        "scripts": {"pre_animation": [f"v.size = ({kids}) ? {rm.KID_SIZE} : 1.0;", "v.lift = 0.0;"],
                    "animate": ["grow", "propeller", "moves"]}}}}


def guest_behavior():
    beh = am.visitor_behavior()
    ent = beh["minecraft:entity"]
    ent["description"]["identifier"] = GUEST_ID
    ent["description"]["properties"]["ocean:pose"]["range"] = [0, max(POSES.values())]
    ent["components"]["minecraft:type_family"] = {"family": ["ocean_park_guest", "mob"]}
    ent["components"]["minecraft:interact"]["interactions"][0]["on_interact"]["event"] = "ocean:park_guest_tapped"
    ent["components"]["minecraft:interact"]["interactions"][0]["interact_text"] = "action.ocean.visitor"
    ent["events"] = {"ocean:park_guest_tapped": {}}
    return beh


# ================================================================ blocks: the Water Park Desk and a splash nozzle
def _counter(face, x, y, w, h):
    if face in ("top", "bottom"):
        return shade(AQUA, -18)
    if y in (0, h - 1) or x in (0, w - 1):
        return WHITE
    if face == "front" and y == h // 2 + int(round(math.sin(x * 0.9) * 1.3)):
        return WHITE
    return AQUA


def _ball(face, x, y, w, h):
    return [RED, YELLOW, BLUE, WHITE][(x // 2 + (y // 2 if face in ("top", "bottom") else 0)) % 4]


def _wheel_sign(face, x, y, w, h):
    if face not in ("front", "back"):
        return WHITE
    cx, cy = (w - 1) / 2, (h - 1) / 2
    d = math.hypot(x - cx, y - cy)
    if abs(d - 2.6) < 0.7:
        return [RED, YELLOW, AQUA, hexc("ff6fb5")][int((math.atan2(y - cy, x - cx) + math.pi) / (math.pi / 2)) % 4]
    if d < 0.8:
        return ORANGE
    return hexc("bfe8ff")


def desk_boxes():
    return [
        {"origin": (-7, 0, -6), "size": (14, 11, 12), "paint": _counter},
        {"origin": (-8, 11, -7), "size": (16, 2, 14), "paint": blocks.wood(hexc("e8d6b0"))},
        {"origin": (-6, 13, -2), "size": (7, 7, 1), "paint": _wheel_sign},                 # a little picture of the wheel
        {"origin": (-3, 13, -1), "size": (1, 1, 3), "paint": flat(hexc("9aa4ab"))},
        {"origin": (2, 13, -3), "size": (4, 4, 4), "paint": _ball},                        # a beach ball
    ]


def nozzle_boxes():
    ring = lambda f, x, y, w, h: hexc("6fc8ff") if f == "top" and 1 <= x < w - 1 and 1 <= y < h - 1 else hexc("c9cfd4")
    return [{"origin": (-3, 0, -3), "size": (6, 1, 6), "paint": ring},
            {"origin": (-1.5, 1, -1.5), "size": (3, 1, 3), "paint": flat(hexc("9aa4ab"))}]


# ================================================================ pictures
def drop_texture():
    """The sprinkler's water drop (8 x 8): a round blue drop with a white shine."""
    img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    px = img.load()
    for y in range(8):
        for x in range(8):
            d = math.hypot(x - 3.5, (y - 4.2) * 1.1)
            if d <= 3.3:
                px[x, y] = (140, 205, 255, 230) if d > 2.2 else (190, 230, 255, 240)
    px[2, 3] = px[3, 2] = (255, 255, 255, 255)
    return img


def park_icon():
    """The Shack Desk's picture of the Water Park: a Ferris wheel over blue water."""
    return outline(grid([
        "................",
        "......RRRR......",
        "....Y..w...A....",
        "...Y...w....A...",
        "..R..w.w.w..R...",
        "..R...www...R...",
        "..RwwwwOwwwwR...",
        "..R...www...R...",
        "..A..w.w.w..Y...",
        "...A...w...Y....",
        "....A..w..Y.....",
        "......RRRR......",
        ".....g..g.......",
        "....g....g......",
        "BBBBBBBBBBBBBBBB",
        "bbBBbbBBbbBBbbBB",
    ], {"R": "e8463c", "Y": "ffd23f", "A": "3fd0d4", "w": "f4f4ee", "O": "ff8a2a", "g": "c9cfd4", "B": "3f8fe0", "b": "6fc8ff"}))
