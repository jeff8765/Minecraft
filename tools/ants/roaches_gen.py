"""The Cockroach: a shiny brown, flat, FAST runner with long feelers. It comes out at night and in the dark,
around restaurant kitchens, village beds and food that is lying about.
Loaded by tools/make_ants.py; when and where roaches turn up, the cook shooing them and the tray snatching
are scripts/roaches.js (numbers in the B block at the top).

Made here:
    - how a cockroach behaves (behavior_pack/entities/cockroach.json): it runs up and gives quick little bites,
      and its trick: when it is hurt it SCURRIES AWAY fast, stays away for a few seconds and then comes back,
      so you have to chase it down (or wait for it). Some roaches are food thieves: they run to food lying on
      the ground, grab one piece and carry it about; beat the thief and it drops what it took.
      It is in the "monster" and "arthropod" families, so colony ants fight it and beating one pays Ant Points.
    - how it looks: model, painted skin, moves, spawn egg colours
    - its name

Pictures without the game: python tools/preview_ant_crawlers.py <folder>

Model space as for the ants and bosses: 16 pixels = 1 block, y is up, the roach faces -z.
"""
from PIL import Image

from . import bosses_gen, entities, model
from .model import hexc, shade, mix

# ---------------------------------------------------------------- things you can tune
ROACH = "ants:cockroach"
HEALTH = 10                # low-medium: an average ant (bites for 4) needs 3 bites, but has to catch it three times
BITE = 2                   # damage of one bite (1 heart)
BITE_EVERY = 1.2           # seconds between bites: quick little nips
BITE_REACH = 0.6           # blocks: how far its bite reaches
SPEED = 0.3                # walking speed: FAST for a bug (a beetle has 0.25, a bedbug 0.17). MEASURED: it comes at you at
#                            3.9 blocks a second (ants walk 4.1-6.5) and runs away at 8
CHASE = 1.0                # x speed while it is after somebody
FLEE = 1.5                 # x speed while it scurries away (it is quicker running away than coming at you)
FLEE_TIME = 2.0            # seconds it stays scared after it was hurt (MEASURED: it gets about 12 blocks away); then it comes back
FLEE_FROM = 12             # blocks: while scared it keeps this far away from players and ants
BACK_TIME = 6.0            # seconds after a fright in which it finds its way back to a player even round a corner...
BACK_FROM = 24             # ...from at most this many blocks away
SEES = 10                  # blocks: how far away it notices a player
THIEVES = 50               # out of 100 roaches, how many are food thieves (0 = none ever snatch food)
SMELLS = 6                 # blocks: how far away a thief notices food lying on the ground
EGG = ("#6b3413", "#e0b070")   # spawn egg: base colour, spots
# ----------------------------------------------------------------------------------------
PICKUP_TO_HAND = False     # (a thief keeps what it takes in its pocket, not in a hand: see the thief group below)

FAMILY = ["cockroach", "monster", "arthropod", "mob"]
LANG = ["entity.ants:cockroach.name=Cockroach", "item.spawn_egg.entity.ants:cockroach.name=Cockroach Spawn Egg"]


# ================================================================ behavior
def _is(name):
    return {"test": "is_family", "subject": "other", "value": name}


def behavior():
    brave = {
        # what it does when it is not scared: go for players (and whoever hurt it), with quick bites
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.nearest_attackable_target": {
            "priority": 2, "must_see": True, "reselect_targets": True, "within_radius": float(SEES),
            "entity_types": [{"filters": _is("player"), "max_dist": SEES}]},
        # a "box" attack lands when its body is next to the target's body (the plain melee attack loses
        # track of a shrunk ant player; see the ants in entities.py)
        "minecraft:behavior.melee_box_attack": {"priority": 3, "speed_multiplier": CHASE, "track_target": True,
                                                "horizontal_reach": BITE_REACH, "cooldown_time": BITE_EVERY},
    }
    scared = {
        # SCURRY AWAY: keep away from players and ants, fast, until the timer says it is brave again
        "minecraft:behavior.avoid_mob_type": {
            "priority": 1, "max_dist": FLEE_FROM, "max_flee": FLEE_FROM, "ignore_visibility": True,
            "walk_speed_multiplier": FLEE, "sprint_speed_multiplier": FLEE,
            "entity_types": [{"filters": {"any_of": [_is("player"), _is("ant")]}, "max_dist": FLEE_FROM,
                              "walk_speed_multiplier": FLEE, "sprint_speed_multiplier": FLEE}]},
        "minecraft:timer": {"looping": False, "time": FLEE_TIME, "time_down_event": {"event": "ants:brave", "target": "self"}},
    }
    back = {
        # ...AND THEN IT COMES BACK: for a few seconds after a fright it knows where the players are, walls or not
        # (a different "target" part than the brave group's own, so taking this one away never takes that one too)
        "minecraft:behavior.nearest_prioritized_attackable_target": {
            "priority": 2, "must_see": False, "reselect_targets": True, "within_radius": float(BACK_FROM),
            "entity_types": [{"priority": 0, "filters": _is("player"), "max_dist": BACK_FROM, "must_see": False}]},
        "minecraft:timer": {"looping": False, "time": BACK_TIME, "time_down_event": {"event": "ants:calm", "target": "self"}},
    }
    thief = {
        # a food thief runs to food lying on the ground, picks up one piece and holds it; it drops it when it is beaten
        "minecraft:shareables": {"all_items": False, "items": [{"item": i, "want_amount": 1, "surplus_amount": -1, "max_amount": 1, "priority": 0}
                                                               for i in food_items()]},
        "minecraft:behavior.pickup_items": {"priority": 4, "max_dist": SMELLS, "goal_radius": 1.5, "speed_multiplier": 1.2,
                                            "pickup_based_on_chance": False, "can_pickup_any_item": False,
                                            "can_pickup_to_hand_or_equipment": PICKUP_TO_HAND},
        # ...in a pocket of its own, one thing big. The game drops what is in there when the roach is beaten, and
        # scripts/roaches.js looks in there to see what it took
        "minecraft:inventory": {"inventory_size": 1, "private": False, "can_be_siphoned_from": False},
    }
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": ROACH, "spawn_category": "monster", "is_spawnable": True, "is_summonable": True,
                        "properties": {
                            "ants:scared": {"type": "bool", "default": False, "client_sync": True},
                            "ants:thief": {"type": "bool", "default": False, "client_sync": False},
                            "ants:carry": {"type": "bool", "default": False, "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": FAMILY},
            "minecraft:collision_box": {"width": 0.6, "height": 0.3},
            "minecraft:health": {"value": HEALTH, "max": HEALTH},
            "minecraft:attack": {"damage": BITE},
            "minecraft:movement": {"value": SPEED},
            "minecraft:movement.basic": {},
            "minecraft:jump.static": {},
            "minecraft:navigation.walk": {"can_path_over_water": False, "avoid_water": True, "avoid_damage_blocks": True},
            "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
            "minecraft:follow_range": {"value": 32, "max": 32},
            # gone again when nobody is near (roaches never pile up in a world)
            "minecraft:despawn": {"despawn_from_distance": {"min_distance": 32, "max_distance": 64}},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
            # every time it is hurt (by anything but a fall) it gets a fright
            "minecraft:damage_sensor": {"triggers": [entities.NO_FALL, {"on_damage": {"event": "ants:scared", "target": "self"}}]},
            "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 2 : 0"},
            "minecraft:nameable": {},
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.8},
            "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 6.0},
            "minecraft:behavior.random_look_around": {"priority": 8},
        },
        "component_groups": {"ants:brave": brave, "ants:scared": scared, "ants:back": back, "ants:thief": thief},
        "events": {
            "minecraft:entity_spawned": {"sequence": [
                {"add": {"component_groups": ["ants:brave"]}},
                {"randomize": [
                    {"weight": THIEVES, "add": {"component_groups": ["ants:thief"]}, "set_property": {"ants:thief": True}},
                    {"weight": 100 - THIEVES}]}]},
            "ants:scared": {"remove": {"component_groups": ["ants:brave", "ants:back"]}, "add": {"component_groups": ["ants:scared"]},
                            "set_property": {"ants:scared": True}},
            "ants:brave": {"remove": {"component_groups": ["ants:scared"]}, "add": {"component_groups": ["ants:brave", "ants:back"]},
                           "set_property": {"ants:scared": False}},
            "ants:calm": {"remove": {"component_groups": ["ants:back"]}},
            # it has snatched something (scripts/roaches.js): show the crumb, and off it runs
            # (it stays a thief: taking that group away would take its pocket away, with the food in it. A full pocket takes nothing more)
            "ants:loaded": {"remove": {"component_groups": ["ants:brave", "ants:back"]}, "add": {"component_groups": ["ants:scared"]},
                            "set_property": {"ants:scared": True, "ants:carry": True}},
            # (for the script and for tests: make this roach a food thief, or an honest one)
            "ants:thief": {"add": {"component_groups": ["ants:thief"]}, "set_property": {"ants:thief": True}},
            "ants:honest": {"remove": {"component_groups": ["ants:thief"]}, "set_property": {"ants:thief": False}},
        },
    }}


def food_items():
    """Everything a thief roach will grab: the add-on's own food (fruit, meals, breakfast, drinks) and the game's snacks."""
    out = []
    try:
        from . import fruit
        out += [f"ants:{row['key']}" for row in fruit.FRUITS]
    except Exception:
        pass
    try:
        from . import meals
        out += [f"ants:{row['key']}" for row in list(meals.MEALS) + list(getattr(meals, "BREAKFAST", []))]
    except Exception:
        pass
    try:                                   # (the foods the other kinds of restaurant bring: Billy Bob's shrimp...)
        from . import restaurants
        out += [f"ants:{row['key']}" for kind in restaurants.KINDS for row in kind["meals"]]
    except Exception:
        pass
    out += ["minecraft:bread", "minecraft:cookie", "minecraft:apple", "minecraft:carrot", "minecraft:potato", "minecraft:baked_potato",
            "minecraft:beetroot", "minecraft:melon_slice", "minecraft:sweet_berries", "minecraft:glow_berries", "minecraft:pumpkin_pie",
            "minecraft:cooked_beef", "minecraft:cooked_porkchop", "minecraft:cooked_chicken", "minecraft:cooked_mutton",
            "minecraft:cooked_rabbit", "minecraft:cooked_cod", "minecraft:cooked_salmon", "minecraft:beef", "minecraft:porkchop",
            "minecraft:chicken", "minecraft:mutton", "minecraft:rabbit", "minecraft:cod", "minecraft:salmon", "minecraft:honey_bottle",
            "minecraft:wheat_seeds", "minecraft:sugar", "minecraft:cake", "minecraft:dried_kelp"]
    return out


# ================================================================ model
LEGS = ((-2.5, -32, 3), (1.5, 8, 3), (5.0, 50, 5))     # (z of the hip, degrees it points backwards, how long) front, middle, back


def thin(c, by):
    """Make a box thinner by `by` pixels on every side (the game's "inflate", turned round). Its picture on the skin stays the same size."""
    c["inflate"] = -by
    return c


def slim(bones):
    """The same bones with every thinned box really made smaller (for the preview pictures; the game does this itself)."""
    out = []
    for b in bones:
        b = dict(b, cubes=[dict(c) for c in b["cubes"]])
        for c in b["cubes"]:
            if "inflate" in c:
                c["origin"] = [v - c["inflate"] for v in c["origin"]]
                c["size"] = [v + 2 * c["inflate"] for v in c["size"]]
        out.append(b)
    return out


def geometry(key, b, skin, bounds):
    """bosses_gen.geometry plus the thinned boxes ("inflate")."""
    geo = bosses_gen.geometry(key, b, skin.width, skin.height, bounds)
    for jb, bone in zip(geo["minecraft:geometry"][0]["bones"], b):
        for jc, c in zip(jb.get("cubes", []), bone["cubes"]):
            if "inflate" in c:
                jc["inflate"] = c["inflate"]
    return geo


def bones():
    """A flat oval bug: long shiny wing cases, a wide neck shield with a pale rim, a small head with big eyes,
    two very long feelers (each in two parts), six spiny legs (the back pair long and swept back), two little tails."""
    s, cube = bosses_gen.Shape(), bosses_gen.Shape.cube
    s.bone("cockroach", None, (0, 0, 0))
    s.bone("body", "cockroach", (0, 2, 1), cubes=[
        cube((-3, 1, -2), (6, 1, 10), "belly"),
        cube((-4, 2, -1), (8, 1, 8), "wings"),             # the flat wing cases: a long oval...
        cube((-3, 2, 7), (6, 1, 2), "wings"),              # ...getting narrower...
        cube((-2, 2, 9), (4, 1, 1), "wings"),              # ...to a rounded tip at the back
        cube((-3, 3, 0), (6, 1, 7), "wings")])             # a low ridge on top (it is nearly flat)
    s.bone("shield", "body", (0, 2, -1), cubes=[
        cube((-4, 1, -3), (8, 2, 2), "shield"),            # the neck shield: wide and flat...
        cube((-3, 1, -4), (6, 2, 1), "shield"),            # ...rounded at the front...
        cube((-3, 3, -3), (6, 1, 2), "shield")])           # ...a little domed
    s.bone("head", "shield", (0, 2, -4), cubes=[
        cube((-2, 1, -7), (4, 2, 3), "head")])
    # something it has snatched, held in its mouth (only shown while it carries food: see the render controller)
    s.bone("crumb", "head", (0, 2, -7), cubes=[cube((-1.5, 0.5, -9.5), (3, 2, 3), "crumb")])
    for side, sx in (("r", -1), ("l", 1)):
        # long thin feelers in two parts: up, out and forward from behind the eyes, then curving out and down again
        x0 = sx * 1.5 - 0.5
        s.bone(f"feeler_{side}", "head", (sx * 1.5, 3, -5), (-32, sx * -30, 0), cubes=[
            thin(cube((x0, 2.5, -11.5), (1, 1, 7), "feeler"), 0.25)])
        s.bone(f"feeler_{side}2", f"feeler_{side}", (sx * 1.5, 3, -11), (30, sx * -22, 0), cubes=[
            thin(cube((x0, 2.5, -17.5), (1, 1, 7), "feeler_tip"), 0.3)])
        # two little tails at the back
        s.bone(f"tail_{side}", "body", (sx * 1.5, 2, 9.5), (-10, sx * 30, 0), cubes=[
            thin(cube((sx * 1.5 - 0.5, 1.5, 9.5), (1, 1, 3), "tail"), 0.2)])
    # six spiny legs: out sideways from under the body, then down to the ground; the back pair long and swept back
    for i, (z, yaw, long) in enumerate(LEGS):
        for side, sx in (("r", -1), ("l", 1)):
            hip = (sx * 3, 1.5, z)
            x0 = hip[0] if sx > 0 else hip[0] - long
            foot = hip[0] + sx * long - (0 if sx > 0 else 1)
            s.bone(f"leg_{side}{i + 1}", "body", hip, (0, -sx * yaw, 0), cubes=[
                thin(cube((x0, 1, z - 0.5), (long, 1, 1), "legs"), 0.15),
                thin(cube((foot, -0.15, z - 0.5), (1, 2, 1), "shins"), 0.15),
                thin(cube((foot, -0.25, z + 0.25), (1, 1, 1), "spines"), 0.25)])   # a little spur on every foot
    return s.bones


WING, WING_DARK, WING_LIGHT = hexc("8a431a"), hexc("5a2a10"), hexc("b5672c")
GLINT, GLINT_HOT = hexc("f0b878"), hexc("fff3dc")
SHIELD, RIM = hexc("6e3212"), hexc("e3b36a")
HEAD, HEAD_LIGHT = hexc("4a2410"), hexc("6e3a1a")
BELLY, LEG, LEG_DARK, FEELER = hexc("b98248"), hexc("b0682a"), hexc("7a4418"), hexc("9a5a26")
EYE, PUPIL = hexc("fffaf0"), hexc("1a0c06")
CRUMB, CRUMB_LIGHT = hexc("f2cf6a"), hexc("fff0b0")


def colour(part, face, x, y, z):
    ax = abs(x)
    grain = (bosses_gen.speck(x, y, z, 23) - 0.5) * 8
    if part == "crumb":
        k = CRUMB_LIGHT if bosses_gen.speck(x, y, z, 5) > 0.7 else CRUMB        # a golden crumb with light specks
        return shade(k, grain * 0.5 - (14 if face == "bottom" else 0))
    if part == "legs":
        return shade(LEG, grain * 0.6 + (10 if face == "top" else -4))
    if part == "shins":
        return shade(LEG if y > 1 else LEG_DARK, grain * 0.6)
    if part == "spines":
        return shade(LEG_DARK, grain * 0.5)
    if part == "feeler":
        return shade(FEELER, grain * 0.5 + (8 if face == "top" else 0))
    if part == "feeler_tip":
        return shade(mix(FEELER, RIM, min(1.0, (-z - 11) / 7 * 0.8)), grain * 0.5)   # lighter towards the ends
    if part == "tail":
        return shade(LEG, grain * 0.5)
    if part == "belly":
        if face == "bottom" and int(z + 20) % 2 == 0:
            return shade(BELLY, -14)                                    # the rings of its tummy
        return shade(BELLY, grain * 0.6 - (10 if face != "bottom" else 0))
    if part == "head":
        # big friendly eyes on the corners of the head: white, with a dark pupil looking forward
        if face == "top" and ax > 1 and z < -5:
            return PUPIL if z < -6 else EYE
        if face == "front" and ax > 1 and y > 2:
            return EYE
        if face == "side" and y > 2 and z < -5:
            return PUPIL if z < -6 else EYE
        if face == "front" and ax < 1 and y < 2:
            return shade(RIM, -30)                                      # a little mouth
        return shade(HEAD_LIGHT if face == "top" else HEAD, grain)
    if part == "shield":
        if face == "bottom":
            return shade(BELLY, -16)
        # a pale rim round the front and the sides, like a little collar
        rim = (face == "top" and (ax > 3 or z < -3)) or (face in ("front", "side") and y > 1.5 and y < 3)
        if rim:
            return shade(RIM, grain * 0.5 - (10 if face != "top" else 0))
        if face == "top" and y > 3.5 and ax < 2 and -2.5 < z < -1.5:
            return shade(mix(SHIELD, GLINT, 0.55), grain * 0.3)         # a soft shine in the middle
        return shade(SHIELD, grain * 0.8 + (6 if face == "top" else -8))
    # ---- the wing cases
    if face == "bottom":
        return shade(BELLY, -18)
    k = WING
    if face == "top":
        k = shade(WING, 6 + (y - 3) * 8)
        if ax < 0.5 and y > 3.5:
            k = shade(k, -34)                                           # the line where the two wing cases meet
        elif ax < 1 and y < 3.5:
            k = shade(k, -34)
        elif (int(ax * 2) % 3 == 0) and z > 1:
            k = shade(k, -7)                                            # fine veins along the wings
        # the big shine: a bright streak along each wing case with a white-hot spot at its front end
        if y > 3.5 and 0.5 < z < 5.5 and 1 < ax < 2:
            k = GLINT_HOT if z < 1.5 else mix(k, GLINT, 0.8 if z < 3.5 else 0.45)
        if z > 7:
            k = shade(k, -10 - (z - 7) * 5)                             # darker towards the tip
        if y < 3.5 and ax > 3:
            k = shade(k, -12)                                           # and along the outer edges
    elif face == "side":
        k = shade(WING_DARK, (y - 2) * 10)
    elif face == "back":
        k = shade(WING_DARK, -4)
    elif face == "front":
        k = shade(WING_DARK, 4)
    return shade(k, grain)


SKIN_WIDTH = 64


def make():
    b = bones()
    height = model.layout(b, SKIN_WIDTH)
    return b, bosses_gen.paint(b, SKIN_WIDTH, height, colour)


# ================================================================ moves
STEP = 90.0          # leg speed while running (bigger = more of a blur). The game's walk counter runs about 6 a block here,
#                      so 90 = one and a half steps a block: about 6 steps a second coming at you, 12 running away


def animations():
    swing = f"math.sin(q.anim_time * {STEP}) * 26"
    legs = {}
    for i in range(1, 4):
        for side in "rl":
            # two triangles of legs take turns, like a real insect: r1 l2 r3 together, then l1 r2 l3
            sign = 1 if (side == "r") == (i % 2 == 1) else -1
            legs[f"leg_{side}{i}"] = {"rotation": [0, f"{sign} * {swing}", 0]}
    wave = "math.sin(q.life_time * 260) * 9"
    wave2 = "math.sin(q.life_time * 260 - 70) * 12"
    return {"format_version": "1.8.0", "animations": {
        # a quick scuttle: legs a blur, the body sways a little from side to side
        "animation.ants.cockroach.walk": {"loop": True, "anim_time_update": "q.modified_distance_moved * 1.5", "bones": {
            **legs, "body": {"rotation": [0, f"math.sin(q.anim_time * {STEP}) * 3", 0]}}},
        # the feelers are never still
        "animation.ants.cockroach.idle": {"loop": True, "bones": {
            "feeler_r": {"rotation": [wave, f"-({wave2})", 0]}, "feeler_l": {"rotation": [f"-({wave})", wave2, 0]},
            "feeler_r2": {"rotation": [0, f"-({wave})", 0]}, "feeler_l2": {"rotation": [0, wave, 0]},
            "tail_r": {"rotation": [0, "math.sin(q.life_time * 180) * 6", 0]}, "tail_l": {"rotation": [0, "-math.sin(q.life_time * 180) * 6", 0]}}},
        "animation.ants.cockroach.look": {"loop": True, "bones": {"head": {"rotation": [0, "math.clamp(q.target_y_rotation, -20, 20)", 0]}}},
        # the bite: a quick jab forward with the head
        "animation.ants.cockroach.bite": {"loop": False, "animation_length": 0.25, "bones": {
            "head": {"position": {"0.0": [0, 0, 0], "0.1": [0, 0, -1.5], "0.25": [0, 0, 0]}},
            "shield": {"rotation": {"0.0": [0, 0, 0], "0.1": [8, 0, 0], "0.25": [0, 0, 0]}}}},
        # scared: feelers laid flat back along the body, head down
        "animation.ants.cockroach.scared": {"loop": True, "bones": {
            "feeler_r": {"rotation": [14, 120, 0]}, "feeler_l": {"rotation": [14, -120, 0]},
            "feeler_r2": {"rotation": [0, -20, 0]}, "feeler_l2": {"rotation": [0, 20, 0]},
            "shield": {"rotation": [6, 0, 0]}}},
    }}


def animation_controllers():
    walk = {"walk": "q.modified_move_speed"}
    return {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.ants.cockroach": {
            "initial_state": "default", "states": {
                "default": {"animations": ["idle", walk],
                            "transitions": [{"scared": "q.property('ants:scared')"}, {"bite": "v.attack_time > 0"}], "blend_transition": 0.1},
                "bite": {"animations": ["idle", walk, "bite"],
                         "transitions": [{"scared": "q.property('ants:scared')"}, {"default": "q.all_animations_finished && v.attack_time <= 0"}],
                         "blend_transition": 0.1},
                "scared": {"animations": [walk, "scared"],
                           "transitions": [{"default": "!q.property('ants:scared')"}], "blend_transition": 0.15}}}}}


def client():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ROACH, "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/ants/cockroach"},
        "geometry": {"default": "geometry.ants.cockroach"},
        "spawn_egg": {"base_color": EGG[0], "overlay_color": EGG[1]},
        "scripts": {"animate": ["look", "moves"]},     # (the game sets v.attack_time while a mob swings at something)
        "animations": {"idle": "animation.ants.cockroach.idle", "walk": "animation.ants.cockroach.walk",
                       "look": "animation.ants.cockroach.look", "bite": "animation.ants.cockroach.bite",
                       "scared": "animation.ants.cockroach.scared", "moves": "controller.animation.ants.cockroach"},
        "render_controllers": ["controller.render.ants.cockroach"]}}}


def write(BP, RP, write_json, write_text):
    b, skin = make()
    write_json(BP / "entities/cockroach.json", behavior())
    write_json(RP / "models/entity/cockroach.geo.json", geometry("cockroach", b, skin, (2, 1)))
    (RP / "textures/ants").mkdir(parents=True, exist_ok=True)
    skin.save(RP / "textures/ants/cockroach.png")
    write_json(RP / "entity/cockroach.entity.json", client())
    write_json(RP / "animations/ants_cockroach.animation.json", animations())
    write_json(RP / "animation_controllers/ants_cockroach.animation_controllers.json", animation_controllers())
    write_json(RP / "render_controllers/ants_cockroach.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.ants.cockroach": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                             "textures": ["Texture.default"],
                                             # the crumb in its mouth only shows while it carries food
                                             "part_visibility": [{"*": True}, {"crumb": "q.property('ants:carry')"}]}}})


# ================================================================ pictures without the game
def preview(out_dir):
    """cockroach.png: five views, a running step, scared (feelers back) with a crumb, and the skin. -> list of files"""
    from pathlib import Path
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    b, skin = make()
    b = slim(b)
    plain = [x for x in b if x["name"] != "crumb"]           # (the crumb is hidden unless it carries something)
    w, h = 460, 340
    zoom = 15.0
    sheet = Image.new("RGBA", (w * 4, h * 2), (255, 255, 255, 255))
    for n, view in enumerate(bosses_gen.VIEWS):
        sheet.paste(bosses_gen.render(plain, skin, view, (w, h), 10.0 if view == "top" else zoom, ground=0.42 if view == "top" else 0.75), ((n % 4) * w, (n // 4) * h))
    step = {f"leg_{side}{i}": (0, (26 if (side == "r") == (i % 2 == 1) else -26), 0) for i in (1, 2, 3) for side in "rl"}
    sheet.paste(bosses_gen.render(plain, skin, "top", (w, h), 10.0, step, ground=0.42), (w, h))
    scared = {"feeler_r": (14, 120, 0), "feeler_l": (14, -120, 0), "feeler_r2": (0, -20, 0), "feeler_l2": (0, 20, 0), "shield": (6, 0, 0)}
    sheet.paste(bosses_gen.render(b, skin, "three_quarter", (w, h), zoom, scared, ground=0.75), (2 * w, h))
    sheet.paste(skin.resize((skin.width * 4, skin.height * 4), Image.NEAREST), (3 * w + 20, h + 20))
    sheet.save(out_dir / "cockroach.png")
    return [out_dir / "cockroach.png"]
