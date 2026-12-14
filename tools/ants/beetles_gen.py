"""The Beetle: a big, shiny, armoured beetle with a horn (a rhinoceros beetle). It lumbers about near
trees and logs, and when it hits you its horn tosses you up into the air.
Loaded by tools/make_ants.py; when and where beetles turn up and the horn toss itself are
scripts/beetles.js (numbers in the B and T blocks at the top).

Made here:
    - how a beetle behaves (behavior_pack/entities/beetle.json): slow and tough, it walks up to players and
      butts them with its horn, and wanders off (despawns) when nobody is near. It is in the "monster"
      family, so colony ants fight it and beating one pays Ant Points like any monster.
    - how it looks: model, painted skin, moves, spawn egg colours
    - its name, and what it sometimes drops: the Beetle Horn (a toy that tosses things, see scripts/beetles.js)

Pictures without the game: python tools/preview_ant_beetle.py <folder>

Model space as for the ants and bosses: 16 pixels = 1 block, y is up, the beetle faces -z.
"""
import math

from PIL import Image

from . import bosses_gen, entities, model
from .model import hexc, shade, mix

# ---------------------------------------------------------------- things you can tune
BEETLE = "ants:beetle"
HEALTH = 24                # a hard shell: 4 bedbugs' worth. An average ant (bites for 4) needs 6 bites.
BITE = 4                   # damage of one horn butt (2 hearts; a bedbug does 1); every hit also tosses you (scripts/beetles.js)
BITE_EVERY = 3.0           # seconds between butts: it is slow and heavy, so you get time to run back in (or away)
ANTS_TAKE = 0.25           # your colony's worker ants are so light that a butt mostly just sends them flying:
#                            they take only this much of the damage (1 = all of it). MEASURED: with 1, three
#                            weaver workers lost to one beetle as often as not; with 0.5 they won but lost a friend or two
BITE_REACH = 0.9           # blocks: how far the horn reaches
SPEED = 0.25               # walking speed. MEASURED: it chases at about 2.7 blocks a second; the slowest ant
#                            (a honeypot ant) walks 4.1 and most ants 5 or more, so every ant can get away
CHASE = 1.0                # x speed while it is after somebody
SEES = 8                   # blocks: how far away it notices a player
HEAVY = 0.6                # 0-1: how much of a push it shrugs off (1 = cannot be knocked back at all)
EGG = ("#3a1c10", "#c8823c")   # spawn egg: base colour, spots
HORN_DROP = 0.34           # chance (0-1) that a beaten beetle leaves its horn behind
HORN_ITEM = "ants:beetle_horn"
HORN_COOLDOWN = 3          # seconds between tosses with the Beetle Horn
# raids (Beetle Bash, scripts/raids.js) and the Ultimate Bug Rumble (scripts/rumble.js)
RAIDER_SEES = 16           # blocks: a raiding beetle goes for your ants and you from this far, walls or not
KING_HEALTH = 90           # the Beetle King: the boss of Beetle Bash's last wave...
KING_BITE = 6              # ...butts for 3 hearts (and tosses half as hard again: KING in scripts/beetles.js)...
KING_SIZE = 1.6            # ...and is this much bigger than a beetle
KING_SPEED = 0.22          # ...a bit slower still
# ----------------------------------------------------------------------------------------

FAMILY = ["beetle", "monster", "arthropod", "mob"]
LOOT = "loot_tables/ants/beetle.json"
LANG = ["entity.ants:beetle.name=Beetle", "item.spawn_egg.entity.ants:beetle.name=Beetle Spawn Egg",
        f"item.{HORN_ITEM}=Beetle Horn"]


# ================================================================ behavior
def _is(name, yes=True):
    return {"test": "is_family", "subject": "other", "operator": "==" if yes else "!=", "value": name}


def raider_groups():
    """ants:raider - a beetle in a raid: it never wanders off, heads for the nest door (the trail mark) and goes for
    colony ants (not the queen) and players. ants:king - the Beetle King: much bigger, tougher, a golden shell.
    Both are in the ant_raider family, like raider ants and the bosses (so raiders never fight each other)."""
    raider = {
        "minecraft:type_family": {"family": FAMILY[:-1] + ["ant_raider", "mob"]},
        "minecraft:persistent": {},
        "minecraft:follow_range": {"value": 32, "max": 32},
        "minecraft:behavior.nearest_attackable_target": {
            "priority": 2, "must_see": False, "reselect_targets": True, "within_radius": float(RAIDER_SEES),
            "entity_types": [{"max_dist": RAIDER_SEES, "must_see": False, "filters": {"any_of": [
                {"all_of": [_is("ant_colony"), _is("ant_queen", False)]}, _is("player")]}}]},
        "minecraft:behavior.move_to_block": {
            "priority": 5, "tick_interval": 20, "speed_multiplier": 1.0, "search_range": 16, "search_height": 10,
            "goal_radius": 2.5, "target_selection_method": "nearest", "target_blocks": ["ants:trail_mark"]},
    }
    king = {
        "minecraft:health": {"value": KING_HEALTH, "max": KING_HEALTH},
        "minecraft:attack": {"damage": KING_BITE},
        "minecraft:scale": {"value": KING_SIZE},
        "minecraft:collision_box": {"width": round(0.8 * KING_SIZE, 2), "height": round(0.6 * KING_SIZE, 2)},
        "minecraft:movement": {"value": KING_SPEED},
        "minecraft:knockback_resistance": {"value": 0.9},
        "minecraft:variant": {"value": 1},
        "minecraft:boss": {"name": "Beetle King", "hud_range": 32, "should_darken_sky": False},
    }
    groups = {"ants:raider": raider, "ants:king": king}
    events = {"ants:raider": {"add": {"component_groups": ["ants:raider"]}},
              "ants:king": {"add": {"component_groups": ["ants:raider", "ants:king"]}},
              "ants:calm": {"remove": {"component_groups": ["ants:raider"]}}}
    return groups, events


def behavior():
    player = {"test": "is_family", "subject": "other", "value": "player"}
    groups, events = raider_groups()
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": BEETLE, "spawn_category": "monster", "is_spawnable": True, "is_summonable": True},
        "components": {
            "minecraft:type_family": {"family": FAMILY},
            "minecraft:collision_box": {"width": 0.8, "height": 0.6},
            "minecraft:health": {"value": HEALTH, "max": HEALTH},
            "minecraft:attack": {"damage": BITE},
            "minecraft:movement": {"value": SPEED},
            "minecraft:knockback_resistance": {"value": HEAVY},
            "minecraft:movement.basic": {},
            "minecraft:jump.static": {},
            "minecraft:navigation.walk": {"can_path_over_water": False, "avoid_water": True, "avoid_damage_blocks": True},
            "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
            "minecraft:follow_range": {"value": 16},
            # gone again when nobody is near (beetles never pile up in a world)
            "minecraft:despawn": {"despawn_from_distance": {"min_distance": 32, "max_distance": 64}},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
            "minecraft:damage_sensor": {"triggers": [entities.NO_FALL]},
            "minecraft:loot": {"table": LOOT},
            "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 3 : 0"},
            "minecraft:nameable": {},
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:behavior.hurt_by_target": {"priority": 1},
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 2, "must_see": True, "reselect_targets": True, "within_radius": float(SEES),
                "entity_types": [{"filters": player, "max_dist": SEES}]},
            # a "box" attack lands when its body is next to the target's body (the plain melee attack loses
            # track of a shrunk ant player; see the ants in entities.py)
            "minecraft:behavior.melee_box_attack": {"priority": 3, "speed_multiplier": CHASE, "track_target": True,
                                                    "horizontal_reach": BITE_REACH, "cooldown_time": BITE_EVERY},
            "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.8},
            "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 6.0},
            "minecraft:behavior.random_look_around": {"priority": 8},
        },
        "component_groups": groups,
        "events": events,
    }}


def extend_ant(ent):
    """Colony ants take only part of a beetle's damage (ANTS_TAKE)."""
    soft = {"on_damage": {"filters": {"test": "is_family", "subject": "other", "value": "beetle"}},
            "damage_multiplier": ANTS_TAKE}
    for name, group in ent["component_groups"].items():
        if name.startswith("ants:colony_") and "minecraft:damage_sensor" in group:
            group["minecraft:damage_sensor"]["triggers"] = list(group["minecraft:damage_sensor"]["triggers"]) + [soft]


def loot():
    """Now and then a beaten beetle leaves its horn behind."""
    weight = round(HORN_DROP * 100)
    return {"pools": [{"rolls": 1, "entries": [
        {"type": "item", "name": HORN_ITEM, "weight": weight},
        {"type": "empty", "weight": 100 - weight}]}]}


# ================================================================ model
LEGS = ((-2.5, -28), (2.0, 4), (6.0, 30))     # (z of the hip, degrees it points backwards) for the front, middle, back legs


def bones():
    """A rhinoceros beetle: a tall round shell (two wing cases), a neck shield with a little horn,
    a small head with one big forked horn curving up, two short feelers, six strong legs."""
    s, cube = bosses_gen.Shape(), bosses_gen.Shape.cube
    s.bone("beetle", None, (0, 0, 0))
    s.bone("body", "beetle", (0, 4, 3), cubes=[
        cube((-4, 2, -4), (8, 1, 13), "belly"),
        cube((-5, 3, 0), (10, 4, 9), "shell"),            # the wing cases: a tall dome...
        cube((-4, 3, 9), (8, 3, 1), "shell"),             # ...rounded at the back
        cube((-4, 7, 0), (8, 1, 8), "shell"),
        cube((-3, 8, 1), (6, 1, 5), "shell")])
    # the front part (neck shield + head) is its own bone: it dips and flicks up for the horn toss
    s.bone("front", "body", (0, 4, 0), cubes=[
        cube((-4, 3, -4), (8, 4, 4), "shield"),
        cube((-3, 7, -3), (6, 1, 3), "shield")])
    s.bone("horn_top", "front", (0, 7.5, -3), (-25, 0, 0), cubes=[
        cube((-0.5, 7, -6), (1, 1, 3), "horn")])          # the little horn on the neck shield
    s.bone("head", "front", (0, 4.5, -4), cubes=[
        cube((-2, 3, -7), (4, 3, 3), "head")])
    # the big horn: out of the front of the head, curving up, with a fork at the end
    s.bone("horn", "head", (0, 4, -7), (-28, 0, 0), cubes=[
        cube((-1, 3, -11), (2, 2, 4), "horn")])
    s.bone("horn_mid", "horn", (0, 4, -11), (-30, 0, 0), cubes=[
        cube((-0.5, 3.5, -15), (1, 1, 4), "horn")])
    s.bone("horn_fork", "horn_mid", (0, 4, -15), (-20, 0, 0), cubes=[
        cube((-1.5, 3.5, -16), (3, 1, 1), "horn_tip"),
        cube((-1.5, 3.5, -17), (1, 1, 1), "horn_tip"), cube((0.5, 3.5, -17), (1, 1, 1), "horn_tip")])
    for side, sx in (("r", -1), ("l", 1)):
        s.bone(f"feeler_{side}", "head", (sx * 2, 4, -6), (0, sx * 35, 0), cubes=[
            cube((sx * 2 - 0.5 + (sx - 1) * 1.0, 3.5, -6.5), (3, 1, 1), "feeler")])
    # six strong legs: out sideways from under the shell, then down to the ground, with a little claw
    for i, (z, yaw) in enumerate(LEGS):
        for side, sx in (("r", -1), ("l", 1)):
            hip = (sx * 4, 3.5, z)
            x0 = hip[0] if sx > 0 else hip[0] - 4
            foot = hip[0] + sx * 3 if sx > 0 else hip[0] - 4
            s.bone(f"leg_{side}{i + 1}", "body" if i else "front", hip, (0, sx * yaw, 0), cubes=[
                cube((x0, 3, z - 0.5), (4, 1, 1), "legs"),
                cube((foot, 0, z - 0.5), (1, 3, 1), "shins"),
                cube((foot + sx, 0, z - 0.5), (1, 1, 1), "claws")])
    return s.bones


SHELL, SHELL_DARK, SHELL_LIGHT = hexc("6b2f14"), hexc("3c170a"), hexc("a8562a")
GLINT, GLINT_HOT = hexc("e9b47a"), hexc("fff1d6")
BLACK, BLACK_LIGHT = hexc("24130d"), hexc("4a2a1c")
HORN, HORN_TIP = hexc("2b1710"), hexc("8a5a34")
BELLY, LEG, CLAW, EYE = hexc("7a4a2a"), hexc("2e1a12"), hexc("9a6a40"), hexc("f4e9d0")


def colour(part, face, x, y, z):
    ax = abs(x)
    grain = (bosses_gen.speck(x, y, z, 11) - 0.5) * 8
    if part == "legs":
        return shade(LEG, grain * 0.6 + (8 if face == "top" else 0))
    if part == "shins":
        return shade(LEG, grain * 0.6 + (14 if y > 2 else 0))          # a lighter knee
    if part == "claws":
        return shade(CLAW, grain * 0.5)
    if part == "feeler":
        return shade(HORN_TIP if ax > 3.4 else BLACK_LIGHT, grain * 0.5)   # little clubs on the ends
    if part == "horn_tip":
        return shade(HORN_TIP, grain * 0.5 + (10 if face == "top" else 0))
    if part == "horn":
        if face == "top":
            return shade(mix(HORN, HORN_TIP, 0.45), grain * 0.5)       # a shine along the top of the horn
        return shade(HORN, grain * 0.5 - (8 if face == "bottom" else 0))
    if part == "belly":
        return shade(BELLY, grain * 0.6 - (18 if face == "bottom" else 6))
    if part == "head":
        if face == "side" and -6 < z < -4 and y > 4:
            return EYE if (z < -5 and y > 5) else hexc("0c0605")      # big dark eyes with a white sparkle
        if face == "front" and y < 4 and ax < 1:
            return shade(HORN_TIP, -20)                                # a little mouth
        return shade(BLACK_LIGHT if face == "top" else BLACK, grain)
    if part == "shield":
        if face == "top" and y > 7.5 and 1 < ax < 2 and -3 < z < -1:
            return shade(GLINT if z < -2 else SHELL_LIGHT, grain * 0.4)    # a small shine either side of the little horn
        if face == "back":
            return shade(BLACK, -10)
        if face == "bottom":
            return shade(BELLY, -20)
        return shade(BLACK_LIGHT if (face == "top" or y > 6) else BLACK, grain * 0.7 - (8 if y < 4 else 0))
    # ---- the shell (wing cases)
    if face == "bottom":
        return shade(BELLY, -14)
    if face == "front":
        return shade(SHELL_DARK, grain * 0.5)
    k = SHELL
    if face == "top":
        k = shade(SHELL, 10 + (y - 7) * 7)
        if ax < 1:
            k = shade(k, -36)                                          # the line where the two wing cases meet
        elif int(ax) % 2 == 0 and z > 0.5:
            k = shade(k, -8)                                           # fine grooves along the wing cases
        # the big shine on each wing case: a bright slanting streak with a white-hot spot at its front end
        streak = 3.2 - (z - 1.5) * 0.35                                # where the streak is (how far from the middle) at this z
        if 1.5 < z < 6.5 and abs(ax - streak) < 0.55:
            k = GLINT_HOT if z < 2.5 else mix(k, GLINT, 0.85 if z < 4.5 else 0.5)
        if z > 7.5:
            k = shade(k, -12)
    elif face == "side":
        k = shade(SHELL, (y - 5) * 7 - 6)                              # darker low down, lighter up high
        if 5 < y < 6 and 2 < z < 6:
            k = mix(k, SHELL_LIGHT, 0.6)                               # a soft shine along each side
    elif face == "back":
        k = shade(SHELL, (y - 5) * 6 - 14)
        if ax < 1:
            k = shade(k, -20)
    return shade(k, grain)


SKIN_WIDTH = 64


def make():
    b = bones()
    height = model.layout(b, SKIN_WIDTH)
    return b, bosses_gen.paint(b, SKIN_WIDTH, height, colour)


# ================================================================ moves
STEP = 75.0          # leg speed while walking (smaller = slower, heavier steps)
TOSS_TAKES = 0.5     # seconds the horn toss move lasts
TOSS_MOVE = "animation.ants.beetle.toss"   # (scripts/beetles.js plays this one by name when a toss happens)


def animations():
    swing = f"math.sin(q.anim_time * {STEP}) * 20"
    legs = {}
    for i in range(1, 4):
        for side in "rl":
            # two triangles of legs take turns, like a real insect: r1 l2 r3 together, then l1 r2 l3
            sign = 1 if (side == "r") == (i % 2 == 1) else -1
            lift = f"math.max(0, {'-' if sign < 0 else ''}{swing}) * {0.5 if side == 'r' else -0.5}"
            legs[f"leg_{side}{i}"] = {"rotation": [0, f"{sign} * {swing}", lift]}
    feelers = "math.sin(q.life_time * 300) * 10"
    keys = bosses_gen._keys
    t = TOSS_TAKES
    return {"format_version": "1.8.0", "animations": {
        # a heavy, rolling walk
        "animation.ants.beetle.walk": {"loop": True, "anim_time_update": "q.modified_distance_moved * 1.5", "bones": {
            **legs, "body": {"rotation": [0, 0, f"math.sin(q.anim_time * {STEP}) * 2.5"],
                             "position": [0, f"math.abs(math.sin(q.anim_time * {STEP})) * 0.3", 0]}}},
        "animation.ants.beetle.idle": {"loop": True, "bones": {
            "feeler_r": {"rotation": [0, feelers, 0]}, "feeler_l": {"rotation": [0, f"-({feelers})", 0]},
            "front": {"rotation": ["math.sin(q.life_time * 60) * 2", 0, 0]}}},
        "animation.ants.beetle.look": {"loop": True, "bones": {"head": {"rotation": [0, "math.clamp(q.target_y_rotation, -20, 20)", 0]}}},
        # after somebody: head down, horn forward, like a little bull
        "animation.ants.beetle.ready": {"loop": True, "bones": {
            "front": {"rotation": [10, 0, 0]}, "horn": {"rotation": ["12 + math.sin(q.life_time * 500) * 3", 0, 0]}}},
        # the horn toss: dip, then flick the horn right up and rear back
        TOSS_MOVE: {"loop": False, "animation_length": t, "bones": {
            "front": {"rotation": keys(t, {0: [14, 0, 0], 0.25: [-38, 0, 0], 0.55: [-38, 0, 0], 1: [0, 0, 0]})},
            "horn": {"rotation": keys(t, {0: [10, 0, 0], 0.25: [-22, 0, 0], 0.55: [-22, 0, 0], 1: [0, 0, 0]})},
            "body": {"rotation": keys(t, {0: [3, 0, 0], 0.25: [-10, 0, 0], 0.55: [-10, 0, 0], 1: [0, 0, 0]})}}},
    }}


def animation_controllers():
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.ants.beetle": {
        "initial_state": "default", "states": {
            "default": {"animations": ["idle", {"walk": "q.modified_move_speed"}],
                        "transitions": [{"ready": "q.has_target"}], "blend_transition": 0.2},
            "ready": {"animations": ["idle", {"walk": "q.modified_move_speed"}, "ready"],
                      "transitions": [{"default": "!q.has_target"}], "blend_transition": 0.2}}}}}


def client():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": BEETLE, "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/ants/beetle", "king": "textures/ants/beetle_king"},
        "geometry": {"default": "geometry.ants.beetle"},
        "spawn_egg": {"base_color": EGG[0], "overlay_color": EGG[1]},
        "scripts": {"animate": ["look", "moves"]},
        "animations": {"idle": "animation.ants.beetle.idle", "walk": "animation.ants.beetle.walk",
                       "look": "animation.ants.beetle.look", "ready": "animation.ants.beetle.ready",
                       "toss": TOSS_MOVE, "moves": "controller.animation.ants.beetle"},
        "render_controllers": ["controller.render.ants.beetle"]}}}


def king_skin(skin):
    """The Beetle King's skin: the beetle's own skin, its brown turned to shining gold (dark parts stay dark)."""
    out = skin.copy().convert("RGBA")
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            v = (r * 0.5 + g * 0.35 + b * 0.15) / 255          # how light this pixel is
            gold = (int(min(255, 70 + 250 * v)), int(min(255, 40 + 210 * v)), int(min(255, 8 + 70 * v)))
            px[x, y] = (*gold, a)
    return out


# ================================================================ the Beetle Horn (what it sometimes drops)
def horn_icon():
    """A curved dark horn with a forked tip."""
    from .icons import grid
    return grid([
        "................",
        "..........T..T..",
        ".........TT.TT..",
        ".........HTTT...",
        "........HHhT....",
        ".......HHhh.....",
        "......HHhh......",
        ".....HHHh.......",
        "....HHHhh.......",
        "...HHHhh........",
        "..HHHHhh........",
        "..HHHhhh........",
        ".BHHHhhB........",
        ".BBBBBBB........",
        "..BBBBB.........",
        "................",
    ], {"H": shade(HORN, 14), "h": shade(HORN_TIP, -22), "T": HORN_TIP, "B": SHELL})


ICONS = {"beetle_horn": horn_icon}


def horn_item():
    return entities.item(HORN_ITEM, "Beetle Horn", "ants_beetle_horn", cooldown=("ants_beetle_horn", HORN_COOLDOWN),
                         category="equipment", extra={"minecraft:hand_equipped": True})


def write(BP, RP, write_json, write_text):
    b, skin = make()
    write_json(BP / "entities/beetle.json", behavior())
    write_json(BP / LOOT, loot())
    write_json(BP / "items/beetle_horn.json", horn_item())
    write_json(RP / "models/entity/beetle.geo.json", bosses_gen.geometry("beetle", b, skin.width, skin.height, (3, 2)))
    (RP / "textures/ants").mkdir(parents=True, exist_ok=True)
    skin.save(RP / "textures/ants/beetle.png")
    king_skin(skin).save(RP / "textures/ants/beetle_king.png")
    write_json(RP / "entity/beetle.entity.json", client())
    write_json(RP / "animations/ants_beetle.animation.json", animations())
    write_json(RP / "animation_controllers/ants_beetle.animation_controllers.json", animation_controllers())
    write_json(RP / "render_controllers/ants_beetle.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.ants.beetle": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                          "arrays": {"textures": {"Array.skins": ["Texture.default", "Texture.king"]}},
                                          "textures": ["Array.skins[q.variant]"]}}})


# ================================================================ pictures without the game
def preview(out_dir):
    """beetle.png: five views, a walking step, the horn toss and the skin. -> list of files"""
    from pathlib import Path
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    b, skin = make()
    w, h = 460, 340
    zoom = 15.0
    sheet = Image.new("RGBA", (w * 4, h * 2), (255, 255, 255, 255))
    for n, view in enumerate(bosses_gen.VIEWS):
        sheet.paste(bosses_gen.render(b, skin, view, (w, h), zoom, ground=0.5 if view == "top" else 0.75), ((n % 4) * w, (n // 4) * h))
    step = {f"leg_{side}{i}": (0, (20 if (side == "r") == (i % 2 == 1) else -20), 0) for i in (1, 2, 3) for side in "rl"}
    sheet.paste(bosses_gen.render(b, skin, "top", (w, h), zoom, step, ground=0.5), (w, h))
    toss = {"front": (-38, 0, 0), "horn": (-22, 0, 0), "body": (-10, 0, 0)}
    sheet.paste(bosses_gen.render(b, skin, "side", (w, h), zoom, toss, ground=0.75), (2 * w, h))
    sheet.paste(skin.resize((skin.width * 4, skin.height * 4), Image.NEAREST), (3 * w + 20, h + 20))
    sheet.save(out_dir / "beetle.png")
    return [out_dir / "beetle.png"]
