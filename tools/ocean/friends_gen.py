"""Sea friends: seals, sea lions, dugongs and seagulls. They are NOT caught (not on a hook, not with the harpoon)
and nothing hurts them. Tap one while holding something it likes to eat and it becomes your friend: hearts, a
happy sound, a page in the Catch Book ("Sea Friends"), and a Sand Dollar bonus the first time.

    FRIENDS   each friend: what it is like, where it lives, what it eats, how often it turns up
    FRIEND_BONUS   Sand Dollars for making friends with a new kind

What they DO is in scripts/friends.js. Their models: friends_models.py.
Change a number here, run `python tools/make_ocean.py`, deploy.
"""
import json

from . import blocks
from .catches import CATCHES
from .common import grid, hexc, outline, shade
from .dive_gen import ENTITY_FORMAT, SCARED_SECONDS
from .friends_models import MODELS

FRIEND_BONUS = 15

# What sea friends eat. "fish": every catch you can eat (food > 0 in catches.py) and the game's cod and salmon,
# raw or cooked (not pufferfish!). "seagrass": the dugong only eats sea plants.
VANILLA_FISH = ["minecraft:cod", "minecraft:salmon", "minecraft:cooked_cod", "minecraft:cooked_salmon", "minecraft:tropical_fish"]
FISH = sorted({f"ocean:{r['key']}" for r in CATCHES if r.get("food", 0) > 0 and "item" not in r} | set(VANILLA_FISH))
SEAGRASS = ["minecraft:seagrass", "minecraft:kelp", "minecraft:dried_kelp"]

# kind: "beach" swims and also hauls out onto beaches and rocks; "water" stays in the water; "bird" flies
# box: (width, height) in blocks; speed: on land (bird: flying), swim: in the water
# lives: where it spawns by itself (see spawn_rule); weight / group / most: as in dive_gen.SWIMMERS
# call: its sound, (sound, pitch), now and then near a player; favourite: extra-happy foods
FRIENDS = {
    "seal": dict(
        name="Seal", kind="beach", box=(0.9, 0.6), speed=0.1, swim=0.16, lives="cool", weight=6, group=(1, 3), most=3,
        food="fish", favourite=["minecraft:cod", "ocean:mackerel", "ocean:arctic_char"], call=("mob.wolf.whine", 0.6),
        colours=dict(body="8d9096", belly="cfcbc2", spots="5c6067", dark="2b2b30"),
        fact="Seals wiggle along on their tummies on land, but in the water they are fast swimmers - and some can hold "
             "their breath for over an hour!"),
    "sea_lion": dict(
        name="Sea Lion", kind="beach", box=(0.9, 0.8), speed=0.12, swim=0.18, lives="mild", weight=5, group=(2, 3), most=3,
        food="fish", favourite=["ocean:sardine", "ocean:anchovy", "ocean:squid"], call=("mob.wolf.bark", 0.55),
        colours=dict(body="7a5434", belly="9c7450", dark="2a1d12"),
        fact="Sea lions can walk on land by turning their back flippers forward - and they bark like dogs!"),
    "dugong": dict(
        name="Dugong", kind="water", box=(1.1, 0.7), speed=0.05, swim=0.05, lives="warm_shallow", weight=4, group=(1, 2), most=2,
        food="seagrass", favourite=["minecraft:seagrass"], call=("mob.turtle.ambient", 0.6),
        colours=dict(body="9d958c", belly="c4bcb2", dark="4a4440"),
        fact="The dugong is a gentle sea cow that grazes on seagrass all day. Its closest cousin on land is the elephant!"),
    "seagull": dict(
        name="Seagull", kind="bird", box=(0.5, 0.6), speed=0.35, swim=0.1, lives="coast", weight=8, group=(1, 3), most=4,
        food="fish", favourite=["ocean:sardine", "ocean:anchovy"], call=("mob.parrot.idle", 1.5),
        colours=dict(body="f4f4f0", wing="a9b2ba", tip="26282c", beak="f2c230", spot="d8402a", legs="f0a030"),
        fact="Gulls are clever: some drop shellfish onto rocks to crack them open. They can even drink salty sea water!"),
}
FOOD = {"fish": FISH, "seagrass": SEAGRASS}
FOOD_WORDS = {"fish": "fish", "seagrass": "seagrass"}

# perches the seagulls like: the shack's fence posts (and any other fence)
PERCH = ["minecraft:spruce_fence", "minecraft:oak_fence", "minecraft:birch_fence", "minecraft:jungle_fence",
         "minecraft:acacia_fence", "minecraft:dark_oak_fence", "minecraft:mangrove_fence", "minecraft:cherry_fence",
         "minecraft:bamboo_fence"]
SHACK_GULLS = {"most": 2, "range": 32, "every": 30}   # gulls kept flying round your shack in the daytime (scripts/friends.js)


# ================================================================ spawning by themselves
def biome_filter(lives):
    tag = lambda v, op="==": {"test": "has_biome_tag", "operator": op, "value": v}
    not_warm = [tag("warm", "!="), tag("lukewarm", "!=")]
    if lives == "cool":                 # seals: cold, frozen and normal seas and their beaches
        return {"all_of": [{"any_of": [tag("beach"), tag("ocean"), tag("stone_beach")]}, *not_warm]}
    if lives == "mild":                 # sea lions: normal seas and their beaches (not frozen, not warm)
        return {"all_of": [{"any_of": [tag("beach"), tag("ocean"), tag("stone_beach")]}, *not_warm, tag("frozen", "!=")]}
    if lives == "warm_shallow":         # dugongs: warm, shallow sea
        return {"all_of": [tag("ocean"), {"any_of": [tag("warm"), tag("lukewarm")]}]}
    return {"any_of": [tag("beach"), tag("ocean"), tag("stone_beach")]}   # seagulls: every coast


def spawn_rule(key, f):
    cond = {
        "minecraft:weight": {"default": f["weight"]},
        "minecraft:herd": {"min_size": f["group"][0], "max_size": f["group"][1]},
        "minecraft:density_limit": {"surface": f["most"]},
        "minecraft:biome_filter": biome_filter(f["lives"]),
    }
    if f["kind"] == "water":
        cond["minecraft:spawns_underwater"] = {}
        cond["minecraft:height_filter"] = {"min": 50, "max": 64}   # shallow water only
        cond["minecraft:density_limit"] = {"surface": f["most"], "underground": f["most"]}
    else:
        cond["minecraft:spawns_on_surface"] = {}
        cond["minecraft:brightness_filter"] = {"min": 7, "max": 15, "adjust_for_weather": False}
        ground = ["minecraft:sand", "minecraft:gravel", "minecraft:stone"]
        if key == "seal":
            ground += ["minecraft:snow", "minecraft:ice", "minecraft:packed_ice"]
        if f["kind"] == "bird":
            ground += ["minecraft:grass_block", "minecraft:red_sand"]
        cond["minecraft:spawns_on_block_filter"] = ground
    # (not "water_animal": these don't take the places of the game's fish and squid)
    pool = "ambient" if f["kind"] == "bird" else "animal"
    return {"format_version": "1.8.0", "minecraft:spawn_rules": {
        "description": {"identifier": f"ocean:{key}", "population_control": pool}, "conditions": [cond]}}


# ================================================================ the entities
def behavior(key, f):
    comps = {
        "minecraft:type_family": {"family": ["ocean_friend", f"ocean_{key}", "mob"]},
        "minecraft:collision_box": {"width": f["box"][0], "height": f["box"][1]},
        "minecraft:health": {"value": 10, "max": 10},
        # nothing hurts a sea friend (it hurries off for a moment instead); only the void and /kill remove it
        "minecraft:damage_sensor": {"triggers": [
            {"cause": "void", "deals_damage": "yes"},
            {"cause": "all", "deals_damage": "no", "on_damage": {"event": "ocean:scared", "target": "self"}}]},
        "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0, "total_supply": 15},
        "minecraft:nameable": {},
        "minecraft:loot": {"table": "loot_tables/empty.json"},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:despawn": {"filters": {"all_of": [{"test": "is_persistent", "value": False},
                                                     {"test": "distance_to_nearest_player", "operator": ">", "value": 54}]}},
        "minecraft:conditional_bandwidth_optimization": {},
        "minecraft:behavior.look_at_player": {"priority": 8, "look_distance": 8, "probability": 0.05},
        # tap it (with food in your hand) to make friends: scripts/friends.js
        "minecraft:interact": {"interactions": [{
            "on_interact": {"filters": {"test": "is_family", "subject": "other", "value": "player"},
                            "event": "ocean:friend_tapped", "target": "self"},
            "interact_text": "action.ocean.feed", "swing": True}]},
    }
    groups = {
        "ocean:scared": {
            "minecraft:behavior.avoid_mob_type": {"priority": 1, "entity_types": [{
                "filters": {"test": "is_family", "subject": "other", "value": "player"},
                "max_dist": 10, "walk_speed_multiplier": 1.4, "sprint_speed_multiplier": 1.6}]},
            "minecraft:timer": {"time": SCARED_SECONDS, "looping": False, "time_down_event": {"event": "ocean:calm"}}},
        # a friend stays (doesn't wander off and disappear when you go away)
        "ocean:befriended": {"minecraft:persistent": {}},
    }
    events = {
        "ocean:friend_tapped": {},
        "ocean:befriended": {"add": {"component_groups": ["ocean:befriended"]}, "set_property": {"ocean:friend": True}},
        "ocean:scared": {"add": {"component_groups": ["ocean:scared"]}},
        "ocean:calm": {"remove": {"component_groups": ["ocean:scared"]}},
    }
    if f["kind"] == "beach":
        # swims, and now and then hauls out onto the beach for a rest (like a turtle getting about)
        comps.update({
            "minecraft:movement": {"value": f["speed"]},
            "minecraft:underwater_movement": {"value": f["swim"]},
            "minecraft:movement.amphibious": {"max_turn": 10},
            "minecraft:navigation.generic": {"avoid_damage_blocks": True, "can_path_over_water": False, "can_sink": False,
                                             "can_swim": True, "can_walk": True, "is_amphibious": True},
            "minecraft:physics": {},
            "minecraft:jump.static": {},
            "minecraft:water_movement": {"drag_factor": 0.9},
            "minecraft:behavior.random_swim": {"priority": 6, "interval": 40, "xz_dist": 12, "y_dist": 4},
            "minecraft:behavior.random_stroll": {"priority": 7, "interval": 80, "speed_multiplier": 0.8, "xz_dist": 5},
        })
        groups["ocean:ashore"] = {
            "minecraft:behavior.move_to_land": {"priority": 4, "search_range": 16, "search_height": 5, "goal_radius": 0.5},
            "minecraft:timer": {"looping": False, "randomInterval": True, "time": [25, 50], "time_down_event": {"event": "ocean:to_sea"}}}
        groups["ocean:at_sea"] = {
            "minecraft:behavior.move_to_water": {"priority": 4, "search_range": 16, "search_height": 5, "goal_radius": 0.5},
            "minecraft:timer": {"looping": False, "randomInterval": True, "time": [30, 60], "time_down_event": {"event": "ocean:haul_out"}}}
        events["minecraft:entity_spawned"] = {"add": {"component_groups": ["ocean:ashore"]}}
        events["ocean:haul_out"] = {"remove": {"component_groups": ["ocean:at_sea"]}, "add": {"component_groups": ["ocean:ashore"]}}
        events["ocean:to_sea"] = {"remove": {"component_groups": ["ocean:ashore"]}, "add": {"component_groups": ["ocean:at_sea"]}}
    elif f["kind"] == "water":
        comps.update({
            "minecraft:movement": {"value": 0.1},
            "minecraft:underwater_movement": {"value": f["swim"]},
            "minecraft:navigation.generic": {"can_breach": True, "can_walk": False, "can_path_over_water": False,
                                             "can_sink": False, "can_swim": True, "is_amphibious": False},
            "minecraft:movement.sway": {"sway_amplitude": 0},
            "minecraft:physics": {"has_gravity": False},
            "minecraft:behavior.random_swim": {"priority": 3, "speed_multiplier": 1.0, "xz_dist": 10, "y_dist": 3, "interval": 20},
            "minecraft:behavior.swim_idle": {"priority": 5, "idle_time": 8, "success_rate": 0.2},
        })
    else:  # a bird: flies about over the coast, lands on posts and fences, floats on the water
        # (flies like the game's bee - hover navigation: a parrot-style random_fly gull sat on the sand for 15 s)
        comps.update({
            "minecraft:movement": {"value": f["speed"]},
            "minecraft:flying_speed": {"value": 0.2},
            "minecraft:can_fly": {},
            "minecraft:movement.hover": {},
            "minecraft:navigation.hover": {"avoid_damage_blocks": True, "can_path_from_air": True, "avoid_water": False,
                                           "can_path_over_water": True, "can_sink": False},
            "minecraft:physics": {},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:behavior.random_hover": {"priority": 4, "xz_dist": 14, "y_dist": 6, "y_offset": -1, "interval": 1,
                                                "hover_height": [2, 7]},
            "minecraft:behavior.move_to_block": {"priority": 3, "tick_interval": 20, "start_chance": 0.1, "search_range": 16,
                                                 "search_height": 6, "goal_radius": 0.8, "stay_duration": 15,
                                                 "target_offset": [0, 1, 0], "target_selection_method": "random",
                                                 "target_blocks": PERCH},
        })
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": f"ocean:{key}", "is_spawnable": True, "is_summonable": True,
                        "properties": {"ocean:friend": {"type": "bool", "default": False, "client_sync": False}}},
        "component_groups": groups, "components": comps, "events": events}}


def model_of(key):
    """-> (geometry json, texture image, model) for a friend."""
    model = MODELS[key](FRIENDS[key]["colours"])
    cubes = [cu for b in model["bones"] for cu in b["cubes"]]
    image, width, height = blocks.texture(cubes)
    bones = []
    span, top = 0.0, 0.0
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
        bones.append(out)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ocean.{key}", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": round(span * 2 / 16 + 1, 1), "visible_bounds_height": round(top / 16 + 1, 1),
                        "visible_bounds_offset": [0, top / 32, 0]},
        "bones": bones}]}
    return geo, image, model


def client(pack, key, f):
    geo, image, model = model_of(key)
    pack.json(pack.rp / f"models/entity/{key}.geo.json", geo)
    folder = pack.rp / "textures/ocean/entity"
    folder.mkdir(parents=True, exist_ok=True)
    image.save(folder / f"{key}.png")
    anims = {name: f"animation.ocean.{key}.{name}" for name in model["anims"]}
    if any(b["name"] == "head" for b in model["bones"]):
        anims["look_at_target"] = "animation.common.look_at_target"     # (the game's own: turns the "head" bone)
    c = f["colours"]
    pack.json(pack.rp / f"entity/{key}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {
        "description": {
            "identifier": f"ocean:{key}",
            "materials": {"default": "entity_alphatest"},
            "textures": {"default": f"textures/ocean/entity/{key}"},
            "geometry": {"default": f"geometry.ocean.{key}"},
            "render_controllers": ["controller.render.ocean.swimmer"],
            "animations": anims,
            "scripts": {"animate": list(anims)},
            "spawn_egg": {"base_color": f"#{c['body']}", "overlay_color": f"#{c.get('belly') or c.get('wing')}"}}}})
    return {f"animation.ocean.{key}.{name}": {"loop": True, "bones": bones} for name, bones in model["anims"].items()}


# ================================================================ Catch Book pictures
def icon(key):
    c = FRIENDS[key]["colours"]
    if key == "seal":
        rows = [
            "................",
            "................",
            "................",
            "................",
            "................",
            "..BBBB..........",
            ".BkBBBB.........",
            "nBBBBBBBBBB.....",
            ".WWBBBsBBBBBB...",
            "..WWWBBBBsBBBB..",
            "...WWWWWWWBBBBF.",
            "....FF..WWWWWFFF",
            "................",
            "................",
            "................",
            "................"]
        pal = {"B": c["body"], "W": c["belly"], "s": c["spots"], "k": c["dark"], "n": c["dark"], "F": "6c7076"}
    elif key == "sea_lion":
        rows = [
            "................",
            "................",
            "...BBB..........",
            "..BkBBB.........",
            "nBBBBBB.........",
            "...BBBB.........",
            "...BBBBB........",
            "...WBBBBB.......",
            "...WWBBBBBB.....",
            "...WWWBBBBBBB...",
            "...WWWWWBBBBBB..",
            "..FFF.WWWWWBBBF.",
            ".FFF.......FFFFF",
            "................",
            "................",
            "................"]
        pal = {"B": c["body"], "W": c["belly"], "k": c["dark"], "n": c["dark"], "F": "4f3520"}
    elif key == "dugong":
        rows = [
            "................",
            "................",
            "................",
            "................",
            "......BBBBBBB...",
            "....BBBBBBBBBB..",
            "..BkBBBBBBBBBBB.",
            ".BBBBBBBBBBBBBBB",
            ".nBBWWWWWWWBBBBF",
            "..nWWWWWWWWWBBFF",
            "....FF...WWW.FFF",
            "...............F",
            "................",
            "................",
            "................",
            "................"]
        pal = {"B": c["body"], "W": c["belly"], "k": c["dark"], "n": c["dark"], "F": "7a736b"}
    else:
        rows = [
            "................",
            "................",
            "...WWW..........",
            "..WWkW..........",
            "ysWWWW..........",
            "...WWWG.........",
            "...WWGGGGGG.....",
            "...WWWGGGGGGGT..",
            "....WWWWGGGGGTT.",
            ".....WWWWWWWGG..",
            "........WWWWW...",
            "........l.l.....",
            "........l.l.....",
            ".......ll.ll....",
            "................",
            "................"]
        pal = {"W": c["body"], "G": c["wing"], "T": c["tip"], "y": c["beak"], "s": c["spot"], "k": "1b1b1b", "l": c["legs"]}
    img = grid(rows, pal)
    return outline(img, shade(hexc(pal.get("F", pal.get("G"))), -70))


def shadow(img):
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            if px[x, y][3]:
                px[x, y] = (52, 58, 74, 255)
    return out


# ================================================================ the script table
def table_js():
    friends = []
    for key, f in FRIENDS.items():
        friends.append({"key": key, "id": f"ocean:{key}", "name": f["name"], "kind": f["kind"], "food": FOOD[f["food"]],
                        "eats": FOOD_WORDS[f["food"]], "favourite": f["favourite"], "call": list(f["call"]),
                        "fact": f["fact"], "lives": f["lives"]})
    return ("// MADE BY tools/make_ocean.py from tools/ocean/friends_gen.py - change it there, not here.\n"
            f"export const FRIENDS = {json.dumps(friends, indent=1, ensure_ascii=False)};\n"
            "export const FRIEND_BY_ID = Object.fromEntries(FRIENDS.map((f) => [f.id, f]));\n"
            f"export const FRIEND_BONUS = {FRIEND_BONUS};\n"
            f"export const SHACK_GULLS = {json.dumps(SHACK_GULLS)};\n")


def build(pack):
    animations = {}
    icons = pack.rp / "textures/ocean/friends"
    icons.mkdir(parents=True, exist_ok=True)
    for key, f in FRIENDS.items():
        pack.json(pack.bp / f"entities/{key}.json", behavior(key, f))
        pack.json(pack.bp / f"spawn_rules/{key}.json", spawn_rule(key, f))
        animations.update(client(pack, key, f))
        pack.lang(f"entity.ocean:{key}.name", f["name"])
        pack.lang(f"item.spawn_egg.entity.ocean:{key}.name", f"Spawn {f['name']}")
        pic = icon(key)
        pic.save(icons / f"{key}.png")
        shadow(pic).save(icons / f"shadow_{key}.png")
    pack.lang("action.ocean.feed", "Feed")
    pack.json(pack.rp / "animations/ocean_friends.animation.json", {"format_version": "1.8.0", "animations": animations})
    pack.text(pack.bp / "scripts/friends_table.js", table_js())
