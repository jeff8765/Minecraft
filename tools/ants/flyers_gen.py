"""The flyers: the BEE and the FLIES, two enemies that fly.
Loaded by tools/make_ants.py; when and where they turn up is scripts/bees.js (the B block at its top)
and scripts/flies.js (the F and SMELL blocks).

THE BEE (ants:bee): a big fuzzy yellow-and-black bee, bigger than any ant. It buzzes about its flowers and
leaves everybody alone. Hit it, or crowd it for too long, and it turns ANGRY: its eyes go red, it calls the
other bees near it and dives at you to STING (a little damage and a short Poison). After a sting it is worn
out: it flies off to rest for a few seconds and then calms down (it does not die, as the game's own bees do),
and for a while after that it has had enough: it does not come when another bee calls.
A calm bee is not a monster, so your colony's ants leave it alone; an angry or resting one is, so they fight it
and beating it pays Ant Points. Now and then a beaten bee leaves a piece of honeycomb (food for the colony).

THE FLIES (ants:fly): small, quick and weak. They come in little swarms to wherever it smells: a mess in the
nest, the rubbish pile, the food pile, a picnic, a restaurant tray, a composter, rotten flesh on the ground.
They flit about, pester anybody close (a nibble of half a heart every couple of seconds for the whole swarm,
never below 3 hearts) and nibble the colony's food pile (both in scripts/flies.js). One bite swats one.

Made here:
    - how they behave (behavior_pack/entities/bee.json, fly.json)
    - how they look: models, painted skins (the bee has a second, red-eyed "angry" skin), see-through wings,
      moves (wing buzz, the sting, the nibble), spawn eggs
    - their names, the bee's honeycomb drop
    - scripts/flyers_table.js: the block lists the scripts share with the entity files (flowers, smelly blocks)

Pictures without the game: python tools/preview_ant_flyers.py <folder>

Model space as for the ants and bosses: 16 pixels = 1 block, y is up, they face -z.
"""
import json
import math

from PIL import Image, ImageDraw

from . import bosses_gen, entities, model
from .model import hexc, shade, mix

# ---------------------------------------------------------------- things you can tune: the bee
BEE = "ants:bee"
BEE_HEALTH = 14            # an average ant (bites for 4) needs 4 bites
BEE_STING = 2              # damage of one sting (1 heart); the Poison on top is in scripts/bees.js (B.POISON)
BEE_ANTS_TAKE = 0.5        # your colony's worker ants are tough little fighters: a sting does them only this much of the
#                            damage (1 = all of it). MEASURED with a sting of 3 and all of it: three weaver workers beat
#                            a bee in 70 seconds, but one of them took three stings and was lost
BEE_SIZE = 0.8             # 0.8 = about 1 block long and half a block fat (a weaver ant is 0.6 long, a bullet ant 1.0)
BEE_SPEED = 0.3            # how fast it gets about (the game's own bee: 0.3)
BEE_DIVE = 1.5             # x speed while it dives at somebody to sting
BEE_ANGRY_FOR = 20         # seconds: a bee that cannot get at you gives up and calms down after this long
BEE_CALLS = 10             # blocks: an angry bee calls every bee this close to help (a bee that has just stung has had
#                            enough for a while and does not come: B.ENOUGH in scripts/bees.js)
BEE_SEES = 10              # blocks: a bee made angry by crowding goes for the nearest player this close
BEE_REST = 6               # seconds it rests after a sting before it is calm again
BEE_FLOWERS = 8            # blocks: how far (sideways) a calm bee looks for a flower to visit
BEE_HOME = 12              # blocks: a bee stays about this close to where it turned up
BEE_REACH = 0.8            # blocks: how far the sting reaches
BEE_HIGH = [0.5, 1.5]      # blocks above the ground it likes to hover (low: an ant is tiny, and has to be able to get at it)
HONEY_DROP = 0.4           # chance (0-1) that a beaten bee leaves a piece of honeycomb
HONEY_ITEM = "minecraft:honeycomb"   # (worth 5 food at the food pile: FOOD_VALUES in scripts/colony.js)
BEE_EGG = ("#f2bd1d", "#2a1d12")     # spawn egg: base colour, spots
# ---------------------------------------------------------------- things you can tune: the flies
FLY = "ants:fly"
FLY_HEALTH = 2             # one bite from any ant swats it
FLY_NIBBLE = 1             # damage of one nibble at an ANT that swats at it (how flies pester PLAYERS: the F block
#                            of scripts/flies.js - their own nibbles never hurt a player, see extend_player below)
FLY_NIBBLE_EVERY = 3.0     # seconds between one fly's nibbles
FLY_SIZE = 0.4             # the model is built big (for detail) and shrunk: 0.4 = about 0.4 blocks long
FLY_BOX = (0.45, 0.4)      # its hit box (wide, high): a bit bigger than it looks, so it is easy to swat
FLY_SPEED = 0.4            # quick
FLY_SEES = 5               # blocks: how close you have to be before a fly comes to nibble you
FLY_SMELLS = 10            # blocks: how far (sideways) a fly smells a mess, food or rubbish
FLY_HOME = 8               # blocks: a fly stays about this close to where the swarm turned up
FLY_REACH = 0.6            # blocks: how far the nibble reaches
FLY_HIGH = [0.3, 1.2]      # blocks above the ground it likes to flit
FLY_EGG = ("#3b3f46", "#c0281e")
# ----------------------------------------------------------------------------------------

BEE_LOOT = "loot_tables/ants/bee.json"
BEE_FAMILY_CALM = ["big_bee", "arthropod", "mob"]                 # not a monster: your ants leave a calm bee alone
BEE_FAMILY_ANGRY = ["big_bee", "monster", "arthropod", "mob"]     # angry or resting: your ants fight it, beating it pays
FLY_FAMILY = ["fly", "pest", "monster", "arthropod", "mob"]
MOOD = {"calm": 0, "angry": 1, "resting": 2}                      # the bee's minecraft:variant (scripts read it, the skin follows it)
STING_MOVE = "animation.ants.bee.sting"       # (scripts/bees.js plays this one by name when a sting lands)
NIBBLE_MOVE = "animation.ants.fly.nibble"     # (scripts/flies.js, when a nibble lands)
LANG = ["entity.ants:bee.name=Bee", "item.spawn_egg.entity.ants:bee.name=Bee Spawn Egg",
        "entity.ants:fly.name=Fly", "item.spawn_egg.entity.ants:fly.name=Fly Spawn Egg"]

# what a bee visits (and where bees turn up: scripts/bees.js). Every small flower, the tall ones, blossom.
FLOWERS = ["minecraft:" + f for f in (
    "dandelion", "poppy", "blue_orchid", "allium", "azure_bluet", "red_tulip", "orange_tulip", "white_tulip", "pink_tulip",
    "oxeye_daisy", "cornflower", "lily_of_the_valley", "sunflower", "lilac", "rose_bush", "peony", "torchflower",
    "pink_petals", "wildflowers", "flowering_azalea", "azalea_leaves_flowered")]
HIVES = ["minecraft:bee_nest", "minecraft:beehive"]
# what flies come to: block -> which line of the SMELL table in scripts/flies.js says how much it smells
SMELLY = {"ants:mess": "mess", "ants:rubbish_pile": "rubbish", "ants:food_pile": "pile", "ants:picnic": "picnic",
          "ants:picnic_plate": "picnic",     # (the Big Picnic's plates, scripts/bigpicnic.js)
          "minecraft:composter": "composter"}
SMELLY_ITEMS = {"minecraft:rotten_flesh": "rotten"}     # lying on the ground


def smelly_blocks():
    """SMELLY plus every restaurant tray (the tray blocks are made by restaurants_gen.py from the meals table)."""
    out = dict(SMELLY)
    try:
        from . import meals
        for m in meals.MEALS:
            key = m["key"] if isinstance(m, dict) else m[0]
            out[f"ants:tray_{key}"] = "tray"
    except Exception:
        pass
    try:                                   # (the trays of the other kinds of restaurant: Billy Bob's shrimp...)
        from . import restaurants
        for kind in restaurants.KINDS:
            for tray in kind["trays"]:
                out[f"ants:tray_{tray['meal']}"] = "tray"
    except Exception:
        pass
    return out


# ================================================================ behavior
def _family(name, yes=True):
    return {"test": "is_family", "subject": "other", "operator": "==" if yes else "!=", "value": name}


def _fly_parts(speed):
    """What every flyer needs to stay in the air (the same parts the game's own bee has)."""
    return {
        "minecraft:movement": {"value": speed},
        "minecraft:flying_speed": {"value": round(speed / 2, 3)},
        "minecraft:navigation.hover": {"can_path_over_water": True, "can_sink": False, "can_pass_doors": False,
                                       "can_path_from_air": True, "avoid_water": True, "avoid_damage_blocks": True, "avoid_sun": False},
        "minecraft:movement.hover": {},
        "minecraft:jump.static": {},
        "minecraft:can_fly": {},
        "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
        "minecraft:damage_sensor": {"triggers": [entities.NO_FALL]},
        "minecraft:nameable": {},
        "minecraft:conditional_bandwidth_optimization": {},
        "minecraft:behavior.float": {"priority": 0},
    }


def bee_behavior():
    mood = "is_variant"
    groups = {
        # CALM (MEASURED: taking a group away does not bring back the family and variant written under "components",
        # the bee is left with no family at all - so being calm is a group of its own, put on again every time)
        "ants:calm": {
            "minecraft:variant": {"value": MOOD["calm"]},
            "minecraft:type_family": {"family": BEE_FAMILY_CALM},
        },
        # ANGRY: red eyes, a monster now (colony ants fight it), it calls the bees near it and dives to sting ONCE
        "ants:angry": {
            "minecraft:variant": {"value": MOOD["angry"]},
            "minecraft:type_family": {"family": BEE_FAMILY_ANGRY},
            "minecraft:angry": {"duration": BEE_ANGRY_FOR, "broadcast_anger": True, "broadcast_range": BEE_CALLS,
                                "broadcast_anger_when_dying": False,
                                "calm_event": {"event": "ants:calm", "target": "self"}},
            "minecraft:behavior.melee_box_attack": {"priority": 2, "attack_once": True, "speed_multiplier": BEE_DIVE,
                                                    "track_target": True, "horizontal_reach": BEE_REACH,
                                                    "on_attack": {"event": "ants:stung", "target": "self"}},
            # (a bee made angry by crowding has nobody who hit it: it picks the nearest player)
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 3, "must_see": True, "within_radius": float(BEE_SEES),
                "entity_types": [{"filters": _family("player"), "max_dist": BEE_SEES}]},
        },
        # RESTING after a sting: it flies off, worn out, and is calm again when the timer runs out
        "ants:resting": {
            "minecraft:variant": {"value": MOOD["resting"]},
            "minecraft:type_family": {"family": BEE_FAMILY_ANGRY},
            "minecraft:behavior.panic": {"priority": 1, "speed_multiplier": 1.25, "force": True},
            "minecraft:timer": {"looping": False, "time": BEE_REST, "time_down_event": {"event": "ants:rested", "target": "self"}},
        },
    }
    def switch(mood):
        return {"remove": {"component_groups": [g for g in groups if g != f"ants:{mood}"]}, "add": {"component_groups": [f"ants:{mood}"]}}
    events = {
        # it has somebody to go for: it was hit, or an angry bee near it called. scripts/bees.js hears this and
        # answers with ants:angry - or with ants:shrug, when the bee has stung a moment ago and has had enough
        "ants:provoked": {},
        "ants:shrug": {"reset_target": {}},
        # (scripts/bees.js sends this one, also for a bee that was crowded.) A resting bee stays resting.
        "ants:angry": {"sequence": [{"filters": {"test": mood, "subject": "self", "operator": "!=", "value": MOOD["resting"]},
                                     **switch("angry")}]},
        "ants:stung": {"sequence": [switch("resting"), {"reset_target": {}}]},
        # it could not get at anybody for BEE_ANGRY_FOR seconds
        "ants:calm": {"sequence": [switch("calm"), {"reset_target": {}}]},
        # rested: calm again, and whoever it was after is forgotten. (MEASURED: when "still has a target" made it
        # angry again here, a player was stung twice by a friend of the bee they had hit: the call for help reaches
        # a resting bee too and gives it a target)
        "ants:rested": {"sequence": [switch("calm"), {"reset_target": {}}]},
    }
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": BEE, "spawn_category": "creature", "is_spawnable": True, "is_summonable": True},
        "components": {
            **_fly_parts(BEE_SPEED),
            "minecraft:type_family": {"family": BEE_FAMILY_CALM},
            "minecraft:variant": {"value": MOOD["calm"]},
            "minecraft:collision_box": {"width": round(0.7 * BEE_SIZE, 3), "height": round(0.6 * BEE_SIZE, 3)},
            "minecraft:scale": {"value": BEE_SIZE},
            "minecraft:health": {"value": BEE_HEALTH, "max": BEE_HEALTH},
            "minecraft:attack": {"damage": BEE_STING},
            "minecraft:follow_range": {"value": 24},
            "minecraft:home": {"restriction_type": "random_movement", "restriction_radius": BEE_HOME},
            "minecraft:despawn": {"despawn_from_distance": {"min_distance": 32, "max_distance": 64}},
            "minecraft:loot": {"table": BEE_LOOT},
            "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 2 : 0"},
            "minecraft:on_target_acquired": {"event": "ants:provoked", "target": "self"},
            "minecraft:behavior.hurt_by_target": {"priority": 1},
            # calm: from flower to flower (it hangs over each one for a moment), never far from home
            "minecraft:behavior.move_to_block": {
                "priority": 6, "tick_interval": 1, "start_chance": 0.5, "search_range": BEE_FLOWERS, "search_height": 4,
                "goal_radius": 1.0, "stay_duration": 6.0, "target_selection_method": "random", "target_offset": [0, 0.2, 0],
                "target_blocks": FLOWERS},
            "minecraft:behavior.move_towards_home_restriction": {"priority": 7},
            "minecraft:behavior.random_hover": {"priority": 8, "xz_dist": 6, "y_dist": 3, "y_offset": -1, "interval": 1,
                                                "hover_height": BEE_HIGH},
            "minecraft:behavior.look_at_player": {"priority": 9, "look_distance": 6.0},
        },
        "component_groups": groups,
        "events": events,
    }}


def fly_behavior():
    return {"format_version": entities.FORMAT, "minecraft:entity": {
        "description": {"identifier": FLY, "spawn_category": "monster", "is_spawnable": True, "is_summonable": True},
        "components": {
            **_fly_parts(FLY_SPEED),
            "minecraft:type_family": {"family": FLY_FAMILY},
            "minecraft:collision_box": {"width": FLY_BOX[0], "height": FLY_BOX[1]},
            "minecraft:scale": {"value": FLY_SIZE},
            "minecraft:health": {"value": FLY_HEALTH, "max": FLY_HEALTH},
            "minecraft:attack": {"damage": FLY_NIBBLE},
            "minecraft:follow_range": {"value": 12},
            "minecraft:home": {"restriction_type": "random_movement", "restriction_radius": FLY_HOME},
            # gone again when nobody is near (flies never pile up in a world)
            "minecraft:despawn": {"despawn_from_distance": {"min_distance": 24, "max_distance": 48}},
            "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 1 : 0"},
            "minecraft:behavior.hurt_by_target": {"priority": 1},
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 2, "must_see": True, "reselect_targets": True, "within_radius": float(FLY_SEES),
                "entity_types": [{"filters": _family("player"), "max_dist": FLY_SEES}]},
            "minecraft:behavior.melee_box_attack": {"priority": 3, "speed_multiplier": 1.0, "track_target": True,
                                                    "horizontal_reach": FLY_REACH, "cooldown_time": FLY_NIBBLE_EVERY},
            # to the smell: a mess, the rubbish, food. It hangs over it for a moment, then flits off and comes back
            "minecraft:behavior.move_to_block": {
                "priority": 5, "tick_interval": 1, "start_chance": 0.5, "search_range": FLY_SMELLS, "search_height": 6,
                "goal_radius": 1.2, "stay_duration": 2.0, "target_selection_method": "random", "target_offset": [0, 0.1, 0],
                "target_blocks": sorted(smelly_blocks())},
            "minecraft:behavior.move_towards_home_restriction": {"priority": 6},
            # (short hops, a new one every moment: that is the flitting)
            "minecraft:behavior.random_hover": {"priority": 7, "xz_dist": 3, "y_dist": 2, "y_offset": -1, "interval": 1,
                                                "hover_height": FLY_HIGH},
        },
    }}


def extend_player(ent):
    """A fly's own nibble never hurts a player. scripts/flies.js does the pestering instead: one nibble for the
    whole swarm every few seconds, and never below three hearts. (MEASURED: a swarm of three flies left to bite
    by themselves took 11 health in 20 seconds; and a damage_sensor filter on the player's own health -
    actor_health - did not hold a nibble back.)"""
    spared = {"on_damage": {"filters": {"test": "is_family", "subject": "other", "value": "fly"}}, "deals_damage": "no"}
    holders = [ent["components"]] + [g for name, g in ent["component_groups"].items() if name == "ants:human" or name.startswith("ants:sp_")]
    for group in holders:
        sensor = group.setdefault("minecraft:damage_sensor", {"triggers": []})
        triggers = sensor["triggers"] if isinstance(sensor["triggers"], list) else [sensor["triggers"]]
        sensor["triggers"] = list(triggers) + [spared]


def extend_ant(ent):
    """Colony ants take only part of a bee sting (BEE_ANTS_TAKE)."""
    soft = {"on_damage": {"filters": {"test": "is_family", "subject": "other", "value": "big_bee"}},
            "damage_multiplier": BEE_ANTS_TAKE}
    for name, group in ent["component_groups"].items():
        if name.startswith("ants:colony_") and "minecraft:damage_sensor" in group:
            group["minecraft:damage_sensor"]["triggers"] = list(group["minecraft:damage_sensor"]["triggers"]) + [soft]


def bee_loot():
    """Now and then a beaten bee leaves a piece of honeycomb."""
    weight = round(HONEY_DROP * 100)
    return {"pools": [{"rolls": 1, "entries": [
        {"type": "item", "name": HONEY_ITEM, "weight": weight},
        {"type": "empty", "weight": 100 - weight}]}]}


def table_js():
    def const(name, value, note=""):
        return f"export const {name} = {json.dumps(value)};" + (f" // {note}" if note else "")
    return "\n".join([
        "// MADE BY tools/make_ants.py from tools/ants/flyers_gen.py - change it there, not here.",
        const("BEE", BEE), const("FLY", FLY),
        const("MOOD", MOOD, "the bee's minecraft:variant"),
        const("FLOWERS", FLOWERS, "what bees visit"),
        const("HIVES", HIVES),
        const("SMELLY", smelly_blocks(), "block -> line of the SMELL table in flies.js"),
        const("SMELLY_ITEMS", SMELLY_ITEMS, "lying on the ground"),
        const("STING_MOVE", STING_MOVE), const("NIBBLE_MOVE", NIBBLE_MOVE),
        const("BEE_REST", BEE_REST, "seconds a bee rests after a sting"),
        const("HONEY_ITEM", HONEY_ITEM)]) + "\n"


# ================================================================ the bee's model
BEE_LEGS = (-2.0, 0.0, 2.0)       # z of the three pairs of legs
WING_SWEEP = (-30, -55)           # degrees the front and the back pair of wings are swept back


def bee_bones():
    """A round, fuzzy bumblebee: a small dark head with big shiny eyes and two feelers, a fluffy yellow chest,
    a fat striped back end with a stinger, two pairs of see-through wings, six little legs hanging down."""
    s, cube = bosses_gen.Shape(), bosses_gen.Shape.cube
    s.bone("bee", None, (0, 0, 0))
    s.bone("body", "bee", (0, 6, 0), cubes=[
        cube((-3, 3, -3), (6, 6, 5), "chest"),
        cube((-4, 2, -2), (8, 8, 3), "fuzz")])              # a thick ruff of fluff round the chest
    s.bone("head", "body", (0, 6, -3), cubes=[
        cube((-3, 3, -7), (6, 5, 4), "head"),
        cube((-4, 4, -7), (1, 3, 3), "eye"), cube((3, 4, -7), (1, 3, 3), "eye"),     # big eyes, sticking out a bit
        cube((-1, 2, -7), (2, 1, 2), "mouth")])
    for side, sx in (("r", -1), ("l", 1)):
        s.bone(f"feeler_{side}", "head", (sx * 1.5, 8, -6), (-30, sx * 22, 0), cubes=[
            cube((sx * 1.5 - 0.5, 7.5, -9), (1, 1, 3), "feeler"),
            cube((sx * 1.5 - 0.5, 6.5, -9), (1, 1, 1), "feeler_tip")])        # the bent tip
    # the back end is its own bone: it curls under for the sting
    s.bone("abdomen", "body", (0, 7, 2), cubes=[
        cube((-4, 2, 2), (8, 7, 7), "abdomen"),
        cube((-3, 3, 9), (6, 5, 2), "abdomen")])
    s.bone("stinger", "abdomen", (0, 5, 11), cubes=[
        cube((-0.5, 4.5, 11), (1, 1, 3), "stinger")])
    # wings: a big front pair and a small back pair, lying out and back from the top of the chest
    for side, sx in (("r", -1), ("l", 1)):
        x0 = 1.5 if sx > 0 else -11.5
        s.bone(f"wing_{side}", "body", (sx * 1.5, 9, -1), (0, sx * WING_SWEEP[0], sx * 14), cubes=[
            cube((x0, 9, -3), (10, 1, 5), "wing")])
        x1 = 1.5 if sx > 0 else -8.5
        s.bone(f"wing2_{side}", "body", (sx * 1.5, 9, 1), (0, sx * WING_SWEEP[1], sx * 6), cubes=[
            cube((x1, 8.6, 0), (7, 1, 4), "wing2")])
    for i, z in enumerate(BEE_LEGS):
        for side, sx in (("r", -1), ("l", 1)):
            x = sx * 2 - 0.5
            s.bone(f"leg_{side}{i + 1}", "body", (sx * 2, 3, z), (18, 0, sx * -16), cubes=[
                cube((x, 0.5, z - 0.5), (1, 3, 1), "legs"),
                cube((x, -0.5, z - 1.5), (1, 1, 2), "feet")])
    return s.bones


B_YELLOW, B_LIGHT, B_AMBER = hexc("f5c21b"), hexc("ffe36e"), hexc("d9960a")
B_BLACK, B_SOFT, B_BROWN = hexc("2a1d12"), hexc("4d3822"), hexc("6b4a22")
B_CREAM, B_EYE, B_EYE_ANGRY = hexc("fff3c4"), hexc("120c08"), hexc("d21f1f")
WING, WING_VEIN, WING_EDGE = (226, 238, 255, 105), (150, 176, 214, 200), (120, 150, 196, 225)


def _wing(face, u, v, long, wide):
    """A see-through wing. u = 0..1 from the root out to the tip, v = 0..1 from its front edge to its back edge.
    Rounded at the tip (the corners are cut away), an outline, and veins."""
    if face in ("top", "bottom"):
        du, dv = (u - 0.45) / 0.56, (v - 0.5) / 0.52
        r = du * du + dv * dv
        if r > 1.0:
            return (0, 0, 0, 0)
        if r > 0.72 or v < 0.5 / wide:
            return WING_EDGE
        if abs(v - 0.5) < 0.5 / wide or (int(u * long) % 3 == 1 and 0.2 < v < 0.8):
            return WING_VEIN
        return WING
    return WING_EDGE if 0.15 < u < 0.8 and 0.2 < v < 0.8 else (0, 0, 0, 0)


def bee_colour(angry=False):
    def colour(part, face, x, y, z):
        ax = abs(x)
        fluff = (bosses_gen.speck(x, y, z, 5) - 0.5) * 34          # fuzz: every pixel a bit lighter or darker
        grain = (bosses_gen.speck(x, y, z, 9) - 0.5) * 10
        if part == "wing":
            return _wing(face, (ax - 1.5) / 10, (z + 3) / 5, 10, 5)
        if part == "wing2":
            return _wing(face, (ax - 1.5) / 7, z / 4, 7, 4)
        if part == "stinger":
            return shade(B_BLACK if z < 13 else B_BROWN, grain)
        if part in ("legs", "feet"):
            return shade(B_BLACK if part == "legs" else B_SOFT, grain + (8 if face == "top" else 0))
        if part == "feeler":
            return shade(B_BLACK, grain + 6)
        if part == "feeler_tip":
            return shade(B_SOFT, grain + 10)
        if part == "mouth":
            return shade(B_BROWN, grain - 10)
        if part == "eye":
            # big shiny eyes on the sides of the head (red when it is angry, with a dark brow along the top)
            if angry:
                if y > 6:
                    return shade(B_BLACK, grain)
                return shade(B_EYE_ANGRY, (y - 5) * 14 + grain)
            if face == "side" and y > 6 and z < -5:
                return hexc("ffffff")                               # a white sparkle
            return shade(B_EYE, (y - 4) * 7)
        if part == "head":
            # a fuzzy golden face; the eyes wrap round onto the front of it
            if face == "front":
                if 4 < y < 7 and ax > 1.5:
                    if angry:
                        return shade(B_BLACK, grain) if y - 5.2 > (3 - ax) * 0.9 else shade(B_EYE_ANGRY, (y - 5) * 14)   # slanting brows
                    return hexc("ffffff") if (y > 6 and ax < 2.5) else shade(B_EYE, (y - 4) * 7)
                if y < 4:
                    return shade(B_BROWN if ax < 1.5 else B_AMBER, fluff * 0.4 - 6)
                return shade(B_YELLOW, fluff * 0.7)
            if face == "top":
                return shade(B_LIGHT if z > -6 else B_YELLOW, fluff * 0.7)
            if face == "bottom":
                return shade(B_BROWN, grain - 8)
            return shade(B_YELLOW if y > 4 else B_AMBER, fluff * 0.7)
        if part == "fuzz":
            # the ruff: bright, fluffy yellow, lighter on top
            if face == "bottom":
                return shade(B_AMBER, fluff * 0.6 - 16)
            k = mix(B_YELLOW, B_LIGHT, max(0.0, min(1.0, (y - 4) / 6)))
            if face == "top":
                k = B_LIGHT
            return shade(k, fluff)
        if part == "chest":
            if face == "bottom":
                return shade(B_SOFT, grain - 6)
            if z > 0.5 and face in ("top", "side"):
                return shade(B_BLACK, fluff * 0.3)                  # a black band behind the ruff
            return shade(B_YELLOW, fluff)
        # ---- the back end: yellow and black stripes across it right to the black tip, a paler belly
        stripe = z
        if face == "back":
            return shade(B_BLACK, fluff * 0.3)
        if face == "front":
            return shade(B_BLACK, grain)
        black = (3.5 <= stripe < 5.5) or (7.5 <= stripe < 9.0) or stripe >= 10.0
        k = B_BLACK if black else B_YELLOW
        if face == "bottom":
            k = shade(mix(k, B_AMBER, 0.35) if not black else B_SOFT, -10)
        elif face == "top" and not black:
            k = mix(k, B_LIGHT, 0.45)
        elif face == "side" and not black:
            k = shade(k, (y - 5) * 5)
        return shade(k, fluff * (0.35 if black else 0.7))
    return colour


# ================================================================ the fly's model
FLY_LEGS = ((-2.0, -34), (0.5, 0), (2.5, 38))       # (z of the hip, degrees it points backwards)
FLY_WING_SPLAY = 26                                 # degrees each wing is turned out from the body


def fly_bones():
    """A housefly: two huge red eyes that are most of its head, a grey striped chest, a short hairy back end,
    two clear wings swept back in a V, six thin hairy legs."""
    s, cube = bosses_gen.Shape(), bosses_gen.Shape.cube
    s.bone("fly", None, (0, 0, 0))
    s.bone("body", "fly", (0, 7, 0), cubes=[
        cube((-3, 4, -3), (6, 6, 6), "chest")])
    s.bone("head", "body", (0, 7, -3), cubes=[
        cube((-2, 4, -6), (4, 5, 3), "head"),
        cube((-5, 5, -7), (3, 5, 4), "eye"), cube((2, 5, -7), (3, 5, 4), "eye"),      # huge red eyes
        cube((-1, 6, -7), (2, 2, 1), "face"),
        cube((-0.5, 2, -6.5), (1, 2, 1), "mouth")])                                    # its little sucker
    for side, sx in (("r", -1), ("l", 1)):
        s.bone(f"feeler_{side}", "head", (sx * 0.5, 8, -7), (-20, sx * 25, 0), cubes=[
            cube((sx * 0.5 - 0.5 + (sx - 1) * 0.0, 7.5, -9), (1, 1, 2), "feeler")])
    s.bone("abdomen", "body", (0, 7, 3), cubes=[
        cube((-3, 4, 3), (6, 5, 5), "abdomen"),
        cube((-2, 4, 8), (4, 4, 2), "abdomen")])
    for side, sx in (("r", -1), ("l", 1)):
        # long wings lying back along the body and out to the side: a V seen from above
        x0 = 0.5 if sx > 0 else -5.5
        s.bone(f"wing_{side}", "body", (sx * 1.5, 10, -1), (-8, sx * FLY_WING_SPLAY, sx * 10), cubes=[
            cube((x0, 10, -2), (5, 1, 12), "wing")])
    for i, (z, yaw) in enumerate(FLY_LEGS):
        for side, sx in (("r", -1), ("l", 1)):
            hip = (sx * 3, 4.5, z)
            x0 = hip[0] if sx > 0 else hip[0] - 3
            foot = hip[0] + sx * 2 if sx > 0 else hip[0] - 3
            s.bone(f"leg_{side}{i + 1}", "body", hip, (0, sx * yaw, sx * -14), cubes=[
                cube((x0, 4, z - 0.5), (3, 1, 1), "legs"),
                cube((foot, 1, z - 0.5), (1, 3, 1), "shins")])
    return s.bones


F_GREY, F_DARK, F_STRIPE = hexc("4a4f58"), hexc("26282d"), hexc("8d939c")
F_BACK, F_BAND, F_BELLY = hexc("1f4a55"), hexc("58a7ad"), hexc("6f7468")      # a shiny blue-green back end (a bluebottle)
F_EYE, F_EYE_DARK, F_EYE_LIGHT = hexc("c8261c"), hexc("7d130e"), hexc("ff8f7d")
F_LEG, F_HAIR, F_FACE = hexc("1b1b1f"), hexc("7b7b84"), hexc("cdbd8e")
F_WING, F_VEIN, F_WEDGE = (232, 240, 248, 96), (120, 134, 160, 190), (92, 106, 134, 225)


def _fly_wing(face, u, v):
    """u = 0..1 across the wing (0 = the edge next to the body), v = 0..1 from the root back to the tip."""
    if face not in ("top", "bottom"):
        return F_WEDGE if 0.2 < v < 0.8 else (0, 0, 0, 0)
    du, dv = (u - 0.5) / 0.56, (v - 0.47) / 0.55
    r = du * du + dv * dv
    if r > 1.0:
        return (0, 0, 0, 0)
    if r > 0.74:
        return F_WEDGE
    if abs(u - 0.5) < 0.11 or (abs(v - 0.62) < 0.045 and u > 0.5):
        return F_VEIN
    return F_WING


def fly_colour(part, face, x, y, z):
    ax = abs(x)
    grain = (bosses_gen.speck(x, y, z, 3) - 0.5) * 12
    hairy = bosses_gen.speck(x, y, z, 17) > 0.72                   # scattered bristles
    if part == "wing":
        return _fly_wing(face, (ax - 0.5) / 5, (z + 2) / 12)
    if part in ("legs", "shins"):
        if hairy:
            return shade(F_HAIR, grain)                            # hairy legs: light bristles on black
        return shade(F_LEG, grain * 0.5 + (10 if face == "top" else 0))
    if part == "feeler":
        return shade(F_DARK, grain)
    if part == "mouth":
        return shade(F_FACE if y < 3 else F_DARK, grain * 0.5)
    if part == "face":
        return shade(F_FACE, grain * 0.5 - 20)                     # the pale strip between the eyes
    if part == "eye":
        # big red eyes: a honeycomb of darker dots, a lighter top and a white sparkle
        if face in ("side", "front") and 8 < y < 9 and (z < -5.5 if face == "side" else 3 < ax < 4):
            return hexc("ffffff")
        k = F_EYE
        if (int(math.floor(x * 1 + 40)) + int(math.floor(y)) + int(math.floor(z + 40))) % 2 == 0:
            k = mix(F_EYE, F_EYE_DARK, 0.55)
        if face == "top" or y > 9:
            k = mix(k, F_EYE_LIGHT, 0.45)
        if face == "bottom":
            k = F_EYE_DARK
        return shade(k, grain * 0.4)
    if part == "head":
        return shade(F_DARK, grain + (8 if face == "top" else 0))
    if part == "chest":
        if face == "bottom":
            return shade(F_DARK, grain - 6)
        k = F_GREY
        if face == "top":
            k = F_STRIPE if int(ax) in (1,) else (F_DARK if ax < 1 else F_GREY)     # dark and light stripes along the back
        elif face == "side":
            k = shade(F_GREY, (y - 7) * 6)
        elif face == "back":
            k = F_DARK
        if hairy and face in ("top", "side"):
            k = shade(k, -26)                                      # bristles
        return shade(k, grain)
    # ---- the back end: shiny blue-green, lighter bands across it, a shine along the top, bristles
    if face == "bottom":
        return shade(F_BELLY, grain)
    k = F_BACK
    if int(z) % 2 == 1 and face in ("top", "side"):
        k = mix(F_BACK, F_BAND, 0.55 if face == "top" else 0.35)
    if face == "top" and 1 <= ax < 2:
        k = mix(k, F_BAND, 0.7)                                    # the shine
    if face == "side":
        k = shade(k, (y - 6.5) * 8)
    if face == "back":
        k = shade(F_BACK, -14)
    if hairy and face != "front":
        k = shade(k, -24)
    return shade(k, grain)


SKIN_WIDTH = 64


def make_bee(angry=False):
    b = bee_bones()
    height = model.layout(b, SKIN_WIDTH)
    return b, bosses_gen.paint(b, SKIN_WIDTH, height, bee_colour(angry))


def make_fly():
    b = fly_bones()
    height = model.layout(b, SKIN_WIDTH)
    return b, bosses_gen.paint(b, SKIN_WIDTH, height, fly_colour)


# ================================================================ moves
BUZZ = 2400.0          # wing speed (degrees a second: far too quick to see, so the wings look like a blur)
STING_TAKES = 0.45     # seconds the sting move lasts
NIBBLE_TAKES = 0.3


def animations():
    keys = bosses_gen._keys
    buzz = f"math.sin(q.life_time * {BUZZ})"
    bee_legs, fly_legs = {}, {}
    for i in range(1, 4):
        for side, sign in (("r", 1), ("l", -1)):
            bee_legs[f"leg_{side}{i}"] = {"rotation": [f"math.sin(q.life_time * 220 + {i * 70}) * 8", 0, 0]}
            fly_legs[f"leg_{side}{i}"] = {"rotation": [0, f"math.sin(q.life_time * 500 + {i * 90}) * {6 * sign}", 0]}
    # the fly rubs its front legs together, as flies do
    fly_legs["leg_r1"] = {"rotation": [0, "-18 + math.sin(q.life_time * 900) * 10", 0]}
    fly_legs["leg_l1"] = {"rotation": [0, "18 - math.sin(q.life_time * 900) * 10", 0]}
    t, n = STING_TAKES, NIBBLE_TAKES
    return {"format_version": "1.8.0", "animations": {
        # ---- the bee
        "animation.ants.bee.fly": {"loop": True, "bones": {
            "wing_r": {"rotation": [0, 0, f"{buzz} * 32"]}, "wing_l": {"rotation": [0, 0, f"-{buzz} * 32"]},
            "wing2_r": {"rotation": [0, 0, f"{buzz} * 24"]}, "wing2_l": {"rotation": [0, 0, f"-{buzz} * 24"]},
            # it bobs up and down in the air, and its back end swings a little
            "body": {"position": [0, "math.sin(q.life_time * 180) * 0.6", 0], "rotation": ["math.sin(q.life_time * 90) * 3", 0, 0]},
            "abdomen": {"rotation": ["math.sin(q.life_time * 180 + 60) * 4", 0, 0]},
            "feeler_r": {"rotation": ["math.sin(q.life_time * 260) * 8", 0, 0]},
            "feeler_l": {"rotation": ["math.sin(q.life_time * 260 + 90) * 8", 0, 0]},
            **bee_legs}},
        "animation.ants.bee.look": {"loop": True, "bones": {"head": {"rotation": [0, "math.clamp(q.target_y_rotation, -25, 25)", 0]}}},
        # angry: nose up, back end curled under with the stinger pointing at you, shaking with rage
        "animation.ants.bee.angry": {"loop": True, "bones": {
            "body": {"rotation": ["-14 + math.sin(q.life_time * 1400) * 2", 0, "math.sin(q.life_time * 1100) * 3"]},
            "abdomen": {"rotation": [-34, 0, 0]}}},
        # worn out after a sting: it droops
        "animation.ants.bee.tired": {"loop": True, "bones": {
            "body": {"rotation": [8, 0, 0]}, "abdomen": {"rotation": [10, 0, 0]},
            "feeler_r": {"rotation": [25, 0, 0]}, "feeler_l": {"rotation": [25, 0, 0]}}},
        # the sting: the back end whips under and forward, then back
        STING_MOVE: {"loop": False, "animation_length": t, "bones": {
            "body": {"rotation": keys(t, {0: [-14, 0, 0], 0.3: [-38, 0, 0], 0.6: [-38, 0, 0], 1: [0, 0, 0]})},
            "abdomen": {"rotation": keys(t, {0: [-34, 0, 0], 0.3: [-70, 0, 0], 0.6: [-70, 0, 0], 1: [0, 0, 0]})},
            "stinger": {"position": keys(t, {0: [0, 0, 0], 0.3: [0, 0, 1.5], 0.6: [0, 0, 1.5], 1: [0, 0, 0]})}}},
        # ---- the fly
        "animation.ants.fly.fly": {"loop": True, "bones": {
            "wing_r": {"rotation": [0, 0, f"{buzz} * 30"]}, "wing_l": {"rotation": [0, 0, f"-{buzz} * 30"]},
            # it jitters about in the air: two wobbles that never line up
            "body": {"position": ["math.sin(q.life_time * 700) * 0.8", "math.sin(q.life_time * 530 + 40) * 1.0", 0],
                     "rotation": [0, "math.sin(q.life_time * 410) * 10", "math.sin(q.life_time * 610) * 8"]},
            **fly_legs}},
        "animation.ants.fly.look": {"loop": True, "bones": {"head": {"rotation": [0, "math.clamp(q.target_y_rotation, -30, 30)", 0]}}},
        # the nibble: a quick peck forward with its sucker
        NIBBLE_MOVE: {"loop": False, "animation_length": n, "bones": {
            "body": {"rotation": keys(n, {0: [0, 0, 0], 0.4: [24, 0, 0], 1: [0, 0, 0]})},
            "head": {"rotation": keys(n, {0: [0, 0, 0], 0.4: [18, 0, 0], 1: [0, 0, 0]})}}},
    }}


def animation_controllers():
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.ants.bee": {
        "initial_state": "calm", "states": {
            "calm": {"animations": ["fly"], "blend_transition": 0.2,
                     "transitions": [{"angry": f"q.variant == {MOOD['angry']}"}, {"tired": f"q.variant == {MOOD['resting']}"}]},
            "angry": {"animations": ["fly", "angry"], "blend_transition": 0.2,
                      "transitions": [{"calm": f"q.variant == {MOOD['calm']}"}, {"tired": f"q.variant == {MOOD['resting']}"}]},
            "tired": {"animations": ["fly", "tired"], "blend_transition": 0.2,
                      "transitions": [{"calm": f"q.variant == {MOOD['calm']}"}, {"angry": f"q.variant == {MOOD['angry']}"}]}}}}}


def render_controllers():
    """The wings are drawn see-through (their own material); the bee's skin follows its mood (red eyes when angry)."""
    def one(key, wings, textures, arrays=None):
        rc = {"geometry": "Geometry.default",
              "materials": [{"*": "Material.default"}] + [{w: "Material.wings"} for w in wings],
              "textures": textures}
        if arrays:
            rc["arrays"] = arrays
        return rc
    return {"format_version": "1.8.0", "render_controllers": {
        "controller.render.ants.bee": one("bee", ["wing_r", "wing_l", "wing2_r", "wing2_l"],
                                          [f"Array.skins[q.variant == {MOOD['angry']} ? 1 : 0]"],
                                          {"textures": {"Array.skins": ["Texture.default", "Texture.angry"]}}),
        "controller.render.ants.fly": one("fly", ["wing_r", "wing_l"], ["Texture.default"])}}


def bee_client():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": BEE, "materials": {"default": "entity_alphatest", "wings": "entity_alphablend"},
        "textures": {"default": "textures/ants/bee", "angry": "textures/ants/bee_angry"},
        "geometry": {"default": "geometry.ants.bee"},
        "spawn_egg": {"base_color": BEE_EGG[0], "overlay_color": BEE_EGG[1]},
        "scripts": {"animate": ["look", "moves"]},
        "animations": {"fly": "animation.ants.bee.fly", "look": "animation.ants.bee.look",
                       "angry": "animation.ants.bee.angry", "tired": "animation.ants.bee.tired",
                       "sting": STING_MOVE, "moves": "controller.animation.ants.bee"},
        "render_controllers": ["controller.render.ants.bee"]}}}


def fly_client():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": FLY, "materials": {"default": "entity_alphatest", "wings": "entity_alphablend"},
        "textures": {"default": "textures/ants/fly"},
        "geometry": {"default": "geometry.ants.fly"},
        "spawn_egg": {"base_color": FLY_EGG[0], "overlay_color": FLY_EGG[1]},
        "scripts": {"animate": ["fly", "look"]},
        "animations": {"fly": "animation.ants.fly.fly", "look": "animation.ants.fly.look", "nibble": NIBBLE_MOVE},
        "render_controllers": ["controller.render.ants.fly"]}}}


def write(BP, RP, write_json, write_text):
    bee, bee_skin = make_bee()
    _, bee_angry = make_bee(angry=True)
    fly, fly_skin = make_fly()
    write_json(BP / "entities/bee.json", bee_behavior())
    write_json(BP / "entities/fly.json", fly_behavior())
    write_json(BP / BEE_LOOT, bee_loot())
    write_text(BP / "scripts/flyers_table.js", table_js())
    write_json(RP / "models/entity/bee.geo.json", bosses_gen.geometry("bee", bee, bee_skin.width, bee_skin.height, (3, 2)))
    write_json(RP / "models/entity/fly.geo.json", bosses_gen.geometry("fly", fly, fly_skin.width, fly_skin.height, (2, 2)))
    (RP / "textures/ants").mkdir(parents=True, exist_ok=True)
    bee_skin.save(RP / "textures/ants/bee.png")
    bee_angry.save(RP / "textures/ants/bee_angry.png")
    fly_skin.save(RP / "textures/ants/fly.png")
    write_json(RP / "entity/bee.entity.json", bee_client())
    write_json(RP / "entity/fly.entity.json", fly_client())
    write_json(RP / "animations/ants_flyers.animation.json", animations())
    write_json(RP / "animation_controllers/ants_flyers.animation_controllers.json", animation_controllers())
    write_json(RP / "render_controllers/ants_flyers.render_controllers.json", render_controllers())


# ================================================================ pictures without the game
def render(bones, skin, view="three_quarter", size=(460, 340), zoom=14.0, pose=None, ground=0.8, back=(196, 214, 190)):
    """Like bosses_gen.render, but see-through skin pixels (the wings) are drawn see-through and
    cut-away pixels are left out, as the game draws them."""
    yaw, pitch = bosses_gen.VIEWS[view]
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    wide, high = size

    def cam(p):
        x0 = -p[0]
        x = x0 * cy + p[2] * sy
        z = -x0 * sy + p[2] * cy
        y = p[1] * cp + z * sp
        return (wide / 2 + x * zoom, high * ground - y * zoom, -p[1] * sp + z * cp)

    spx = skin.convert("RGBA").load()
    quads = []
    for b, c, pts in model.world_points(bones, pose):
        o = pts[0]
        ex, ey, ez = ([pts[i][k] - o[k] for k in range(3)] for i in (4, 2, 1))
        thin = b["name"].startswith("wing")

        def at(q):
            return cam([o[k] + q[0] * ex[k] + q[1] * ey[k] + q[2] * ez[k] for k in range(3)])
        for face, fx, fy, nu, nv, corner, du, dv in bosses_gen.face_frames(c):
            def grid(i, j):
                return at([corner[k] + i * du[k] + j * dv[k] for k in range(3)])
            a, b_, d_ = grid(0, 0), grid(nu, 0), grid(0, nv)
            v1, v2 = [b_[k] - a[k] for k in range(3)], [d_[k] - a[k] for k in range(3)]
            n = [v1[1] * v2[2] - v1[2] * v2[1], v1[2] * v2[0] - v1[0] * v2[2], v1[0] * v2[1] - v1[1] * v2[0]]
            length = math.sqrt(sum(k * k for k in n)) or 1.0
            n = [k / length for k in n]
            centre, mid = at([0.5, 0.5, 0.5]), grid(nu / 2, nv / 2)
            if sum(n[k] * (mid[k] - centre[k]) for k in range(3)) < 0:
                n = [-k for k in n]
            if n[2] > 0.02 and not thin:
                continue
            light = 0.62 + 0.38 * max(0.0, n[0] * 0.35 + n[1] * -0.8 + n[2] * -0.48)
            for i in range(nu):
                for j in range(nv):
                    col = spx[min(skin.width - 1, fx + i), min(skin.height - 1, fy + j)]
                    if col[3] == 0:
                        continue
                    q = [grid(i, j), grid(i + 1, j), grid(i + 1, j + 1), grid(i, j + 1)]
                    quads.append((sum(p[2] for p in q) / 4, [(p[0], p[1]) for p in q],
                                  tuple(int(col[k] * light) for k in range(3)) + (col[3],)))
    img = Image.new("RGB", size, back)
    d = ImageDraw.Draw(img, "RGBA")
    if view != "top":
        d.line([(0, high * ground), (wide, high * ground)], fill=(120, 140, 110, 255))
    for _, poly, col in sorted(quads, key=lambda t: -t[0]):
        d.polygon(poly, fill=col)
    return img


def _sheet(name, bones, skin, zoom, poses, out_dir, extra_skins=()):
    w, h = 460, 340
    views = list(bosses_gen.VIEWS)
    cells = [(v, None, skin) for v in views] + [(v, p, s or skin) for v, p, s in poses]
    cols = 4
    rows = (len(cells) + 1 + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, h * rows), (255, 255, 255))
    for n, (view, pose, sk) in enumerate(cells):
        sheet.paste(render(bones, sk, view, (w, h), zoom, pose, ground=0.5 if view == "top" else 0.8), ((n % cols) * w, (n // cols) * h))
    n = len(cells)
    x, y = (n % cols) * w + 12, (n // cols) * h + 12
    for sk in (skin,) + tuple(extra_skins):
        big = sk.resize((sk.width * 3, sk.height * 3), Image.NEAREST)
        tile = Image.new("RGB", big.size, (150, 170, 150))
        tile.paste(big, (0, 0), big)
        sheet.paste(tile, (x, y))
        x += big.width + 8
    sheet.save(out_dir / f"{name}.png")
    return out_dir / f"{name}.png"


def preview(out_dir):
    """bee.png and fly.png: five views, some moves and the skins. scale.png: both next to a weaver ant. -> list of files"""
    from pathlib import Path
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    bee, bee_skin = make_bee()
    _, bee_angry = make_bee(angry=True)
    fly, fly_skin = make_fly()
    up = {"wing_r": (0, 0, 32), "wing_l": (0, 0, -32), "wing2_r": (0, 0, 24), "wing2_l": (0, 0, -24)}
    angry = {**up, "body": (-14, 0, 0), "abdomen": (-34, 0, 0)}
    sting = {"body": (-38, 0, 0), "abdomen": (-70, 0, 0)}
    files = [_sheet("bee", bee, bee_skin, 15.0, [("three_quarter", up, None), ("side", angry, bee_angry), ("front", angry, bee_angry),
                                                ("side", sting, bee_angry)], out_dir, (bee_angry,))]
    fup = {"wing_r": (0, 0, 30), "wing_l": (0, 0, -30)}
    files.append(_sheet("fly", fly, fly_skin, 17.0, [("three_quarter", fup, None), ("side", {"body": (24, 0, 0), "head": (18, 0, 0)}, None)],
                        out_dir))
    # how big they are in the game, next to a weaver ant (0.6 blocks long) - one grid square = 1 block
    from .species import BY_KEY
    sp = BY_KEY["weaver"]
    ant = model.build(sp)
    ant_skin = model.paint_skin(sp, ant, model.layout(ant))
    zoom = 9.0
    w, h = 300, 260
    scale = Image.new("RGB", (w * 3, h), (255, 255, 255))
    for n, (b, sk, size) in enumerate(((bee, bee_skin, BEE_SIZE), (ant, ant_skin, sp["scale"]), (fly, fly_skin, FLY_SIZE))):
        scale.paste(render(b, sk, "three_quarter", (w, h), zoom * size, ground=0.75), (n * w, 0))
    d = ImageDraw.Draw(scale)
    for gx in range(0, w * 3, int(zoom * 16)):
        d.line([(gx, h - 6), (gx, h)], fill=(0, 0, 0))
    scale.save(out_dir / "flyers_scale.png")
    files.append(out_dir / "flyers_scale.png")
    return files
