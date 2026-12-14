"""Boss battles (2026-12-07, the son: "can you also add some cool boss battles"; 2026-12-09: "more, harder,
bosses").

Six sea bosses you call on purpose with a call item from the Shack Desk, and fight with the Harpoon:

    crab     Big Pinch, the giant crab          in the shallows
    shark    Old Gnasher, the giant shark       out in the sea
    kraken   The Kraken (and its arms)          over deep water
    puffer   Prickles, the giant pufferfish     out in the sea          (the hard ones start here)
    ship     The Foggy Dutchman, a ghost ship   out in the sea
    serpent  Stormcoil, the sea serpent         over the deep sea       (the last and hardest)

The fights are scripts/boss.js (the first three and everything they share) and scripts/boss_more.js (the three
hard ones); every number they use is in BOSSES / FIGHT below -> scripts/boss_table.js.
A boss never walks or swims by itself: the script moves it and picks what it does, and tells the game which
move to show through the entity property ocean:act (the number of an animation in the boss's "acts" list).
Kind rules: a boss only comes when called, never near the shack by itself; a boss never kills a player - a hit
that would is turned into being "tossed out of the fight" (boss.js toss); everybody in a fight can breathe under
water (FIGHT breath); a boss that is left alone goes home and its call item comes back.

Models and moves: tools/ocean/boss_models_a.py (crab, shark), boss_models_b.py (kraken, arm), boss_models_c.py
(pufferfish, the things bosses shoot, ghost wisp), boss_models_d.py (ghost ship), boss_models_e.py (sea serpent:
head, body piece, tail).
Design notes: OceanAddon/design/bosses.md.
"""
import importlib
import json

from . import blocks
from .common import NS, grid

ENTITY_FORMAT = "1.21.40"

# ---------------------------------------------------------------- things you can tune
FIGHT = {
    "harpoon": 10,        # damage of one harpoon bolt on a boss
    "tired_times": 2,     # ...times this while the boss is tired or dizzy ("hit it now!")
    "range": 56,          # blocks: players this close are in the fight (and see the health bar)
    "leave_after": 25,    # seconds with nobody in range before the boss goes home (the call item comes back)
    "longest": 900,       # seconds: after this long the boss goes home too
    "toss_far": 26,       # blocks a player is tossed away instead of being killed
    "toss_health": 10,    # ...and they are healed up to this (20 = full)
    "toss_heals": 0.1,    # ...while the boss gets this much of its health back
    "arm_hits": 2,        # harpoon hits to beat one of the Kraken's arms
    "breath": 6,          # seconds of Water Breathing everybody in the fight keeps getting (nobody drowns in a fight)
}

BOSSES = {
    "crab": {
        "id": "ocean:boss_crab", "model": "boss_crab", "name": "Big Pinch", "what": "the giant crab",
        "health": 140, "box": (3.2, 2.2), "prize": 300, "needs": None,
        "call": {"item": "ocean:crab_rattle", "name": "Crab Rattle", "price": 150},
        "trophy": {"item": "ocean:big_pinch_claw", "name": "Big Pinch's Claw"},
        "where": "in shallow sea water - somewhere you can nearly stand", "depth": (1, 9), "ahead": 9,
        "tip": "Swim up when it rears up to slam. When it is tired, hit it!",
        "acts": ["idle", "walk", "pinch_windup", "pinch", "slam_windup", "slam", "tired", "spit", "spin"],
        "speed": 0.13, "fast": 0.19,     # blocks a tick: walking, and walking when it is angry (half health)
        "leash": 36,                     # blocks: it never goes further than this from where it came up
        "rest": 1.4, "fast_rest": 0.8,   # seconds between attacks
        "pinch": {"reach": 4.6, "windup": 0.8, "hit": 0.4, "damage": 4, "push": 1.0},
        "slam": {"reach": 6.0, "windup": 1.5, "hit": 0.5, "damage": 6, "push": 1.6, "high": 2.6, "tired": 4.0},
        "spit": {"from": 7.5, "bubbles": 3, "every": 0.5, "speed": 0.5, "damage": 3, "reach": 1.3, "life": 3.5},
        "spin": {"windup": 1.0, "time": 3.5, "speed": 0.4, "damage": 5, "reach": 2.7, "push": 1.4, "tired": 5.0},
    },
    "shark": {
        "id": "ocean:boss_shark", "model": "boss_shark", "name": "Old Gnasher", "what": "the giant shark",
        "health": 220, "box": (2.6, 2.2), "prize": 800, "needs": "crab",
        "call": {"item": "ocean:shark_lure", "name": "Giant Shark Lure", "price": 400},
        "trophy": {"item": "ocean:gnasher_tooth", "name": "Old Gnasher's Tooth"},
        "where": "out at sea, over water at least 7 deep", "depth": (7, None), "ahead": 14,
        "tip": "Swim sideways when it shakes - it charges in a straight line. After its charges it is tired!",
        "acts": ["swim", "windup", "charge", "tired", "swipe", "whirl"],
        "long": 9.0,                     # blocks from nose to tail (the harpoon can hit it anywhere along that)
        "circle": {"far": 11, "speed": 0.36, "time": (3.0, 5.0), "fast_time": (1.8, 3.0)},
        "charge": {"windup": 1.2, "speed": 0.95, "far": 26, "damage": 7, "reach": 2.3, "push": 1.5,
                   "count": 3, "tired": 5.0},
        "swipe": {"reach": 4.2, "windup": 0.35, "time": 0.6, "damage": 4, "push": 1.4, "rest": 4.0},
        "whirl": {"time": 3.0, "far": 6, "speed": 0.5, "pull_from": 14, "pull": 0.35},
    },
    "kraken": {
        "id": "ocean:boss_kraken", "model": "boss_kraken", "name": "The Kraken", "what": "the monster of the deep",
        "health": 320, "box": (3.6, 5.0), "prize": 2000, "needs": "shark",
        "call": {"item": "ocean:kraken_horn", "name": "Kraken Horn", "price": 900},
        "trophy": {"item": "ocean:kraken_eye", "name": "Kraken's Eye Pearl"},
        "where": "over deep water, at least 12 deep", "depth": (12, None), "ahead": 13,
        "tip": "Beat its arms first: then it is dizzy and you can hit it!",
        "acts": ["idle", "rise", "roar", "ink", "dizzy"],
        "under": 5.0,                    # its feet are this far under the sea's surface (its top just reaches it)
        "rise": 2.0, "roar": 1.2,
        "arms": 4, "more_arms": 6,       # arms in a wave; and when it is angry (half health)
        "arm_hurts": 8,                  # every beaten arm hurts the Kraken this much
        "dizzy": 8.0, "fast_dizzy": 7.0,
        "ink": {"time": 1.0, "reach": 20, "blind": 4.0},
    },
    # ------------------------------------------------------------ the hard ones (2026-12-09)
    "puffer": {
        "id": "ocean:boss_puffer", "model": "boss_puffer", "name": "Prickles", "what": "the giant pufferfish",
        "health": 380, "box": (3.0, 3.0), "prize": 3000, "needs": "kraken",
        "call": {"item": "ocean:bubble_whistle", "name": "Bubble Whistle", "price": 1400},
        "trophy": {"item": "ocean:prickles_spike", "name": "Prickles' Spike"},
        "where": "out at sea, over water at least 8 deep", "depth": (8, None), "ahead": 12,
        "tip": "Swim up or down when it puffs up - its spikes fly out flat. When it lets its air out, hit it!",
        "acts": ["swim", "aim", "shoot", "puff", "burst", "bounce", "tired"],
        "keep": 8.0,                     # blocks it likes to stay from the player it is after
        "mid": 1.5, "puffed_mid": 2.05,  # its middle is this far above its feet (the model rises when it puffs up)
        "mouth": (1.5, 1.1),             # where its spikes come out: blocks in front of its middle, above its feet
        "speed": 0.17, "fast": 0.23,     # blocks a tick: swimming, and when it is angry (half health)
        "rest": 1.5, "fast_rest": 0.8,   # seconds between attacks
        # a fan of spikes at a player (3 fans when it is angry); after `before_puff` rounds of that it puffs up
        "shoot": {"windup": 0.9, "time": 0.4, "spikes": 5, "more": 7, "fan": 48, "speed": 0.55, "damage": 4,
                  "reach": 1.0, "life": 3.0, "volleys": 1, "more_volleys": 2, "between": 0.5, "before_puff": 2},
        # puffed up nothing hurts it. Burst: a flat ring of spikes at its own height (swim up or down!). Angry: a
        # second burst `second` seconds later, two rings tilted up and down by `tilt` degrees (now stay level!)
        "puff": {"windup": 1.3},
        "burst": {"time": 0.5, "at": 0.15, "spikes": 14, "speed": 0.45, "damage": 5, "reach": 1.1, "life": 3.2,
                  "tilt": 32, "second": 0.9},
        # ...then it rolls after a player like a spiky ball; a bump hurts and slows you for `slow` seconds
        "bounce": {"time": 4.0, "speed": 0.26, "fast": 0.31, "damage": 6, "reach": 2.9, "push": 1.6, "slow": 3.0,
                   "again": 1.0},
        "tired": 4.5, "fast_tired": 3.5,  # seconds it floats about worn out afterwards (hits count double)
    },
    "ship": {
        "id": "ocean:boss_ship", "model": "boss_ship", "name": "The Foggy Dutchman", "what": "the ghost ship",
        "health": 460, "box": (4.0, 5.0), "prize": 5000, "needs": "puffer",
        "call": {"item": "ocean:ghost_lantern", "name": "Ghost Lantern", "price": 2400},
        "trophy": {"item": "ocean:ghost_wheel", "name": "Ghost Captain's Wheel"},
        "where": "out at sea, over water at least 10 deep", "depth": (10, None), "ahead": 18,
        "tip": "Keep away from the rings on the water - that is where its cannonballs land. When it sinks, watch "
               "the bubbles and get away from them: it bursts up there. Then it is stuck - hit it!",
        "acts": ["sail", "aim", "fire", "sink", "under", "rise", "tired"],
        "draft": 1.5,                    # its keel is this far under the sea's surface
        # the harpoon hits it anywhere along its hull: within `r` blocks of the line from bow to stern (`long`
        # blocks), from `low` to `high` blocks above its keel
        "long": 13.0, "hull": {"r": 2.5, "low": -0.5, "high": 7.5},
        # where the cannonballs come out (the model's three ports a side, boss_models_d.py): blocks out from the
        # middle, above the keel, and toward the bow
        "muzzles": {"out": 2.95, "high": 3.0, "along": (1.5, -0.25, -2.0)},
        "circle": {"far": 15, "speed": 0.3, "fast": 0.36},
        # cannons: the balls take `fly` seconds to come down on rings marked on the water (one on a player, one
        # where that player is swimming to, the rest within `spread` blocks); a ball hurts everybody within
        # `reach` blocks of its ring who is less than `deep` blocks under the surface
        "broadside": {"every": (3.5, 5.0), "fast_every": (2.2, 3.2), "windup": 1.0, "time": 0.5, "balls": 3, "more": 5,
                      "spread": 5.5, "fly": 1.5, "arc": 7.0, "damage": 6, "reach": 2.6, "push": 1.2, "deep": 3.5,
                      "before_dive": 2},
        # it sinks, follows a player from below for `follow` seconds (bubbles show where), stays put for `lock`
        # seconds, then bursts up: everybody within `reach` blocks (and less than `deep` under the surface) is hit.
        # Then it is stuck for `tired` seconds. Angry: it goes down a second time at once (`twice_lock`).
        "dive": {"sink": 1.5, "follow": 1.6, "lock": 1.0, "rise": 1.2, "hit_at": 0.45, "damage": 8, "reach": 4.6,
                 "push": 1.8, "deep": 7.0, "tired": 5.0, "fast_tired": 4.0, "twice_lock": 0.8},
        # angry: ghost wisps that swim slowly after the players; a harpoon bolt pops one
        "wisps": {"count": 3, "every": 13.0, "speed": 0.13, "damage": 4, "reach": 1.2, "life": 10.0, "push": 0.8},
    },
    "serpent": {
        "id": "ocean:boss_serpent", "model": "boss_serpent", "name": "Stormcoil", "what": "the sea serpent",
        "health": 520, "box": (2.4, 2.4), "prize": 9000, "needs": "ship", "dark": True,
        "call": {"item": "ocean:storm_conch", "name": "Storm Conch", "price": 4000},
        "trophy": {"item": "ocean:stormcoil_scale", "name": "Stormcoil's Scale"},
        "where": "over the deep sea, at least 14 deep", "depth": (14, None), "ahead": 16,
        "tip": "Aim for its head! Swim sideways when it lunges, and up or down out of its ring when it coils "
               "round you - then it ties itself in a knot.",
        "acts": ["swim", "windup", "lunge", "tired", "roar", "coil"],
        # (2026-12-12, the family: "much harder than the others" - it was harder in every way at once. Now it is
        # one step up from the ghost ship: its hits are the ship's (6-8), it is tired as long (5 s), it swims no
        # faster than the shark, a hit on its body counts 7 of 10, and the storm is no thicker than the ship's
        # angry cannon fire. What still makes it the last boss: the most health, the small target that pays best,
        # three kinds of attack that each want a different way out.)
        # its body: `pieces` body pieces + a tail, strung along the way its head swam (blocks between them)
        # (from the models, boss_models_e.py: 30 px head to first piece, 24 px between pieces - the glowing stripe
        # only lines up from piece to piece at these distances)
        "pieces": 10, "neck": 1.875, "gap": 1.5, "tail_gap": 1.5,
        "body_hit": 7,                   # a harpoon bolt on its body takes only this much (the head: FIGHT harpoon)
        # a near miss on its head is a hit: a bolt that passes within `r` blocks of the line from the middle of
        # its head to the tip of its snout (`snout` blocks ahead; the model's head is 3 blocks long, its box 2.4)
        "head_hit": {"r": 1.5, "snout": 1.8},
        "weave": {"far": 12, "speed": 0.36, "fast": 0.42, "wave": 2.0, "time": (2.5, 4.0), "fast_time": (2.0, 3.0)},
        "lunge": {"windup": 1.1, "speed": 1.0, "far": 20, "damage": 7, "reach": 2.0, "push": 1.6, "count": 3,
                  "more": 4, "between": (1.0, 1.5), "fast_between": (0.8, 1.1), "tired": 5.0},
        # it swims a ring round a player, then squeezes: everybody inside the ring (`reach` blocks from its
        # middle) and within `high` blocks of its height is hit. Nobody caught: it is in a knot (`knot_tired`).
        # (The ring never comes nearer the surface than `high` + 0.8: floating on top is always "up out of it".)
        "coil": {"far": 5.0, "speed": 0.62, "time": 3.2, "fast_time": 2.8, "damage": 8, "reach": 5.0, "high": 2.0,
                 "push": 0.6, "caught_tired": 3.0, "knot_tired": 6.0},
        # angry: head out of the water, it calls lightning: every `every` seconds a ring on the water at each
        # player (and one where they are swimming to), struck `delay` seconds later - everybody within `reach`
        # blocks who is less than `deep` blocks under the surface is hit
        "storm": {"time": 4.0, "every": 1.0, "delay": 1.5, "damage": 6, "reach": 2.6, "deep": 3.5, "push": 1.0},
    },
}

# one of the Kraken's arms (a creature of its own; boss.js counts its hits, nothing hurts it for real)
ARM = {
    "id": "ocean:kraken_arm", "model": "kraken_arm", "name": "Kraken Arm", "box": (1.2, 7.0),
    "acts": ["sway", "rise", "windup", "slam", "recover", "sink"],
    "under": 4.0,                        # its foot is this far under the sea's surface (3 blocks poke out)
    "near": (3.5, 6.0),                  # it comes up this far from a player
    "rise": 1.0, "windup": 1.0, "slam": 0.4, "hit_at": 0.2, "recover": 0.8, "sink": 1.0,
    "reach": 7.0,                        # it slams at a player this close (more than "near": nobody is safe
                                         # just by standing still)...
    "long": 7.0, "wide": 1.6,            # ...and hits a strip this long and this far to each side
    "damage": 5, "push": 1.3,
    "every": (3.0, 4.5), "first": (1.5, 3.0),   # seconds between slams; before the first
    "bored": 9.0,                        # seconds with nobody near before it goes under and comes up near a player
}

# creatures that belong to a boss: pieces of its body and things it shoots (boss_more.js moves them all)
PARTS = {
    "serpent_body": {"id": "ocean:serpent_body", "model": "serpent_body", "name": "Stormcoil", "box": (1.8, 1.8),
                     "acts": ["swim", "tired"]},
    "serpent_tail": {"id": "ocean:serpent_tail", "model": "serpent_tail", "name": "Stormcoil", "box": (1.6, 1.6),
                     "acts": ["swim", "tired"]},
    # a spike or a cannonball (which one: its move), too small to be hit
    "shot": {"id": "ocean:boss_shot", "model": "boss_shot", "name": "Spike", "box": (0.2, 0.2),
             "acts": ["spike", "ball"]},
    "wisp": {"id": "ocean:boss_wisp", "model": "boss_wisp", "name": "Ghost Wisp", "box": (0.9, 0.9),
             "acts": ["float", "pop"]},
}

ORDER = ["crab", "shark", "kraken", "puffer", "ship", "serpent"]


# ================================================================ models
def _models():
    """-> ({key: model maker}, {key: it glows}, {key: the skin's width in pixels, if the model asks for one})"""
    out, glow, width = {}, {}, {}
    for name in ("boss_models_a", "boss_models_b", "boss_models_c", "boss_models_d", "boss_models_e"):
        mod = importlib.import_module(f"{__package__}.{name}")
        out.update(mod.MODELS)
        glow.update(getattr(mod, "GLOW", {}))
        width.update(getattr(mod, "TEXTURE_WIDTH", {}))
    return out, glow, width


def model_of(key, box):
    """-> (geometry json, texture image, {animation name: body}, glows, has a "pitch" bone) for a boss model."""
    models, glow, widths = _models()
    model = models[key]()
    cubes = [cu for b in model["bones"] for cu in b["cubes"]]
    # (blocks.texture picks 128 pixels at most by itself: too narrow for a boss's biggest boxes)
    need = max(2 * (int(-(-cu["size"][0] // 1)) + int(-(-cu["size"][2] // 1))) for cu in cubes)
    image, width, height = blocks.texture(cubes, widths.get(key) or (
        32 if need <= 32 else 64 if need <= 64 else 128 if need <= 128 else 256 if need <= 256 else 512))
    bones, span, top, low = [], 0.0, 0.0, 0.0
    for b in model["bones"]:
        out = {k: v for k, v in b.items() if k != "cubes"}
        out["cubes"] = []
        for cu in b["cubes"]:
            c = {"origin": cu["origin"], "size": cu["size"], "uv": cu["uv"]}
            if "rotation" in cu:
                c["rotation"], c["pivot"] = cu["rotation"], cu["pivot"]
            out["cubes"].append(c)
            span = max(span, *(abs(cu["origin"][i]) + cu["size"][i] for i in (0, 2)))
            top = max(top, cu["origin"][1] + cu["size"][1])
            low = min(low, cu["origin"][1])
        bones.append(out)
    # (a boss's moves throw its parts far about: draw it even when only a corner of this big box is on screen)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ocean.{key}", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": round(span * 2 / 16 + 8, 1),
                        "visible_bounds_height": round((top - low) / 16 + 10, 1),
                        "visible_bounds_offset": [0, round((top + low) / 32, 2), 0]},
        "bones": bones}]}
    return geo, image, model["anims"], bool(glow.get(key)), any(b["name"] == "pitch" for b in bones)


# ================================================================ behavior
# what never hurts a boss, whoever does it (walls it is moved through, falls, fire, other creatures' magic...)
NO_HARM = ["suffocation", "fall", "drowning", "fire", "fire_tick", "lava", "magma", "contact", "lightning", "freezing",
           "block_explosion", "entity_explosion", "falling_block", "anvil", "magic", "wither", "stalactite", "stalagmite",
           "fly_into_wall", "starve"]


def behavior(identifier, family, box, health, boss_name=None, shielded=False, dark=False):
    comps = {
        "minecraft:type_family": {"family": ["ocean_boss", family, "mob"]},
        "minecraft:collision_box": {"width": box[0], "height": box[1]},
        "minecraft:health": {"value": health, "max": health},
        # the script moves it: nothing pushes it, it doesn't fall, walls don't stop it
        "minecraft:physics": {"has_gravity": False, "has_collision": False},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:movement": {"value": 0.0},
        "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0, "total_supply": 15},
        "minecraft:fire_immune": {},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": "loot_tables/empty.json"},
        # Players hurt it (the harpoon's hit is given by the script in the player's name) - but nobody does while
        # its shield is up (the crab's spin, the Kraken while its arms are out) - and the world never does (NO_HARM).
        # How the game reads this list (tried out on a server, 2026-12-07): it takes the FIRST trigger whose cause
        # fits; if that trigger's filter says no, the damage is DEALT (later triggers are not asked). A filter on
        # "other" is false when nobody did the damage. And the cause "none" means every cause.
        "minecraft:damage_sensor": {"triggers": [
            {"cause": "void", "deals_damage": "yes"},
            *({"cause": c, "deals_damage": "no"} for c in NO_HARM),
            {"cause": "all", "deals_damage": "no", "on_damage": {"filters": {
                "test": "bool_property", "domain": "ocean:shield", "value": True}}}]},
        "minecraft:conditional_bandwidth_optimization": {},
    }
    if boss_name:
        comps["minecraft:boss"] = {"name": boss_name, "hud_range": FIGHT["range"], "should_darken_sky": dark}
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": identifier, "is_spawnable": False, "is_summonable": True,
                        "properties": {
                            "ocean:act": {"type": "int", "range": [0, 15], "default": 0, "client_sync": True},
                            "ocean:shield": {"type": "bool", "default": shielded, "client_sync": False}}},
        "component_groups": {}, "components": comps, "events": {}}}


LENIENT = set()     # models that may lack a move (it then shows the first one); none do today


def client(pack, identifier, key, acts, box):
    """Writes the model, skin and client entity; returns (animations, controller) to add to the shared files."""
    geo, image, anims, glows, pitched = model_of(key, box)
    pack.json(pack.rp / f"models/entity/{key}.geo.json", geo)
    folder = pack.rp / "textures/ocean/entity"
    folder.mkdir(parents=True, exist_ok=True)
    image.save(folder / f"{key}.png")
    have = [a for a in acts if a in anims]
    assert key in LENIENT or len(have) == len(acts), f"{key}: no animation for {[a for a in acts if a not in anims]}"
    ctrl = f"controller.animation.ocean.{key}"
    # one state for each move; ocean:act says which (a move the model doesn't have shows the first one)
    index = {i: (a if a in anims else (have[0] if have else None)) for i, a in enumerate(acts)}
    states = {}
    for i, a in index.items():
        others = [{f"s{j}": f"q.property('ocean:act') == {j}"} for j in index if j != i]
        states[f"s{i}"] = {"animations": [a] if a else [], "transitions": others, "blend_transition": 0.15}
    controller = {ctrl: {"initial_state": "s0", "states": states}}
    pack.json(pack.rp / f"entity/{key}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {
        "description": {
            "identifier": identifier,
            "materials": {"default": "entity_emissive" if glows else "entity_alphatest"},
            "textures": {"default": f"textures/ocean/entity/{key}"},
            "geometry": {"default": f"geometry.ocean.{key}"},
            "render_controllers": ["controller.render.ocean.swimmer"],
            "animations": {**{a: f"animation.ocean.{key}.{a}" for a in have}, "moves": ctrl,
                           **({"pitch": f"animation.ocean.{key}.pitch"} if pitched else {})},
            "scripts": {"animate": ["moves"] + (["pitch"] if pitched else [])}}}})
    out = {f"animation.ocean.{key}.{a}": anims[a] for a in have}
    if pitched:
        # a model with a "pitch" bone tips up and down with the creature's own pitch (boss_more.js turns it along
        # the way it moves; the game's dolphin does the same with this number)
        out[f"animation.ocean.{key}.pitch"] = {"loop": True, "bones": {"pitch": {"rotation": ["q.target_x_rotation", 0, 0]}}}
    return out, controller


# ================================================================ items (drawn here)
def _icon(rows, pal):
    return grid(rows, pal)


ICONS = {
    # a wooden rattle with a little red crab on it
    "crab_rattle": (["................", "......rr..rr....", ".....r.rrrr.r...", "......rRRRRr....", ".....rRRkRkRr...",
                     "....r.rRRRRr.r..", "......wwwwww....", ".....wWWWWWWw...", ".....wWbWWbWw...", ".....wWWWWWWw...",
                     "......wwwwww....", ".......hh.......", ".......hh.......", ".......hh.......", ".......hH.......",
                     "................"],
                    {"r": "9e2c1c", "R": "d8452e", "k": "1b1b1b", "w": "8a5a2a", "W": "c8924a", "b": "5a3a1a",
                     "h": "6a4420", "H": "4a2e14"}),
    # a big red-and-white float with a hook and a fish on it
    "shark_lure": (["................", ".......ss.......", ".......ss.......", "......RRRR......", ".....RRRRRR.....",
                    ".....RRRRRR.....", ".....WWWWWW.....", ".....WWWWWW.....", "......WWWW......", ".......ss.......",
                    ".......ss.......", "....ff.ss..h....", "...fFFfss..h....", "....ff..hhhh....", "................",
                    "................"],
                   {"s": "c8ccd4", "R": "d8302a", "W": "f4f4f0", "f": "3a78c8", "F": "9fd0f0", "h": "8a8e98"}),
    # a curly sea-shell horn, purple inside
    "kraken_horn": (["................", "..........ggg...", ".........gGGGg..", "........gGGpGg..", ".......gGGppGg..",
                     "......gGGGpGg...", ".....gGGGGGg....", "....gGGgGGg.....", "...gGGgGGg......", "..gWGgGGg.......",
                     "..gWWGGg........", "..gWWWg.........", "...ggg..........", "................", "................",
                     "................"],
                    {"g": "6a5a3a", "G": "e8d8b0", "p": "8a4ac0", "W": "fff8e0"}),
    # trophies
    "big_pinch_claw": (["................", "....rrr.........", "...rRRRr........", "..rRRRRRr..rr...", "..rRRRRRRrrRRr..",
                        "..rRRRRRRRRRRr..", "...rRRRRRRRRr...", "....rRRRRRRr....", "...rRRrrRRr.....", "..rRRr..rr......",
                        "..rRr...........", "...rRr....wW....", "....rRRr.wW.....", ".....rrRRW......", ".......rr.......",
                        "................"],
                       {"r": "8e2214", "R": "e8502e", "w": "c8ccd4", "W": "f4f4f0"}),
    "gnasher_tooth": (["................", "...gggggggggg...", "..gWWWWWWWWWWg..", "..gWWWWWWWWWWg..", "...gWWWWWWWWg...",
                       "...gWWWwWWWWg...", "....gWWWwWWg....", "....gWWWwWWg....", ".....gWWWWg.....", ".....gWWwWg.....",
                       "......gWWg......", "......gWWg......", ".......gg.......", "................", "................",
                       "................"],
                      {"g": "8a8e98", "W": "f8f6ec", "w": "d8d4c4"}),
    "kraken_eye": (["................", ".....pppppp.....", "...ppPPPPPPpp...", "..pPPyyyyyyPPp..", "..pPyyYYYYyyPp..",
                    ".pPyyYYkkYYyyPp.", ".pPyYYkkkkYYyPp.", ".pPyYYkkkkYYyPp.", ".pPyyYYkkYYyyPp.", "..pPyyYYYYyyPp..",
                    "..pPPyyyyyyPPp..", "...ppPPPPPPpp...", ".....pppppp.....", "................", "................",
                    "................"],
                   {"p": "3e1458", "P": "8a4ac0", "y": "f2c230", "Y": "fff0a0", "k": "1b1b1b"}),
    # ---- the hard ones: call items
    # a yellow whistle blowing bubbles
    "bubble_whistle": (["................", "...........b....", "..........bBb...", "...........b....", ".......b........",
                        "......bBb.......", ".......b........", "..yyyyyyyyy.....", ".yYYYYYYYYYyyyy.", ".yYYkkYYYYYYYYy.",
                        ".yYYkkYYYYYyyyy.", ".yYYYYYYYYYy....", ".yYYYYYYYYYy....", "..yyYYYYYyy.....", "....yyyyy.......",
                        "................"],
                       {"y": "8a6a1e", "Y": "f0c840", "k": "3a2a10", "b": "6ab8e8", "B": "dff4ff"}),
    # an iron lantern with a ghostly green light
    "ghost_lantern": (["................", ".......hh.......", "......h..h......", "......h..h......", ".....iiiiii.....",
                       "....iIIIIIIi....", "....igGGGGgi....", "....iGGwwGGi....", "....iGwWWwGi....", "....iGwWWwGi....",
                       "....iGGwwGGi....", "....igGGGGgi....", "....iIIIIIIi....", ".....iiiiii.....", "................",
                       "................"],
                      {"h": "8a8e98", "i": "2e3038", "I": "5a5e68", "g": "2a8a4a", "G": "5ae88a", "w": "b8ffd0",
                       "W": "f0fff4"}),
    # a blue spiral shell with a spark in the middle
    "storm_conch": (["................", "......bbbb......", "....bbBBBBbb....", "...bBBBwwBBBb...", "..bBBwwBBwBBBb..",
                     "..bBwBBbbBwBBb..", "..bBwBbyybBwBb..", "..bBwBbyybBwBb..", "..bBBwBbbBBwBb..", "...bBBwwwwwBb...",
                     "....bbBBBBBbb...", "......bbbBBBbb..", ".........bBBBb..", "..........bBb...", "...........b....",
                     "................"],
                    {"b": "1e3a6a", "B": "4a8ad8", "w": "c8e4ff", "y": "ffe860"}),
    # ---- the hard ones: trophies
    "prickles_spike": (["................", "............kk..", "...........kKk..", "..........cKk...", ".........cCc....",
                        "........cCCc....", ".......cCCc.....", "......cCCCc.....", ".....cCCCc......", "....cCCCCc......",
                        "...cCCCCc.......", "..sCCCCCc.......", "..sSCCCc........", "..ssSSc.........", "...sss..........",
                        "................"],
                       {"c": "b89a5a", "C": "f6e8b8", "k": "3a2a1a", "K": "6a4a2a", "s": "c8a040", "S": "e8c860"}),
    "ghost_wheel": (["................", ".......ww.......", "..w...wWWw...w..", "...w.wwWWww.w...", "....wWW..WWw....",
                     "...wW.w..w.Ww...", "..wW...ww...Ww..", ".wWWwwwGGwwwWWw.", ".wWWwwwGGwwwWWw.", "..wW...ww...Ww..",
                     "...wW.w..w.Ww...", "....wWW..WWw....", "...w.wwWWww.w...", "..w...wWWw...w..", ".......ww.......",
                     "................"],
                    {"w": "5a3a1a", "W": "a8743a", "G": "5ae88a"}),
    "stormcoil_scale": (["................", ".......gg.......", "......gGGg......", ".....gGTTGg.....", "....gGTTTTGg....",
                         "...gGTTttTTGg...", "..gGTTttttTTGg..", "..gGTtttwttTGg..", "..gGTTttwtTTGg..", "...gGTTttTTGg...",
                         "....gGTTTTGg....", ".....gGTTGg.....", "......gGGg......", ".......gg.......", "................",
                         "................"],
                        {"g": "0e2a4a", "G": "5ad8ff", "T": "1e6a8a", "t": "2a9ab8", "w": "e8faff"}),
}
assert all(len(rows) == 16 and all(len(r) == 16 for r in rows) for rows, _ in ICONS.values()), "an icon is 16 x 16"


# ================================================================ the script table
def table_js():
    def clean(d):
        return {k: (list(v) if isinstance(v, tuple) else clean(v) if isinstance(v, dict) else v) for k, v in d.items()}
    bosses = {k: {"key": k, **clean(b)} for k, b in BOSSES.items()}
    return ("// MADE BY tools/make_ocean.py from tools/ocean/boss_gen.py - change it there, not here.\n"
            f"export const FIGHT = {json.dumps(FIGHT, indent=1)};\n"
            f"export const BOSSES = {json.dumps(bosses, indent=1)};\n"
            f"export const ORDER = {json.dumps(ORDER)};\n"
            f"export const ARM = {json.dumps(clean(ARM), indent=1)};\n"
            f"export const PARTS = {json.dumps({k: clean(v) for k, v in PARTS.items()}, indent=1)};\n"
            "export const BOSS_BY_ID = Object.fromEntries(Object.values(BOSSES).map((b) => [b.id, b]));\n"
            "export const BOSS_BY_CALL = Object.fromEntries(Object.values(BOSSES).map((b) => [b.call.item, b]));\n")


def build(pack):
    animations, controllers = {}, {}
    for key, b in BOSSES.items():
        assert b["needs"] in (None, *BOSSES), key
        pack.json(pack.bp / f"entities/{b['model']}.json",
                  behavior(b["id"], f"ocean_{b['model']}", b["box"], b["health"], b["name"], dark=bool(b.get("dark"))))
        a, c = client(pack, b["id"], b["model"], b["acts"], b["box"])
        animations.update(a)
        controllers.update(c)
        pack.lang(f"entity.{b['id']}.name", b["name"])
        for part, glint in (("call", False), ("trophy", True)):
            it = b[part]
            short = it["item"].split(":")[1]
            rows, pal = ICONS[short]
            pack.item(it["item"], it["name"], _icon(rows, pal), stack=16 if part == "call" else 64,
                      components={"minecraft:glint": True} if glint else None)
    pack.json(pack.bp / f"entities/{ARM['model']}.json", behavior(ARM["id"], "ocean_kraken_arm", ARM["box"], 20))
    a, c = client(pack, ARM["id"], ARM["model"], ARM["acts"], ARM["box"])
    animations.update(a)
    controllers.update(c)
    pack.lang(f"entity.{ARM['id']}.name", ARM["name"])
    for part in PARTS.values():
        # (nothing hurts a part for real: boss_more.js counts the hits on it)
        pack.json(pack.bp / f"entities/{part['model']}.json",
                  behavior(part["id"], f"ocean_{part['model']}", part["box"], 20, shielded=True))
        a, c = client(pack, part["id"], part["model"], part["acts"], part["box"])
        animations.update(a)
        controllers.update(c)
        pack.lang(f"entity.{part['id']}.name", part["name"])
    pack.json(pack.rp / "animations/ocean_boss.animation.json", {"format_version": "1.8.0", "animations": animations})
    pack.json(pack.rp / "animation_controllers/ocean_boss.animation_controllers.json",
              {"format_version": "1.10.0", "animation_controllers": controllers})
    pack.text(pack.bp / "scripts/boss_table.js", table_js())
