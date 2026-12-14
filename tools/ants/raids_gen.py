"""Raids (design/ant_raids.md): everything the generator makes for them. Loaded by
tools/make_ants.py; the script side is scripts/raids.js. The two boss animals (antlion and
anteater) have their own module, bosses_gen.py.

    - raider ants: an ants:ant that walks to the nest door and then goes for the queen
    - thief ants: walk in, grab food from the food pile, run out again (script counts the food)
    - the alarm: every colony ant drops its job and runs to the door ("rally"), or to the player
    - the queen can only be hurt by raiders (and script stops the raid long before she is in danger)
    - seven trophy blocks

Numbers about HOW ants behave are below; how many raiders come, how often, and what you win are in
the R and RAIDS blocks at the top of scripts/raids.js.
"""
from . import blocks, jobs_gen
from .model import hexc, shade
from .species import KEYS

# ---------------------------------------------------------------- things you can tune
RAIDER_SEES = 8            # blocks: a raider goes for a defender it can SEE this close...
RAIDER_SMELLS_QUEEN = 18   # ...and for the queen from this far, walls or not (door to queen is about 12)
RALLY_SEES = 24            # blocks: a rallied ant goes for raiders this far away, walls or not
RALLY_SEES_BUGS = 16       # ...and for spiders and other bugs
DOOR_SEARCH = (16, 10)     # how far (sideways, up/down) an ant looks for the trail mark at the door
# ----------------------------------------------------------------------------------------

RAIDER_GROUPS = [f"ants:raider_{k}" for k in KEYS]
THIEF_STEPS = {
    # group: (block to walk to, event when it arrives)
    "ants:thief_in": ("ants:trail_mark", "ants:ev_thief_door"),
    "ants:thief_pile": ("ants:food_pile", "ants:ev_thief_grab"),
    "ants:thief_out": ("ants:trail_mark", "ants:ev_thief_gone"),
}
RALLY_GROUPS = ["ants:rally", "ants:rally_door", "ants:rally_me"]


def family(name, **more):
    return {"test": "is_family", "subject": "other", "value": name, **more}


def walk_to(block, close, speed=1.0, stay=0, on_reach=None):
    c = {"priority": 5, "tick_interval": 20, "speed_multiplier": speed, "search_range": DOOR_SEARCH[0],
         "search_height": DOOR_SEARCH[1], "goal_radius": close, "target_selection_method": "nearest",
         "target_blocks": [block]}
    if stay:
        c["stay_duration"] = float(stay)
    if on_reach:
        c["on_reach"] = [{"event": on_reach, "target": "self"}]
    return c


def extend_ant(ent):
    groups, events = ent["component_groups"], ent["events"]
    sp_groups = [f"ants:sp_{k}" for k in KEYS]
    side_groups = [f"ants:{side}_{k}" for side in ("wild", "colony") for k in KEYS]
    job_groups = [g for g in jobs_gen.JOB_GROUPS if g in groups]

    # ---- raiders
    for k in KEYS:
        groups[f"ants:raider_{k}"] = {
            "minecraft:type_family": {"family": ["ant", "ant_raider", f"ant_{k}", "mob"]},
            "minecraft:follow_range": {"value": 32, "max": 32},
            # the nearest of: a defender in sight, or the queen (through walls)
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 3, "reselect_targets": True, "must_see": False, "within_radius": float(RAIDER_SMELLS_QUEEN + 2),
                "entity_types": [
                    {"max_dist": RAIDER_SEES, "must_see": True, "filters": {"any_of": [
                        {"all_of": [family("ant_colony"), family("ant_queen", operator="!=")]}, family("player")]}},
                    {"max_dist": RAIDER_SMELLS_QUEEN, "must_see": False, "filters": family("ant_queen")}]},
            "minecraft:behavior.move_to_block": walk_to("ants:trail_mark", 2.0, on_reach="ants:ev_raider_door"),
            "minecraft:persistent": {},
        }
        keep = {f"ants:sp_{k}", f"ants:raider_{k}"}
        events[f"ants:raider_{k}"] = {"sequence": [
            {"remove": {"component_groups": [g for g in sp_groups + side_groups + RAIDER_GROUPS + list(THIEF_STEPS) + job_groups
                                             if g not in keep]}},
            {"add": {"component_groups": sorted(keep)}},
            {"set_property": {"ants:type": KEYS.index(k) + 1}},
        ]}
    events["ants:ev_raider_door"] = {}

    # ---- thieves (any kind of ant: it is made a raider first, which gives it its looks)
    for name, (block, on_reach) in THIEF_STEPS.items():
        groups[name] = {
            "minecraft:type_family": {"family": ["ant", "ant_raider", "mob"]},
            "minecraft:persistent": {},
            "minecraft:behavior.move_to_block": walk_to(block, 1.5, speed=1.2, on_reach=on_reach),
        }
        # (reset_target: a thief is a plain raider for its first two ticks, and one that appeared within smelling
        #  distance of the queen kept her as its target: it stood on the grass above her instead of going to the door)
        events["ants:go_" + name[len("ants:"):]] = {"sequence": [
            {"remove": {"component_groups": RAIDER_GROUPS + [g for g in THIEF_STEPS if g != name]}},
            {"add": {"component_groups": [name]}},
            {"reset_target": {}}]}
        events[on_reach] = {}

    # ---- a wild or colony ant is never a raider at the same time
    for name, ev in events.items():
        if name.startswith(("ants:wild_", "ants:colony_")) and "sequence" in ev:
            ev["sequence"][0]["remove"]["component_groups"] += RAIDER_GROUPS + list(THIEF_STEPS)

    # ---- the alarm
    groups["ants:rally"] = {
        "minecraft:follow_range": {"value": 32, "max": 32},
        "minecraft:behavior.nearest_prioritized_attackable_target": {
            "priority": 1, "reselect_targets": True, "must_see": False, "within_radius": float(RALLY_SEES), "persist_time": 2,
            "entity_types": [
                {"priority": 0, "max_dist": RALLY_SEES, "must_see": False, "filters": family("ant_raider")},
                {"priority": 1, "max_dist": RALLY_SEES_BUGS, "must_see": False, "filters": {"all_of": [
                    family("monster"), family("arthropod")]}}]},
    }
    # hold the door: walk to the trail mark; an ant that is out with the player comes back with the player
    groups["ants:rally_door"] = {
        "minecraft:behavior.move_to_block": walk_to("ants:trail_mark", 3.0, speed=1.3, stay=4),
        "minecraft:behavior.follow_owner": {"priority": 6, "speed_multiplier": 1.3, "start_distance": 12, "stop_distance": 4,
                                            "can_teleport": True},
    }
    # "to me!": the Alarm Scent outside a raid
    groups["ants:rally_me"] = {
        "minecraft:behavior.follow_owner": {"priority": 4, "speed_multiplier": 1.4, "start_distance": 6, "stop_distance": 3,
                                            "can_teleport": True},
    }
    calm = {"set_property": {"ants:working": False, "ants:carry": 0}}
    events["ants:rally_start"] = {"sequence": [
        {"remove": {"component_groups": job_groups + ["ants:rally_me"]}},
        {"add": {"component_groups": ["ants:rally", "ants:rally_door"]}}, calm]}
    events["ants:rally_me"] = {"sequence": [
        {"remove": {"component_groups": job_groups + ["ants:rally_door"]}},
        {"add": {"component_groups": ["ants:rally", "ants:rally_me"]}}, calm]}
    events["ants:rally_end"] = {"remove": {"component_groups": RALLY_GROUPS}}


def extend_queen(ent):
    """Only raiders can hurt the queen. (Triggers are tried in order; the first one that fits decides.)"""
    comps = ent["components"]
    comps["minecraft:damage_sensor"] = {"triggers": [
        {"on_damage": {"filters": family("ant_raider")}, "deals_damage": "yes"},
        {"cause": "all", "deals_damage": "no"},
    ]}


# ---------------------------------------------------------------- trophies
# One per raid, given the first time you win it. 10 x 10 pictures: "." = the plate, other letters = colours.
TROPHIES = {
    "scouts": ("Trap-Jaw Trophy", "b98a2e", {"j": "3a2616", "J": "6b4a2b", "r": "c2452d"}, [
        "..........",
        ".j......j.",
        ".jj....jj.",
        "..jj..jj..",
        "..Jj..jJ..",
        "..Jj..jJ..",
        "...JrrJ...",
        "...rrrr...",
        "....rr....",
        "..........",
    ]),
    "spiders": ("Spider Fang", "8f8f8a", {"f": "f3ecd8", "F": "cfc6ab", "g": "5fae3c"}, [
        "..........",
        "...ffff...",
        "..ffffFF..",
        "..fffFF...",
        "...ffF....",
        "...ffF....",
        "....fF....",
        "....fF....",
        ".....g....",
        "..........",
    ]),
    "thieves": ("Ghost Flag", "7d8fa3", {"p": "5c3b1e", "w": "f4f4f4", "W": "d5dbe3", "e": "2a2a2a"}, [
        "..........",
        ".pwwwwww..",
        ".pwewwew..",
        ".pwwwwwW..",
        ".pwwwwWW..",
        ".pWwWwW...",
        ".p........",
        ".p........",
        ".p........",
        "..........",
    ]),
    "army": ("Army Banner", "5a4632", {"p": "3a2616", "r": "a3271f", "R": "c9382d", "y": "f0c040"}, [
        "..........",
        ".pppppppp.",
        "..rRRRRr..",
        "..rRyyRr..",
        "..rRyyRr..",
        "..rRRRRr..",
        "..rRRRRr..",
        "..rR..Rr..",
        "..r....r..",
        "..........",
    ]),
    "beetles": ("Golden Horn", "3d5a3a", {"g": "f0c040", "G": "b8860b", "w": "fff4b0"}, [
        "..........",
        "...g...g..",
        "...gw..g..",
        "....gGg...",
        "....gG....",
        "...gGG....",
        "..gGG.....",
        "..gGG.....",
        ".GGGGG....",
        "..........",
    ]),
    "antlion": ("Antlion Jaws", "c9b27a", {"j": "3a2616", "J": "5c3b1e", "s": "7a6845"}, [
        "..........",
        "..j....j..",
        ".j......j.",
        ".j......j.",
        ".J......J.",
        ".J......J.",
        "..J....J..",
        "..sJ..Js..",
        "...ssss...",
        "..........",
    ]),
    "anteater": ("Anteater Claw", "6e665c", {"c": "e6e0d2", "C": "b8b09c", "k": "1d1b19"}, [
        "..........",
        "..c..c..c.",
        "..c..c..c.",
        "..cC.cC.cC",
        "..CC.CC.CC",
        "..kkkkkkk.",
        "..kkkkkkk.",
        "...kkkkk..",
        "...kkkkk..",
        "..........",
    ]),
}


def _plate(base, palette, rows, seed):
    base = hexc(base)
    colours = {k: hexc(v) for k, v in palette.items()}

    def paint(face, x, y, w, h):
        k = shade(base, ((x * 7 + y * 13 + seed) % 5) * 3 - 6)
        if face in ("front", "back", "side_a", "side_b") and w == 10 and h == 10:
            ch = rows[y][x]
            if ch in colours:
                k = colours[ch]
            elif x in (0, 9) or y in (0, 9):
                k = shade(base, 22)        # a lighter rim round the picture
        elif face == "top":
            k = shade(k, 14)
        elif face == "bottom":
            k = shade(k, -20)
        return k
    return paint


def _gold(face, x, y, w, h):
    k = hexc("d9a520")
    if face == "top":
        k = shade(k, 24)
    elif face == "bottom" or y == h - 1:
        k = shade(k, -30)
    return shade(k, ((x + y) % 3) * 4)


def write(BP, RP, write_json, write_text):
    for i, (key, (name, base, palette, rows)) in enumerate(TROPHIES.items()):
        boxes = [{"origin": (-6, 0, -6), "size": (12, 2, 12), "paint": _gold},
                 {"origin": (-5, 2, -5), "size": (10, 10, 10), "paint": _plate(base, palette, rows, i)},
                 {"origin": (-3, 12, -3), "size": (6, 1, 6), "paint": _gold}]
        blocks.add(BP, RP, write_json, f"ants:trophy_{key}", name, boxes, sound="stone", category="items", light=4,
                   components={"minecraft:destructible_by_mining": {"seconds_to_destroy": 0.5}})
