"""Diving: sea creatures you can see swimming in the sea, the Harpoon that catches them, and Diving Gear.

    SWIMMERS   every creature from catches.py as a mob that swims, crawls or drifts in the sea (ocean:<key>): how
               big, how fast, where and how often it turns up by itself (spawn rules). The first 17 are set by
               hand below; the rest come from their models' INFO and their row in catches.py. Models:
               dive_models.py, dive_models_fish.py, dive_models_floor.py, dive_models_more.py.
    HARPOON    the harpoon: how fast the bolt flies, the cooldown, the poke a sea monster gets.
    GEAR       the Diving Helmet, Flippers and Wetsuit: what each gives while you are in the water.

What they DO is in scripts/dive.js (the harpoon, the gear's effects, creatures that get stranded on land).
Change a number here, run `python tools/make_ocean.py`, deploy.
"""
import json
import math

from PIL import Image

from . import blocks
from .catches import CATCHES, CHARM
from .common import grid, hexc, shade
from .dive_models import MODELS as FIRST_MODELS
from .dive_models_fish import INFO as FISH_INFO, MODELS as FISH_MODELS
from .dive_models_floor import INFO as FLOOR_INFO, MODELS as FLOOR_MODELS
from .dive_models_more import INFO as LATER_INFO, MODELS as LATER_MODELS

MODELS = {**FIRST_MODELS, **FISH_MODELS, **FLOOR_MODELS, **LATER_MODELS}

ENTITY_FORMAT = "1.21.40"
BY_KEY = {r["key"]: r for r in CATCHES}

# ---------------------------------------------------------------- the creatures that swim in the sea
# box: collision box (width, height) in blocks - the harpoon has to hit this
# speed: swimming speed (minecraft:underwater_movement; the game's cod has 0.1)
# lives: "sea" anywhere in the sea, "deep" 10+ blocks under the surface, "night" it only turns up at night
#        ("sea+deep+night": all of them). EVERY kind of sea has every creature - warm, lukewarm, ordinary, cold and
#        frozen oceans alike (2026-12-14, the family: "all the fish available in every type of ocean biome"; there
#        used to be "warm" and "cold" creatures, and frozen seas had only the cold ones).
# weight: how often it is picked when the game puts sea creatures in the water (the game's cod: 75 in cold and
#         normal seas, tropical fish 75 + 25 in warm seas). Keep these low: every one of ours that spawns takes a
#         place the game's cod and squid could have had.
# keep:  (rare ones) the chance that one the game picked really turns up - the rest vanish before anybody sees them
# group: how many come together; most: at most this many of the kind around one spot (keeps the sea from filling up)
# small: swims in a shoal (like cod); shark: now and then swims along with a diver (never attacks);
# crawler: sinks to the sea floor and walks about there; glow: its texture has glowing pixels (the anglerfish's lure)
SWIMMERS = {
    # (weights cut to about 4/10 on 2026-12-07, when all the other creatures started swimming too)
    # (2026-12-14, every creature in every sea: the cold-sea ones joined the rest, so a dozen of these weights came
    # down by one or two - the ones that come in groups first - to keep ours at half of a sea's spawns: was anchovy
    # 4, sardine school 4, butterflyfish 4, goby 4, the tunas 3, lobster 3, reef shark 3, mako 2, clownfish 2)
    # (2026-12-18, 35 more creatures: anchovy and sardine school 3 -> 2, and the three new Common ones get 1 (MORE
    # below), so that of the creatures that STAY in a deep sea ours are still at most half - see "keep")
    "anchovy":        dict(box=(0.5, 0.4), speed=0.11, lives="sea", weight=2, group=(3, 5), most=6, small=True),
    "sardine_school": dict(box=(1.4, 1.0), speed=0.07, lives="sea", weight=2, group=(1, 1), most=2),
    "butterflyfish":  dict(box=(0.5, 0.6), speed=0.08, lives="sea", weight=2, group=(2, 3), most=6, small=True),
    "bumblebee_goby": dict(box=(0.35, 0.3), speed=0.06, lives="sea", weight=2, group=(2, 3), most=5, small=True),
    "yellowfin_tuna": dict(box=(0.9, 0.7), speed=0.13, lives="sea", weight=2, group=(2, 3), most=3),
    "bluefin_tuna":   dict(box=(1.1, 0.9), speed=0.13, lives="deep", weight=2, group=(1, 2), most=3),
    "octopus":        dict(box=(1.6, 1.0), speed=0.05, lives="sea", weight=3, group=(1, 1), most=2, crawler=True),
    "lobster":        dict(box=(0.6, 0.35), speed=0.05, lives="sea", weight=2, group=(1, 2), most=3, crawler=True),
    "reef_shark":     dict(box=(1.1, 0.8), speed=0.10, lives="sea", weight=2, group=(1, 2), most=2, shark=True),
    "mako_shark":     dict(box=(1.2, 0.8), speed=0.14, lives="deep", weight=1, group=(1, 1), most=1, shark=True),
    "anglerfish":     dict(box=(0.6, 0.5), speed=0.05, lives="deep", weight=1, group=(1, 1), most=2, glow=True),
    "great_white":    dict(box=(1.8, 1.3), speed=0.09, lives="deep", weight=1, group=(1, 1), most=1, shark=True),
    "giant_squid":    dict(box=(2.0, 1.0), speed=0.07, lives="deep", weight=1, group=(1, 1), most=1),
    "whale_shark":    dict(box=(2.6, 1.6), speed=0.05, lives="deep", weight=1, group=(1, 1), most=1, shark=True),
    "clownfish":      dict(box=(0.4, 0.35), speed=0.06, lives="sea", weight=1, group=(2, 3), most=4, small=True),
    "cuttlefish":     dict(box=(0.6, 0.4), speed=0.06, lives="sea", weight=1, group=(1, 2), most=2),
    "whitetip_reef_shark": dict(box=(1.0, 0.7), speed=0.10, lives="sea", weight=1, group=(1, 2), most=2, shark=True),
}
FIRST = tuple(SWIMMERS)   # the 17 set by hand

# All the others (2026-12-07: "can you make it so all sea creatures can be caught by a harpoon"). How each behaves
# (box, speed, crawler, small, glow, group, most) comes with its model (INFO in dive_models_fish.py and
# dive_models_floor.py); where it lives and how often it turns up comes from its row in catches.py:
NEW_WEIGHT = {1: 2}     # spawn weight by rarity (all the others: 1 - a spawn weight can't be less than 1...)
# (2026-12-09 "everything somewhat more common, especially epics": was 0.6, 0.4, 0.12, 0.04, 0.03, 0.02, 0.012, 0.008)
# (2026-12-11 "all the tiers more common, Legendary especially": was 0.8, 0.65, 0.3, 0.06, 0.045, 0.03, 0.018, 0.012)
KEEP = {3: 0.95, 4: 0.85, 5: 0.75, 6: 0.15, 7: 0.11, 8: 0.08, 9: 0.05, 10: 0.035}   # ...so the rarer tiers mostly vanish again


# 2026-12-09 "make the snow crab, king crab and golden lobster more common" (their rows in catches.py got boost 3
# for the trap): the ones crawling about turn up more often too
# (fish eggs: weight 1 since 2026-12-14, see the note at the top of SWIMMERS)
MORE = {"snow_crab": dict(weight=2), "king_crab": dict(keep=1), "golden_lobster": dict(keep=1), "fish_eggs": dict(weight=1),
        "sea_bass": dict(weight=1), "mussel": dict(weight=1), "krill": dict(weight=1)}


def kept_weight(sw):
    """A swimmer's spawn weight counted by how many of the ones the game picks really stay (no Lucky Charm). This
    is its share of the creatures IN the water: one that vanishes at once (`keep`) gives its place straight back."""
    return sw["weight"] * sw.get("keep", 1)


SEAS = ("normal", "lukewarm", "warm", "cold", "frozen")    # every kind of ocean the game has


def lives_in(sw, sea, deep=True):
    """Does a swimmer turn up in this sea (one of SEAS)? Every creature lives in every kind of sea; what is left to
    ask is how far down (deep: 10+ blocks under the surface)."""
    assert sea in SEAS, sea
    return deep or "deep" not in sw["lives"].split("+")


def lives_of(row):
    """Where a creature swims, from where the rod / net / trap finds it. "boat" (only from the Old Boat) becomes
    deep water: big-game fish swim out where it is deep."""
    w = row["where"]
    parts = ["sea"]
    if "deep" in w or "boat" in w:
        parts.append("deep")
    if "night" in w:
        parts.append("night")
    return "+".join(parts)


for _key, _info in {**FISH_INFO, **FLOOR_INFO, **LATER_INFO}.items():
    _row = BY_KEY[_key]
    _sw = dict(_info, lives=lives_of(_row), weight=NEW_WEIGHT.get(_row["rarity"], 1))
    if _row["rarity"] in KEEP:
        _sw["keep"] = KEEP[_row["rarity"]]
    _sw.update(MORE.get(_key, {}))
    if _row["rarity"] >= 4:
        _sw.update(group=(1, 1), most=1)     # the really rare ones come alone
    _sw.setdefault("group", (1, 1))
    _sw.setdefault("most", 2)
    SWIMMERS[_key] = _sw
DEEP_TOP = 52        # "deep": spawns only at y 52 or lower (the sea's surface is at 62)
SCARED_SECONDS = 5   # after being hit, a creature swims away from players for this long

# The game's own sea creatures the harpoon catches too: entity -> catch key in catches.py
VANILLA_CATCH = {"minecraft:cod": "cod", "minecraft:salmon": "salmon", "minecraft:tropicalfish": "tropical_fish",
                 "minecraft:pufferfish": "pufferfish", "minecraft:squid": "squid", "minecraft:glow_squid": "squid"}

HARPOON = {
    "item": "ocean:harpoon", "bolt": "ocean:harpoon_bolt",
    "speed": 2.2,        # blocks per tick when it leaves your hand (an arrow from a full bow: about 3)
    "cooldown": 0.6,     # seconds between shots
    "poke": 2,           # damage to sea monsters (drowned, guardians) - nobody else gets hurt
    "life": 3.0,         # seconds before a bolt that hit nothing disappears
    "gravity": 0.02,     # how fast it drops (an arrow: 0.05)
    "water_drag": 0.97,  # speed kept each tick under water (an arrow: 0.6, a trident: 0.99)
    # the Harpoon upgrade's levels 1, 2 (Quick Harpoon), 3 (Master Harpoon): `cooldown` seconds between shots,
    # `speed` blocks per tick, `reach` = how many times as far from a creature's middle a passing bolt still catches
    # it (scripts/dive.js D.REACH). Mind the bosses: a shorter cooldown is more hits on a boss too - at level 3 half
    # as many again as at level 1, no more.
    "better": [{"cooldown": 0.6, "speed": 2.2, "reach": 1.0},
               {"cooldown": 0.5, "speed": 2.6, "reach": 1.25},
               {"cooldown": 0.4, "speed": 3.0, "reach": 1.5}],
}

GEAR = {
    "helmet": {"item": "ocean:diving_helmet", "name": "Diving Helmet", "slot": "Head", "protection": 2,
               "effects": [["water_breathing", 0, 60], ["night_vision", 0, 320]], "when": "head",
               "enchant": [["aqua_affinity", 1]]},
    "wetsuit": {"item": "ocean:wetsuit", "name": "Wetsuit", "slot": "Chest", "protection": 3,
                "effects": [["resistance", 0, 40]], "when": "water", "enchant": []},
    "flippers": {"item": "ocean:flippers", "name": "Flippers", "slot": "Feet", "protection": 1,
                 "effects": [["speed", 1, 40]], "when": "water", "enchant": [["depth_strider", 3]]},
}
# effects: [effect, amplifier, ticks] given every second while worn; "head" = only while your head is under water,
# "water" = while you are in the water. (Night vision lasts 16 s so it doesn't flicker; it is taken away
# again when your head comes out of the water.)
# enchant: what the Tool Stand's piece comes with (Aqua Affinity: dig at normal speed under water; Depth Strider:
# move fast under water - this Minecraft has no Dolphin's Grace effect for players)
WEAR_SLOT = {"Head": ("slot.armor.head", "armor_head", "helmet"), "Chest": ("slot.armor.chest", "armor_torso", "chestplate"),
             "Feet": ("slot.armor.feet", "armor_feet", "boots")}


# ================================================================ creatures
def colours(key):
    return BY_KEY[key]["art"][1]


def model_of(key):
    """-> (geometry json, texture image, model) for a creature."""
    model = MODELS[key](colours(key))
    cubes = [cu for b in model["bones"] for cu in b["cubes"]]
    image, width, height = blocks.texture(cubes)
    bones = []
    span_xz, top = 0.0, 0.0
    for b in model["bones"]:
        out = {k: v for k, v in b.items() if k != "cubes"}
        out["cubes"] = []
        for cu in b["cubes"]:
            c = {"origin": cu["origin"], "size": cu["size"], "uv": cu["uv"]}
            if "rotation" in cu:
                c["rotation"], c["pivot"] = cu["rotation"], cu["pivot"]
            out["cubes"].append(c)
            span_xz = max(span_xz, *(abs(cu["origin"][i]) + cu["size"][i] for i in (0, 2)))
            top = max(top, cu["origin"][1] + cu["size"][1])
        bones.append(out)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ocean.{key}", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": round(span_xz * 2 / 16 + 1, 1),
                        "visible_bounds_height": round(top / 16 + 1, 1), "visible_bounds_offset": [0, top / 32, 0]},
        "bones": bones}]}
    return geo, image, model


def bad_pixels(key, model):
    """What is wrong with a creature's skin for its material, in words ("" = nothing). A glow creature (material
    entity_emissive) may only have solid pixels and glowing ones (alpha GLOW_ALPHA): a see-through pixel would show
    as a black, glowing one. The others (entity_alphatest) may have see-through pixels, but nothing in between: an
    almost see-through pixel is simply a hole there."""
    glow = bool(SWIMMERS[key].get("glow"))
    alphas = set()
    for b in model["bones"]:
        for cu in b["cubes"]:
            w, h, d = (int(math.ceil(v)) for v in cu["size"])
            for face, (fw, fh) in (("top", (w, d)), ("bottom", (w, d)), ("side_a", (d, h)), ("side_b", (d, h)),
                                   ("front", (w, h)), ("back", (w, h))):
                for y in range(fh):
                    for x in range(fw):
                        col = cu["paint"](face, x, y, fw, fh) if callable(cu["paint"]) else cu["paint"]
                        alphas.add(col[3] if len(col) > 3 else 255)
    if glow and 0 in alphas:
        return "a glow creature with see-through pixels (they would show black)"
    if not glow and alphas - {0, 255}:
        return f"pixels that are neither solid nor see-through (alpha {sorted(alphas - {0, 255})}) on a creature that doesn't glow"
    return ""


def biome_filter(lives):
    """Every ocean biome - warm, lukewarm, ordinary, cold, frozen, and the deep ones (they all carry the tag "ocean")."""
    assert not ({"warm", "cold"} & set(lives.split("+"))), f'{lives}: every creature lives in every kind of sea'
    return [{"test": "has_biome_tag", "operator": "==", "value": "ocean"}]


def spawn_rule(key, sw):
    cond = {
        "minecraft:spawns_underwater": {},
        "minecraft:spawns_on_surface": {},
        "minecraft:distance_filter": {"min": 12, "max": 32},
        "minecraft:weight": {"default": sw["weight"]},
        "minecraft:density_limit": {"surface": sw["most"], "underground": sw["most"]},
        # every one the game puts in the sea by itself gets the event ocean:wild (one from a spawn egg or a command
        # doesn't): it marks it as wild, and takes night creatures away by day and most of the rare ones away at
        # once. (The herd's event is how the game's own animals get their babies; a "minecraft:spawn_event" in
        # the rule did nothing - tried 2026-12-07.)
        "minecraft:herd": {"min_size": sw["group"][0], "max_size": sw["group"][1], "event": "ocean:wild", "event_skip_count": 0},
        "minecraft:biome_filter": biome_filter(sw["lives"]),
    }
    if "deep" in sw["lives"].split("+"):
        cond["minecraft:height_filter"] = {"min": -64, "max": DEEP_TOP}
    return {"format_version": "1.8.0", "minecraft:spawn_rules": {
        "description": {"identifier": f"ocean:{key}", "population_control": "water_animal"}, "conditions": [cond]}}


def swimmer_behavior(key, sw):
    fam = ["ocean_swimmer", f"ocean_{key}", "ocean_shark" if sw.get("shark") else "ocean_fish", "mob"]
    comps = {
        "minecraft:type_family": {"family": fam},
        "minecraft:collision_box": {"width": sw["box"][0], "height": sw["box"][1]},
        "minecraft:health": {"value": 10, "max": 10},
        # gentle creatures: nothing hurts them (they swim away instead); only the void and /kill remove them
        "minecraft:damage_sensor": {"triggers": [
            {"cause": "void", "deals_damage": "yes"},
            {"cause": "all", "deals_damage": "no", "on_damage": {"event": "ocean:scared", "target": "self"}}]},
        "minecraft:breathable": {"breathes_air": False, "breathes_water": True, "suffocate_time": 0, "total_supply": 15},
        "minecraft:navigation.generic": {"can_breach": False, "can_walk": False, "can_path_over_water": False,
                                         "can_sink": False, "can_swim": True, "is_amphibious": False},
        "minecraft:movement": {"value": 0.1},
        "minecraft:underwater_movement": {"value": sw["speed"]},
        "minecraft:movement.sway": {"sway_amplitude": 0},
        "minecraft:physics": {"has_gravity": False},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:behavior.random_swim": {"priority": 3, "speed_multiplier": 1.0, "xz_dist": 16, "y_dist": 4, "interval": 0},
        "minecraft:behavior.swim_wander": {"priority": 4, "interval": 0.1, "look_ahead": 2},
        "minecraft:behavior.swim_idle": {"priority": 5},
        "minecraft:despawn": {"filters": {"all_of": [{"test": "is_persistent", "value": False},
                                                     {"test": "distance_to_nearest_player", "operator": ">", "value": 48}]}},
        "minecraft:loot": {"table": "loot_tables/empty.json"},
        "minecraft:nameable": {},
        "minecraft:conditional_bandwidth_optimization": {},
    }
    if sw.get("crawler"):
        # sinks to the sea floor and walks about on it (and back into the sea if it wanders up the beach)
        for k in ("minecraft:behavior.random_swim", "minecraft:behavior.swim_wander", "minecraft:behavior.swim_idle",
                  "minecraft:movement.sway"):
            comps.pop(k)
        comps["minecraft:physics"] = {"has_gravity": True}
        comps["minecraft:movement"] = {"value": sw["speed"]}
        comps["minecraft:navigation.generic"] = {"can_walk": True, "can_swim": False, "can_sink": True, "is_amphibious": True,
                                                 "can_path_over_water": False, "avoid_water": False, "can_breach": False}
        comps["minecraft:movement.basic"] = {}
        comps["minecraft:jump.static"] = {}
        comps["minecraft:behavior.move_to_water"] = {"priority": 1, "search_range": 12, "search_height": 5, "goal_radius": 0.5}
        comps["minecraft:behavior.random_stroll"] = {"priority": 3, "speed_multiplier": 1.0, "xz_dist": 6, "y_dist": 2, "interval": 40}
    if sw.get("small"):
        # little fish swim together, like the game's cod
        comps["minecraft:flocking"] = {"in_water": True, "match_variants": False, "use_center_of_mass": True,
                                       "low_flock_limit": 3, "high_flock_limit": 8, "goal_weight": 2, "loner_chance": 0.1,
                                       "influence_radius": 3, "breach_influence": 7, "separation_weight": 1.75,
                                       "separation_threshold": 0.95, "cohesion_weight": 2, "cohesion_threshold": 1.95,
                                       "innner_cohesion_threshold": 1.25, "min_height": 1.5, "max_height": 6,
                                       "block_distance": 2, "block_weight": 0.85}
    wild = [{"set_property": {"ocean:wild": True}}]
    if "night" in sw["lives"].split("+"):
        wild.append({"filters": {"test": "is_daytime", "value": True}, "add": {"component_groups": ["ocean:gone"]}})
    if sw.get("keep", 1) < 1:
        stay = max(1, round(sw["keep"] * 1000))
        # The Lucky Charm (catches.py CHARM, scripts/luck.js) lets more of them stay: at its top level
        # 1 + spawn x levels times as many. The ones only luck can keep are marked ocean:maybe here, and
        # scripts/dive.js decides a moment later (no charm: every one of them goes, just as before).
        most = min(1000, round(stay * (1 + CHARM["spawn"] * CHARM["levels"])))
        choices = [{"weight": stay}]
        if most > stay:
            choices.append({"weight": most - stay, "set_property": {"ocean:maybe": True}})
        if most < 1000:
            choices.append({"weight": 1000 - most, "add": {"component_groups": ["ocean:gone"]}})
        wild.append({"randomize": choices})
    if sw.get("shark"):
        # sharks are curious: now and then one swims along with a diver for a while (it never attacks)
        comps["minecraft:behavior.swim_with_entity"] = {
            "priority": 4, "success_rate": 0.05, "chance_to_stop": 0.04, "state_check_interval": 1.0,
            "catch_up_threshold": 12, "match_direction_threshold": 2, "catch_up_multiplier": 1.4, "speed_multiplier": 1.1,
            "search_range": 16, "stop_distance": 4,
            "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}}]}
        comps["minecraft:knockback_resistance"] = {"value": 0.6}
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": f"ocean:{key}", "is_spawnable": True, "is_summonable": True,
                        "properties": {"ocean:scared": {"type": "bool", "default": False, "client_sync": False},
                                       "ocean:wild": {"type": "bool", "default": False, "client_sync": False},
                                       "ocean:maybe": {"type": "bool", "default": False, "client_sync": False}}},
        "component_groups": {
            "ocean:gone": {"minecraft:instant_despawn": {}},
            "ocean:scared": {
                "minecraft:behavior.avoid_mob_type": {"priority": 1, "entity_types": [{
                    "filters": {"test": "is_family", "subject": "other", "value": "player"},
                    "max_dist": 12, "walk_speed_multiplier": 1.6, "sprint_speed_multiplier": 2.0}]},
                "minecraft:timer": {"time": SCARED_SECONDS, "looping": False, "time_down_event": {"event": "ocean:calm"}}}},
        "components": comps,
        "events": {
            "ocean:wild": {"sequence": wild},
            "ocean:scared": {"add": {"component_groups": ["ocean:scared"]}, "set_property": {"ocean:scared": True}},
            "ocean:calm": {"remove": {"component_groups": ["ocean:scared"]}, "set_property": {"ocean:scared": False}}}}}


def egg_colours(key):
    c = colours(key)
    base = c.get("body")
    over = c.get("belly") or c.get("face") or c.get("fin") or c.get("band") or c.get("dark") or c.get("tail") or base
    return f"#{base}", f"#{over}"


def swimmer_client(pack, key, geo, image, model):
    pack.json(pack.rp / f"models/entity/{key}.geo.json", geo)
    folder = pack.rp / "textures/ocean/entity"
    folder.mkdir(parents=True, exist_ok=True)
    image.save(folder / f"{key}.png")
    base, over = egg_colours(key)
    anims = {name: f"animation.ocean.{key}.{name}" for name in model["anims"]}
    pack.json(pack.rp / f"entity/{key}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {
        "description": {
            "identifier": f"ocean:{key}",
            # (entity_emissive: a pixel whose alpha is almost 0 glows - the anglerfish's lure)
            "materials": {"default": "entity_emissive" if SWIMMERS[key].get("glow") else "entity_alphatest"},
            "textures": {"default": f"textures/ocean/entity/{key}"},
            "geometry": {"default": f"geometry.ocean.{key}"},
            "render_controllers": ["controller.render.ocean.swimmer"],
            "animations": anims,
            "scripts": {"animate": list(anims)},
            "spawn_egg": {"base_color": base, "overlay_color": over}}}})
    return {f"animation.ocean.{key}.{name}": {"loop": True, "bones": bones} for name, bones in model["anims"].items()}


# ================================================================ the harpoon
def harpoon_icon():
    return grid([
        "...........SS...",
        "..........SSWS..",
        ".........SSSS...",
        "........SSSSs...",
        ".......sSSs.....",
        "......HHs.......",
        ".....HH.........",
        "....HH..........",
        "...HHr..........",
        "..HHrr..........",
        ".HHr.r..........",
        "HH..rr..........",
        "H....r..........",
        ".....rr.........",
        "......r.........",
        "................",
    ], {"S": "b8c4cc", "W": "f4f8fa", "s": "6f7c86", "H": "8a5f36", "r": "d9c79a"})


def bolt_model():
    shaft = lambda face, x, y, w, h: hexc("8a5f36") if (x + y) % 4 else hexc("6b4a2a")
    steel = lambda face, x, y, w, h: hexc("c9d3da") if (x + y) % 3 else hexc("8d99a3")
    rope = lambda face, x, y, w, h: hexc("d9c79a")
    cubes = [
        {"origin": [-0.5, -0.5, -6], "size": [1, 1, 16], "paint": shaft},
        {"origin": [-1, -1, -10], "size": [2, 2, 4], "paint": steel},
        {"origin": [-0.5, -0.5, -12], "size": [1, 1, 2], "paint": steel},
        {"origin": [-2, -0.5, -8], "size": [4, 1, 1], "paint": steel},       # the barbs
        {"origin": [-1, -1, 7], "size": [2, 2, 2], "paint": rope},
    ]
    image, width, height = blocks.texture(cubes, width=64)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.ocean.harpoon_bolt", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0, 0]},
        "bones": [{"name": "body", "pivot": [0, 0, 0],
                   "cubes": [{k: c[k] for k in ("origin", "size", "uv")} for c in cubes]}]}]}
    return geo, image


def bolt_behavior():
    h = HARPOON
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        # (flies like the game's own thrown things: without this the game ignores gravity / drag settings)
        "description": {"identifier": h["bolt"], "is_spawnable": False, "is_summonable": True,
                        "runtime_identifier": "minecraft:snowball"},
        "component_groups": {"ocean:gone": {"minecraft:instant_despawn": {}}},
        "components": {
            "minecraft:collision_box": {"width": 0.25, "height": 0.25},
            "minecraft:physics": {},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:dimension_bound": {},
            # no impact_damage: the bolt itself never hurts anyone. scripts/dive.js decides what a hit does.
            "minecraft:projectile": {
                "anchor": 1, "offset": [0, 0, 0], "power": h["speed"], "gravity": h["gravity"],
                "inertia": 0.995, "liquid_inertia": h["water_drag"], "uncertainty_base": 0, "uncertainty_multiplier": 0,
                "should_bounce": False, "multiple_targets": False,
                "hit_sound": "item.trident.hit", "hit_ground_sound": "item.trident.hit_ground",
                "on_hit": {"remove_on_hit": {}}},
            # a bolt that hit nothing goes away by itself (scripts/dive.js removes it sooner)
            "minecraft:timer": {"time": h["life"] + 2, "looping": False, "time_down_event": {"event": "ocean:gone"}},
        },
        "events": {"ocean:gone": {"add": {"component_groups": ["ocean:gone"]}}}}}


def harpoon(pack):
    h = HARPOON
    pack.item(h["item"], "Harpoon", icon=harpoon_icon(), category="equipment", stack=1, components={
        "minecraft:cooldown": {"category": "ocean_harpoon", "duration": float(h["cooldown"])},
        "minecraft:hand_equipped": True})
    pack.json(pack.bp / "entities/harpoon_bolt.json", bolt_behavior())
    geo, image = bolt_model()
    pack.json(pack.rp / "models/entity/harpoon_bolt.geo.json", geo)
    folder = pack.rp / "textures/ocean/entity"
    folder.mkdir(parents=True, exist_ok=True)
    image.save(folder / "harpoon_bolt.png")
    pack.json(pack.rp / "entity/harpoon_bolt.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {
        "description": {
            "identifier": h["bolt"],
            "materials": {"default": "entity_alphatest"},
            "textures": {"default": "textures/ocean/entity/harpoon_bolt"},
            "geometry": {"default": "geometry.ocean.harpoon_bolt"},
            "render_controllers": ["controller.render.ocean.swimmer"],
            "animations": {"move": "animation.ocean.harpoon_bolt.move"},
            "scripts": {"animate": ["move"]}}}})
    pack.lang(f"entity.{h['bolt']}.name", "Harpoon")
    # points the way it flies (like the game's arrow)
    return {"animation.ocean.harpoon_bolt.move": {"loop": True, "bones": {
        "body": {"rotation": ["-q.target_x_rotation", "-q.target_y_rotation", 0]}}}}


# ================================================================ diving gear
BRASS, BRASS_DARK, GLASS = hexc("c9a04a"), hexc("8a6a2a"), hexc("9fe3f0")
SUIT, SUIT_BLUE, SUIT_YELLOW = hexc("24272e"), hexc("2f7fd0"), hexc("f2c230")
FLIPPER, FLIPPER_DARK, RUBBER = hexc("1fb0a0"), hexc("137a70"), hexc("2a2d34")


def paint_box(img, u, v, size, painter):
    px = img.load()
    b = {"uv": [u, v], "size": size}
    for face, (fx, fy, fw, fh) in blocks.faces(b).items():
        for yy in range(fh):
            for xx in range(fw):
                c = painter(face, xx, yy, fw, fh)
                if c:
                    px[fx + xx, fy + yy] = c


def helmet_paint(face, x, y, w, h):
    if face == "bottom":
        return None                                  # open at the neck
    if face == "front":
        r = math.hypot(x - 3.5, y - 3.7)
        if r < 2.2:
            return (255, 255, 255, 255) if (x, y) == (2, 2) else GLASS
        if r < 3.2:
            return BRASS_DARK
    if face in ("side_a", "side_b"):
        r = math.hypot(x - 3.5, y - 3.5)
        if r < 1.5:
            return GLASS
        if r < 2.4:
            return BRASS_DARK
    if face == "top" and 3 <= x <= 4 and 3 <= y <= 4:
        return BRASS_DARK                            # the air valve
    if (x in (0, w - 1) or y in (0, h - 1)) and (x + y) % 2 == 0:
        return BRASS_DARK                            # rivets round the edges
    return shade(BRASS, 14) if (x + 2 * y) % 7 == 0 else BRASS


def suit_body(face, x, y, w, h):
    if face == "front" and x in (w // 2 - 1, w // 2):
        return SUIT_BLUE if y % 3 else SUIT_YELLOW   # the zip
    if face in ("front", "back") and (x in (0, w - 1)):
        return SUIT_YELLOW
    if face in ("side_a", "side_b"):
        return SUIT_BLUE if y < 4 else SUIT
    return SUIT


def suit_arm(face, x, y, w, h):
    if face in ("top", "bottom"):
        return SUIT
    if y >= h - 2:
        return SUIT_BLUE                             # cuffs
    if face in ("side_a", "side_b") and y < 4:
        return SUIT_BLUE
    return SUIT


def armour_textures():
    """(helmet, wetsuit) armour pictures in the game's 64 x 32 armour layout."""
    helm = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    paint_box(helm, 0, 0, (8, 8, 8), helmet_paint)
    suit = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    paint_box(suit, 16, 16, (8, 12, 4), suit_body)
    paint_box(suit, 40, 16, (4, 12, 4), suit_arm)
    return helm, suit


def flipper_model():
    boot = lambda face, x, y, w, h: RUBBER if y > 0 or face == "top" else shade(RUBBER, 20)

    def fin_paint(face, x, y, w, h):
        if face in ("top", "bottom"):
            if x in (0, w - 1) or y == 0:
                return FLIPPER_DARK
            return FLIPPER_DARK if x % 2 == 1 and y > 1 else FLIPPER
        return FLIPPER_DARK
    cubes = {
        "rightLeg": [{"origin": [-4.4, -0.5, -2.5], "size": [5, 4, 5], "paint": boot},
                     {"origin": [-5.0, -0.5, -10.5], "size": [5, 1, 8], "paint": fin_paint}],
        "leftLeg": [{"origin": [-0.6, -0.5, -2.5], "size": [5, 4, 5], "paint": boot},
                    {"origin": [0.0, -0.5, -10.5], "size": [5, 1, 8], "paint": fin_paint}],
    }
    allc = [c for cs in cubes.values() for c in cs]
    image, width, height = blocks.texture(allc, width=64)
    bones = [{"name": "waist", "pivot": [0, 12, 0]},
             {"name": "body", "parent": "waist", "pivot": [0, 24, 0]}]
    for name, pivot in (("rightLeg", [-1.9, 12, 0]), ("leftLeg", [1.9, 12, 0])):
        bones.append({"name": name, "parent": "body", "pivot": pivot,
                      "cubes": [{k: c[k] for k in ("origin", "size", "uv")} for c in cubes[name]]})
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.ocean.flippers", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 1, 0]},
        "bones": bones}]}
    return geo, image


def helmet_icon():
    return grid([
        "................",
        ".....DDDDDD.....",
        "....DBBBBBBD....",
        "...DBBBDDBBBD...",
        "..DBBDDGGDDBBD..",
        "..DBDGGWGGGDBD..",
        "..DBDGWGGGGDBD..",
        "..DBDGGGGGGDBD..",
        "..DBDGGGGGGDBD..",
        "..DBBDDGGDDBBD..",
        "...DBBBDDBBBD...",
        "...DDDDDDDDDD...",
        "..DBBBBBBBBBBD..",
        "..DDDDDDDDDDDD..",
        "................",
        "................",
    ], {"D": "6e5222", "B": "c9a04a", "G": "9fe3f0", "W": "ffffff"})


def flippers_icon():
    return grid([
        "................",
        "..KKKK....KKKK..",
        "..KKKK....KKKK..",
        "..KKKK....KKKK..",
        "..TTTT....TTTT..",
        ".TTdTTT..TTdTTT.",
        ".TTdTTT..TTdTTT.",
        ".TdTdTT..TdTdTT.",
        "TTdTdTTTTTdTdTTT",
        "TTdTdTTTTTdTdTTT",
        "TdTdTdTTTdTdTdTT",
        "TdTdTdTTTdTdTdTT",
        "TTTTTTTTTTTTTTTT",
        "dddddddddddddddd",
        "................",
        "................",
    ], {"K": "2a2d34", "T": "1fb0a0", "d": "137a70"})


def wetsuit_icon():
    return grid([
        "................",
        "...KKKK..KKKK...",
        "..KKKKKyyKKKKK..",
        ".KKKKKKbbKKKKKK.",
        ".KKKKKKbbKKKKKK.",
        ".KKKKKKyyKKKKKK.",
        ".KK.KKKbbKKK.KK.",
        ".KK.KKKbbKKK.KK.",
        ".bb.KKKyyKKK.bb.",
        "....KKKbbKKK....",
        "....KKKKKKKK....",
        "....KKK..KKK....",
        "....KKK..KKK....",
        "....KKK..KKK....",
        "....bbb..bbb....",
        "................",
    ], {"K": "24272e", "b": "2f7fd0", "y": "f2c230"})


def attachable(pack, item, geometry, texture, part, custom=False):
    """The two attachables the game wants for a piece of armour: one for players, one for others (armour stands)."""
    short = item.split(":")[1]
    base = {"materials": {"default": "armor", "enchanted": "armor_enchanted"},
            "textures": {"default": texture, "enchanted": "textures/misc/enchanted_actor_glint"},
            "render_controllers": ["controller.render.armor"]}
    setup = {"helmet": "v.helmet_layer_visible = 0.0;", "chestplate": "v.chest_layer_visible = 0.0;",
             "boots": "v.boot_layer_visible = 0.0;"}[part]
    other = dict(base, identifier=item, geometry={"default": geometry if custom else f"geometry.humanoid.armor.{part}"},
                 scripts={"parent_setup": setup})
    player = dict(base, identifier=f"{item}.player", item={item: "query.owner_identifier == 'minecraft:player'"},
                  geometry={"default": geometry if custom else f"geometry.player.armor.{part}"},
                  scripts={"parent_setup": setup, "animate": ["offset"]},
                  animations={"offset": f"animation.armor.{part}.offset"})
    pack.json(pack.rp / f"attachables/{short}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": other}})
    pack.json(pack.rp / f"attachables/{short}.player.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": player}})


def gear(pack):
    helm_tex, suit_tex = armour_textures()
    folder = pack.rp / "textures/ocean/models"
    folder.mkdir(parents=True, exist_ok=True)
    helm_tex.save(folder / "diving_helmet.png")
    suit_tex.save(folder / "wetsuit.png")
    geo, flip_tex = flipper_model()
    flip_tex.save(folder / "flippers.png")
    pack.json(pack.rp / "models/entity/flippers.geo.json", geo)
    icons = {"helmet": helmet_icon(), "wetsuit": wetsuit_icon(), "flippers": flippers_icon()}
    for key, g in GEAR.items():
        wear, enchant, part = WEAR_SLOT[g["slot"]]
        pack.item(g["item"], g["name"], icon=icons[key], category="equipment", stack=1,
                  group=f"minecraft:itemGroup.name.{part}", tags=["minecraft:is_armor", "ocean:diving_gear"], components={
                      "minecraft:wearable": {"slot": wear, "protection": g["protection"]},
                      "minecraft:enchantable": {"slot": enchant, "value": 10}})
        short = g["item"].split(":")[1]
        attachable(pack, g["item"], "geometry.ocean.flippers" if key == "flippers" else None,
                   f"textures/ocean/models/{short}", part, custom=key == "flippers")


# ================================================================ the script table
def table_js():
    swimmers = [{"key": k, "id": f"ocean:{k}", "name": BY_KEY[k]["name"], "shark": bool(sw.get("shark")),
                 "lives": sw["lives"], "box": list(sw["box"]), "crawler": bool(sw.get("crawler")),
                 "rarity": BY_KEY[k]["rarity"]} for k, sw in SWIMMERS.items()]
    return ("// MADE BY tools/make_ocean.py from tools/ocean/dive_gen.py - change it there, not here.\n"
            f"export const SWIMMERS = {json.dumps(swimmers, indent=1)};\n"
            "export const SWIMMER_BY_ID = Object.fromEntries(SWIMMERS.map((s) => [s.id, s]));\n"
            f"export const VANILLA_CATCH = {json.dumps(VANILLA_CATCH, indent=1)};\n"
            f"export const HARPOON = {json.dumps(HARPOON, indent=1)};\n"
            f"export const GEAR = {json.dumps(GEAR, indent=1)};\n")


def build(pack):
    for key in SWIMMERS:
        assert key in BY_KEY, f"{key}: a swimmer must be a creature in catches.py"
    for key, row in BY_KEY.items():
        assert key in SWIMMERS or key in VANILLA_CATCH.values(), \
            f"{key} doesn't swim in the sea: give it a model with INFO (dive_models_*.py) or a game mob (VANILLA_CATCH)"
    assert set(SWIMMERS) <= set(MODELS), sorted(set(SWIMMERS) - set(MODELS))
    animations = {}
    for key, sw in SWIMMERS.items():
        pack.json(pack.bp / f"entities/{key}.json", swimmer_behavior(key, sw))
        pack.json(pack.bp / f"spawn_rules/{key}.json", spawn_rule(key, sw))
        geo, image, model = model_of(key)
        assert not bad_pixels(key, model), f"{key}: {bad_pixels(key, model)}"
        animations.update(swimmer_client(pack, key, geo, image, model))
        name = BY_KEY[key]["name"]
        pack.lang(f"entity.ocean:{key}.name", name)
        pack.lang(f"item.spawn_egg.entity.ocean:{key}.name", f"Spawn {name}")
    animations.update(harpoon(pack))
    gear(pack)
    pack.json(pack.rp / "animations/ocean_dive.animation.json", {"format_version": "1.8.0", "animations": animations})
    pack.json(pack.rp / "render_controllers/ocean_dive.render_controllers.json", {
        "format_version": "1.8.0", "render_controllers": {"controller.render.ocean.swimmer": {
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}})
    pack.text(pack.bp / "scripts/dive_table.js", table_js())
    # no drowned: this rule takes the place of the game's own (same name), and never lets one spawn
    # (scripts/drowned.js takes away any that turn up another way)
    pack.json(pack.bp / "spawn_rules/drowned.json", {"format_version": "1.8.0", "minecraft:spawn_rules": {
        "description": {"identifier": "minecraft:drowned", "population_control": "monster"}, "conditions": []}})
