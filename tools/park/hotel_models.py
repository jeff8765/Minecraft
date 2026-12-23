"""Models for the hotel (tools/park/things/hotel.py): the beds (tidy, messy, and with somebody in them), the reception
desk with its bell, the rack of keys, the duck telephone, the bedside lamp, the pile of pillows, the suitcases; Quackers,
the bellboy duck who brings room service; the pillow you throw; the treats; the lift's bubbles and the pillow's feathers.

Block models are little boxes in pixels (x and z -8..8, y 0..16, the front toward -z): see tools/park/blocks.py.
Mob models: the same pixels, the front toward -z, feet at y 0.
"""
import math

from PIL import Image

from ocean import waterpark_gen as og
from ocean import waterpark_models as om

from . import blocks
from .common import grid, hexc, outline, shade

BED_COLOURS = ("blue", "pink")
BED_STATES = ("tidy", "messy", "full")


def bed_id(part, colour, state):
    """A bed is two blocks: part "head" (the pillow) and "foot"."""
    return f"park:hotel_bed_{part}_{colour}" + ("" if state == "tidy" else f"_{state}")


DESK, BELL, KEYS, PHONE, LAMP = "park:hotel_desk", "park:hotel_bell", "park:hotel_keys", "park:hotel_phone", "park:hotel_lamp"
PILLOWS, LUGGAGE = "park:hotel_pillows", "park:hotel_luggage"
DUCK_ID, SHOT_ID = "park:hotel_duck", "park:pillow_shot"
PILLOW = "park:pillow"
PANCAKES, COCOA, COOKIE = "park:room_pancakes", "park:room_cocoa", "park:duck_cookie"
TREATS = {PANCAKES: "a stack of pancakes", COCOA: "a mug of hot cocoa", COOKIE: "a duck cookie"}
BUBBLE, FEATHER = "park:hotel_bubble", "park:hotel_feather"

WHITE, CREAM = hexc("fbfbf4"), hexc("f1e6cc")
AQUA, SEA, PINK, ROSE = hexc("6fc8ff"), hexc("2f8fd8"), hexc("ffa6cf"), hexc("e8609f")
GOLD, GOLD_D, RED, WOOD = hexc("ffcf2e"), hexc("d89a1a"), hexc("d8342c"), hexc("b88450")
YELLOW, YELLOW_D, BEAK, DARK = hexc("ffd62e"), hexc("eebb18"), hexc("ff8a1f"), hexc("23232b")
SILVER, SILVER_D = hexc("dfe6ea"), hexc("aab6bd")


def B(origin, size, paint, **more):
    return {"origin": tuple(origin), "size": tuple(size), "paint": paint if callable(paint) else (lambda f, x, y, w, h, c=paint: c), **more}


def edged(c, k=-24):
    return lambda face, x, y, w, h: shade(c, k) if (x in (0, w - 1) or y in (0, h - 1)) and min(w, h) > 2 else c


def turned(box, ry=0, rx=0, rz=0):
    """A box turned round its own middle."""
    o, s = box["origin"], box["size"]
    return {**box, "rotation": [rx, ry, rz], "pivot": [o[i] + s[i] / 2 for i in range(3)]}


# ---------------------------------------------------------------- the beds. The mattress is MATTRESS pixels up.
MATTRESS = 9.0


def _frame(c):
    return blocks.wood(c, plank=0)


def _blanket(colour):
    """Waves on blue, hearts on pink."""
    a, b = (SEA, AQUA) if colour == "blue" else (ROSE, PINK)
    heart = {(1, 1), (3, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 2), (1, 3), (2, 3), (3, 3), (2, 4)}

    def paint(face, x, y, w, h):
        if colour == "blue":
            k = b if (y + round(1.2 * math.sin(x * math.pi / 4))) % 5 == 0 else a
            return shade(k, 0 if face == "top" else -14)
        k = WHITE if face == "top" and ((x + 5 * (y // 7 % 2)) % 10, y % 7) in heart else b
        return shade(k, 0 if face == "top" else -14)
    return paint


def _sheet(face, x, y, w, h):
    return shade(WHITE, -10) if (x * 3 + y) % 7 == 0 else WHITE


def _headboard(colour):
    a, b = (SEA, AQUA) if colour == "blue" else (ROSE, PINK)
    shell = {(6, 5), (7, 4), (8, 4), (9, 5), (5, 6), (10, 6), (6, 7), (7, 7), (8, 7), (9, 7), (7, 8), (8, 8)}

    def paint(face, x, y, w, h):
        if face == "front" and w > 8:
            if x in (0, w - 1) or y == 0:
                return a
            return WHITE if (x, y) in shell else b
        return a
    return paint


def bed_head(colour, state):
    out = [
        B((-8, 0, -8), (16, 5, 15), _frame(CREAM)),
        B((-7.5, 5, -8), (15, MATTRESS - 5, 15), _sheet),
        B((-8, 0, 7), (16, 16, 1), _headboard(colour)),
    ]
    pillow = B((-6, MATTRESS, 1.5), (12, 2, 5), edged(WHITE, -16))
    if state == "messy":
        out += [turned(B((-5, MATTRESS + .4, 0), (11, 2, 5), edged(WHITE, -16)), 24),
                turned(B((-7, MATTRESS, -8), (8, 1.6, 6), _blanket(colour)), -10),
                # a teddy who was left behind
                B((3.6, MATTRESS, -5), (2.6, 3, 2), hexc("a8693f")), B((3.4, MATTRESS + 3, -5.4), (3, 2.6, 2.6), hexc("b87a4c")),
                B((3.1, MATTRESS + 5, -4.6), (1, 1, 1), hexc("8a5230")), B((5.7, MATTRESS + 5, -4.6), (1, 1, 1), hexc("8a5230"))]
        return out
    if state == "full":
        return out + [pillow, B((-7.9, 4, -8), (15.8, MATTRESS + 4.6 - 4, 6.4), _blanket(colour)),
                      B((-7.95, MATTRESS + 1, -1.8), (15.9, 3.9, 1.2), _sheet)]
    return out + [pillow, B((-7.9, 4, -8), (15.8, MATTRESS + .8 - 4, 5), _blanket(colour)),
                  B((-7.95, MATTRESS - 2, -3), (15.9, 3.1, 2), _sheet)]


def bed_foot(colour, state):
    out = [
        B((-8, 0, -7), (16, 5, 15), _frame(CREAM)),
        B((-7.5, 5, -7), (15, MATTRESS - 5, 15), _sheet),
        B((-8, 0, -8), (16, 14 if state == "full" else 12, 1), edged(SEA if colour == "blue" else ROSE)),
    ]
    if state == "messy":
        return out + [turned(B((-3, MATTRESS, -5), (9, 1.8, 11), _blanket(colour)), 18), turned(B((-7, MATTRESS, 1), (7, 3, 6), _blanket(colour)), -14),
                      B((-8.4, 1, -4), (1, 8.6, 7), _blanket(colour)),
                      turned(B((-5.6, MATTRESS, -5.6), (4, 1, 1.8), lambda f, x, y, w, h: RED if x % 2 else WHITE), 40)]      # a stripy sock
    top = MATTRESS + (4.6 if state == "full" else .8)
    return out + [B((-7.9, 4, -7), (15.8, top - 4, 15), _blanket(colour))]


# ---------------------------------------------------------------- reception and rooms
def _counter(face, x, y, w, h):
    """White boards with a blue wave along them."""
    if face in ("top", "bottom"):
        return shade(WHITE, -20)
    k = round(1.4 * math.sin(x * math.pi / 4))
    if y == h - 1:
        return SEA
    if y in (5 + k, 6 + k):
        return SEA if y == 5 + k else AQUA
    return shade(WHITE, -12) if x % 4 == 3 else WHITE


def desk_boxes(bell=False):
    out = [B((-8, 0, -5), (16, 13, 11), _counter), B((-8, 13, -7), (16, 2, 14), blocks.wood(WOOD))]
    if bell:
        out += [B((-3, 15, -5), (6, 1, 6), edged(hexc("6a4326"))), B((-2.5, 16, -4.5), (5, 2, 5), edged(GOLD)), B((-1.5, 18, -3.5), (3, 1, 3), GOLD),
                B((-.5, 19, -2.5), (1, 1, 1), GOLD_D)]
    else:
        out += [B((-5, 15, -3), (6, .6, 7), edged(WHITE, -40)), B((3, 15, 0), (2, 3, 2), SEA), B((3.6, 18, .6), (.8, 2, .8), RED)]     # the guest book, a pen pot
    return out


def _rack(face, x, y, w, h):
    if face != "front":
        return shade(WOOD, -20)
    if x in (0, w - 1) or y in (0, h - 1):
        return shade(WOOD, -34)
    if y in (4, 9) and x % 4 == 2:
        return SILVER_D
    if x % 4 == 2 and y in (5, 6, 10, 11):
        return [RED, SEA, GOLD, hexc("3fae4a")][(x // 4 + y // 5) % 4]                                          # the keys' tags
    return WOOD


def keys_boxes():
    return [B((-8, 0, 6), (16, 15, 2), _rack)]


def _drawers(face, x, y, w, h):
    if face == "front":
        if y in (0, h - 1) or x in (0, w - 1) or y == h // 2:
            return shade(CREAM, -34)
        if y in (h // 4, 3 * h // 4) and x in (w // 2 - 1, w // 2):
            return GOLD
    return shade(CREAM, -8) if face == "top" else CREAM


def phone_boxes():
    """The telephone is a rubber duck; its back is the receiver."""
    def duck(face, x, y, w, h):
        return YELLOW if y < h - 1 else YELLOW_D
    return [
        B((-6, 0, -4), (12, 9, 12), _drawers),
        B((-3, 9, -2), (6, 3, 7), duck), B((-2.5, 12, -3), (5, 4, 4.5), duck), B((-1.5, 12.8, -4.8), (3, 1.2, 2), BEAK),
        B((-1.9, 14, -3.2), (1, 1, .4), DARK), B((.9, 14, -3.2), (1, 1, .4), DARK),
        B((-1, 12, 2), (2, .8, 5), RED), B((-1.4, 11.6, 1.6), (2.8, 1.6, 1.4), RED), B((-1.4, 11.6, 5.8), (2.8, 1.6, 1.4), RED),          # the receiver
    ]


def lamp_boxes():
    def shell(face, x, y, w, h):
        return hexc("fff2b0") if (x // 2 + (face == "top")) % 2 else hexc("ffd98a")
    return [B((-6, 0, -4), (12, 9, 12), _drawers), B((-2, 9, 0), (4, 1, 4), GOLD_D), B((-.7, 10, 1.3), (1.4, 2, 1.4), GOLD_D),
            B((-4, 12, -2), (8, 3, 8), shell), B((-3, 15, -1), (6, 2, 6), shell)]


def _pillow(c):
    return lambda face, x, y, w, h: shade(c, -22) if x in (0, w - 1) or (y in (0, h - 1) and face == "top") else c


def pillows_boxes():
    out = []
    for i, (dx, dz, ry, c) in enumerate(((0, 0, 0, WHITE), (.6, -.5, 14, hexc("a8dcf8")), (-.5, .4, -10, hexc("ffc4de")), (.3, 0, 20, hexc("ffe98a")))):
        out.append(turned(B((-6 + dx, i * 3, -4.5 + dz), (12, 3, 9), _pillow(c)), ry))
    return out


def luggage_boxes():
    def case(c):
        def paint(face, x, y, w, h):
            if x in (2, w - 3) and w > 6:
                return GOLD_D
            return shade(c, -30) if x in (0, w - 1) or y in (0, h - 1) else c
        return paint
    return [B((-7, 0, -4), (14, 7, 8), case(hexc("c0532e"))), B((-1.5, 7, -.5), (3, 1, 1), GOLD_D),
            B((-5.5, 8, -3.5), (11, 5, 7), case(SEA)), B((-2, 13, -2), (4, 3, 4), lambda f, x, y, w, h: [RED, WHITE, SEA, GOLD][x % 4])]           # a beach ball on top


def build_blocks(pack):
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}}
    bed = {"origin": [-8, 0, -8], "size": [16, MATTRESS, 16]}
    for colour in BED_COLOURS:
        for state in BED_STATES:
            for part, make in (("head", bed_head), ("foot", bed_foot)):
                blocks.add(pack, bed_id(part, colour, state), "Hotel Bed", make(colour, state), turn=True, category="none", sound="cloth", components=tap,
                           collision=bed, selection={"origin": [-8, 0, -8], "size": [16, 14, 16]})
    top = {"origin": [-8, 0, -7], "size": [16, 15, 14]}
    blocks.add(pack, DESK, "Hotel Reception", desk_boxes(), turn=True, category="none", components=tap, collision=top, selection=top)
    blocks.add(pack, BELL, "Reception Bell", desk_boxes(True), turn=True, category="none", components=tap, collision=top, selection={"origin": [-8, 0, -7], "size": [16, 16, 14]})
    blocks.add(pack, KEYS, "Room Keys", keys_boxes(), turn=True, category="none", components=tap, collision=False, selection={"origin": [-8, 0, 5], "size": [16, 15, 3]})
    box = {"origin": [-6, 0, -4], "size": [12, 9, 12]}
    tall = {"origin": [-6, 0, -5], "size": [12, 16, 13]}
    blocks.add(pack, PHONE, "Duck Telephone", phone_boxes(), turn=True, category="none", components=tap, collision=box, selection=tall)
    blocks.add(pack, LAMP, "Bedside Lamp", lamp_boxes(), turn=True, category="none", light=12, components=tap, collision=box, selection=tall)
    blocks.add(pack, PILLOWS, "Pile of Pillows", pillows_boxes(), category="none", sound="cloth", components=tap, collision={"origin": [-6, 0, -5], "size": [12, 12, 10]},
               selection={"origin": [-7, 0, -6], "size": [14, 12, 12]})
    blocks.add(pack, LUGGAGE, "Suitcases", luggage_boxes(), category="none", turn=True, components=tap, collision={"origin": [-7, 0, -4], "size": [14, 13, 8]},
               selection={"origin": [-7, 0, -4], "size": [14, 16, 8]})


# ---------------------------------------------------------------- Quackers, the bellboy duck
DUCK_POSES = {"idle": 0, "roll": 1, "quack": 2}


def _yellow(face, x, y, w, h):
    if face == "bottom":
        return shade(YELLOW_D, -20)
    return YELLOW if y < h * .7 or face == "top" else YELLOW_D


def _coat(face, x, y, w, h):
    """A red bellboy's jacket with gold buttons."""
    if face == "front" and x in (w // 2 - 2, w // 2 + 1) and y % 2 == 1:
        return GOLD
    return shade(RED, -30) if y == h - 1 else RED


def _hat(face, x, y, w, h):
    return GOLD if face not in ("top", "bottom") and y == h - 1 else RED


def duck_bones():
    out = []

    def bone(name, parent=None, pivot=(0, 0, 0), rotation=(0, 0, 0), cubes=()):
        out.append({"name": name, "parent": parent, "pivot": [float(v) for v in pivot], "rotation": [float(v) for v in rotation], "cubes": list(cubes)})
    bone("root")
    for i, (x, z) in enumerate(((-4, -3.5), (3, -3.5), (-4, 3), (3, 3))):
        bone(f"wheel{i}", "root", (x + .5, 1.25, z + .75), cubes=[B((x, 0, z - .5), (1, 2.5, 2.5), lambda f, a, b, w, h: SILVER if f in ("side_a", "side_b") and a == 1 and b == 1 else DARK)])
    bone("body", "root", (0, 2, 0), cubes=[
        B((-4.5, 1.8, -5.5), (9, 1.4, 11), SEA),                                                         # the little cart he stands on
        B((-4, 3.2, -4.5), (8, 6, 9.5), _yellow), B((-4.2, 5, -4.8), (8.4, 4, 4), _coat)])
    bone("tail", "body", (0, 8, 5), (30, 0, 0), [B((-2, 7, 4.5), (4, 2, 3.5), _yellow)])
    bone("head", "body", (0, 9, -2.5), cubes=[
        B((-3.5, 9, -5.5), (7, 6, 6.5), _yellow), B((-2.8, 15, -4.5), (5.6, 2.6, 5), _hat),
        B((-2.4, 12, -5.8), (1.4, 1.8, .4), DARK), B((1, 12, -5.8), (1.4, 1.8, .4), DARK), B((-2, 13, -5.9), (.6, .6, .3), WHITE), B((1.4, 13, -5.9), (.6, .6, .3), WHITE),
        B((-2, 10.9, -8), (4, 1.1, 2.6), BEAK)])
    bone("beak", "head", (0, 10.8, -5.5), cubes=[B((-1.7, 10, -7.6), (3.4, .9, 2.2), shade(BEAK, -30))])
    bone("bow", "body", (0, 8.6, -5), cubes=[B((-2.4, 7.8, -5.6), (1.9, 1.8, .7), GOLD), B((.5, 7.8, -5.6), (1.9, 1.8, .7), GOLD), B((-.5, 8.2, -5.7), (1, 1, .8), GOLD_D)])
    bone("wing_r", "body", (-4, 8, -1), cubes=[B((-5.2, 4, -2.5), (1.2, 4.2, 5.5), _yellow)])
    bone("wing_l", "body", (4, 8, -1), cubes=[B((4, 4, -2.5), (1.2, 4.2, 5.5), _yellow)])
    bone("tray", "body", (0, 9.2, 1.5), cubes=[
        B((-5, 9.4, .8), (10, .7, 7), edged(SILVER, -30)), B((-3, 10.1, 1.8), (6, 2.6, 5), SILVER), B((-2, 12.7, 2.6), (4, 1, 3.4), hexc("eef3f6")), B((-.5, 13.7, 3.8), (1, 1, 1), GOLD)])
    return out


def duck_anims():
    tau = 2 * math.pi
    wheel = lambda t: (-720 * t, 0, 0)
    roll = {"length": .5, "step": .05, "bones": {
        **{f"wheel{i}": {"rotation": wheel} for i in range(4)},
        "body": {"rotation": lambda t: (-3, 0, 4 * math.sin(tau * t / .5))},
        "head": {"rotation": lambda t: (4 * math.sin(2 * tau * t / .5), 0, -5 * math.sin(tau * t / .5))},
        "tail": {"rotation": lambda t: (0, 18 * math.sin(tau * t / .5), 0)}}}
    idle = {"length": 6.0, "step": .1, "bones": {
        "head": {"rotation": lambda t: (0, 30 * math.sin(tau * t / 6), 6 * math.sin(tau * t / 3))},
        "tail": {"rotation": lambda t: (0, 22 * math.sin(tau * t / .5) * (1 if t % 3 < 1 else 0), 0)},
        "body": {"rotation": lambda t: (1.5 * math.sin(tau * t / 3), 0, 0)}}}
    flap = lambda s: (lambda t: (0, 0, s * (35 + 30 * math.sin(tau * t / .3))))
    quack = {"length": 1.2, "step": .05, "bones": {
        "head": {"rotation": lambda t: (-14 - 10 * abs(math.sin(tau * t / 1.2)), 0, 0)},
        "beak": {"rotation": lambda t: (32 * max(0.0, math.sin(tau * t / .4)), 0, 0)},
        "wing_r": {"rotation": flap(1)}, "wing_l": {"rotation": flap(-1)},
        "body": {"position": lambda t: (0, 1.6 * abs(math.sin(tau * t / .6)), 0)}}}
    return {"idle": idle, "roll": roll, "quack": quack}


def duck_controller():
    p = "q.property('park:pose')"
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.park.hotel_duck": {"initial_state": "idle", "states": {
        name: {"animations": [name], "blend_transition": .15, "transitions": [{o: f"{p} == {n}"} for o, n in DUCK_POSES.items() if o != name]} for name in DUCK_POSES}}}}


# ---------------------------------------------------------------- the pillow that flies
def shot_bones():
    return [{"name": "pillow", "parent": None, "pivot": [0.0, 2.0, 0.0], "rotation": [0.0, 0.0, 0.0], "cubes": [
        B((-5, 0, -3.5), (10, 3.6, 7), lambda f, x, y, w, h: AQUA if f == "top" and x in (2, 3, w - 4, w - 3) else shade(WHITE, -18) if x in (0, w - 1) else WHITE)]}]


def shot_behavior():
    return {"format_version": "1.21.40", "minecraft:entity": {
        # (flies like a snowball: without the runtime_identifier the game ignores gravity and drag)
        "description": {"identifier": SHOT_ID, "is_spawnable": False, "is_summonable": True, "runtime_identifier": "minecraft:snowball"},
        "component_groups": {"park:gone": {"minecraft:instant_despawn": {}}},
        "components": {
            "minecraft:type_family": {"family": ["park_pillow", "inanimate"]},
            "minecraft:collision_box": {"width": .4, "height": .4}, "minecraft:physics": {},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False}, "minecraft:dimension_bound": {},
            # no impact_damage: a pillow never hurts anybody (scripts/brains/hotel.js does the feathers)
            "minecraft:projectile": {"anchor": 1, "offset": [0, 0, 0], "power": 1.0, "gravity": .035, "inertia": .99, "liquid_inertia": .8, "uncertainty_base": 0,
                                     "uncertainty_multiplier": 0, "should_bounce": False, "multiple_targets": False, "on_hit": {"remove_on_hit": {}}},
            "minecraft:timer": {"time": 6, "looping": False, "time_down_event": {"event": "park:gone"}}},
        "events": {"park:gone": {"add": {"component_groups": ["park:gone"]}}}}}


# ---------------------------------------------------------------- sleeping (a guest lying on the back; the mob stands at the bed's foot end)
# (blocks) head: from a grown-up's feet to the top of the head; mattress: how high the bed is; back: from the back to the middle of
# the body; end: from the foot's square to where the head ends; kid: a kid's size
SLEEP = {"head": 2.0, "mattress": MATTRESS / 16, "back": 2 / 16, "end": 2.02, "kid": 0.72}


def sleep_anim():
    """The lines for people.py's anims() are the same: see ParkAddon/design/hotel.md."""
    return {"length": 4.0, "step": .1, "bones": {
        "seat": {"rotation": (-90, 0, 0)}, "head": {"rotation": (12, 0, 0)},
        "body": {"position": lambda t: (0, 0, .25 * math.sin(2 * math.pi * t / 4))}}}


# ---------------------------------------------------------------- pictures: items
def pillow_icon():
    return outline(grid([
        "................", "................", "................", ".ww..........ww.", ".wwwwwwwwwwwwww.", "..wbwwwwwwwwbw..", "..wbwwwwwwwwbw..", "..wbwwwwwwwwbw..",
        "..wbwwwwwwwwbw..", "..wbwwwwwwwwbw..", "..sbssssssssbs..", ".wwwwwwwwwwwwww.", ".ww..........ww.", "................", "................", "................"],
        {"w": "fbfbf4", "b": "6fc8ff", "s": "d9dde0"}))


def pancakes_icon():
    return outline(grid([
        "................", "................", "......YYYY......", ".....YYYYYY.....", "...ccYYYYccc....", "..cssYYsccssc...", "..cssssssssscc..", "..dccccccccccd..",
        "..cssccccccssc..", "..dcccsscccccd..", "..cccccccccccc..", "..ddccccccccdd..", ".wwddddddddddww.", "..wwwwwwwwwwww..", "................", "................"],
        {"Y": "ffe98a", "c": "e8a850", "s": "a8541e", "d": "c07a30", "w": "eef3f6"}))


def cocoa_icon():
    return outline(grid([
        "................", "......s..s......", ".....s..s.......", "......s..s......", "................", "...wwbbwwbbw....", "...RRRRRRRRR....", "...RRRRRRRRRRR..",
        "...RRWRRRWRR..R.", "...RWWWRWWWR..R.", "...RRWRRRWRR..R.", "...RRRRRRRRRRR..", "....RRRRRRRR....", ".....RRRRRR.....", "................", "................"],
        {"s": "d9dde0", "w": "fbfbf4", "b": "7a4424", "R": "2f8fd8", "W": "fbfbf4"}))


def cookie_icon():
    return outline(grid([
        "................", "................", ".........YYYY...", "........YYYYYY..", "........YYKYYYOO", "........YYYYYYO.", ".Y......YYYYYY..", ".YYY...YYYYYY...",
        ".YYYYYYYYYYYYY..", ".YYYPYYYYYYYYYY.", ".YYYYYBYYYPYYYY.", "..YYYYYYYYYYYY..", "...YYGYYYYBYY...", ".....YYYYYY.....", "................", "................"],
        {"Y": "f0c060", "K": "3a2516", "O": "ff8a1f", "P": "ff6fa5", "B": "4a9fe8", "G": "3fae4a"}))


# ---------------------------------------------------------------- particles
def bubble_texture():
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y in range(16):
        for x in range(16):
            r = math.hypot(x - 7.5, y - 7.5)
            if r <= 7.6:
                px[x, y] = (255, 255, 255, 230) if r > 6.3 else (190, 230, 255, 70)
    for x, y in ((4, 4), (5, 4), (4, 5), (5, 3)):
        px[x, y] = (255, 255, 255, 255)
    return img


def feather_texture():
    return grid([".....ww.", "....www.", "...wwws.", "..wwws..", ".wwws...", ".wss....", "s.......", "........"], {"w": "ffffff", "s": "c9d2d8"}, 8)


def _board(size, px):
    return {"size": [size, size], "facing_camera_mode": "lookat_xyz", "uv": {"texture_width": px, "texture_height": px, "uv": [0, 0], "uv_size": [px, px]}}


def particles():
    def one(pid, tex, comps, blend=False):
        return {"format_version": "1.10.0", "particle_effect": {"description": {"identifier": pid, "basic_render_parameters": {
            "material": "particles_blend" if blend else "particles_alpha", "texture": f"textures/park/particle/{tex}"}},
            "components": {"minecraft:emitter_lifetime_once": {"active_time": .1}, **comps}}}
    return [
        # bubbles rising through one storey of the lift
        one(BUBBLE, "hotel_bubble", {
            "minecraft:emitter_rate_instant": {"num_particles": 4},
            "minecraft:emitter_shape_box": {"offset": [0, 0, 0], "half_dimensions": [.7, .2, 1.1], "direction": [0, 1, 0]},
            "minecraft:particle_initial_speed": "math.random(1.8, 2.6)", "minecraft:particle_motion_dynamic": {},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.5, 2.1)"},
            "minecraft:particle_appearance_billboard": _board("0.06 + v.particle_random_1 * 0.12", 16)}, True),
        # a pillow bursts: feathers float down
        one(FEATHER, "hotel_feather", {
            "minecraft:emitter_rate_instant": {"num_particles": 14},
            "minecraft:emitter_shape_sphere": {"radius": .3, "direction": "outwards"},
            "minecraft:particle_initial_speed": "math.random(1.0, 2.6)", "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-120, 120)"},
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -1.6, 0], "linear_drag_coefficient": 2.2},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.2, 2.4)"},
            "minecraft:particle_appearance_billboard": _board("0.09 + v.particle_random_1 * 0.07", 8)}),
    ]


# ---------------------------------------------------------------- game files
def build(pack):
    from ocean import restaurant_models as rm
    build_blocks(pack)
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)

    # Quackers
    geo, img = om.geometry("geometry.park.hotel_duck", duck_bones(), (2, 2, .75))
    pack.json(pack.rp / "models/entity/hotel_duck.geo.json", geo)
    img.save(folder / "hotel_duck.png")
    pack.json(pack.rp / "animations/hotel_duck.animation.json", rm._anim_file("animation.park.hotel_duck.", duck_anims()))
    pack.json(pack.rp / "animation_controllers/hotel_duck.animation_controllers.json", duck_controller())
    rc = "controller.render.park.hotel_duck"
    pack.json(pack.rp / "render_controllers/hotel_duck.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        rc: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
             "part_visibility": [{"*": True}, {"tray": "q.property('park:tray') == 1"}]}}})
    pack.json(pack.rp / "entity/hotel_duck.entity.json", og._client(
        DUCK_ID, {"default": "textures/park/entity/hotel_duck"}, "geometry.park.hotel_duck", rc,
        anims={**{n: f"animation.park.hotel_duck.{n}" for n in DUCK_POSES}, "moves": "controller.animation.park.hotel_duck"}, scripts={"animate": ["moves"]}))
    whole = lambda hi: {"type": "int", "range": [0, hi], "default": 0, "client_sync": True}
    beh = og._mob(DUCK_ID, (.7, 1.1), props={"park:pose": whole(2), "park:tray": whole(1)}, family="park_hotel_duck")
    comp = beh["minecraft:entity"]["components"]
    comp["minecraft:type_family"] = {"family": ["park_hotel_duck", "park_person", "inanimate"]}
    comp["minecraft:nameable"] = {"always_show": False, "allow_name_tag_renaming": False}
    pack.json(pack.bp / "entities/hotel_duck.json", beh)
    pack.lang(f"entity.{DUCK_ID}.name", "Quackers")

    # the thrown pillow
    geo, img = om.geometry("geometry.park.pillow_shot", shot_bones(), (2, 2, 0))
    pack.json(pack.rp / "models/entity/pillow_shot.geo.json", geo)
    img.save(folder / "pillow_shot.png")
    pack.json(pack.bp / "entities/pillow_shot.json", shot_behavior())
    pack.json(pack.rp / "animations/pillow_shot.animation.json", {"format_version": "1.8.0", "animations": {"animation.park.pillow_shot.tumble": {
        "loop": True, "bones": {"pillow": {"rotation": ["q.life_time * 540", 0, "q.life_time * 200"]}}}}})
    pack.json(pack.rp / "render_controllers/pillow_shot.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.park.pillow_shot": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}})
    pack.json(pack.rp / "entity/pillow_shot.entity.json", og._client(
        SHOT_ID, {"default": "textures/park/entity/pillow_shot"}, "geometry.park.pillow_shot", "controller.render.park.pillow_shot",
        anims={"tumble": "animation.park.pillow_shot.tumble"}, scripts={"animate": ["tumble"]}))
    pack.lang(f"entity.{SHOT_ID}.name", "Pillow")

    # a guest asleep (brains/hotel.js plays it when the core has no "sleep" pose of its own)
    pack.json(pack.rp / "animations/hotel_guest.animation.json", rm._anim_file("animation.park.hotel_guest.", {"sleep": sleep_anim()}))

    # items
    pack.item(PILLOW, "Pillow", icon=pillow_icon(), stack=1, components={"minecraft:cooldown": {"category": "park_pillow", "duration": .4}})
    for pid, name, icon, food in ((PANCAKES, "Pancakes", pancakes_icon(), (8, .7)), (COCOA, "Hot Cocoa", cocoa_icon(), (5, .6)), (COOKIE, "Duck Cookie", cookie_icon(), (4, .4))):
        comp = pack.food(*food, always=True)
        if pid == COCOA:
            comp["minecraft:use_animation"] = "drink"
        pack.item(pid, name, icon=icon, stack=16, components=comp)

    folder = pack.rp / "textures/park/particle"
    folder.mkdir(parents=True, exist_ok=True)
    bubble_texture().save(folder / "hotel_bubble.png")
    feather_texture().save(folder / "hotel_feather.png")
    for p in particles():
        pack.json(pack.rp / f"particles/{p['particle_effect']['description']['identifier'].split(':')[1]}.json", p)


def box_count():
    return {"Quackers": sum(len(b["cubes"]) for b in duck_bones()), "pillow": 1}
