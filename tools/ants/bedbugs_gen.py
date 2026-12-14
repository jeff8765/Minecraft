"""Bedbugs: little biting bugs that live in beds (the restaurant staff room's beds and village beds) and
crawl out to bite, mostly at night. Loaded by tools/make_ants.py; when and where they crawl out is
scripts/bedbugs.js (numbers in the B block at the top).

Made here:
    - how a bedbug behaves (behavior_pack/entities/bedbug.json): it chases and bites players, climbs walls
      like a spider, and wanders off (despawns) when nobody is near. It is in the "monster" family, so
      colony ants fight it and beating one pays Ant Points like any monster.
    - how it looks: model, painted skin, moves, spawn egg colours
    - its name

Pictures without the game: python tools/preview_ant_bedbug.py <folder>

Model space as for the ants and bosses: 16 pixels = 1 block, y is up, the bug faces -z.
"""
from PIL import Image

from . import bosses_gen, entities, model
from .model import hexc, shade

# ---------------------------------------------------------------- things you can tune
BEDBUG = "ants:bedbug"
HEALTH = 6                 # a weaver ant (18 health, bites for 3) needs 2 bites; a human needs 1-2 hits
BITE = 2                   # damage (1 heart)
SPEED = 0.17               # a bit quicker than most ants (0.11-0.15): you can't just walk away, but a ghost ant can
SEES = 10                  # blocks: how far away it notices a player
SIZE = 1.0                 # bigger or smaller model and collision box (1.0 = about half a block long)
EGG = ("#8a3b22", "#e8c39e")   # spawn egg: base colour, spots
# ----------------------------------------------------------------------------------------

LANG = ["entity.ants:bedbug.name=Bedbug", "item.spawn_egg.entity.ants:bedbug.name=Bedbug Spawn Egg"]


# ================================================================ behavior
def behavior():
    player = {"test": "is_family", "subject": "other", "value": "player"}
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": BEDBUG, "spawn_category": "monster", "is_spawnable": True, "is_summonable": True},
        "components": {
            "minecraft:type_family": {"family": ["bedbug", "monster", "mob"]},
            "minecraft:collision_box": {"width": round(0.45 * SIZE, 3), "height": round(0.3 * SIZE, 3)},
            "minecraft:scale": {"value": SIZE},
            "minecraft:health": {"value": HEALTH, "max": HEALTH},
            "minecraft:attack": {"damage": BITE},
            "minecraft:movement": {"value": SPEED},
            "minecraft:movement.basic": {},
            "minecraft:jump.static": {},
            # it climbs walls like a spider (to get out of a bedroom, or after an ant on a wall)
            "minecraft:navigation.climb": {"can_path_over_water": False, "avoid_water": True, "avoid_damage_blocks": True},
            "minecraft:can_climb": {},
            "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
            "minecraft:follow_range": {"value": 16},
            # gone again when nobody is near (bedbugs never pile up in a world)
            "minecraft:despawn": {"despawn_from_distance": {"min_distance": 32, "max_distance": 64}},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
            "minecraft:damage_sensor": {"triggers": [entities.NO_FALL]},
            "minecraft:nameable": {},
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:behavior.hurt_by_target": {"priority": 1},
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 2, "must_see": True, "reselect_targets": True, "within_radius": float(SEES),
                "entity_types": [{"filters": player, "max_dist": SEES}]},
            "minecraft:behavior.melee_attack": {"priority": 3, "speed_multiplier": 1.2, "track_target": True},
            "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.8},
            "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 6.0},
            "minecraft:behavior.random_look_around": {"priority": 8},
        },
    }}


# ================================================================ model
def bones():
    """A flat, round, rusty-red bug: a big oval body, a small neck shield and head, two short feelers, six legs."""
    s, cube = bosses_gen.Shape(), bosses_gen.Shape.cube
    s.bone("bedbug", None, (0, 0, 0))
    s.bone("body", "bedbug", (0, 2, 0), cubes=[
        cube((-3.5, 1, -1.5), (7, 2, 6), "belly"),         # the wide, flat oval...
        cube((-2.5, 1, 4.5), (5, 2, 1), "belly"),          # ...rounded at the back
        cube((-2.5, 3, -1), (5, 1, 5), "back"),            # a low dome on top
        cube((-3, 1.5, -3.5), (6, 1, 2), "shield")])       # the neck shield, wide and flat
    s.bone("head", "body", (0, 2, -3.5), cubes=[
        cube((-1.5, 1.5, -5.5), (3, 1, 2), "head"),
        cube((-0.5, 1, -6.5), (1, 1, 1), "beak")])         # the little beak it bites with
    for side, sx in (("r", -1), ("l", 1)):
        s.bone(f"feeler_{side}", "head", (sx * 1, 2.5, -5.5), (-25, sx * 30, 0), cubes=[
            cube((sx * 1 - 0.5, 2, -9.5), (1, 1, 4), "feeler")])
    # six legs: out sideways from under the body, then down to the ground
    for i, (z, yaw) in enumerate(zip((-2.5, 0.5, 3.0), (-30, 0, 30))):
        for side, sx in (("r", -1), ("l", 1)):
            hip = (sx * 3, 1.5, z)
            x0 = hip[0] if sx > 0 else hip[0] - 2
            foot = hip[0] + sx * 2 - (0 if sx > 0 else 1)
            s.bone(f"leg_{side}{i + 1}", "body", hip, (0, sx * yaw, 0), cubes=[
                cube((x0, 1.5, z - 0.5), (2, 1, 1), "legs"),
                cube((foot, 0, z - 0.5), (1, 2, 1), "legs")])
    return s.bones


RED, DARK, LIGHT, SHINE = hexc("8a3b22"), hexc("5e2414"), hexc("b0613f"), hexc("d08a68")
LEG, EYE = hexc("9a5a3a"), hexc("1d0806")


def colour(part, face, x, y, z):
    grain = (bosses_gen.speck(x, y, z, 7) - 0.5) * 10
    if part in ("legs", "feeler"):
        return shade(LEG, grain * 0.6 - (12 if face == "bottom" else 0))
    if part == "beak":
        return shade(DARK, grain * 0.4)
    if part == "head":
        if face in ("side",) and z < -4.5 and y > 1.5:
            return EYE                                   # little dark eyes on each side
        return shade(RED, grain - (16 if face == "bottom" else 0))
    if face == "bottom":
        return shade(LIGHT, grain * 0.5 - 8)             # a paler belly
    if part == "shield":
        return shade(DARK if face == "top" and abs(x) > 2 else RED, grain)
    # the body: stripes across the back (the joins between its segments) and a shiny spot on top
    if face == "top" and int(z + 10) % 2 == 0 and z > -1:
        return shade(DARK, grain * 0.5)
    if part == "back" and face == "top" and -1.5 < x < 0.5 and 0 < z < 2:
        return shade(SHINE, grain * 0.4)
    if face == "side" or abs(x) > 3:
        return shade(RED, grain - 10)
    return shade(RED, grain)


SKIN_WIDTH = 64


def make():
    b = bones()
    height = model.layout(b, SKIN_WIDTH)
    return b, bosses_gen.paint(b, SKIN_WIDTH, height, colour)


# ================================================================ moves
def animations():
    step = 110.0                                          # leg speed while scuttling
    swing = f"math.sin(q.anim_time * {step}) * 22"
    legs = {}
    for i in range(1, 4):
        for side in "rl":
            # two triangles of legs take turns, like a real insect: r1 l2 r3 together, then l1 r2 l3
            sign = 1 if (side == "r") == (i % 2 == 1) else -1
            legs[f"leg_{side}{i}"] = {"rotation": [f"math.max(0, {'-' if sign < 0 else ''}{swing}) * -0.5", f"{sign} * {swing}", 0]}
    feelers = "math.sin(q.life_time * 400) * 8"
    return {"format_version": "1.8.0", "animations": {
        "animation.ants.bedbug.walk": {"loop": True, "anim_time_update": "q.modified_distance_moved * 1.5", "bones": {
            **legs, "body": {"position": [0, f"math.abs(math.sin(q.anim_time * {step})) * 0.3", 0]}}},
        "animation.ants.bedbug.idle": {"loop": True, "bones": {
            "feeler_r": {"rotation": [feelers, 0, 0]}, "feeler_l": {"rotation": [f"-({feelers})", 0, 0]},
            "body": {"scale": [1, "1 + math.sin(q.life_time * 120) * 0.05", 1]}}},
        "animation.ants.bedbug.look": {"loop": True, "bones": {"head": {"rotation": [0, "math.clamp(q.target_y_rotation, -25, 25)", 0]}}},
        # the bite: a quick jab forward with the head
        "animation.ants.bedbug.bite": {"loop": False, "animation_length": 0.3, "bones": {
            "head": {"position": {"0.0": [0, 0, 0], "0.12": [0, -0.3, -1.5], "0.3": [0, 0, 0]}}}},
    }}


def animation_controllers():
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.ants.bedbug": {
        "initial_state": "default", "states": {
            "default": {"animations": ["idle", {"walk": "q.modified_move_speed"}],
                        "transitions": [{"bite": "v.attack_time > 0"}], "blend_transition": 0.1},
            "bite": {"animations": ["idle", {"walk": "q.modified_move_speed"}, "bite"],
                     "transitions": [{"default": "q.all_animations_finished && v.attack_time <= 0"}], "blend_transition": 0.1}}}}}


def client():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": BEDBUG, "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/ants/bedbug"},
        "geometry": {"default": "geometry.ants.bedbug"},
        "spawn_egg": {"base_color": EGG[0], "overlay_color": EGG[1]},
        "scripts": {"animate": ["look", "moves"]},     # (the game sets v.attack_time while a mob swings at something)
        "animations": {"idle": "animation.ants.bedbug.idle", "walk": "animation.ants.bedbug.walk",
                       "look": "animation.ants.bedbug.look", "bite": "animation.ants.bedbug.bite",
                       "moves": "controller.animation.ants.bedbug"},
        "render_controllers": ["controller.render.ants.bedbug"]}}}


def write(BP, RP, write_json, write_text):
    b, skin = make()
    write_json(BP / "entities/bedbug.json", behavior())
    write_json(RP / "models/entity/bedbug.geo.json", bosses_gen.geometry("bedbug", b, skin.width, skin.height, (1, 1)))
    (RP / "textures/ants").mkdir(parents=True, exist_ok=True)
    skin.save(RP / "textures/ants/bedbug.png")
    write_json(RP / "entity/bedbug.entity.json", client())
    write_json(RP / "animations/ants_bedbug.animation.json", animations())
    write_json(RP / "animation_controllers/ants_bedbug.animation_controllers.json", animation_controllers())
    write_json(RP / "render_controllers/ants_bedbug.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.ants.bedbug": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                          "textures": ["Texture.default"]}}})


# ================================================================ pictures without the game
def preview(out_dir):
    """bedbug.png: five views, a walking step and the skin. -> list of files"""
    from pathlib import Path
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    b, skin = make()
    w, h = 420, 320
    sheet = Image.new("RGBA", (w * 4, h * 2), (255, 255, 255, 255))
    for n, view in enumerate(bosses_gen.VIEWS):
        sheet.paste(bosses_gen.render(b, skin, view, (w, h), 22.0, ground=0.5 if view == "top" else 0.75), ((n % 4) * w, (n // 4) * h))
    step = {"leg_r1": (0, 22, 0), "leg_l2": (0, -22, 0), "leg_r3": (0, 22, 0), "leg_l1": (0, -22, 0), "leg_r2": (0, 22, 0), "leg_l3": (0, -22, 0)}
    sheet.paste(bosses_gen.render(b, skin, "top", (w, h), 22.0, step, ground=0.5), (w, h))
    sheet.paste(skin.resize((skin.width * 4, skin.height * 4), Image.NEAREST), (2 * w + 20, h + 20))
    sheet.save(out_dir / "bedbug.png")
    return [out_dir / "bedbug.png"]
