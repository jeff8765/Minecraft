"""The two raid bosses (design/ant_raids.md 7.4 and 7.5): the antlion and the anteater.
Loaded by tools/make_ants.py; the raid itself (when they come, the sand flick, the slurp) is
scripts/raids.js. Everything about the two mobs is made here:

    - how they behave (behavior_pack/entities/antlion.json, anteater.json)
    - how they look: model, painted skin, moves (resource_pack: entity/, models/entity/,
      textures/ants/, animations/ants_bosses..., animation_controllers/..., render_controllers/...)
    - their names

The antlion sits still in its sand pit and bites whatever comes close.
The anteater walks to the nest door (an ant trail mark), bites, and now and then rears up and
swipes everything around it away (script fires the event ants:swipe; see SWIPE below).

Pictures without the game: python tools/preview_ant_bosses.py <folder>

Model space is the same as for the ants (tools/ants/model.py): 16 pixels = 1 block, y is up,
the animal faces -z. Its RIGHT side is at -x (the game mirrors x).
"""
import math

from PIL import Image, ImageDraw

from . import entities, model
from .model import hexc, shade, mix

# ---------------------------------------------------------------- things you can tune
# health for the three raid sizes (events ants:size_1, ants:size_2, ants:size_3)
ANTLION_HEALTH = (60, 90, 130)
ANTEATER_HEALTH = (160, 240, 320)
ANTLION_BITE = 4          # damage
ANTLION_BITE_TAKES = 1.5  # seconds for one bite (it hurts halfway through). With a victim in reach it
#                           bites again straight away, so this is also the time from bite to bite.
ANTLION_SEES = 4          # blocks: it only bites what comes this close
ANTEATER_BITE = 5
ANTEATER_BITE_TAKES = 0.8
ANTEATER_SEES = 6
ANTEATER_SPEED = 0.2
BOSS_BAR_RANGE = 40       # blocks: how far away the health bar shows
# the anteater's big swipe: everything within `knockback_range` blocks is hurt a little and thrown back
SWIPE = {"priority": 1, "duration": 1, "attack_time": 0.5, "knockback_damage": 3,
         "knockback_horizontal_strength": 2, "knockback_vertical_strength": 1.5, "knockback_range": 4,
         "cooldown_time": 0.1}
# ----------------------------------------------------------------------------------------

LANG = ["entity.ants:antlion.name=Antlion", "entity.ants:anteater.name=Anteater"]
RAIDER_FAMILY = "ant_raider"     # antlion, anteater and raider ants: they never hurt each other
SIZE_GROUPS = [f"ants:size_{n}" for n in (1, 2, 3)]


# ================================================================ behavior (what they do)
def _family(name, yes=True):
    f = {"test": "is_family", "subject": "other", "value": name}
    if not yes:
        f["operator"] = "!="
    return f


def _victims(sees):
    """Who a boss bites: colony ants and players that come close."""
    return {"priority": 2, "must_see": True, "reselect_targets": True, "within_radius": float(sees + 2),
            "entity_types": [{"filters": {"any_of": [_family("ant_colony"), _family("player")]}, "max_dist": sees}]}


def _sizes(health):
    groups = {g: {"minecraft:health": {"value": hp, "max": hp}} for g, hp in zip(SIZE_GROUPS, health)}
    events = {g: {"sequence": [{"remove": {"component_groups": [o for o in SIZE_GROUPS if o != g]}},
                               {"add": {"component_groups": [g]}}]} for g in SIZE_GROUPS}
    return groups, events


def _boss_bar(name):
    return {"hud_range": BOSS_BAR_RANGE, "should_darken_sky": False, "name": name}


def antlion_behavior():
    groups, events = _sizes(ANTLION_HEALTH)
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": "ants:antlion", "spawn_category": "creature", "is_spawnable": False,
                        "is_summonable": True},
        "component_groups": groups,
        "components": {
            "minecraft:type_family": {"family": ["antlion", RAIDER_FAMILY, "monster", "mob"]},
            "minecraft:collision_box": {"width": 1.0, "height": 0.5},
            "minecraft:health": {"value": ANTLION_HEALTH[0], "max": ANTLION_HEALTH[0]},   # size 1 unless an event says more
            "minecraft:attack": {"damage": ANTLION_BITE},
            # it never leaves its pit: no speed, and nothing can push or knock it away
            "minecraft:movement": {"value": 0.0},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            # (tested: without these two it never bites; with speed 0 it still stays where it is)
            "minecraft:movement.basic": {}, "minecraft:navigation.walk": {},
            "minecraft:follow_range": {"value": 8},
            "minecraft:persistent": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
            "minecraft:damage_sensor": {"triggers": [entities.NO_FALL]},
            "minecraft:boss": _boss_bar("Antlion"),
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:behavior.nearest_attackable_target": _victims(ANTLION_SEES),
            "minecraft:behavior.delayed_attack": {"priority": 3, "reach_multiplier": 2.0, "attack_duration": ANTLION_BITE_TAKES,
                                                  "hit_delay_pct": 0.5, "track_target": False,
                                                  "require_complete_path": False},
            "minecraft:behavior.look_at_target": {"priority": 4, "look_distance": 8.0},
            "minecraft:behavior.random_look_around": {"priority": 8},
        },
        "events": events,
    }}


def anteater_behavior():
    groups, events = _sizes(ANTEATER_HEALTH)
    not_raider = _family(RAIDER_FAMILY, yes=False)
    groups["ants:swipe"] = {"minecraft:behavior.knockback_roar": {
        **SWIPE, "knockback_filters": not_raider, "damage_filters": not_raider,
        "on_roar_end": {"event": "ants:swipe_done"}}}
    events["ants:swipe"] = {"add": {"component_groups": ["ants:swipe"]}}
    events["ants:swipe_done"] = {"remove": {"component_groups": ["ants:swipe"]}}
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": "ants:anteater", "spawn_category": "creature", "is_spawnable": False,
                        "is_summonable": True},
        "component_groups": groups,
        "components": {
            "minecraft:type_family": {"family": ["anteater", RAIDER_FAMILY, "monster", "mob"]},
            "minecraft:collision_box": {"width": 1.2, "height": 1.1},
            "minecraft:health": {"value": ANTEATER_HEALTH[0], "max": ANTEATER_HEALTH[0]},
            "minecraft:attack": {"damage": ANTEATER_BITE},
            "minecraft:movement": {"value": ANTEATER_SPEED},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:follow_range": {"value": 32},
            "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
            "minecraft:movement.basic": {}, "minecraft:jump.static": {},
            "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True, "avoid_damage_blocks": True},
            "minecraft:persistent": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
            "minecraft:damage_sensor": {"triggers": [entities.NO_FALL]},
            "minecraft:boss": _boss_bar("Anteater"),
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:behavior.nearest_attackable_target": _victims(ANTEATER_SEES),
            "minecraft:behavior.delayed_attack": {"priority": 3, "reach_multiplier": 2.2, "attack_duration": ANTEATER_BITE_TAKES,
                                                  "hit_delay_pct": 0.5, "track_target": True,
                                                  "require_complete_path": False},
            # it heads for the nest door: the nearest ant trail mark
            "minecraft:behavior.move_to_block": {"priority": 5, "tick_interval": 20, "speed_multiplier": 1.0,
                                                 "search_range": 16, "search_height": 10, "goal_radius": 3.0,
                                                 "stay_duration": 6.0, "target_selection_method": "nearest",
                                                 "target_blocks": ["ants:trail_mark"]},
            "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.8},
            "minecraft:behavior.random_look_around": {"priority": 8},
        },
        "events": events,
    }}


# ================================================================ models
class Shape:
    """Collects bones in the same form tools/ants/model.py uses, so its layout and
    world_points work on them."""

    def __init__(self):
        self.bones = []

    def bone(self, name, parent, pivot, rotation=(0, 0, 0), cubes=()):
        self.bones.append({"name": name, "parent": parent, "pivot": [float(v) for v in pivot],
                           "rotation": [float(v) for v in rotation], "cubes": [dict(c) for c in cubes]})

    @staticmethod
    def cube(origin, size, part):
        return {"origin": [float(v) for v in origin], "size": list(size), "part": part}


def antlion_bones():
    """A fat, flat grub half dug into a ring of sand, with two long curved jaws."""
    s, cube = Shape(), Shape.cube
    s.bone("antlion", None, (0, 0, 0))
    # the pit: a sand plate (sunk a little into the ground) with a raised rim
    s.bone("sand", "antlion", (0, 0, 0), cubes=[
        cube((-9, -1, -9), (18, 2, 18), "sand"),
        cube((-10, 0, -10), (20, 2, 2), "rim"), cube((-10, 0, 8), (20, 2, 2), "rim"),
        cube((-10, 0, -8), (2, 2, 16), "rim"), cube((8, 0, -8), (2, 2, 16), "rim")])
    s.bone("body", "antlion", (0, 3, 0), cubes=[cube((-4, 0.5, -5), (8, 4, 5), "thorax")])
    s.bone("abdomen", "body", (0, 3, 0), cubes=[
        cube((-6, 0.5, 0), (12, 5, 9), "abdomen"),
        cube((-4, 5.5, 1), (8, 1, 6), "abdomen"),        # a low hump on top
        cube((-4, 0.75, 9), (8, 4, 2), "abdomen")])      # the narrow back end
    s.bone("head", "body", (0, 3.5, -5), cubes=[cube((-3, 2, -9), (6, 3, 4), "head")])
    # jaws: wide open, each ending in a hook that turns back inward (a sickle)
    for side, sx in (("r", 1), ("l", -1)):
        x = sx * 2
        s.bone(f"jaw_{side}", "head", (x, 3, -9), (0, sx * -24, 0), cubes=[
            cube((x - 1, 2.5, -13), (2, 1, 4), "jaw"),
            cube((x - 0.5, 2.5, -17), (1, 1, 4), "jaw"),
            cube((x - sx - 0.5, 2.5, -15.5), (1, 1, 1), "tooth")])
        s.bone(f"jaw_{side}_tip", f"jaw_{side}", (x, 3, -17), (0, sx * 38, 0), cubes=[
            cube((x - 0.5, 2.5, -21), (1, 1, 4), "jaw")])
    # six short legs, splayed out flat like an ant's (same turns as model.build)
    hip_y, femur, shin = 3.0, 2, 3
    knee_y = hip_y - 0.5 + femur * math.sin(math.radians(model.KNEE_UP))
    drop = math.degrees(math.asin((knee_y - 1.2) / shin))     # the feet rest on the sand
    for i, (z, yaw) in enumerate(zip((-4.5, -2.5, -0.5), model.LEG_YAW)):
        for side, sx in (("r", 1), ("l", -1)):
            n = f"leg_{side}{i + 1}"
            hip = (sx * 4, hip_y - 0.5, z)
            s.bone(n, "body", hip, (0, sx * yaw, 0))
            x0 = hip[0] if sx > 0 else hip[0] - femur
            s.bone(n + "_upper", n, hip, (0, 0, -sx * model.KNEE_UP),
                   cubes=[cube((x0, hip[1] - 0.5, z - 0.5), (femur, 1, 1), "legs")])
            knee = (hip[0] + sx * femur, hip[1], z)
            x1 = knee[0] if sx > 0 else knee[0] - shin
            s.bone(n + "_lower", n + "_upper", knee, (0, 0, sx * (model.KNEE_UP + drop)),
                   cubes=[cube((x1, knee[1] - 0.5, z - 0.5), (shin, 1, 1), "legs")])
    return s.bones


def anteater_bones():
    """A giant anteater: long tube snout, big body, pale front legs with claws, a huge bushy tail."""
    s, cube = Shape(), Shape.cube
    s.bone("anteater", None, (0, 0, 0))
    # the body turns round the back hips when it rears up
    s.bone("body", "anteater", (0, 10, 7), cubes=[
        cube((-5, 8, -9), (10, 9, 18), "body"),
        cube((-1, 17, -7), (2, 1, 15), "mane")])
    s.bone("neck", "body", (0, 13, -9), (12, 0, 0), cubes=[cube((-3, 10, -13), (6, 6, 4), "neck")])
    s.bone("head", "neck", (0, 13, -13), (8, 0, 0), cubes=[cube((-2.5, 10.5, -18), (5, 5, 5), "head")])
    s.bone("ear_r", "head", (-2, 15.5, -14), cubes=[cube((-2.5, 15.5, -14.5), (1, 2, 1), "ear")])
    s.bone("ear_l", "head", (2, 15.5, -14), cubes=[cube((1.5, 15.5, -14.5), (1, 2, 1), "ear")])
    s.bone("snout1", "head", (0, 12.5, -18), (6, 0, 0), cubes=[cube((-1.5, 11, -24), (3, 3, 6), "snout")])
    s.bone("snout2", "snout1", (0, 12.5, -24), (10, 0, 0), cubes=[cube((-1, 11.5, -29), (2, 2, 5), "snout_tip")])
    # the tongue hides inside the snout and slides out to slurp
    s.bone("tongue", "snout2", (0, 12.5, -28), cubes=[cube((-0.5, 12, -28), (1, 1, 8), "tongue")])
    # front legs: thick, with three claws each. They belong to the body, so they lift when it rears up.
    for side, sx in (("r", -1), ("l", 1)):
        x0 = -6 if sx < 0 else 2
        claws = [cube((x0 + dx, 0, -11.5), (1, 1, 2), "claw") for dx in (0.25, 1.5, 2.75)]
        s.bone(f"leg_f{side}", "body", (sx * 4, 9, -7.5),
               cubes=[cube((x0, 0, -9.5), (4, 9, 4), "leg_front")] + claws)
        xb = -5.5 if sx < 0 else 2.5
        s.bone(f"leg_b{side}", "anteater", (sx * 4, 9, 7), cubes=[cube((xb, 0, 5.5), (3, 9, 3), "leg_back")])
    # the tail: a tall thin fan of long hair, hanging down a little
    s.bone("tail", "body", (0, 15, 9), (-12, 0, 0), cubes=[
        cube((-2, 8, 9), (4, 8, 3), "tail"),            # where it joins the body
        cube((-2, 5, 12), (4, 11, 5), "tail"),          # the fan gets taller towards the end
        cube((-2, 3, 17), (4, 14, 8), "tail"),
        cube((-1, 5, 25), (2, 10, 3), "tail"),          # the wispy end
        cube((-1, 16, 13), (2, 1, 3), "tail"),          # tufts of long hair above and below
        cube((-1, 3, 13), (2, 2, 2), "tail"),
        cube((-1, 1, 19), (2, 2, 2), "tail")])
    return s.bones


# ================================================================ skins
def face_frames(c):
    """The six faces of a cube in the game's box-UV layout:
    (face, texture x, texture y, pixels across, pixels down, corner, step across, step down).
    Corner and steps are in "cube units": (0,0,0) = the cube's origin corner, (1,1,1) = the opposite one.
    Checked against the game's own layout (the player skin): the first side picture is the -x side."""
    u, v = c["uv"]
    w, h, d = (int(math.ceil(n)) for n in c["size"])
    return [
        ("side", u, v + d, d, h, (0, 1, 1), (0, 0, -1 / d), (0, -1 / h, 0)),          # the -x side
        ("front", u + d, v + d, w, h, (0, 1, 0), (1 / w, 0, 0), (0, -1 / h, 0)),
        ("side", u + d + w, v + d, d, h, (1, 1, 0), (0, 0, 1 / d), (0, -1 / h, 0)),   # the +x side
        ("back", u + 2 * d + w, v + d, w, h, (1, 1, 1), (-1 / w, 0, 0), (0, -1 / h, 0)),
        ("top", u + d, v, w, d, (0, 1, 1), (1 / w, 0, 0), (0, 0, -1 / d)),
        ("bottom", u + d + w, v, w, d, (0, 0, 1), (1 / w, 0, 0), (0, 0, -1 / d)),
    ]


def speck(a, b, c, salt=0):
    """A fixed "random" number 0..1 for a spot on the model (the same every build)."""
    n = (int(round(a * 2)) * 73856093) ^ (int(round(b * 2)) * 19349663) ^ (int(round(c * 2)) * 83492791) ^ (salt * 40503)
    n &= 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 0xffff


def paint(bones, width, height, colour):
    """Paint a skin. colour(part, face, x, y, z) -> colour of the pixel whose middle is at that
    place on the model (before any bone is turned). Painting by PLACE keeps left and right the same
    and lets a stripe run across several boxes."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    px = img.load()
    for b in bones:
        for c in b["cubes"]:
            o, size = c["origin"], c["size"]
            for face, fx, fy, nu, nv, corner, du, dv in face_frames(c):
                for i in range(nu):
                    for j in range(nv):
                        p = [o[k] + (corner[k] + (i + 0.5) * du[k] + (j + 0.5) * dv[k]) * size[k] for k in range(3)]
                        px[fx + i, fy + j] = colour(c["part"], face, p[0], p[1], p[2])
    return img


# ---- antlion
A_BODY, A_SPOT, A_JAW, A_SAND = hexc("c9b27a"), hexc("7a6845"), hexc("3a2616"), hexc("e2d6a4")


def antlion_colour(part, face, x, y, z):
    ax = abs(x)
    if part in ("sand", "rim"):
        r = math.hypot(x, z)
        k = shade(A_SAND, math.sin(r * 1.5) * 9)                 # ripples going round
        if part == "sand" and face == "top":
            k = shade(k, -max(0.0, 9 - r) * 5)                  # darker towards the middle: it looks deeper
        if part == "rim":
            k = shade(k, 8 if face == "top" else -10)
        elif face != "top":
            k = shade(k, -22)
        return shade(k, (speck(x, y, z, 1) - 0.5) * 12)
    if part == "jaw":
        k = mix(A_JAW, hexc("8a5a2c"), max(0.0, (z + 13) / 4) * 0.7)   # paler where it joins the head
        return shade(k, (speck(ax, y, z, 2) - 0.5) * 10 + (10 if face == "top" else 0))
    if part == "tooth":
        return hexc("2a1a0e")
    if part == "legs":
        return shade(A_SPOT, (speck(ax, y, z, 3) - 0.5) * 14 + 10)
    k = A_BODY
    if part == "head":
        k = hexc("a9853f")
        if -8.6 < z < -7.4 and ((face == "top" and ax > 2) or (face == "side" and y > 4)):
            return hexc("120d08")                                # little black eyes
        if face == "front":
            k = shade(k, -22)
    elif part == "thorax":
        k = shade(k, -8)
    elif int(math.floor(z)) % 3 == 2 and face in ("top", "side", "bottom"):
        k = shade(k, -26)                                        # the rings of the back end
    if speck(ax, y, z, 4) < 0.09:
        k = mix(k, A_SPOT, 0.85)                                 # dark freckles
    if face == "top" and part != "head" and ax < 1:
        k = shade(k, -16)                                        # a faint line down the back
    if face == "bottom":
        k = shade(k, -30)
    return shade(k, (speck(ax, y, z, 5) - 0.5) * 12)


# ---- anteater
FUR, BLACK, WHITE, PALE, DARK = hexc("6e665c"), hexc("1d1b19"), hexc("e6e0d2"), hexc("cfc8b8"), hexc("3b362f")


def _stripe(z, s):
    """The black shoulder stripe with its white edges. z = how far along the body, s = how high
    (it carries on over the top of the back). -> BLACK, WHITE or None."""
    if z > 5.5:
        return None
    middle = 10.3 + (z + 13) * 0.47          # rises from the throat to the top of the shoulder
    half = 2.7 - (z + 13) * 0.125            # wide at the throat, a point at the back
    off = abs(s - middle)
    if off <= half:
        return BLACK
    if off <= half + 1.0:
        return WHITE
    return None


def anteater_colour(part, face, x, y, z):
    ax = abs(x)
    grain = (speck(ax, y, z, 11) - 0.5) * 14
    if part == "tongue":
        return shade(hexc("e8798f"), grain * 0.5)
    if part == "claw":
        return shade(hexc("26211d"), grain * 0.5)
    if part == "ear":
        return shade(PALE if face == "front" else DARK, grain)
    if part == "mane":
        return shade(mix(FUR, DARK, 0.75), (speck(0, 0, z, 12) - 0.5) * 24)
    if part == "tail":
        # long coarse hair: streaks running the length of the tail, some of them grey
        across = ax if face in ("top", "bottom", "back", "front") else 0
        strand = speck(across, y, math.floor(z / 6), 13) * 0.6 + speck(across, y, 0, 13) * 0.4
        k = mix(DARK, FUR, 0.6) if strand > 0.66 else shade(DARK, (strand - 0.4) * 20)
        if face == "side" and (y < 4.5 or z > 25.5):
            k = mix(k, FUR, 0.45)                              # paler tips
        return shade(k, grain * 0.7)
    if part == "leg_front":
        k = PALE
        if 2 < y < 4.5:
            k = BLACK                                          # the black wrist band
        elif y < 1:
            k = shade(PALE, -45)                               # paw
        elif face == "back":
            k = shade(k, -14)
        return shade(k, grain * 0.8 + (speck(ax, 0, z, 14) - 0.5) * 10)
    if part == "leg_back":
        k = mix(FUR, DARK, 0.65)
        if y < 1:
            k = shade(DARK, -12)
        return shade(k, grain + (speck(ax, 0, z, 14) - 0.5) * 10)
    if part == "snout_tip":
        k = mix(FUR, PALE, 0.55)
        if face == "front" or z < -28:
            k = BLACK                                          # the nose
        elif face == "bottom":
            k = shade(k, -18)
        return shade(k, grain * 0.6)
    if part == "snout":
        k = mix(FUR, PALE, 0.42)
        if face == "bottom":
            k = shade(k, -18)
        return shade(k, grain * 0.7)
    if part == "head":
        k = mix(FUR, PALE, 0.22)
        if face == "side" and -17 < z < -16 and 13.5 < y < 14.5:
            return hexc("0c0b0a")                              # eye
        if face == "bottom":
            k = shade(k, -20)
        return shade(k, grain)
    # body and neck: coarse grey-brown fur, hair hanging down in strands
    strand = (speck(ax if face in ("front", "back", "top", "bottom") else 0, 0, z, 15) - 0.5) * 16
    k = shade(FUR, strand)
    if face == "top":
        k = shade(k, 8)
    if face == "bottom":
        k = shade(k, -22)
    mark = None
    if face == "side":
        mark = _stripe(z, y)
    elif face == "top":
        mark = _stripe(z, 17 + (5 - ax)) if part == "body" else None
    elif face == "front":                                      # chest and throat
        mark = BLACK if y < 14.2 else WHITE if y < 15.2 else None
    elif face == "bottom" and z < -4:
        mark = BLACK
    if mark:
        k = shade(mark, grain * 0.5)
    else:
        k = shade(k, grain)
    return k


# ================================================================ geometry + looks (resource pack)
def geometry(key, bones, width, height, bounds):
    out = []
    for b in bones:
        jb = {"name": b["name"], "pivot": b["pivot"]}
        if b["parent"]:
            jb["parent"] = b["parent"]
        if any(b["rotation"]):
            jb["rotation"] = b["rotation"]
        if b["cubes"]:
            jb["cubes"] = [{"origin": c["origin"], "size": c["size"], "uv": c["uv"]} for c in b["cubes"]]
        out.append(jb)
    wide, tall = bounds
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ants.{key}", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": wide, "visible_bounds_height": tall,
                        "visible_bounds_offset": [0, tall / 2 - 0.25, 0]},
        "bones": out}]}


SKIN_WIDTH = 128
# key -> (bones, painter, visible bounds in blocks (wide, tall))
MODELS = {"antlion": (antlion_bones, antlion_colour, (4, 2)), "anteater": (anteater_bones, anteater_colour, (6, 3))}


def make(key):
    """-> (bones with their texture places, skin picture)"""
    builder, colour, _ = MODELS[key]
    bones = builder()
    height = model.layout(bones, SKIN_WIDTH)
    return bones, paint(bones, SKIN_WIDTH, height, colour)


def client(key, animations, animate):
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"ants:{key}", "materials": {"default": "entity_alphatest"},
        "textures": {"default": f"textures/ants/{key}"},
        "geometry": {"default": f"geometry.ants.{key}"},
        "animations": animations, "scripts": {"animate": animate},
        "render_controllers": [f"controller.render.ants.{key}"]}}}


def render_controllers():
    def plain(extra=()):
        rc = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}
        if extra:
            rc["part_visibility"] = [{"*": True}] + list(extra)
        return rc
    return {"format_version": "1.8.0", "render_controllers": {
        "controller.render.ants.antlion": plain(),
        # the tongue only shows while it is slurping
        "controller.render.ants.anteater": plain([{"tongue": "q.is_delayed_attacking"}])}}


def _keys(length, frames):
    """Key frames for a move that lasts `length` seconds: {part of the way (0..1): value} -> {"seconds": value}"""
    return {str(round(float(part * length), 3)): value for part, value in frames.items()}


def animations():
    step = 55.0      # anteater legs: how fast they swing as it walks (the game's own four-legged animals use 38)
    bite = ANTLION_BITE_TAKES
    roar, hit = SWIPE["duration"], SWIPE["attack_time"] / SWIPE["duration"]
    swing = f"math.cos(q.anim_time * {step}) * 26"
    jaw_idle = "math.sin(q.life_time * 55) * 4 + (q.has_target ? 6 : 0)"
    return {"format_version": "1.8.0", "animations": {
        # ---- antlion (in a bone turn, + closes the right jaw and - closes the left one)
        "animation.ants.antlion.idle": {"loop": True, "bones": {
            "jaw_r": {"rotation": [0, jaw_idle, 0]}, "jaw_l": {"rotation": [0, f"-({jaw_idle})", 0]},
            "abdomen": {"scale": ["1 + math.sin(q.life_time * 90) * 0.02", "1 + math.sin(q.life_time * 90) * 0.04", 1]}}},
        "animation.ants.antlion.look": {"loop": True, "bones": {"head": {"rotation": [
            0, "math.clamp(q.target_y_rotation, -35, 35)", 0]}}},
        # the bite: open wide (so you can see it coming), snap shut at the moment it hurts (halfway), open again
        "animation.ants.antlion.bite": {"loop": True, "animation_length": bite, "bones": {
            "jaw_r": {"rotation": _keys(bite, {0: [0, 0, 0], 0.42: [0, -14, 0], 0.5: [0, 27, 0], 0.7: [0, 27, 0], 1: [0, 0, 0]})},
            "jaw_l": {"rotation": _keys(bite, {0: [0, 0, 0], 0.42: [0, 14, 0], 0.5: [0, -27, 0], 0.7: [0, -27, 0], 1: [0, 0, 0]})},
            "head": {"position": _keys(bite, {0: [0, 0, 0], 0.42: [0, 0, 1], 0.5: [0, 0, -2], 1: [0, 0, 0]})}}},
        # ---- anteater
        "animation.ants.anteater.walk": {"loop": True, "anim_time_update": "q.modified_distance_moved", "bones": {
            "leg_fr": {"rotation": [swing, 0, 0]}, "leg_bl": {"rotation": [swing, 0, 0]},
            "leg_fl": {"rotation": [f"-({swing})", 0, 0]}, "leg_br": {"rotation": [f"-({swing})", 0, 0]},
            "tail": {"rotation": [0, f"math.sin(q.anim_time * {step}) * 7", 0]},
            "head": {"rotation": [f"math.sin(q.anim_time * {step * 2}) * 2", 0, 0]}}},
        "animation.ants.anteater.idle": {"loop": True, "bones": {
            "head": {"rotation": ["math.sin(q.life_time * 70) * 3", 0, 0]},          # the snout bobs: sniff, sniff
            "snout2": {"rotation": ["math.sin(q.life_time * 140) * 2", 0, 0]},
            "tail": {"rotation": ["math.sin(q.life_time * 40) * 2", "math.sin(q.life_time * 55) * 4", 0]},
            "ear_r": {"rotation": [0, 0, "math.sin(q.life_time * 300) * 6"]},
            "ear_l": {"rotation": [0, 0, "-math.sin(q.life_time * 300) * 6"]}}},
        "animation.ants.anteater.look": {"loop": True, "bones": {"neck": {"rotation": [
            "math.clamp(q.target_x_rotation, -15, 20)", "math.clamp(q.target_y_rotation, -35, 35)", 0]}}},
        # the tongue flicks in and out (- z is forwards, out of the snout)
        "animation.ants.anteater.tongue": {"loop": True, "bones": {"tongue": {"position": [
            0, 0, "-(math.sin(q.life_time * 1300) * 0.5 + 0.5) * 7"]}}},
        # the swipe: rear up, then slam the front paws down just as the throw happens
        "animation.ants.anteater.swipe": {"loop": True, "animation_length": roar, "bones": {
            "body": {"rotation": _keys(roar, {0: [0, 0, 0], hit * 0.6: [-32, 0, 0], hit * 0.85: [-34, 0, 0], hit: [4, 0, 0], 1: [0, 0, 0]})},
            "neck": {"rotation": _keys(roar, {0: [0, 0, 0], hit * 0.6: [22, 0, 0], hit: [-8, 0, 0], 1: [0, 0, 0]})},
            "leg_fr": {"rotation": _keys(roar, {0: [0, 0, 0], hit * 0.6: [-70, 0, 14], hit * 0.85: [-80, 0, 14], hit: [-8, 0, 0], 1: [0, 0, 0]})},
            "leg_fl": {"rotation": _keys(roar, {0: [0, 0, 0], hit * 0.6: [-70, 0, -14], hit * 0.85: [-80, 0, -14], hit: [-8, 0, 0], 1: [0, 0, 0]})},
            "tail": {"rotation": _keys(roar, {0: [0, 0, 0], hit * 0.6: [34, 0, 0], hit: [-6, 0, 0], 1: [0, 0, 0]})}}},
    }}


def animation_controllers():
    def two(base, special, when):
        return {"initial_state": "default", "states": {
            "default": {"animations": base, "transitions": [{"special": when}], "blend_transition": 0.1},
            "special": {"animations": [special], "transitions": [{"default": f"!({when})"}], "blend_transition": 0.1}}}
    return {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.ants.antlion": two(["idle"], "bite", "q.is_delayed_attacking"),
        "controller.animation.ants.anteater": two(["idle", {"walk": "q.modified_move_speed"}], "swipe", "q.is_roaring")}}


CLIENTS = {
    "antlion": ({"idle": "animation.ants.antlion.idle", "look": "animation.ants.antlion.look",
                 "bite": "animation.ants.antlion.bite", "moves": "controller.animation.ants.antlion"},
                ["look", "moves"]),
    "anteater": ({"idle": "animation.ants.anteater.idle", "look": "animation.ants.anteater.look",
                  "walk": "animation.ants.anteater.walk", "tongue": "animation.ants.anteater.tongue",
                  "swipe": "animation.ants.anteater.swipe", "moves": "controller.animation.ants.anteater"},
                 ["look", "moves", {"tongue": "q.is_delayed_attacking"}]),
}


def write(BP, RP, write_json, write_text):
    write_json(BP / "entities/antlion.json", antlion_behavior())
    write_json(BP / "entities/anteater.json", anteater_behavior())
    (RP / "textures/ants").mkdir(parents=True, exist_ok=True)
    for key, (_, _, bounds) in MODELS.items():
        bones, skin = make(key)
        write_json(RP / f"models/entity/{key}.geo.json", geometry(key, bones, skin.width, skin.height, bounds))
        skin.save(RP / f"textures/ants/{key}.png")
        write_json(RP / f"entity/{key}.entity.json", client(key, *CLIENTS[key]))
    write_json(RP / "animations/ants_bosses.animation.json", animations())
    write_json(RP / "animation_controllers/ants_bosses.animation_controllers.json", animation_controllers())
    write_json(RP / "render_controllers/ants_bosses.render_controllers.json", render_controllers())


# ================================================================ pictures without the game
VIEWS = {"three_quarter": (35, 22), "side": (90, 0), "front": (0, 0), "top": (0, 89), "back_quarter": (145, 22)}


def render(bones, skin, view="three_quarter", size=(520, 380), zoom=9.0, pose=None, ground=0.72):
    """A picture of the model with its real skin on, every skin pixel in its place, as the game shows
    it (x mirrored). pose: {bone name: (rx, ry, rz)} extra turns, to try out a move."""
    yaw, pitch = VIEWS[view]
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    wide, high = size

    def cam(p):
        x0 = -p[0]                              # the game mirrors x
        x = x0 * cy + p[2] * sy
        z = -x0 * sy + p[2] * cy
        y = p[1] * cp + z * sp
        return (wide / 2 + x * zoom, high * ground - y * zoom, -p[1] * sp + z * cp)

    spx = skin.convert("RGBA").load()
    quads = []
    for b, c, pts in model.world_points(bones, pose):
        o = pts[0]
        ex, ey, ez = ([pts[i][k] - o[k] for k in range(3)] for i in (4, 2, 1))   # the cube's three edges

        def at(q):
            return cam([o[k] + q[0] * ex[k] + q[1] * ey[k] + q[2] * ez[k] for k in range(3)])
        for face, fx, fy, nu, nv, corner, du, dv in face_frames(c):
            def grid(i, j):
                return at([corner[k] + i * du[k] + j * dv[k] for k in range(3)])
            a, b_, d_ = grid(0, 0), grid(nu, 0), grid(0, nv)
            v1, v2 = [b_[k] - a[k] for k in range(3)], [d_[k] - a[k] for k in range(3)]
            n = [v1[1] * v2[2] - v1[2] * v2[1], v1[2] * v2[0] - v1[0] * v2[2], v1[0] * v2[1] - v1[1] * v2[0]]
            length = math.sqrt(sum(k * k for k in n)) or 1.0
            n = [k / length for k in n]
            centre = at([0.5, 0.5, 0.5])
            mid = grid(nu / 2, nv / 2)
            if sum(n[k] * (mid[k] - centre[k]) for k in range(3)) < 0:
                n = [-k for k in n]                 # make it point out of the cube
            if n[2] > 0.02:
                continue                            # faces away from the camera
            light = 0.62 + 0.38 * max(0.0, n[0] * 0.35 + n[1] * -0.8 + n[2] * -0.48)   # screen y points down
            for i in range(nu):
                for j in range(nv):
                    col = spx[min(skin.width - 1, fx + i), min(skin.height - 1, fy + j)]
                    if col[3] == 0:
                        col = (255, 0, 255, 255)
                    q = [grid(i, j), grid(i + 1, j), grid(i + 1, j + 1), grid(i, j + 1)]
                    quads.append((sum(p[2] for p in q) / 4, [(p[0], p[1]) for p in q],
                                  tuple(int(col[k] * light) for k in range(3)) + (255,)))
    img = Image.new("RGBA", size, (196, 214, 190, 255))
    d = ImageDraw.Draw(img)
    if view != "top":
        d.line([(0, high * ground), (wide, high * ground)], fill=(120, 140, 110, 255))
    for _, poly, col in sorted(quads, key=lambda t: -t[0]):
        d.polygon(poly, fill=col)
    return img


def preview(out_dir):
    """Writes <key>.png (five views + the skin) and <key>_moves.png for both bosses. -> list of files"""
    from pathlib import Path
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    poses = {
        "antlion": [("jaws shut (the bite)", {"jaw_r": (0, 27, 0), "jaw_l": (0, -27, 0)}, "top", {}),
                    ("jaws shut (the bite)", {"jaw_r": (0, 27, 0), "jaw_l": (0, -27, 0)}, "three_quarter", {})],
        "anteater": [("rearing up for the swipe", {"body": (-34, 0, 0), "neck": (22, 0, 0), "leg_fr": (-80, 0, 14),
                                                   "leg_fl": (-80, 0, -14), "tail": (34, 0, 0)}, "side", {}),
                     ("walking", {"leg_fr": (26, 0, 0), "leg_bl": (26, 0, 0), "leg_fl": (-26, 0, 0), "leg_br": (-26, 0, 0)},
                      "side", {}),
                     ("tongue out", {}, "three_quarter", {"tongue": -7})],
    }
    zoom = {"antlion": 11.0, "anteater": 8.0}
    files = []
    for key in MODELS:
        bones, skin = make(key)
        views = list(VIEWS)
        w, h = 520, 380
        sheet = Image.new("RGBA", (w * 3, h * 2), (255, 255, 255, 255))
        for n, view in enumerate(views):
            sheet.paste(render(bones, skin, view, (w, h), zoom[key], ground=0.5 if view == "top" else 0.72),
                        ((n % 3) * w, (n // 3) * h))
        big = skin.resize((skin.width * 3, skin.height * 3), Image.NEAREST)
        sheet.paste(big, (2 * w + (w - big.width) // 2, h + 20))
        sheet.save(out_dir / f"{key}.png")
        files.append(out_dir / f"{key}.png")
        moves = Image.new("RGBA", (w * len(poses[key]), h), (255, 255, 255, 255))
        for n, (_, pose, view, slide) in enumerate(poses[key]):
            posed, _ = make(key)
            for b in posed:                              # slide = move a bone's boxes along z (the tongue)
                for c in b["cubes"]:
                    c["origin"][2] += slide.get(b["name"], 0)
            moves.paste(render(posed, skin, view, (w, h), zoom[key], pose, ground=0.5 if view == "top" else 0.72), (n * w, 0))
        moves.save(out_dir / f"{key}_moves.png")
        files.append(out_dir / f"{key}_moves.png")
    return files
