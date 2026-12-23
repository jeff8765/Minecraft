"""The Aquarium's look: the visitors (ocean:visitor), the creatures you see in the tanks (ocean:tank_fish) and the
Aquarium Desk block. What they DO is in scripts/aquarium.js; this module only draws them and writes their game files.

    build(pack)       writes everything (called by tools/make_ocean.py through aquarium_gen)
    preview(folder)   draws pictures of the visitors' poses, every tank creature, the desk and the aquarium's plan

Visitors are the restaurant's customers (tools/ocean/restaurant_models.py: the same people, bones and skins, kids
drawn at KID_SIZE) under their own id, so the restaurant's script (which takes away any customer it does not know)
leaves them alone. Their poses: the customer's stand / walk / happy, and the aquarium's own look / point / climb /
slide (key-framed here from Python, so the pictures and the game use the same numbers).

A tank creature wears the same model, skin and swimming animation as that creature in the sea (dive_gen.py; the
game's own fish: the game's models and skins), picked by ocean:kind, shrunk to fit the tank (ocean:size). It swims
about its tank by animation alone (no script work each tick): the script puts it in the middle of the tank's bottom,
turned along the tank, and tells it how far it may go (ocean:span along, ocean:deep across, ocean:high up), how fast
(ocean:speed) and how (ocean:style). Model space: 16 pixels = 1 block; a model's head is toward -z.
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

from . import blocks
from . import restaurant_models as rm
from . import workers_gen as wg
from .catches import CATCHES
from .common import hexc, shade

ENTITY_FORMAT = "1.21.40"
VISITOR_ID = "ocean:visitor"
TANK_FISH_ID = "ocean:tank_fish"
DESK_ID = "ocean:aquarium_desk"

# ---------------------------------------------------------------- the visitors
POSES = {"stand": 0, "walk": 1, "look": 2, "point": 3, "climb": 4, "slide": 5, "happy": 6}
LOOKS = rm.LOOKS
KIDS = [i for i, lk in enumerate(LOOKS) if lk.get("kid")]
GROWN_UPS = [i for i, lk in enumerate(LOOKS) if not lk.get("kid")]
SLIDE_SLOPE = math.degrees(math.atan(0.5))     # the slide drops half a block for every block (shack.py AQUARIUM)


def visitor_anims():
    """The customer's grow / propeller / stand / walk / happy, and the aquarium's own poses."""
    base = rm.customer_anims()
    out = {k: base[k] for k in ("grow", "propeller", "stand", "walk", "happy")}
    sz = "v.size"
    lift = (0, rm.THIGH_LIFT, 0)

    def look_head(t):
        # following a fish along the glass: slowly from side to side, a little nod now and then
        return (-6 + 3 * math.sin(2 * math.pi * t / 3.0), 30 * math.sin(2 * math.pi * t / 6.0), 0)

    out["look"] = {"length": 6.0, "step": 0.1, "bones": {
        "head": {"rotation": look_head},
        "body": {"rotation": lambda t: (2 + 1.2 * math.sin(2 * math.pi * t / 3.0), 0, 0)},
        # hands behind the back
        "arm_r": {"rotation": (24, 0, -10)}, "arm_l": {"rotation": (24, 0, 10)}}}

    def point_arm(t):
        return (-100 + 6 * math.sin(2 * math.pi * t / 1.2), 12, 0)

    out["point"] = {"length": 2.4, "step": 0.05, "bones": {
        "arm_r": {"rotation": point_arm},
        "arm_l": {"rotation": lambda t: (-20 + 10 * math.sin(2 * math.pi * t / 1.2), 0, -6)},
        "head": {"rotation": lambda t: (-10, 8 * math.sin(2 * math.pi * t / 2.4), 0)},
        "body": {"rotation": (4, 0, 0)},
        # a little hop of excitement
        "size": {"position": lambda t: (0, 0.8 * abs(math.sin(2 * math.pi * t / 1.2)), 0)}}}

    climb_len = 0.8

    def climb_arm(sign):
        return lambda t: (-150 + sign * 25 * math.sin(2 * math.pi * t / climb_len), 0, sign * 6)

    def climb_leg(sign):
        return lambda t: (-40 * (0.5 + 0.5 * math.sin(2 * math.pi * t / climb_len + (0 if sign > 0 else math.pi))), 0, 0)

    def climb_shin(sign):
        return lambda t: (55 * (0.5 + 0.5 * math.sin(2 * math.pi * t / climb_len + (0 if sign > 0 else math.pi))), 0, 0)

    out["climb"] = {"length": climb_len, "step": 0.05, "bones": {
        "arm_r": {"rotation": climb_arm(1)}, "arm_l": {"rotation": climb_arm(-1)},
        "leg_r": {"rotation": climb_leg(1)}, "leg_l": {"rotation": climb_leg(-1)},
        "shin_r": {"rotation": climb_shin(1)}, "shin_l": {"rotation": climb_shin(-1)},
        "head": {"rotation": (-20, 0, 0)}}}

    def slide_arm(sign):
        return lambda t: (-165 + 10 * math.sin(2 * math.pi * t / 0.5), 0, -sign * 22)

    # sitting on the slide, legs out in front, leaning back, arms up: "wheee!"; the whole person tilted along the slope
    out["slide"] = {"length": 1.0, "step": 0.05, "bones": {
        "seat": {"position": [0, f"{rm.SIT_DROP} * {sz}", 0], "rotation": (SLIDE_SLOPE, 0, 0)},
        "leg_r": {"rotation": (-90, 8, 0), "position": lift}, "leg_l": {"rotation": (-90, -8, 0), "position": lift},
        "skirt": {"rotation": (-80, 0, 0), "position": (0, rm.THIGH_LIFT + 0.5, 0)},
        "body": {"rotation": (-14, 0, 0)},
        "arm_r": {"rotation": slide_arm(1)}, "arm_l": {"rotation": slide_arm(-1)},
        "head": {"rotation": (-16, 0, 0)}}}
    return out


NO_FOOD = ("booster", "dish", "dish_sandwich", "dish_fish", "dish_soup", "bite_sandwich", "bite_fish", "bite_soup")


def visitor_render_controller():
    show = [{"*": True}]
    for w in rm.WEAR:
        cond = rm._looks_with(lambda lk, w=w: w in lk["wear"])
        if w == "propeller":
            cond = rm._looks_with(lambda lk: "propeller" in lk["wear"] and "cap" in lk["wear"])
        show.append({w: cond})
    # the customer's cushion, plate, meals and bites are not for the aquarium (hiding the plate does not hide the meals
    # on it: tools/check_hidden_parts.py)
    show += [{name: False} for name in NO_FOOD]
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.ocean.visitor": {
        "arrays": {"textures": {"Array.skins": [f"Texture.look{i}" for i in range(len(LOOKS))]}},
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": [f"Array.skins[math.clamp(q.property('ocean:look'), 0, {len(LOOKS) - 1})]"],
        "part_visibility": show}}}


def visitor_controller():
    p = "q.property('ocean:pose')"
    states = {name: {"animations": [name], "blend_transition": 0.2,
                     "transitions": [{other: f"{p} == {POSES[other]}"} for other in POSES if other != name]}
              for name in POSES}
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.ocean.visitor": {
        "initial_state": "stand", "states": states}}}


def visitor_client():
    a = "animation.ocean.visitor."
    kids = " || ".join(f"q.property('ocean:look') == {i}" for i in KIDS) or "false"
    anims = {name: a + name for name in visitor_anims()}
    anims["moves"] = "controller.animation.ocean.visitor"
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": VISITOR_ID,
        "materials": {"default": "entity_alphatest"},
        "textures": {f"look{i}": f"textures/ocean/entity/visitor_{i}" for i in range(len(LOOKS))},
        "geometry": {"default": "geometry.ocean.visitor"},
        "render_controllers": ["controller.render.ocean.visitor"],
        "animations": anims,
        "scripts": {"pre_animation": [f"v.size = ({kids}) ? {rm.KID_SIZE} : 1.0;"],
                    "animate": ["grow", "propeller", "moves"]}}}}


def visitor_behavior():
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": VISITOR_ID, "is_spawnable": False, "is_summonable": True, "properties": {
            "ocean:look": {"type": "int", "range": [0, len(LOOKS) - 1], "default": 0, "client_sync": True},
            "ocean:pose": {"type": "int", "range": [0, max(POSES.values())], "default": 0, "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": ["ocean_visitor", "mob"]},
            "minecraft:collision_box": {"width": 0.6, "height": 1.8},
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:nameable": {"always_show": True, "allow_name_tag_renaming": False},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
            # tapping a visitor: they tell you what they think of the aquarium (scripts/aquarium.js)
            "minecraft:interact": {"interactions": [{
                "on_interact": {"filters": {"test": "is_family", "subject": "other", "value": "player"},
                                "event": "ocean:visitor_tapped", "target": "self"},
                "interact_text": "action.ocean.visitor", "swing": True}]},
            "minecraft:conditional_bandwidth_optimization": {},
        },
        "events": {"ocean:visitor_tapped": {}}}}


# ---------------------------------------------------------------- the creatures in the tanks
# (2026-12-11, the family: "make the fish in the aquarium look the same as the fish in the ocean")
# A tank creature wears the SAME model, skin and swimming animation as the creature in the sea (dive_gen.py), or,
# for the game's own fish, the game's model and skin (vanilla_fish_geo.json: copied from the game's resource pack;
# the skins are the game's own files, used by path). One mob, ocean:tank_fish, for every catch: ocean:kind picks the
# model, skin and animations. Each model is copied as geometry.ocean.tank.<key> inside four bones of our own:
#     tk_root > tk_move (where it is in the tank) > tk_size (how big) > tk_turn (which way it faces) > tk_mid
#     (moves the model so the middle of its bottom is at tk_turn's pivot: it turns round on the spot)
# The four game fish have no catch picture of our own: VANILLA_ART only says how they move (aquarium_gen.style_of).
VANILLA_ART = {"cod": ("fish", {}), "salmon": ("fish", {}), "tropical_fish": ("fish", {}), "pufferfish": ("fish", {})}
STYLES = {"swim": 0, "crawl": 1, "side": 2, "float": 3}    # ocean:style (how it moves: aquarium_gen.STYLE)
TURN = -90      # tk_turn's y rotation that makes a model (head toward -z) face +x (memory: +y turns +x toward -z)
VANILLA_GEO = json.loads((Path(__file__).with_name("vanilla_fish_geo.json")).read_text())
VANILLA_SKIN = {"cod": "textures/entity/fish/cod", "salmon": "textures/entity/fish/salmon",
                "tropical_fish": "textures/entity/fish/tropical_a", "pufferfish": "textures/entity/fish/pufferfish",
                "squid": "textures/entity/squid"}
# the game's swimming animations (they read v.animationamountblend, which our pre_animation sets from the clock)
VANILLA_ANIMS = {"cod": "animation.cod.swim", "salmon": "animation.salmon.swim",
                 "tropical_fish": "animation.tropicalfish.swim", "pufferfish": "animation.pufferfish.swim"}
TROPICAL_PATTERN = "textures/entity/fish/tropical_a_pattern_1"
TROPICAL_COLOURS = (1, 0)     # minecraft:color (body: orange) and minecraft:color2 (stripes: white), dye numbers
WRAP = ["tk_root", "tk_move", "tk_size", "tk_turn", "tk_mid"]


def _vanilla_bones(key):
    """The game's model as 1.12 bones (its file is the old 1.8 format)."""
    g = VANILLA_GEO[key]
    bones = []
    for b in g["bones"]:
        out = {k: v for k, v in b.items() if k in ("name", "parent", "pivot", "rotation", "mirror")}
        out.setdefault("pivot", [0, 0, 0])
        out["cubes"] = [{k: v for k, v in c.items() if k in ("origin", "size", "uv", "inflate", "mirror")} for c in b.get("cubes", [])]
        bones.append(out)
    return bones, g["texture_width"], g["texture_height"]


def tank_model(row):
    """-> {bones, width, height, skin, glow, anims (animation ids), box: (x0, x1, y0, y1, z0, z1) in pixels}."""
    from . import dive_gen
    key = row["key"]
    if key in dive_gen.SWIMMERS:
        geo, _image, model = dive_gen.model_of(key)
        g = geo["minecraft:geometry"][0]
        bones, w, h = g["bones"], g["description"]["texture_width"], g["description"]["texture_height"]
        skin, glow = f"textures/ocean/entity/{key}", bool(dive_gen.SWIMMERS[key].get("glow"))
        anims = [f"animation.ocean.{key}.{name}" for name in model["anims"]]
    else:
        bones, w, h = _vanilla_bones(key)
        skin, glow = VANILLA_SKIN[key], False
        anims = [VANILLA_ANIMS[key]] if key in VANILLA_ANIMS else []
    lo, hi = [1e9] * 3, [-1e9] * 3
    for b in bones:
        for c in b["cubes"]:
            for i in range(3):
                lo[i] = min(lo[i], c["origin"][i])
                hi[i] = max(hi[i], c["origin"][i] + c["size"][i])
    if lo[0] > hi[0]:
        lo, hi = [-4, 0, -4], [4, 4, 4]
    return {"bones": bones, "width": w, "height": h, "skin": skin, "glow": glow, "anims": anims,
            "box": (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])}


def tank_geometry(row, m):
    out = [{"name": "tk_root", "pivot": [0, 0, 0]}]
    for parent, name in zip(WRAP, WRAP[1:]):
        out.append({"name": name, "parent": parent, "pivot": [0, 0, 0]})
    names = {b["name"] for b in m["bones"]}
    for b in m["bones"]:
        b = dict(b)
        if not b.get("parent") or b["parent"] not in names:
            b["parent"] = "tk_mid"
        out.append(b)
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ocean.tank.{row['key']}", "texture_width": m["width"],
                        "texture_height": m["height"], "visible_bounds_width": 12, "visible_bounds_height": 5,
                        "visible_bounds_offset": [0, 1.5, 0]},
        "bones": out}]}


def _p(name):
    return f"q.property('ocean:{name}')"


def _kind(i):
    return f"{_p('kind')} == {i}"


def tank_fish_anims(models):
    """Molang only (no key frames): v.a is the creature's own clock (pre_animation), in degrees. models: tank_model()
    of every catch, in CATCHES order (one "fit" animation each: the model's middle-bottom to the pivot)."""
    span, deep, high = (f"{_p(n)} * 16" for n in ("span", "deep", "high"))
    turn = f"{TURN} * v.turn"
    anims = {
        "grow": {"loop": True, "bones": {"tk_size": {"scale": [_p("size")] * 3}}},
        # a fish: to and fro along the tank, up and down, turning round at the ends, wiggling a little
        "swim": {"loop": True, "bones": {
            "tk_move": {"position": [f"{span} * math.sin(v.a)",
                                     f"{high} * (0.5 + 0.5 * math.sin(v.a * 0.43 + 40)) + math.sin(v.a * 3) * 0.6",
                                     f"{deep} * math.sin(v.a * 0.61 + 90)"]},
            "tk_turn": {"rotation": ["math.sin(v.a * 2) * 4", f"{turn} + math.sin(v.a * 12) * 6", 0]}}},
        # walks along the bottom (lobsters, sea pigs...), turning round at the ends
        "crawl": {"loop": True, "bones": {
            "tk_move": {"position": [f"{span} * math.sin(v.a)", "math.abs(math.sin(v.a * 8)) * 0.4",
                                     f"{deep} * math.sin(v.a * 0.5 + 90)"]},
            "tk_turn": {"rotation": [0, turn, 0]}}},
        # sideways along the bottom, facing the glass (crabs), or hardly moving at all (clams, starfish)
        "side": {"loop": True, "bones": {
            "tk_move": {"position": [f"{span} * math.sin(v.a)", 0, f"{deep} * math.sin(v.a * 0.5 + 90)"]},
            "tk_turn": {"rotation": [0, 0, "math.sin(v.a * 6) * 3"]}}},
        # drifts up and down, gently pulsing (jellyfish)
        "float": {"loop": True, "bones": {
            "tk_move": {"position": [f"{span} * math.sin(v.a * 0.5)", f"{high} * (0.5 + 0.5 * math.sin(v.a))",
                                     f"{deep} * math.sin(v.a * 0.3 + 90)"]},
            "tk_turn": {"scale": ["1 + 0.06 * math.sin(v.a * 4)", "1 - 0.08 * math.sin(v.a * 4)", 1]}}},
        # the game's squid: its tentacles open and close (its own animation needs things only a real squid has)
        "squid": {"loop": True, "bones": {
            f"tentacle{i + 1}": {"rotation": ["v.squid_open - this", f"{yaw} - this", 0]}
            for i, yaw in enumerate((90, 45, 0, -45, -90, -135, -180, -225))}},
    }
    for i, m in enumerate(models):
        x0, x1, y0, y1, z0, z1 = m["box"]
        anims[f"fit{i}"] = {"loop": True, "bones": {"tk_mid": {"position": [round(-(x0 + x1) / 2, 3), round(-y0, 3), round(-(z0 + z1) / 2, 3)]}}}
    return anims


def tank_fish_render_controllers():
    n = len(CATCHES)
    k = f"math.clamp({_p('kind')}, 0, {n - 1})"
    return {"format_version": "1.8.0", "render_controllers": {
        "controller.render.ocean.tank_fish": {
            "arrays": {"geometries": {"Array.geos": [f"Geometry.k{i}" for i in range(n)]},
                       "textures": {"Array.skins": [f"Texture.k{i}" for i in range(n)]},
                       "materials": {"Array.mats": [f"Material.m{i}" for i in range(n)]}},
            "geometry": f"Array.geos[{k}]",
            "materials": [{"*": f"Array.mats[{k}]"}],
            "textures": [f"Array.skins[{k}]"]},
        # the game's tropical fish: a white body and a white pattern, coloured by the game from minecraft:color and
        # minecraft:color2 (the tropicalfish material does that)
        "controller.render.ocean.tank_tropical": {
            "geometry": f"Geometry.k{INDEX['tropical_fish']}",
            "materials": [{"*": "Material.tropical"}],
            "textures": [f"Texture.k{INDEX['tropical_fish']}", "Texture.tropical_pattern"]},
    }}


INDEX = {r["key"]: i for i, r in enumerate(CATCHES)}


def tank_fish_client(models):
    anims = {name: f"animation.ocean.tank_fish.{name}" for name in tank_fish_anims(models)}
    animate = ["grow"] + [{name: f"{_p('style')} == {n}"} for name, n in STYLES.items()]
    animate += [{f"fit{i}": _kind(i)} for i in range(len(models))]
    for i, m in enumerate(models):
        for j, aid in enumerate(m["anims"]):
            anims[f"own{i}_{j}"] = aid
            animate.append({f"own{i}_{j}": _kind(i)})
    animate.append({"squid": _kind(INDEX["squid"])})
    trop = INDEX["tropical_fish"]
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": TANK_FISH_ID,
        "materials": {**{f"m{i}": "entity_emissive" if m["glow"] else "entity_alphatest" for i, m in enumerate(models)},
                      "tropical": "tropicalfish"},
        "textures": {**{f"k{i}": m["skin"] for i, m in enumerate(models)}, "tropical_pattern": TROPICAL_PATTERN},
        "geometry": {f"k{i}": f"geometry.ocean.tank.{row['key']}" for i, row in enumerate(CATCHES)},
        "render_controllers": [{"controller.render.ocean.tank_fish": f"{_p('kind')} != {trop}"},
                               {"controller.render.ocean.tank_tropical": f"{_p('kind')} == {trop}"}],
        "animations": anims,
        "scripts": {
            "pre_animation": [f"v.a = (q.life_time * {_p('speed')} + {_p('seed')}) * 57.3;",
                              "v.turn = math.clamp(math.cos(v.a) * 5, -1, 1);",
                              "v.animationamountblend = q.life_time * 25;",
                              "v.squid_open = 25 + math.sin(q.life_time * 160) * 20;"],
            "animate": animate}}}}


TANK_FISH_PROPS = {
    "ocean:kind": {"type": "int", "range": [0, len(CATCHES) - 1], "default": 0},
    "ocean:style": {"type": "int", "range": [0, max(STYLES.values())], "default": 0},
    "ocean:size": {"type": "float", "range": [0.01, 4.0], "default": 0.5},
    "ocean:span": {"type": "float", "range": [0.0, 6.0], "default": 0.0},
    "ocean:deep": {"type": "float", "range": [0.0, 2.0], "default": 0.0},
    "ocean:high": {"type": "float", "range": [0.0, 3.0], "default": 0.0},
    "ocean:speed": {"type": "float", "range": [0.0, 3.0], "default": 0.3},
    "ocean:seed": {"type": "float", "range": [0.0, 100.0], "default": 0.0},
}


def tank_fish_behavior():
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": TANK_FISH_ID, "is_spawnable": False, "is_summonable": True,
                        "properties": {k: {**v, "client_sync": True} for k, v in TANK_FISH_PROPS.items()}},
        "components": {
            "minecraft:type_family": {"family": ["ocean_tank_fish"]},
            "minecraft:collision_box": {"width": 0.2, "height": 0.2},
            "minecraft:health": {"value": 10, "max": 10},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True, "breathes_air": True},
            "minecraft:persistent": {},
            "minecraft:conditional_bandwidth_optimization": {},
            # (only the game's tropical fish shows these: its body and stripe colours)
            "minecraft:color": {"value": TROPICAL_COLOURS[0]},
            "minecraft:color2": {"value": TROPICAL_COLOURS[1]},
        }}}


_MODELS = None


def tank_models():
    global _MODELS
    if _MODELS is None:
        _MODELS = [tank_model(row) for row in CATCHES]
    return _MODELS


def build_tank_fish(pack):
    models = tank_models()
    for row, m in zip(CATCHES, models):
        pack.json(pack.rp / f"models/entity/tank/{row['key']}.geo.json", tank_geometry(row, m))
    pack.json(pack.bp / "entities/tank_fish.json", tank_fish_behavior())
    pack.json(pack.rp / "entity/tank_fish.entity.json", tank_fish_client(models))
    pack.json(pack.rp / "render_controllers/tank_fish.render_controllers.json", tank_fish_render_controllers())
    pack.json(pack.rp / "animations/tank_fish.animation.json",
              {"format_version": "1.8.0", "animations": {f"animation.ocean.tank_fish.{k}": v for k, v in tank_fish_anims(models).items()}})
    pack.lang(f"entity.{TANK_FISH_ID}.name", "Aquarium Creature")


# ---------------------------------------------------------------- the Aquarium Desk (a block)
WOOD = hexc("c99a62")
AQUA = hexc("3fb6c8")
WHITE = hexc("f4f4ee")
WATER = hexc("4a8fe0")


def _flat(c):
    return lambda face, x, y, w, h: c


def _counter(face, x, y, w, h):
    if face in ("top", "bottom"):
        return shade(AQUA, -20)
    if y in (0, h - 1) or x in (0, w - 1):
        return WHITE
    # waves along the front
    if face == "front" and (y == h // 2 + int(round(math.sin(x * 0.9) * 1.2))):
        return WHITE
    return AQUA


def _bowl(face, x, y, w, h):
    if face == "top":
        return shade(WATER, -25) if 0 < x < w - 1 and 0 < y < h - 1 else WHITE
    if face == "bottom":
        return shade(WATER, -40)
    if y == 0:
        return WHITE                                          # the rim
    k = shade(WATER, -8 * (y // 2)) if y > 1 else hexc("bfe4ff")
    if face in ("front", "back") and 2 <= y <= 3 and 1 <= x <= 4:   # a little orange fish
        return hexc("f08a2a") if (x, y) != (1, 2) else hexc("1e1e1e")
    if face in ("front", "back") and y == 3 and x == 5:
        return hexc("f8c070")
    if x in (0, w - 1):
        return shade(k, 30)                                   # the glass catches the light at the edges
    return k


def _ticket(face, x, y, w, h):
    if face in ("top", "bottom"):
        return WHITE if (x + y) % 2 else hexc("e04848")
    return hexc("e04848") if y == 1 else WHITE


def desk_boxes():
    return [
        {"origin": (-7, 0, -6), "size": (14, 11, 12), "paint": _counter},
        {"origin": (-8, 11, -7), "size": (16, 2, 14), "paint": blocks.wood(WOOD)},
        {"origin": (-6, 13, -4), "size": (7, 6, 7), "paint": _bowl},
        {"origin": (2, 13, -3), "size": (4, 3, 3), "paint": _ticket},
    ]


def build_desk(pack):
    blocks.add(pack, DESK_ID, "Aquarium Desk", desk_boxes(), turn=True, light=4)


# ---------------------------------------------------------------- writing it all
def build(pack):
    build_desk(pack)
    # the visitors
    bones, height, skins = rm.customer_model()
    pack.json(pack.bp / "entities/visitor.json", visitor_behavior())
    pack.json(pack.rp / "models/entity/visitor.geo.json", rm._geometry("geometry.ocean.visitor", bones, wg.SKIN_W, height))
    rm._save_skins(pack, "visitor", dict(enumerate(skins)))
    pack.json(pack.rp / "entity/visitor.entity.json", visitor_client())
    pack.json(pack.rp / "render_controllers/visitor.render_controllers.json", visitor_render_controller())
    pack.json(pack.rp / "animations/visitor.animation.json", rm._anim_file("animation.ocean.visitor.", visitor_anims()))
    pack.json(pack.rp / "animation_controllers/visitor.animation_controllers.json", visitor_controller())
    pack.lang(f"entity.{VISITOR_ID}.name", "Visitor")
    pack.lang("action.ocean.visitor", "Talk")
    # the creatures in the tanks
    build_tank_fish(pack)


# ================================================================ pictures without the game (for checking)
SLOPE_BOX = [{"origin": (-8, -16, -8), "size": (16, 16, 16), "uv": [0, 0]}]


def visitor_pose(look, pose, t):
    specs = visitor_anims()
    size = rm.KID_SIZE if look.get("kid") else 1.0
    vals = {"v.size": size, f"{rm.SIT_DROP} * v.size": rm.SIT_DROP * size, "q.life_time * 540": t * 540}
    return rm._pose_at([specs["grow"], specs["propeller"], specs[pose]], t, vals)


def _visitor_hide(look):
    hide = {w for w in rm.WEAR if w not in look["wear"]}
    if "cap" not in look["wear"]:
        hide.add("propeller")
    return hide | set(NO_FOOD)


def preview_visitors(folder):
    bones, _, skins = rm.customer_model()
    pics = []
    stone = Image.new("RGBA", (256, 256), (150, 150, 156, 255))
    copper = Image.new("RGBA", (256, 256), (214, 120, 80, 255))
    wood = Image.new("RGBA", (256, 256), (156, 116, 64, 255))
    for i in (0, 3, 8, 10):
        lk, skin = LOOKS[i], skins[i]
        for pose, t, yaw in (("look", 1.0, -30), ("look", 1.0, 150), ("point", 0.3, -40), ("climb", 0.2, 150),
                             ("slide", 0.2, -70), ("slide", 0.2, -90), ("happy", 0.4, -30), ("walk", 0.2, -30)):
            sc = rm.Scene(yaw=yaw, pitch=12, zoom=6.0, size=(220, 280), centre=(0.5, 0.82))
            if pose == "slide":
                # the slope under them: a box tilted along the slide (its top through the visitor's own position)
                slope = [{"origin": (-8, -4, -20), "size": (16, 4, 40), "uv": [0, 0]}]
                sc.cube(slope[0], copper, lambda p: [sum(wg._rot(SLIDE_SLOPE, 0, 0)[r][k] * p[k] for k in range(3)) for r in range(3)])
            elif pose == "climb":
                sc.boxes([{"origin": (-6, 0, -6), "size": (12, 36, 1), "uv": [0, 0]}], wood)
            else:
                sc.boxes([{"origin": (-12, -2, -12), "size": (24, 2, 24), "uv": [0, 0]}], stone)
            sc.model(bones, skin, visitor_pose(lk, pose, t), _visitor_hide(lk))
            pics.append(rm._label(sc.draw(), f"{lk['key']} {pose}"))
    out = folder / "aquarium_visitors.png"
    rm._sheet(pics, 8).save(out)
    return out


def preview_tank_fish(folder):
    """Every tank creature from the side, to scale in a 3-block-high tank (the game's fish in grey: their skins are
    the game's own, not on this machine)."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from ants import bosses_gen
    from preview_ocean_dive import solid
    from . import dive_gen
    from .aquarium_gen import fish_numbers
    cell, cols = 96, 10
    rows = (len(CATCHES) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell, rows * (cell + 14)), (30, 70, 120, 255))
    d = ImageDraw.Draw(sheet)
    nums = fish_numbers()
    names = {v: k for k, v in STYLES.items()}
    for i, (row, m) in enumerate(zip(CATCHES, tank_models())):
        n = nums[row["key"]]
        if row["key"] in dive_gen.SWIMMERS:
            image = solid(dive_gen.model_of(row["key"])[1])
        else:
            image = Image.new("RGBA", (m["width"], m["height"]), (170, 170, 170, 255))
        bones = []
        for b in m["bones"]:
            bone = {"name": b["name"], "parent": b.get("parent"), "pivot": b.get("pivot", [0, 0, 0]),
                    "rotation": b.get("rotation", [0, 0, 0]), "cubes": []}
            bones.append(bone)
            for j, c in enumerate(b["cubes"]):
                cube = dict(c, size=[max(v, 0.01) for v in c["size"]])
                if "rotation" in c:
                    bones.append({"name": f"{b['name']}#{j}", "parent": b["name"], "pivot": c["pivot"],
                                  "rotation": c["rotation"], "cubes": [cube]})
                else:
                    bone["cubes"].append(cube)
        zoom = n["size"] * cell / 3 / 16          # model pixels -> picture pixels (3 blocks = the cell)
        y0 = m["box"][2]
        pic = bosses_gen.render(bones, image, view="side", size=(cell, cell), zoom=zoom, ground=(cell + y0 * zoom) / cell)
        x, y = (i % cols) * cell, (i // cols) * (cell + 14)
        sheet.alpha_composite(pic, (x, y))
        d.line([(x, y + cell), (x + cell - 2, y + cell)], fill=(230, 210, 150, 255))
        d.text((x + 2, y + cell + 1), f"{row['key'][:12]} {names[n['style']][0]}", fill=(255, 255, 255, 255))
    out = folder / "aquarium_tank_fish.png"
    sheet.save(out)
    return out


def preview_desk(folder):
    boxes = desk_boxes()
    img, w, h = blocks.texture(boxes)
    pics = []
    for yaw in (-35, 150):
        sc = rm.Scene(yaw=yaw, pitch=25, zoom=11, size=(300, 300), centre=(0.5, 0.75))
        sc.boxes(boxes, img)
        pics.append(rm._label(sc.draw(), "Aquarium Desk" + (" (back)" if yaw > 90 else "")))
    out = folder / "aquarium_desk.png"
    rm._sheet(pics, 2).save(out)
    return out


PLAN_COLOURS = {"air": None, "prismarine_bricks": (99, 171, 158), "dark_prismarine": (51, 91, 75), "glass": (200, 232, 242),
                "water": (63, 118, 228), "sandstone": (216, 203, 155), "sea_lantern": (186, 236, 226), "coral": (230, 110, 160),
                "concrete": (220, 180, 40), "cut_copper": (214, 120, 80), "carpet": (240, 90, 120), "ladder": (156, 116, 64),
                "sign": (160, 124, 76), "ocean:": (60, 160, 200), "light_blue_stained_glass": (120, 190, 230)}


def preview_plan(folder):
    """The aquarium from above, layer by layer (y 0 .. 4): one picture, each square coloured by its block."""
    from . import shack
    vox = {}
    for block, x0, y0, z0, x1, y1, z1 in shack.AQUARIUM:
        bid = block if isinstance(block, str) else block[1]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    vox[(x, y, z)] = bid
    s = 18
    W, H = (shack.AX1 - shack.AX0 + 1), (shack.AZ1 - shack.AZ0 + 1)
    out = Image.new("RGBA", (5 * (W * s + 10), H * s + 20), (255, 255, 255, 255))
    d = ImageDraw.Draw(out)
    for layer in range(5):
        ox = layer * (W * s + 10)
        d.text((ox + 2, H * s + 4), f"y {layer}", fill=(0, 0, 0, 255))
        for (x, y, z), bid in vox.items():
            if y != layer:
                continue
            c = next((v for k, v in PLAN_COLOURS.items() if k in bid), (255, 0, 255))
            if c is None:
                continue
            # x across (the far wall -22 on the left), z down (the land side at the top)
            px, pz = ox + (x - shack.AX0) * s, (z - shack.AZ0) * s
            d.rectangle([px, pz, px + s - 2, pz + s - 2], fill=c)
        for t in shack.AQ_TANKS:
            for x, z, look in t["spots"]:
                px, pz = ox + (x - shack.AX0) * s, (z - shack.AZ0) * s
                d.ellipse([px + 5, pz + 5, px + s - 7, pz + s - 7], fill=(0, 0, 0, 255))
    path = folder / "aquarium_plan.png"
    out.save(path)
    return path


FLOOR_COLOURS = {"black_concrete": (30, 30, 40), "froglight": (220, 160, 230), "stairs": (120, 60, 160), "smooth_quartz": (236, 230, 220),
                 "light_blue_concrete": (100, 180, 220), "stained_glass": (240, 200, 90), "water": (63, 118, 228), "lantern": (250, 220, 120)}


def preview_floors(folder):
    """The aquarium with all its floors (everything bought): every storey from above (its floor, then the two layers
    you walk in: black dots are where visitors look from, white ones the Deep Sea Room's windows, red the stairs'
    squares), and two cuts from the side: across the whole building at z 18, and through the stairwell (x -8 and -9)."""
    from . import shack, aquarium_floors as F
    names = ["base", "aquarium", *F.BUILD_ORDER, "aq_decor", "aq_gift", "aq_sign"]
    vox = {}
    for name in names:
        for block, x0, y0, z0, x1, y1, z1 in shack.PARTS[name]:
            bid = block if isinstance(block, str) else block[1]
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        vox[(x, y, z)] = bid
    colours = {**FLOOR_COLOURS, **PLAN_COLOURS}

    def colour(bid):
        if bid.endswith("air"):
            return None
        return next((v for k, v in colours.items() if k in bid), (255, 0, 255))
    s, X0, X1, Z0, Z1 = 16, shack.AX0 - 3, -6, shack.AZ0 - 1, shack.AZ1 + 1
    W, H = X1 - X0 + 1, Z1 - Z0 + 1
    tiles = []
    for key in F.ORDER:
        h = F.FLOORS[key]["y"]
        for y in (h - 1, h, h + 1):
            img = Image.new("RGBA", (W * s, H * s + 16), (210, 230, 240, 255) if y >= 0 else (40, 80, 150, 255))
            d = ImageDraw.Draw(img)
            for x in range(X0, X1 + 1):
                for z in range(Z0, Z1 + 1):
                    c = colour(vox.get((x, y, z), "minecraft:air"))
                    if c:
                        px, pz = (x - X0) * s, (z - Z0) * s
                        d.rectangle([px, pz, px + s - 2, pz + s - 2], fill=c)
            if y == h:
                dot = lambda x, z, c: d.ellipse([(x - X0) * s + 4, (z - Z0) * s + 4, (x - X0) * s + s - 6, (z - Z0) * s + s - 6], fill=c)
                for t in shack.AQUARIUM_SPOTS["tanks"]:
                    if t["floor"] == key:
                        for x, z, _ in t["spots"]:
                            dot(x, z, (0, 0, 0, 255))
                if key == "basement":
                    for x, z, _ in F.SEA_WINDOWS:
                        dot(x, z, (255, 255, 255, 255))
                for x, z in (F.STAIRS["up_at"], F.STAIRS["down_at"], F.STAIRS["inside"]):
                    dot(x, z, (220, 30, 30, 255))
            d.text((2, H * s + 2), f"{F.FLOORS[key]['name']} y {y}", fill=(0, 0, 0, 255) if y >= 0 else (255, 255, 255, 255))
            tiles.append(img)
    # side cuts: across the building at z 18 (x across, y up), and the stairwell at x -8 and -9 (z across, y up)
    Y0, Y1 = -8, 20

    def cut(cols, at, label):
        img = Image.new("RGBA", (len(cols) * s, (Y1 - Y0 + 1) * s + 16), (210, 230, 240, 255))
        d = ImageDraw.Draw(img)
        d.rectangle([0, (Y1 - 0) * s, len(cols) * s, (Y1 - Y0 + 1) * s], fill=(40, 80, 150, 255))   # the sea, y -1 and down
        for i, col in enumerate(cols):
            for y in range(Y0, Y1 + 1):
                c = colour(vox.get(at(col, y), "minecraft:air"))
                if c:
                    d.rectangle([i * s, (Y1 - y) * s, i * s + s - 2, (Y1 - y) * s + s - 2], fill=c)
        d.text((2, (Y1 - Y0 + 1) * s + 2), label, fill=(0, 0, 0, 255))
        return img
    cuts = [cut(list(range(X0, X1 + 1)), lambda x, y: (x, y, 18), "side cut at z 18 (x across)"),
            cut(list(range(Z0, Z1 + 1)), lambda z, y: (-8, y, z), "stairwell at x -8 (z across)"),
            cut(list(range(Z0, Z1 + 1)), lambda z, y: (-9, y, z), "stairwell at x -9 (z across)")]
    tw, th = tiles[0].size
    cw = sum(c.size[0] for c in cuts) + 20
    sheet = Image.new("RGBA", (max(3 * (tw + 6), cw), 4 * (th + 6) + cuts[0].size[1] + 10), (255, 255, 255, 255))
    for i, t in enumerate(tiles):
        sheet.alpha_composite(t, ((i % 3) * (tw + 6), (i // 3) * (th + 6)))
    x = 0
    for c in cuts:
        sheet.alpha_composite(c, (x, 4 * (th + 6) + 4))
        x += c.size[0] + 10
    path = folder / "aquarium_floors.png"
    sheet.save(path)
    return path


def preview(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    return [preview_visitors(folder), preview_tank_fish(folder), preview_desk(folder), preview_plan(folder), preview_floors(folder)]
