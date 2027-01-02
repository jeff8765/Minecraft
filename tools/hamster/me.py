"""The player as a hamster. Three things:
    minecraft:player   the game's own player files (tools/vanilla_ref: pulled out of the installed game with tools/brarchive.py) with a hamster's looks
                       added: property hamster:me = 0 a human, 1.. = HAMSTERS[me - 1];  hamster:hide = not seen (its double is)
    hamster:me         its double: looks and moves like every other hamster, and the player sits on it, unseen, while it rides, bounces, bathes...
    hamster:spot       the little paw sign over a place where players can play
The player's box stays as big as a human's (ladders, doors and hatches are made for that); only the looks are a hamster's."""
import json
from pathlib import Path

from PIL import Image

from ocean import restaurant_models as rm
from ocean import workers_gen as wg
from park.common import hexc, shade

from . import mobs
from .rules import HAMSTERS, ODD_ITEMS, POSES

REF = Path(__file__).resolve().parent.parent / "vanilla_ref"
ME, HIDE = "q.property('hamster:me')", "q.property('hamster:hide')"
IS = f"{ME} > 0"
BIG = 1.2                                     # (a bit bigger than the others)
NOT_ON_ME = {"kart", "board", "cape", "phone", "snack", "foam", "helmet", "armor", "mask", *ODD_ITEMS}      # (what only the double shows)
SEAT_Y = -.7                                  # the player's eyes are then where the double's are


def own(name):
    """Our names for the bones: the game's own player moves turn "head", "body" and so on."""
    return f"hm_{name}"


def bones():
    all_ = mobs.hamster_bones()
    wg.layout(all_)                             # (the same skins as the other hamsters: so the same places on them)
    out = [{**b, "name": own(b["name"]), "parent": b["parent"] and own(b["parent"])} for b in all_ if b["name"] not in NOT_ON_ME]
    out.append(dict(name="rightItem", parent=own("head"), pivot=(0, 3.4, -12.5), rotation=(0, 0, 0), cubes=[]))      # what it holds: in front of its mouth
    return out


def renamed(anims):
    return {k: {**a, "bones": {own(b): v for b, v in a["bones"].items() if b not in NOT_ON_ME}} for k, a in anims.items()}


MOVES = ["stand", "walk", "run", "sit", "swim", "sleep"]


def anims():
    out = rm._anim_file("animation.hamster.me.", renamed({k: v for k, v in mobs.hamster_anims().items() if k in MOVES}))
    out["animations"].update({
        "animation.hamster.me.size": {"loop": True, "bones": {own("root"): {"scale": f"{HIDE} ? 0.0 : {BIG}"}}},
        "animation.hamster.me.look": {"loop": True, "bones": {own("head"): {"rotation": ["math.clamp(q.target_x_rotation, -40, 40) * 0.7", "math.clamp(q.target_y_rotation, -50, 50)", 0]}}},
        "animation.hamster.me.hit": {"loop": True, "bones": {own("body"): {"rotation": ["math.sin(math.clamp(v.attack_time, 0, 1) * 180) * 16", 0, 0], "position": [0, 0, "math.sin(math.clamp(v.attack_time, 0, 1) * 180) * -4"]},
                                                              own("arm_r"): {"rotation": ["math.sin(math.clamp(v.attack_time, 0, 1) * 180) * -80", 0, 0]}}}})
    return out


def controllers():
    """Which move: the first of these that is true."""
    order = [("sleep", "q.is_sleeping"), ("sit", "q.is_riding || (q.is_sneaking && q.modified_move_speed < 0.1)"), ("swim", "q.is_in_water && !q.is_on_ground"),
             ("run", "q.is_sprinting && q.modified_move_speed > 0.1"), ("walk", "q.modified_move_speed > 0.05"), ("stand", "1.0")]
    states = {}
    for name, _ in order:
        go, before = [], []
        for other, test in order:
            if other != name:
                go.append({other: " && ".join([f"({test})", *(f"!({t})" for t in before)])})
            before.append(test)
        states[name] = {"animations": [f"hm_{name}"], "blend_transition": .12, "transitions": go}
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.hamster.me": {"initial_state": "stand", "states": states}}}


def client():
    data = json.loads((REF / "player_1.26.70/player.entity.json").read_text(encoding="utf-8"))
    d = data["minecraft:client_entity"]["description"]
    for i in range(len(HAMSTERS)):
        d["textures"][f"hm_{i}"], d["textures"][f"hm_arm_{i}"] = f"textures/park/entity/pet_{i * 2}", f"textures/park/entity/me_arm_{i}"
    d["geometry"].update(hm="geometry.hamster.me", hm_arm="geometry.hamster.me_arm")
    d["animations"].update({f"hm_{k}": f"animation.hamster.me.{k}" for k in (*MOVES, "size", "look", "hit")}, hm_moves="controller.animation.hamster.me")
    d["scripts"]["animate"] += [{k: IS} for k in ("hm_moves", "hm_size", "hm_look", "hm_hit")]
    rc = []
    for entry in d["render_controllers"]:
        (name, test), = entry.items()
        if name in ("controller.render.player.first_person", "controller.render.player.third_person"):
            test = f"{test} && !({IS})"
        rc.append({name: test})
    rc.append({"controller.render.hamster.me": f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && {IS}"})
    rc.append({"controller.render.hamster.me_arm": f"variable.is_first_person && !query.is_spectator && {IS} && !{HIDE}"})
    d["render_controllers"] = rc
    return data


def renderers():
    n = len(HAMSTERS)
    pick = f"math.clamp({ME} - 1, 0, {n - 1})"
    show = [{own(b): mobs._bool([f"{ME} == {i + 1}" for i, h in enumerate(HAMSTERS) if h["key"] in keys])} for b, keys in mobs.EXTRA.items() if b not in NOT_ON_ME]
    base = {"materials": [{"*": "Material.default"}]}
    return {"format_version": "1.8.0", "render_controllers": {
        "controller.render.hamster.me": {"arrays": {"textures": {"Array.skins": [f"Texture.hm_{i}" for i in range(n)]}}, "geometry": "Geometry.hm", **base, "textures": [f"Array.skins[{pick}]"], "part_visibility": [{"*": True}, *show]},
        "controller.render.hamster.me_arm": {"arrays": {"textures": {"Array.skins": [f"Texture.hm_arm_{i}" for i in range(n)]}}, "geometry": "Geometry.hm_arm", **base, "textures": [f"Array.skins[{pick}]"],
                                             "part_visibility": [{"*": False}, {"rightArm": "query.get_equipped_item_name(0, 1) == ''"}]}}}


def behavior():
    # (the older of the two files: every game since then can read it)
    data = json.loads((REF / "player/player.json").read_text(encoding="utf-8"))
    ent = data["minecraft:entity"]
    ent["description"]["properties"] = {"hamster:me": {"type": "int", "range": [0, len(HAMSTERS)], "default": 0, "client_sync": True}, "hamster:hide": {"type": "bool", "default": False, "client_sync": True}}
    # nothing hurts somebody who is playing (its head may be inside a block for a moment)
    ent["components"]["minecraft:damage_sensor"] = {"triggers": [{"on_damage": {"filters": {"test": "bool_property", "subject": "self", "domain": "hamster:hide", "value": True}}, "deals_damage": "no"}]}
    return data


# ---------------------------------------------------------------- the paw in front of you
def arm_geometry():
    """(the names and places of the game's own arm, so that its first-person moves fit)"""
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.hamster.me_arm", "texture_width": 32, "texture_height": 32, "visible_bounds_width": 2, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": [{"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]}, {"name": "body", "parent": "waist", "pivot": [0, 24, 0]},
                  {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0], "cubes": [{"origin": [-8.5, 14, -2.5], "size": [5, 10, 5], "uv": [0, 0]}, {"origin": [-8, 12, -2], "size": [4, 2, 4], "uv": [0, 16]},
                                                                                        *[{"origin": [x, 11, -2], "size": [1, 1, 2], "uv": [20, 0]} for x in (-8, -6.5, -5)]]},
                  {"name": "rightItem", "parent": "rightArm", "pivot": [-6, 15, 1]}, {"name": "leftArm", "parent": "body", "pivot": [5, 22, 0]}, {"name": "leftItem", "parent": "leftArm", "pivot": [6, 15, 1]}]}]}


def arm_skin(h):
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    main, mark, pink = hexc(h["main"]), hexc(h.get("mark", h["main"])), hexc("f3b3b0")
    for y in range(32):
        for x in range(32):
            if x < 20 and y < 15:
                k = hexc(mobs.RAIN[(y // 3) % 6]) if h["pattern"] == "rainbow" else mark if h["pattern"] == "panda" or (h["pattern"] in ("spots", "stars", "seeds", "fluffy") and wg.speck(x // 2, y // 2, 1, 5) > .82) else main
            else:
                k = pink
            im.putpixel((x, y), shade(k, (wg.speck(x, y, 2, 1) - .5) * 12 - (10 if 5 <= x < 10 else 0)))
    return im


# ---------------------------------------------------------------- the paw sign
def sign_bones():
    b = []
    C, B = wg._cube, wg._bone
    B(b, "sign", None, (0, 8, 0), cubes=[C((-3, 4, -1), (6, 5, 2), "pad"), C((-2, 3, -1), (4, 1, 2), "pad"), *[C((x, y, -1), (2, 2.6, 2), "toe") for x, y in ((-5, 8), (-2.4, 10), (.4, 10), (3, 8))]])
    return b


def sign_colour(part, face, x, y, z):
    return shade(hexc({"pad": "ff6fb5", "toe": "ff9fd0"}[part]), wg.LIGHT[face])


def sign_model():
    b = sign_bones()
    return b, [wg.paint(b, wg.layout(b), sign_colour)]


def build(pack):
    pack.json(pack.bp / "entities/player.json", behavior())
    pack.json(pack.rp / "entity/player.entity.json", client())
    pack.json(pack.rp / "models/entity/me.geo.json", rm._geometry("geometry.hamster.me", bones(), wg.SKIN_W, mobs.hamster_model()[1][0].size[1], (3, 3, 1)))
    pack.json(pack.rp / "models/entity/me_arm.geo.json", arm_geometry())
    pack.json(pack.rp / "animations/me.animation.json", anims())
    pack.json(pack.rp / "animation_controllers/me.animation_controllers.json", controllers())
    pack.json(pack.rp / "render_controllers/me.render_controllers.json", renderers())
    for i, h in enumerate(HAMSTERS):
        arm_skin(h).save(pack.rp / f"textures/park/entity/me_arm_{i}.png")
    # the double: the other hamsters' looks and moves, with a seat
    pet = json.loads((pack.rp / "entity/pet.entity.json").read_text(encoding="utf-8"))
    pet["minecraft:client_entity"]["description"]["identifier"] = "hamster:me"
    pack.json(pack.rp / "entity/me.entity.json", pet)
    mobs._behavior(pack, "me", "Hamster", {"look": len(mobs.LOOKS) - 1, "pose": len(POSES) - 1, "dirty": 1, "item": len(ODD_ITEMS)}, .3, .3, stay=False, named=False)
    path = pack.bp / "entities/me.json"
    double = json.loads(path.read_text(encoding="utf-8"))
    double["minecraft:entity"]["components"]["minecraft:rideable"] = {"seat_count": 1, "family_types": ["player"], "pull_in_entities": False, "crouching_skip_interact": True,
                                                                      "seats": [{"position": [0.0, SEAT_Y, 0.0], "min_rider_count": 0, "max_rider_count": 1}]}
    pack.json(path, double)
    b, skins = sign_model()
    turn = {"length": 3.0, "step": .1, "bones": {"sign": {"rotation": lambda t: (0, 120 * t, 0), "position": lambda t: (0, 3 + mobs.sin(t, 1.5, 1.5), 0)}}}
    mobs._write(pack, "spot", b, skins, {"turn": turn}, None, [], {"scripts": {"animate": ["turn"]}}, (2, 2, .7))
    mobs._behavior(pack, "spot", "Play here", {}, .7, .9, tap="Play!", stay=False)
    path = pack.bp / "entities/spot.json"
    sign = json.loads(path.read_text(encoding="utf-8"))
    del sign["minecraft:entity"]["description"]["properties"]      # (it has none, and the game does not like an empty list)
    pack.json(path, sign)
