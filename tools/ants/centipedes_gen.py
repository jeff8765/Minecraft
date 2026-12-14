"""The Centipede: a long, orange, many-legged bug that lives underground, in caves and dark tunnels.
Loaded by tools/make_ants.py; when and where centipedes turn up is scripts/centipedes.js (numbers in the
B block at the top).

Made here:
    - how a centipede behaves (behavior_pack/entities/centipede.json): slower than any ant but tough, it
      climbs walls like a spider, REARS UP before it bites (so you get a moment to get out of the way), and its
      bite is venomous: a short Poison. It wanders off (despawns) when nobody is near.
      It is in the "monster" and "arthropod" families, so colony ants fight it and beating one pays Ant Points.
    - how it looks: a chain of body segments (each one a bone, so the body can wiggle and rear up), a pair of
      legs on every segment, model, painted skin, moves, spawn egg colours
    - its name

Pictures without the game: python tools/preview_ant_crawlers.py <folder>

Model space as for the ants and bosses: 16 pixels = 1 block, y is up, the centipede faces -z.
"""
from PIL import Image

from . import bosses_gen, entities, model
from .roaches_gen import thin, slim, geometry
from .model import hexc, shade, mix

# ---------------------------------------------------------------- things you can tune
CENTIPEDE = "ants:centipede"
HEALTH = 30                # medium-high: an average ant (bites for 4) needs 8 bites
BITE = 4                   # damage of one bite (2 hearts). The bite is venomous too: how long the Poison lasts is
#                            B.POISON at the top of scripts/centipedes.js (the game's own "poison on a hit" does nothing here)
BITE_TAKES = 1.2           # seconds one bite takes: it rears up first...
BITE_AT = 0.6              # ...and the bite lands this far through (0-1), so there are about 0.7 seconds to back away.
#                            MEASURED: it bites every 2.5 seconds (twice BITE_TAKES)
BITE_REACH = 2.0           # how far the bite reaches (x its own width)
SPEED = 0.22               # walking speed. MEASURED: it comes at you at 2.5 blocks a second; the slowest ant walks 4.1,
#                            so you can always get away on flat ground (but it climbs after you)
CHASE = 1.1                # x speed while it is after somebody
SEES = 10                  # blocks: how far away it notices a player
HEAVY = 0.4                # 0-1: how much of a push it shrugs off
ANTS_TAKE = 0.25           # your colony's worker ants take only this much of its bite (1 = all of it). MEASURED: with 0.5
#                            three weaver workers (9 health each) beat it in 28 seconds but lost one, and a second was down to 1
YOUNG_HEALTH = 15          # the one that crawls into your NEST is a young one: half as tough...
YOUNG_SIZE = 0.8           # ...and a bit smaller (MEASURED: three workers of a new colony needed over 2 minutes for a
#                            grown one down there, and lost one of them)
EGG = ("#e8742a", "#f2c14e")   # spawn egg: base colour, spots
SEGMENTS = 8               # body segments behind the head (each has a pair of legs); 6 or more
# ----------------------------------------------------------------------------------------

FAMILY = ["centipede", "monster", "arthropod", "mob"]
LANG = ["entity.ants:centipede.name=Centipede", "item.spawn_egg.entity.ants:centipede.name=Centipede Spawn Egg"]


# ================================================================ behavior
def behavior():
    player = {"test": "is_family", "subject": "other", "value": "player"}
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": CENTIPEDE, "spawn_category": "monster", "is_spawnable": True, "is_summonable": True},
        "components": {
            "minecraft:type_family": {"family": FAMILY},
            "minecraft:collision_box": {"width": 0.7, "height": 0.4},
            "minecraft:health": {"value": HEALTH, "max": HEALTH},
            "minecraft:attack": {"damage": BITE},
            "minecraft:movement": {"value": SPEED},
            "minecraft:knockback_resistance": {"value": HEAVY},
            "minecraft:movement.basic": {},
            "minecraft:jump.static": {},
            # it climbs walls like a spider (out of a pit, or after an ant on a wall)
            "minecraft:navigation.climb": {"can_path_over_water": False, "avoid_water": True, "avoid_damage_blocks": True},
            "minecraft:can_climb": {},
            "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
            "minecraft:follow_range": {"value": 16},
            # gone again when nobody is near (centipedes never pile up in a world)
            "minecraft:despawn": {"despawn_from_distance": {"min_distance": 32, "max_distance": 64}},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
            "minecraft:damage_sensor": {"triggers": [entities.NO_FALL]},
            "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 5 : 0"},
            "minecraft:nameable": {},
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:behavior.hurt_by_target": {"priority": 1},
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 2, "must_see": True, "reselect_targets": True, "within_radius": float(SEES),
                "entity_types": [{"filters": player, "max_dist": SEES}]},
            # a "delayed" attack: the bite takes BITE_TAKES seconds and lands part of the way through, so the
            # rearing-up move (which the game plays meanwhile) really comes BEFORE the bite
            "minecraft:behavior.delayed_attack": {"priority": 3, "speed_multiplier": CHASE, "reach_multiplier": BITE_REACH,
                                                  "attack_duration": BITE_TAKES, "hit_delay_pct": BITE_AT,
                                                  "track_target": True, "require_complete_path": False},
            "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.8},
            "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 6.0},
            "minecraft:behavior.random_look_around": {"priority": 8},
        },
        # a young one (scripts/centipedes.js makes the centipede that turns up in a nest young)
        "component_groups": {"ants:young": {"minecraft:health": {"value": YOUNG_HEALTH, "max": YOUNG_HEALTH},
                                           "minecraft:scale": {"value": YOUNG_SIZE}}},
        "events": {"ants:young": {"add": {"component_groups": ["ants:young"]}}},
    }}


def extend_ant(ent):
    """Colony ants take only part of a centipede's bite (ANTS_TAKE)."""
    if ANTS_TAKE >= 1:
        return
    soft = {"on_damage": {"filters": {"test": "is_family", "subject": "other", "value": "centipede"}},
            "damage_multiplier": ANTS_TAKE}
    for name, group in ent["component_groups"].items():
        if name.startswith("ants:colony_") and "minecraft:damage_sensor" in group:
            group["minecraft:damage_sensor"]["triggers"] = list(group["minecraft:damage_sensor"]["triggers"]) + [soft]


# ================================================================ model
LONG = 3                                 # pixels: how long one segment is
MID = SEGMENTS // 2 + 1                  # the segment in the middle: it stays put, the rest of the body bends from it
Z0 = -(SEGMENTS * LONG + 4) / 2 + 4      # z of the front edge of segment 1 (the body is centred on the middle of the mob)


def seg_z(i):
    """z of the front edge of segment i (1 = right behind the head)."""
    return Z0 + (i - 1) * LONG


def bones():
    """A head (wide, with big eyes, two feelers and two little fangs), then a chain of segments. The middle segment
    is the anchor; the segments in front of it hang on each other towards the head, the ones behind towards the
    tail, so turning each one a little bends the whole body (a wiggle, or rearing up). Every segment has a low plate
    on its back and a pair of legs; the last one has two long tail legs."""
    s, cube = bosses_gen.Shape(), bosses_gen.Shape.cube
    s.bone("centipede", None, (0, 0, 0))

    def segment(i, parent, pivot_z):
        z = seg_z(i)
        s.bone(f"seg{i}", parent, (0, 2, pivot_z), cubes=[
            cube((-2.5, 1, z), (5, 2, LONG), "seg"),
            cube((-2, 3, z + 0.5), (4, 1, 2), "plate")])
        for side, sx in (("r", -1), ("l", 1)):
            # a leg: out sideways from the edge of the segment, sloping down to the ground
            s.bone(f"leg_{side}{i}", f"seg{i}", (sx * 2.5, 2, z + 1.5), (0, 0, sx * 24), cubes=[
                thin(cube((2 if sx > 0 else -6.5, 1.5, z + 1), (4.5, 1, 1), "legs"), 0.12)])

    segment(MID, "centipede", seg_z(MID) + LONG / 2)
    for i in range(MID - 1, 0, -1):          # towards the head: each hangs on the one behind it
        segment(i, f"seg{i + 1}", seg_z(i) + LONG)
    for i in range(MID + 1, SEGMENTS + 1):   # towards the tail: each hangs on the one in front of it
        segment(i, f"seg{i - 1}", seg_z(i))
    hz = seg_z(1)                            # where the head joins the body
    s.bone("head", "seg1", (0, 2, hz), cubes=[
        cube((-3, 1, hz - 4), (6, 3, 4), "head")])
    for side, sx in (("r", -1), ("l", 1)):
        x0 = sx * 2 - 0.5
        s.bone(f"feeler_{side}", "head", (sx * 2, 3.5, hz - 4), (-25, sx * -35, 0), cubes=[
            thin(cube((x0, 3, hz - 8.5), (1, 1, 5), "feeler"), 0.2)])
        s.bone(f"feeler_{side}2", f"feeler_{side}", (sx * 2, 3.5, hz - 8), (25, sx * -30, 0), cubes=[
            thin(cube((x0, 3, hz - 12.5), (1, 1, 5), "feeler_tip"), 0.25)])
        # the fangs: two little curved pincers under the front of the head
        s.bone(f"fang_{side}", "head", (sx * 2, 1.5, hz - 4), (0, sx * 22, 0), cubes=[
            cube((sx * 2 - 0.5, 1, hz - 6), (1, 1, 2), "fang")])
        # two long tail legs
        tz = seg_z(SEGMENTS) + LONG
        s.bone(f"tail_{side}", f"seg{SEGMENTS}", (sx * 1.5, 2, tz), (-12, sx * 22, 0), cubes=[
            thin(cube((sx * 1.5 - 0.5, 1.5, tz - 0.5), (1, 1, 6), "tail"), 0.15)])
    return s.bones


BODY, BODY_DARK, BODY_LIGHT = hexc("e8742a"), hexc("b8461a"), hexc("f79a4a")
PLATE, SEAM = hexc("f08a34"), hexc("8a2e10")
HEAD, HEAD_LIGHT = hexc("d8402a"), hexc("ef6a4a")
BELLY, LEG, LEG_TIP = hexc("f6c98a"), hexc("f2c14e"), hexc("c8862a")
FANG, FEELER = hexc("ffe9a8"), hexc("c8502a")
EYE, PUPIL = hexc("fffaf0"), hexc("1a0c06")
SHINE = hexc("ffd9a0")


def colour(part, face, x, y, z):
    ax = abs(x)
    grain = (bosses_gen.speck(x, y, z, 31) - 0.5) * 8
    if part == "legs":
        return shade(LEG_TIP if ax > 5.5 else LEG, grain * 0.6 + (8 if face == "top" else -6))     # darker little feet
    if part == "tail":
        return shade(LEG_TIP if z > seg_z(SEGMENTS) + LONG + 3.5 else LEG, grain * 0.6)
    if part == "feeler":
        return shade(FEELER, grain * 0.5 + (8 if face == "top" else 0))
    if part == "feeler_tip":
        return shade(mix(FEELER, LEG, 0.6), grain * 0.5)
    if part == "fang":
        return shade(FANG if z > seg_z(1) - 5 else LEG_TIP, grain * 0.3)            # pale pincers with darker tips
    if part == "head":
        hz = seg_z(1)
        front = hz - 4
        if face == "bottom":
            return shade(BELLY, -10)
        # big friendly eyes on the top corners of the head: white, with a dark pupil looking forward
        if face == "top" and 1 < ax and front < z < front + 2:
            return PUPIL if (z < front + 1 and ax < 2) else EYE
        if face == "front" and ax > 1 and y > 2.5:
            return PUPIL if (ax < 2 and y < 3.5) else EYE
        if face == "side" and y > 2.5 and z < front + 2:
            return EYE
        if face == "front" and ax < 1.5 and y < 2:
            return shade(SEAM, -10)                                                  # a little smiling mouth
        if face == "top" and ax < 1 and z > front + 2.5:
            return shade(SHINE, grain * 0.3)                                         # a shine on the top of its head
        return shade(HEAD_LIGHT if face == "top" else HEAD, grain - (10 if y < 2 and face != "top" else 0))
    # ---- the body segments: where in its own segment is this spot (0 = its front edge)
    rel = (z - Z0) % LONG
    odd = int((z - Z0) // LONG) % 2 == 1
    if face == "bottom":
        return shade(BELLY, grain * 0.5 - (12 if rel < 1 else 0))
    if part == "plate":
        if face == "top":
            k = shade(PLATE, 6 if odd else -4)
            if 1.5 < rel < 2.5 and ax < 1:
                k = mix(k, SHINE, 0.65)                                              # a little shine on every plate
            return shade(k, grain)
        return shade(BODY_DARK, grain * 0.6)
    k = BODY if not odd else shade(BODY, -12)                                        # every other segment a little darker
    if rel < 1:
        k = SEAM                                                                     # the dark joint between two segments
    elif face == "side":
        k = shade(k, (y - 2) * 12 - 6)
        if y < 2 and 1 <= rel < 2:
            k = shade(LEG, -10)                                                      # where the leg joins
    elif face == "top" and ax > 2:
        k = shade(k, -10)
    return shade(k, grain)


SKIN_WIDTH = 64


def make():
    b = bones()
    height = model.layout(b, SKIN_WIDTH)
    return b, bosses_gen.paint(b, SKIN_WIDTH, height, colour)


# ================================================================ moves
STEP = 36.0          # how fast the wave runs down the body while it walks (the game's walk counter runs about 6 a block here,
#                      so 36 = a wiggle every block and a half)...
LEG_STEP = 2.5       # ...and the legs ripple this many times as fast
WIGGLE = 9.0         # degrees each segment turns from side to side
REAR = {             # rearing up: how far (degrees) each of the front segments tips up; the head tips back down to look at you
    MID - 1: -8, MID - 2: -30, MID - 3: -34, "head": 52}


def chain():
    """[(bone, how many joints from the middle, +1 towards the tail / -1 towards the head)]"""
    return [(f"seg{i}", abs(i - MID), 1 if i > MID else -1) for i in range(1, SEGMENTS + 1) if i != MID]


def animations():
    keys = bosses_gen._keys
    walk = {}
    for name, far, way in chain():
        # a wave that runs from the head to the tail: every segment turns a little later than the one before
        walk[name] = {"rotation": [0, f"math.sin(q.anim_time * {STEP} + {way * far * 55}) * {WIGGLE * way}", 0]}
    walk["head"] = {"rotation": [0, f"math.sin(q.anim_time * {STEP} - {MID * 55}) * {WIGGLE}", 0]}
    for i in range(1, SEGMENTS + 1):
        # the legs ripple: each pair steps a little after the pair in front; left and right take turns
        swing = f"math.sin(q.anim_time * {STEP * LEG_STEP} - {i * 65})"
        walk[f"leg_r{i}"] = {"rotation": [0, f"{swing} * 24", f"math.max(0, {swing}) * 10"]}
        walk[f"leg_l{i}"] = {"rotation": [0, f"{swing} * 24", f"math.max(0, -({swing})) * -10"]}
    wave = "math.sin(q.life_time * 220) * 10"
    t = BITE_TAKES
    up = round(BITE_AT * 0.75, 3)          # reared right up a little before the bite...
    hit = BITE_AT                          # ...then the strike
    strike = {}
    for key, deg in REAR.items():
        name = key if key == "head" else f"seg{key}"
        strike[name] = {"rotation": keys(t, {0: [0, 0, 0], up: [deg, 0, 0], hit - 0.04: [deg, 0, 0], hit + 0.06: [-deg * 0.25, 0, 0], 1: [0, 0, 0]})}
    # a little coil: the raised part sways to one side and back while it is up
    strike[f"seg{MID - 2}"]["rotation"] = keys(t, {0: [0, 0, 0], up: [REAR[MID - 2], 14, 0], hit - 0.04: [REAR[MID - 2], -10, 0],
                                                   hit + 0.06: [-REAR[MID - 2] * 0.25, 0, 0], 1: [0, 0, 0]})
    for side, sx in (("r", -1), ("l", 1)):
        strike[f"fang_{side}"] = {"rotation": keys(t, {0: [0, 0, 0], up: [0, sx * -30, 0], hit - 0.04: [0, sx * -30, 0], hit + 0.06: [0, sx * 25, 0], 1: [0, 0, 0]})}
        strike[f"feeler_{side}"] = {"rotation": keys(t, {0: [0, 0, 0], up: [-25, sx * -20, 0], hit + 0.06: [10, 0, 0], 1: [0, 0, 0]})}
    return {"format_version": "1.8.0", "animations": {
        "animation.ants.centipede.walk": {"loop": True, "anim_time_update": "q.modified_distance_moved * 1.5", "bones": walk},
        "animation.ants.centipede.idle": {"loop": True, "bones": {
            "feeler_r": {"rotation": [wave, f"-({wave})", 0]}, "feeler_l": {"rotation": [f"-({wave})", wave, 0]},
            "tail_r": {"rotation": [0, "math.sin(q.life_time * 120) * 8", 0]}, "tail_l": {"rotation": [0, "-math.sin(q.life_time * 120) * 8", 0]},
            f"seg{SEGMENTS}": {"rotation": [0, "math.sin(q.life_time * 60) * 4", 0]}}},
        "animation.ants.centipede.look": {"loop": True, "bones": {"head": {"rotation": [0, "math.clamp(q.target_y_rotation, -25, 25)", 0]}}},
        # after somebody: head up a little, fangs twitching
        "animation.ants.centipede.ready": {"loop": True, "bones": {
            f"seg{MID - 3}": {"rotation": [-10, 0, 0]}, "head": {"rotation": [6, 0, 0]},
            "fang_r": {"rotation": [0, "10 + math.sin(q.life_time * 600) * 8", 0]},
            "fang_l": {"rotation": [0, "-10 - math.sin(q.life_time * 600) * 8", 0]}}},
        # the bite: rear up like a little cobra, sway, then strike down and forward
        STRIKE_MOVE: {"loop": False, "animation_length": t, "bones": strike},
    }}


STRIKE_MOVE = "animation.ants.centipede.strike"


def animation_controllers():
    walk = {"walk": "q.modified_move_speed"}
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.ants.centipede": {
        "initial_state": "default", "states": {
            "default": {"animations": ["idle", walk],
                        "transitions": [{"strike": "q.is_delayed_attacking"}, {"ready": "q.has_target"}], "blend_transition": 0.2},
            "ready": {"animations": ["idle", walk, "ready"],
                      "transitions": [{"strike": "q.is_delayed_attacking"}, {"default": "!q.has_target"}], "blend_transition": 0.2},
            "strike": {"animations": ["idle", "strike"],
                       "transitions": [{"ready": "!q.is_delayed_attacking && q.all_animations_finished"}], "blend_transition": 0.1}}}}}


def client():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": CENTIPEDE, "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/ants/centipede"},
        "geometry": {"default": "geometry.ants.centipede"},
        "spawn_egg": {"base_color": EGG[0], "overlay_color": EGG[1]},
        "scripts": {"animate": ["look", "moves"]},
        "animations": {"idle": "animation.ants.centipede.idle", "walk": "animation.ants.centipede.walk",
                       "look": "animation.ants.centipede.look", "ready": "animation.ants.centipede.ready",
                       "strike": STRIKE_MOVE, "moves": "controller.animation.ants.centipede"},
        "render_controllers": ["controller.render.ants.centipede"]}}}


def write(BP, RP, write_json, write_text):
    b, skin = make()
    write_json(BP / "entities/centipede.json", behavior())
    write_json(RP / "models/entity/centipede.geo.json", geometry("centipede", b, skin, (3, 2)))
    (RP / "textures/ants").mkdir(parents=True, exist_ok=True)
    skin.save(RP / "textures/ants/centipede.png")
    write_json(RP / "entity/centipede.entity.json", client())
    write_json(RP / "animations/ants_centipede.animation.json", animations())
    write_json(RP / "animation_controllers/ants_centipede.animation_controllers.json", animation_controllers())
    write_json(RP / "render_controllers/ants_centipede.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.ants.centipede": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                             "textures": ["Texture.default"]}}})


# ================================================================ pictures without the game
def wiggle_pose(phase=0.0):
    """The body in the middle of a walking wiggle (the same sums as the walk move)."""
    import math
    pose = {}
    for name, far, way in chain():
        pose[name] = (0, math.sin(math.radians(phase + way * far * 55)) * WIGGLE * way, 0)
    pose["head"] = (0, math.sin(math.radians(phase - MID * 55)) * WIGGLE, 0)
    for i in range(1, SEGMENTS + 1):
        sw = math.sin(math.radians(phase * LEG_STEP - i * 65))
        pose[f"leg_r{i}"] = (0, sw * 24, max(0, sw) * 10)
        pose[f"leg_l{i}"] = (0, sw * 24, max(0, -sw) * -10)
    return pose


def rear_pose():
    pose = {(k if k == "head" else f"seg{k}"): (deg, 0, 0) for k, deg in REAR.items()}
    pose[f"seg{MID - 2}"] = (REAR[MID - 2], 14, 0)
    pose["fang_r"], pose["fang_l"] = (0, 30, 0), (0, -30, 0)
    pose["feeler_r"], pose["feeler_l"] = (-25, 20, 0), (-25, -20, 0)
    return pose


def preview(out_dir):
    """centipede.png: five views, a walking wiggle (from above), rearing up (side + three-quarter) and the skin. -> list of files"""
    from pathlib import Path
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    b, skin = make()
    b = slim(b)
    w, h = 520, 360
    zoom = 13.0
    sheet = Image.new("RGBA", (w * 4, h * 3), (255, 255, 255, 255))
    for n, view in enumerate(bosses_gen.VIEWS):
        sheet.paste(bosses_gen.render(b, skin, view, (w, h), 9.0 if view == "top" else zoom, ground=0.5 if view == "top" else 0.75), ((n % 4) * w, (n // 4) * h))
    sheet.paste(bosses_gen.render(b, skin, "top", (w, h), 9.0, wiggle_pose(40), ground=0.5), (w, h))
    sheet.paste(bosses_gen.render(b, skin, "top", (w, h), 9.0, wiggle_pose(160), ground=0.5), (2 * w, h))
    sheet.paste(bosses_gen.render(b, skin, "three_quarter", (w, h), zoom, wiggle_pose(100), ground=0.75), (3 * w, h))
    sheet.paste(bosses_gen.render(b, skin, "side", (w, h), zoom, rear_pose(), ground=0.8), (0, 2 * h))
    sheet.paste(bosses_gen.render(b, skin, "three_quarter", (w, h), zoom, rear_pose(), ground=0.8), (w, 2 * h))
    sheet.paste(bosses_gen.render(b, skin, "front", (w, h), zoom, rear_pose(), ground=0.8), (2 * w, 2 * h))
    sheet.paste(skin.resize((skin.width * 4, skin.height * 4), Image.NEAREST), (3 * w + 20, 2 * h + 20))
    sheet.save(out_dir / "centipede.png")
    return [out_dir / "centipede.png"]
