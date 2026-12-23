"""Models for the safety things (tools/park/things/security.py): Rex the guard dog (a mob), and four little blocks:
the dog's bowl, the X-ray Machine's screen (a green X-ray picture of a bag) and its red lamp, and the Watch Tower's
searchlight.

What the dog DOES (chasing robbers, barking) is the core's scripts/security.js. This module writes its game files:
    park:guard_dog   no game brain, no gravity, can't be hurt or pushed (the script moves it); int property
                     park:pose: 0 sitting (tail wagging, a look round now and then), 1 running (a gallop),
                     2 barking (standing, head up, mouth opening)
Model space: 16 pixels = 1 block, y up, the dog's front (its nose) toward -z, like the park's other mobs.
Animations are key-framed from Python (the same way as the park's people), so the pictures
(python tools/preview_park_security.py) and the game use the same numbers.
"""
import math

from ocean import waterpark_gen as og
from ocean import waterpark_models as om

from . import blocks
from .common import hexc, shade

DOG_ID = "park:guard_dog"
BOWL_ID = "park:dog_bowl"
SCREEN_ID = "park:xray_screen"
LAMP_ID = "park:xray_lamp"
SEARCHLIGHT_ID = "park:searchlight"
DOG_POSES = {"sit": 0, "run": 1, "bark": 2}

GOLD, CREAM, BROWN = hexc("dba35a"), hexc("f6dcae"), hexc("8a5a2e")
BLACK, WHITE, PINK = hexc("1d1d24"), hexc("fbfbf4"), hexc("f08aa0")
RED, TAG = hexc("e8463c"), hexc("ffd23f")
STEEL, STEEL_D = hexc("c4ccd4"), hexc("7d8790")


# ---------------------------------------------------------------- Rex, the guard dog
def _body(face, x, y, w, h):
    """Golden fur with a cream tummy."""
    if face == "bottom":
        return CREAM
    if face in ("side_a", "side_b", "front", "back") and y >= h - 2:
        return CREAM
    if face == "top" and (x + 3 * y) % 7 == 0:
        return shade(GOLD, 10)
    return GOLD


_FACE = ["GGGGGGG", "GBWGBWG", "GBBGBBG"]      # the head's front, top rows: two eyes with a white shine


def _head(face, x, y, w, h):
    """Eyes (black, a white shine) on the front, golden fur, a cream chin."""
    if face == "front" and y < len(_FACE):
        return {"G": GOLD, "B": BLACK, "W": WHITE}[_FACE[y][x]]
    if face == "bottom":
        return CREAM
    return GOLD


def _snout(face, x, y, w, h):
    """A cream muzzle with a black nose at the front, on top."""
    if face == "front" and y == 0 and 0 < x < w - 1:
        return BLACK
    if face == "top" and y == 0 and 0 < x < w - 1:
        return BLACK
    if face == "front" and y == h - 1 and 0 < x < w - 1:
        return shade(CREAM, -40)                            # the mouth line
    return CREAM


def _jaw(face, x, y, w, h):
    return PINK if face == "top" else CREAM                 # pink inside the mouth (seen when it barks)


def _ear(face, x, y, w, h):
    return shade(BROWN, -12) if y == h - 1 else BROWN


def _leg(face, x, y, w, h):
    if face == "bottom" or (face not in ("top",) and y >= h - 2):
        return CREAM                                        # white socks
    return GOLD


def _tail(face, x, y, w, h):
    # a cream tip at the +z end (box UV: side_a runs from +z, side_b toward +z, top and bottom rows from +z)
    tip = (face == "back" or (face == "side_a" and x <= 1) or (face == "side_b" and x >= w - 2)
           or (face in ("top", "bottom") and y <= 1))
    return CREAM if tip else GOLD


def _collar(face, x, y, w, h):
    return shade(RED, -30) if y in (0, h - 1) and h > 2 else RED


TAIL_UP = 40.0             # the tail's rest turn: held up (it is a +z cube, so +x lifts it)


def dog_bones():
    b, c = om.bone, om.cube
    return [
        b("root"),
        b("body", "root", (0, 6, 5), cubes=[
            c((-3, 6, -6), (6, 6, 12), _body),
            c((-3.5, 9.5, -6.5), (7, 3, 2), _collar),                 # the red collar round the neck
            c((-0.75, 8, -7), (1.5, 1.5, 0.5), om.flat(TAG)),         # its golden tag
        ]),
        b("head", "body", (0, 11, -6), cubes=[
            c((-3.5, 9, -11.5), (7, 7, 6), _head),
            c((-2, 9.5, -14), (4, 3, 2.5), _snout),
        ]),
        b("jaw", "head", (0, 9.5, -11.5), cubes=[c((-1.75, 8.5, -13.7), (3.5, 1, 2.2), _jaw)]),
        b("ear_l", "head", (3.5, 15.5, -9), cubes=[c((3.5, 10.5, -10.5), (1, 5, 3), _ear)]),
        b("ear_r", "head", (-3.5, 15.5, -9), cubes=[c((-4.5, 10.5, -10.5), (1, 5, 3), _ear)]),
        b("tail", "body", (0, 11, 6), (TAIL_UP, 0, 0), [c((-1, 10, 6), (2, 2, 6), _tail)]),
        b("leg_fl", "body", (1.75, 6, -4), cubes=[c((0.5, 0, -5.25), (2.5, 6, 2.5), _leg)]),
        b("leg_fr", "body", (-1.75, 6, -4), cubes=[c((-3, 0, -5.25), (2.5, 6, 2.5), _leg)]),
        b("leg_bl", "body", (1.75, 6, 4), cubes=[c((0.5, 0, 2.75), (2.5, 6, 2.5), _leg)]),
        b("leg_br", "body", (-1.75, 6, 4), cubes=[c((-3, 0, 2.75), (2.5, 6, 2.5), _leg)]),
    ]


DOG_BOUNDS = (2, 1.6, 0.5)


def _smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _bump(t, a, b, c, d):
    """0 before a, up to 1 from a to b, 1 until c, down to 0 from c to d."""
    return _smooth((t - a) / (b - a)) - _smooth((t - c) / (d - c))


SIT_TILT = -35.0           # sitting: the body leans back on its hips (-x lifts the front, a -z end)
SIT_DROP = -4.4            # ...and comes down so the bottom sits on the ground


def dog_anims():
    """{name: spec} (restaurant_models._anim_json specs: tuples, or functions of the time in seconds)."""
    tau = 2 * math.pi
    sit_len, run_len, bark_len = 6.0, 0.4, 0.6

    def look(t):                                  # now and then a look round
        return (24.0, 38 * _bump(t, 1.4, 1.9, 2.8, 3.3) - 34 * _bump(t, 4.0, 4.4, 5.1, 5.6), 0)

    def pant(t):
        return (10 + 4 * math.sin(tau * t / 0.5), 0, 0)

    def wag(speed, size, up=0.0):
        return lambda t: (up, size * math.sin(tau * t / speed), 0)

    sit = {"length": sit_len, "step": 0.05, "bones": {
        "body": {"rotation": (SIT_TILT, 0, 0), "position": (0, SIT_DROP, 0)},
        "leg_bl": {"rotation": (-55, 0, -10)}, "leg_br": {"rotation": (-55, 0, 10)},
        "leg_fl": {"rotation": (-SIT_TILT, 0, 0)}, "leg_fr": {"rotation": (-SIT_TILT, 0, 0)},
        "head": {"rotation": look},
        "jaw": {"rotation": pant},
        "tail": {"rotation": wag(0.5, 32, 20.0)},
        "ear_l": {"rotation": lambda t: (0, 0, 4 * math.sin(tau * t / 3.0))},
        "ear_r": {"rotation": lambda t: (0, 0, -4 * math.sin(tau * t / 3.0))},
    }}

    def stride(t):
        return math.sin(tau * t / run_len)

    run = {"length": run_len, "step": 0.025, "bones": {
        "body": {"rotation": lambda t: (5 * stride(t), 0, 0), "position": lambda t: (0, 1.4 * abs(math.sin(tau * t / run_len)), 0)},
        "leg_fl": {"rotation": lambda t: (-50 * stride(t), 0, 0)},
        "leg_fr": {"rotation": lambda t: (-50 * math.sin(tau * t / run_len - 0.5), 0, 0)},
        "leg_bl": {"rotation": lambda t: (50 * math.sin(tau * t / run_len + 0.4), 0, 0)},
        "leg_br": {"rotation": lambda t: (50 * math.sin(tau * t / run_len - 0.1), 0, 0)},
        "head": {"rotation": lambda t: (-4 * stride(t), 0, 0)},
        "jaw": {"rotation": (14, 0, 0)},
        "ear_l": {"rotation": lambda t: (40 + 15 * stride(t), 0, 12)},
        "ear_r": {"rotation": lambda t: (40 + 15 * stride(t), 0, -12)},
        "tail": {"rotation": lambda t: (-25, 12 * math.sin(tau * t / run_len), 0)},
    }}

    def woof(t):                                   # 0 .. 1 .. 0: one bark
        return _bump(t, 0.0, 0.08, 0.2, 0.34)

    bark = {"length": bark_len, "step": 0.02, "bones": {
        "body": {"rotation": lambda t: (3 * woof(t), 0, 0)},
        "head": {"rotation": lambda t: (-22 - 8 * woof(t), 0, 0)},
        "jaw": {"rotation": lambda t: (2 + 34 * woof(t), 0, 0)},
        "leg_fl": {"rotation": (-6, 0, 0)}, "leg_fr": {"rotation": (-6, 0, 0)},
        "ear_l": {"rotation": lambda t: (-8 * woof(t), 0, 10 * woof(t))},
        "ear_r": {"rotation": lambda t: (-8 * woof(t), 0, -10 * woof(t))},
        "tail": {"rotation": wag(0.3, 35)},
    }}
    return {"sit": sit, "run": run, "bark": bark}


def dog_controller():
    p = "q.property('park:pose')"
    states = {name: {"animations": [name], "blend_transition": 0.15,
                     "transitions": [{other: f"{p} == {n}"} for other, n in DOG_POSES.items() if other != name]}
              for name in DOG_POSES}
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.park.guard_dog": {
        "initial_state": "sit", "states": states}}}


def dog_behavior():
    beh = og._mob(DOG_ID, (0.6, 0.8), props={
        "park:pose": {"type": "int", "range": [0, max(DOG_POSES.values())], "default": 0, "client_sync": True}})
    comp = beh["minecraft:entity"]["components"]
    comp["minecraft:type_family"] = {"family": ["park_dog", "mob"]}
    comp["minecraft:nameable"] = {"always_show": False, "allow_name_tag_renaming": False}
    return beh


def build_dog(pack):
    from ocean import restaurant_models as rm
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    geo, img = om.geometry("geometry.park.guard_dog", dog_bones(), DOG_BOUNDS)
    pack.json(pack.rp / "models/entity/guard_dog.geo.json", geo)
    img.save(folder / "guard_dog.png")
    anims = dog_anims()
    pack.json(pack.rp / "animations/guard_dog.animation.json", rm._anim_file("animation.park.guard_dog.", anims))
    pack.json(pack.rp / "animation_controllers/guard_dog.animation_controllers.json", dog_controller())
    rc = "controller.render.park.guard_dog"
    pack.json(pack.rp / "render_controllers/guard_dog.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        rc: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}})
    pack.json(pack.rp / "entity/guard_dog.entity.json", og._client(
        DOG_ID, {"default": "textures/park/entity/guard_dog"}, "geometry.park.guard_dog", rc,
        anims={**{n: f"animation.park.guard_dog.{n}" for n in anims}, "moves": "controller.animation.park.guard_dog"},
        scripts={"animate": ["moves"]}))
    pack.json(pack.bp / "entities/guard_dog.json", dog_behavior())
    pack.lang(f"entity.{DOG_ID}.name", "Guard Dog")


def dog_pose_at(pose, t):
    """The bones' turns and moves in a pose at time t (for pictures)."""
    from ocean import restaurant_models as rm
    return rm._pose_at([dog_anims()[pose]], t)


# ---------------------------------------------------------------- blocks
def _flat(c):
    return lambda face, x, y, w, h: c


def _bowl(face, x, y, w, h):
    if face == "top":
        return hexc("8a5a34") if 0 < x < w - 1 and 0 < y < h - 1 else RED     # biscuits in a red bowl
    return RED if y < h - 1 else shade(RED, -40)


def bowl_boxes():
    """A red dog bowl full of biscuits and a bone, in the front-left of its square (the dog sits beside it)."""
    return [
        {"origin": (-7, 0, -7), "size": (6, 2, 6), "paint": _bowl},
        {"origin": (-6.5, 2, -6), "size": (4, 0.8, 1.2), "paint": _flat(WHITE)},       # a bone
        {"origin": (-7, 2, -6.3), "size": (1, 1, 1.8), "paint": _flat(WHITE)},
        {"origin": (-3, 2, -6.3), "size": (1, 1, 1.8), "paint": _flat(WHITE)},
    ]


# the X-ray picture: a bag with a sword, a comb and a sandwich inside, green on dark green
_XRAY = [
    "################",
    "#..............#",
    "#.....GGGG.....#",
    "#....G....G....#",
    "#..GGGGGGGGGG..#",
    "#..G..s.....G..#",
    "#..G..s..cc.G..#",
    "#..G.sss.cc.G..#",
    "#..G..s.....G..#",
    "#..G..s.bbb.G..#",
    "#..G..s.bbb.G..#",
    "#..GGGGGGGGGG..#",
    "#..............#",
    "#.-.-.-.-.-.-..#",
    "#..............#",
    "################",
]


def _screen(face, x, y, w, h):
    if face == "front":
        ch = _XRAY[y][x]
        return {"#": hexc("5f6870"), ".": hexc("0f3a1e"), "G": hexc("6dff8a"), "s": hexc("ff5050"),
                "c": hexc("b6ffc4"), "b": hexc("b6ffc4"), "-": hexc("2f8a48")}[ch]
    if face == "top":
        return STEEL
    return shade(STEEL, -14) if y % 5 == 4 else STEEL


def screen_boxes():
    return [{"origin": (-8, 0, -8), "size": (16, 16, 16), "paint": _screen}]


def _lamp_dome(face, x, y, w, h):
    if face == "top":
        return hexc("ff7a6a") if 1 <= x <= 2 and 1 <= y <= 2 else hexc("e8302a")
    return hexc("ff8a7a") if x == 1 and 1 <= y <= 2 else hexc("e0302a")


def lamp_boxes():
    """A round red warning lamp on a grey base (the script makes it flash when somebody is caught)."""
    return [
        {"origin": (-4, 0, -4), "size": (8, 2, 8), "paint": om.edged(STEEL_D)},
        {"origin": (-3, 2, -3), "size": (6, 4, 6), "paint": _lamp_dome},
        {"origin": (-2, 6, -2), "size": (4, 1, 4), "paint": _lamp_dome},
    ]


def _lens(face, x, y, w, h):
    if face == "front":
        return hexc("fffbe0") if (x - (w - 1) / 2) ** 2 + (y - (h - 1) / 2) ** 2 < (w / 2) ** 2 * 0.8 else hexc("f2d878")
    return hexc("3a3f48")


def searchlight_boxes():
    """A big lamp on a stand, its bright lens to the front (-z)."""
    return [
        {"origin": (-3, 0, -3), "size": (6, 2, 6), "paint": om.edged(hexc("4a505a"))},
        {"origin": (-1, 2, -1), "size": (2, 4, 2), "paint": _flat(hexc("4a505a"))},
        {"origin": (-5, 6, -6), "size": (10, 8, 10), "paint": _lens},
        {"origin": (-4, 7, -7), "size": (8, 6, 1), "paint": _flat(hexc("fffbe0"))},
    ]


def build_blocks(pack):
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}}
    blocks.add(pack, BOWL_ID, "Dog Bowl", bowl_boxes(), collision=False, category="none", components=tap,
               selection={"origin": [-7, 0, -7], "size": [6, 3, 6]})
    blocks.add(pack, SCREEN_ID, "X-ray Screen", screen_boxes(), turn=True, category="none", light=6, sound="metal",
               components=tap)
    blocks.add(pack, LAMP_ID, "Warning Lamp", lamp_boxes(), category="none", light=3, sound="metal", components=tap)
    blocks.add(pack, SEARCHLIGHT_ID, "Searchlight", searchlight_boxes(), turn=True, category="none", light=15,
               sound="metal", components=tap)


def build(pack):
    build_dog(pack)
    build_blocks(pack)
