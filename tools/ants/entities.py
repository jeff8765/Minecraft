"""Writes the generated game files of the Ant Colony add-on (see tools/make_ants.py):
the player override (so a player can BE an ant), the ant + queen mobs, the power items,
animations, render controllers, names and scripts/species.js.

The player files start from the game's own player.json / player.entity.json
(tools/vanilla_ref/player, pulled out of the installed game with tools/brarchive.py)
and only ADD the ant parts, so a normal human player works exactly as before.
"""
import json
from pathlib import Path

from PIL import Image

from .model import hexc, shade
from .species import SPECIES, KEYS

REF = Path(__file__).resolve().parent.parent / "vanilla_ref" / "player"
IS_ANT = "q.property('ants:type') > 0"
QUEEN_SCALE = 1.7
FORMAT = "1.21.40"

UUIDS = {
    "bp_header": "853ddbe5-5d82-40b2-929a-477c81de48ea", "bp_data": "094a1cf9-79ff-48ea-bf4a-01eaae5d291b",
    "bp_script": "2043e716-908a-48ac-8c8c-fc4648bb35c9", "rp_header": "ff4d1b79-f34c-45c8-be21-60271c0d0abf",
    "rp_res": "69249453-e7ef-4d83-a0ee-14b21bc8accb",
}
VERSION = [1, 0, 0]

NO_FALL = {"cause": "fall", "deals_damage": "no"}
# Lets script hear a player tapping the mob (and shows a button for touch screens). text = button label.
def tap(text):
    return {"interactions": [{"on_interact": {
        "filters": {"test": "is_family", "subject": "other", "value": "player"},
        "event": "ants:tapped", "target": "self"}, "interact_text": text, "swing": True}]}


NO_CHOKE = {"cause": "suffocation", "deals_damage": "no"}
NO_PLAYER_HITS = {"on_damage": {"filters": {"test": "is_family", "subject": "other", "value": "player"}}, "deals_damage": "no"}
PROPERTIES = {
    "ants:type": {"type": "int", "range": [0, 10], "default": 0, "client_sync": True},
    "ants:climb": {"type": "bool", "default": False, "client_sync": True},
}


# ------------------------------------------------------------------ manifests
def manifests(BP, RP, write_json):
    write_json(BP / "manifest.json", {
        "format_version": 2,
        "header": {"name": "Ant Colony (Behavior)", "description": "Be an ant! Pick from ten kinds of ant and grow your colony.",
                   "uuid": UUIDS["bp_header"], "version": VERSION, "min_engine_version": [1, 21, 100]},
        "modules": [
            {"type": "data", "uuid": UUIDS["bp_data"], "version": VERSION},
            {"type": "script", "language": "javascript", "uuid": UUIDS["bp_script"], "version": VERSION, "entry": "scripts/main.js"},
        ],
        "dependencies": [
            {"uuid": UUIDS["rp_header"], "version": VERSION},
            {"module_name": "@minecraft/server", "version": "2.11.0"},
            {"module_name": "@minecraft/server-ui", "version": "2.0.0"},
        ],
    })
    write_json(RP / "manifest.json", {
        "format_version": 2,
        "header": {"name": "Ant Colony (Resources)", "description": "Ant models and pictures for Ant Colony",
                   "uuid": UUIDS["rp_header"], "version": VERSION, "min_engine_version": [1, 21, 100]},
        "modules": [{"type": "resources", "uuid": UUIDS["rp_res"], "version": VERSION}],
    })


# ------------------------------------------------------------------ the player (behavior side)
def player_behavior():
    data = json.loads((REF / "player.json").read_text(encoding="utf-8"))
    ent = data["minecraft:entity"]
    ent["description"]["properties"] = PROPERTIES
    groups, events = ent["component_groups"], ent["events"]
    names = ["ants:human"] + [f"ants:sp_{k}" for k in KEYS]
    groups["ants:human"] = {
        "minecraft:scale": {"value": 1.0},
        "minecraft:health": {"value": 20, "max": 20},
        "minecraft:movement": {"value": 0.1},
        "minecraft:attack": {"damage": 1},
        "minecraft:type_family": {"family": ["player"]},
    }
    for sp in SPECIES:
        groups[f"ants:sp_{sp['key']}"] = {
            "minecraft:scale": {"value": sp["scale"]},
            "minecraft:health": {"value": sp["health"], "max": sp["health"]},
            "minecraft:movement": {"value": sp["speed"]},
            "minecraft:attack": {"damage": sp["attack"]},
            "minecraft:type_family": {"family": ["player", "ant", f"ant_{sp['key']}"]},
            # ants are so light that falls never hurt; and the game still thinks a shrunk player's
            # head is up at human height, so without NO_CHOKE every low tunnel would "suffocate" an ant
            "minecraft:damage_sensor": {"triggers": [NO_FALL, NO_CHOKE]},
        }

    def become(group, type_id):
        return {"sequence": [
            {"remove": {"component_groups": [n for n in names if n != group]}},
            {"add": {"component_groups": [group]}},
            {"set_property": {"ants:type": type_id, "ants:climb": False}},
        ]}
    events["ants:become_human"] = become("ants:human", 0)
    for sp in SPECIES:
        events[f"ants:become_{sp['key']}"] = become(f"ants:sp_{sp['key']}", sp["id"])
    return data


# ------------------------------------------------------------------ the player (looks)
def player_client():
    data = json.loads((REF / "player.entity.json").read_text(encoding="utf-8"))
    d = data["minecraft:client_entity"]["description"]
    for k in KEYS:
        d["textures"][f"ant_{k}"] = f"textures/ants/ant_{k}"
        d["textures"][f"ant_arm_{k}"] = f"textures/ants/arm_{k}"
        d["geometry"][f"ant_{k}"] = f"geometry.ants.{k}"
    d["geometry"]["ant_arm"] = "geometry.ants.arm"
    d["animations"].update(ANIMATION_NAMES)
    d["animations"]["ants_bite"] = "animation.ants.bite_player"
    d["animations"]["ants_root"] = "controller.animation.ants.body"
    d["scripts"]["animate"].append({"ants_root": IS_ANT})
    rc = []
    for entry in d["render_controllers"]:
        (name, cond), = entry.items()
        if name in ("controller.render.player.first_person", "controller.render.player.third_person"):
            cond = f"{cond} && !({IS_ANT})"    # a human body only while you are human
        rc.append({name: cond})
    rc.append({"controller.render.ants.player": f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && {IS_ANT}"})
    rc.append({"controller.render.ants.player_arm": f"variable.is_first_person && !query.is_spectator && {IS_ANT}"})
    d["render_controllers"] = rc
    return data


def arm_geometry():
    """What you see of yourself in first person: one thin ant leg with two little claws.
    Bone names and pivots copy the human model so the game's own first-person moves fit."""
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.ants.arm", "texture_width": 16, "texture_height": 16,
                        "visible_bounds_width": 2, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": [
            {"name": "root", "pivot": [0, 0, 0]},
            {"name": "waist", "parent": "root", "pivot": [0, 12, 0]},
            {"name": "body", "parent": "waist", "pivot": [0, 24, 0]},
            {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0], "cubes": [
                {"origin": [-7, 12, -1], "size": [2, 12, 2], "uv": [0, 0]},
                {"origin": [-7.5, 10.5, -1.5], "size": [1, 2, 1], "uv": [8, 0]},
                {"origin": [-5.5, 10.5, 0.5], "size": [1, 2, 1], "uv": [12, 0]}]},
            {"name": "rightItem", "parent": "rightArm", "pivot": [-6, 15, 1]},
            {"name": "leftArm", "parent": "body", "pivot": [5, 22, 0]},
            {"name": "leftItem", "parent": "leftArm", "pivot": [6, 15, 1]},
        ]}]}


def arm_texture(sp):
    leg = hexc(sp["colors"]["legs"])
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y in range(16):
        for x in range(16):
            k = leg
            if x < 8 and y in (5, 6, 10):      # joints
                k = shade(leg, -28)
            if x >= 8 and y < 3:               # claws
                k = shade(hexc(sp["colors"]["mandible"]), -10)
            px[x, y] = k
    return img


# ------------------------------------------------------------------ moves shared by every ant
ANIMATION_NAMES = {
    "ants_walk": "animation.ants.walk", "ants_look": "animation.ants.look", "ants_idle": "animation.ants.idle",
    "ants_climb": "animation.ants.climb", "ants_sneak": "animation.ants.sneak",
}
STEP = 200.0  # how fast the legs go: bigger = quicker little steps


def animations():
    legs = {}
    # Ants walk on two tripods: front+back legs of one side with the middle leg of the other.
    for side, sx in (("r", 1), ("l", -1)):
        for i in (1, 2, 3):
            in_a = (side == "r") == (i != 2)          # tripod A = r1, l2, r3
            phase = 0 if in_a else 180
            swing = f"math.sin(q.anim_time * {STEP} + {phase}) * {18 * sx}"
            lift = f"math.max(0, math.cos(q.anim_time * {STEP} + {phase})) * {-12 * sx}"
            legs[f"leg_{side}{i}"] = {"rotation": [0, swing, 0]}
            legs[f"leg_{side}{i}_upper"] = {"rotation": [0, 0, lift]}
    legs["abdomen"] = {"rotation": [f"math.sin(q.anim_time * {STEP * 2}) * 2", 0, 0]}
    jaws_player = "math.sin(math.clamp(v.attack_time, 0, 1) * 180) * 35"
    jaws_mob = "q.has_target ? (math.sin(q.life_time * 900) * 0.5 + 0.5) * 30 : 0"
    feel_a, feel_b = "math.sin(q.life_time * 230) * 9", "math.cos(q.life_time * 170) * 6"
    return {"format_version": "1.8.0", "animations": {
        "animation.ants.walk": {"loop": True, "anim_time_update": "q.modified_distance_moved", "bones": legs},
        "animation.ants.look": {"loop": True, "bones": {"ant_head": {"rotation": [
            "math.clamp(q.target_x_rotation, -30, 30)", "math.clamp(q.target_y_rotation, -45, 45)", 0]}}},
        "animation.ants.idle": {"loop": True, "bones": {
            "antenna_r": {"rotation": [feel_a, 0, feel_b]}, "antenna_l": {"rotation": [feel_b, 0, feel_a]},
            "abdomen": {"rotation": ["math.sin(q.life_time * 80) * 1.5", 0, 0]}}},
        "animation.ants.bite_player": {"loop": True, "bones": {
            "mandible_r": {"rotation": [0, jaws_player, 0]}, "mandible_l": {"rotation": [0, "-(" + jaws_player + ")", 0]}}},
        "animation.ants.bite_mob": {"loop": True, "bones": {
            "mandible_r": {"rotation": [0, jaws_mob, 0]}, "mandible_l": {"rotation": [0, "-(" + jaws_mob + ")", 0]}}},
        # going up a wall: the whole ant tips up so it runs up the wall head first
        "animation.ants.climb": {"loop": True, "bones": {"ant": {"rotation": [-80, 0, 0], "position": [0, 5, 0]}}},
        "animation.ants.sneak": {"loop": True, "bones": {"ant": {"position": [0, -1.2, 0]},
                                                           "ant_head": {"rotation": [8, 0, 0]}}},
        "animation.ants.queen": {"loop": True, "bones": {"abdomen": {"scale": [1.35, 1.35, 1.5]}}},
    }}


def animation_controllers():
    base = ["ants_look", "ants_idle", {"ants_walk": "q.modified_move_speed"}, "ants_bite", {"ants_sneak": "q.is_sneaking"}]
    return {"format_version": "1.10.0", "animation_controllers": {"controller.animation.ants.body": {
        "initial_state": "ground",
        "states": {
            "ground": {"animations": base, "transitions": [{"wall": "q.property('ants:climb')"}], "blend_transition": 0.15},
            "wall": {"animations": base + ["ants_climb"], "transitions": [{"ground": "!q.property('ants:climb')"}],
                     "blend_transition": 0.15},
        }}}}


def render_controllers():
    geo = [f"Geometry.ant_{k}" for k in KEYS]
    skin = [f"Texture.ant_{k}" for k in KEYS]
    arm = [f"Texture.ant_arm_{k}" for k in KEYS]
    pick = "q.property('ants:type') - 1"

    def body(crown):
        return {"arrays": {"geometries": {"Array.geo": geo}, "textures": {"Array.skin": skin}},
                "geometry": f"Array.geo[{pick}]", "materials": [{"*": "Material.default"}],
                "textures": [f"Array.skin[{pick}]"], "part_visibility": [{"*": True}, {"crown": crown}]}
    return {"format_version": "1.8.0", "render_controllers": {
        "controller.render.ants.player": body(False),
        "controller.render.ants.ant": body(False),
        "controller.render.ants.queen": body(True),
        "controller.render.ants.player_arm": {
            "arrays": {"textures": {"Array.arm": arm}},
            "geometry": "Geometry.ant_arm", "materials": [{"*": "Material.default"}], "textures": [f"Array.arm[{pick}]"],
            "part_visibility": [{"*": False}, {"rightArm": "query.get_equipped_item_name(0, 1) == ''"}]},
    }}


def mob_client(identifier, controller, queen=False, egg=None):
    d = {"identifier": identifier, "materials": {"default": "entity_alphatest"},
         "textures": {f"ant_{k}": f"textures/ants/ant_{k}" for k in KEYS},
         "geometry": {f"ant_{k}": f"geometry.ants.{k}" for k in KEYS},
         "animations": {**ANIMATION_NAMES, "ants_bite": "animation.ants.bite_mob",
                        "ants_root": "controller.animation.ants.body", "ants_queen": "animation.ants.queen"},
         "scripts": {"animate": ["ants_root"] + (["ants_queen"] if queen else [])},
         "render_controllers": [controller]}
    if egg:
        d["spawn_egg"] = {"base_color": egg[0], "overlay_color": egg[1]}
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": d}}


# ------------------------------------------------------------------ the ant mob
BITE_REACH = 0.8          # blocks: how far an ant's bite reaches (see melee_box_attack below)
BITE_EVERY = 1.5         # seconds between an ant's bites
WILD_SEES_ANTS = 10      # blocks: how far a wild ant notices other ants
WILD_SEES_PLAYERS = 5    # blocks: how far it notices a player who is an ant of another kind


def enemy_of(key):
    """Any ant that is not my kind."""
    return {"all_of": [{"test": "is_family", "subject": "other", "value": "ant"},
                       {"test": "is_family", "subject": "other", "operator": "!=", "value": f"ant_{key}"}]}


def ant_behavior():
    groups, events = {}, {}
    sp_groups = [f"ants:sp_{k}" for k in KEYS]
    side_groups = [f"ants:{side}_{k}" for side in ("wild", "colony") for k in KEYS]
    for sp in SPECIES:
        k = sp["key"]
        groups[f"ants:sp_{k}"] = {
            "minecraft:scale": {"value": sp["scale"]},
            "minecraft:health": {"value": max(4, sp["health"] // 2), "max": max(4, sp["health"] // 2)},
            "minecraft:movement": {"value": round(sp["speed"] * 2.2, 3)},
            "minecraft:attack": {"damage": max(1, sp["attack"] // 2)},
        }
        # wild ants: fight every ant that is not their own kind, and wander off when nobody is near.
        # They spot other ants from WILD_SEES_ANTS blocks but an ant PLAYER only from WILD_SEES_PLAYERS,
        # so a young player can walk around a wild group instead of being rushed.
        not_player = {"test": "is_family", "subject": "other", "operator": "!=", "value": "player"}
        is_player = {"test": "is_family", "subject": "other", "value": "player"}
        groups[f"ants:wild_{k}"] = {
            "minecraft:type_family": {"family": ["ant", "ant_wild", f"ant_{k}", "mob"]},
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 3, "must_see": True, "reselect_targets": True, "within_radius": 12.0,
                "entity_types": [
                    {"filters": {"all_of": enemy_of(k)["all_of"] + [not_player]}, "max_dist": WILD_SEES_ANTS},
                    {"filters": {"all_of": enemy_of(k)["all_of"] + [is_player]}, "max_dist": WILD_SEES_PLAYERS}]},
            "minecraft:despawn": {"despawn_from_distance": {}},
        }
        # colony ants: belong to a player; fight wild ants of other kinds and monsters that come close
        groups[f"ants:colony_{k}"] = {
            "minecraft:type_family": {"family": ["ant", "ant_colony", f"ant_{k}", "mob"]},
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 3, "must_see": True, "reselect_targets": True, "within_radius": 10.0,
                "entity_types": [{"max_dist": 8, "filters": {"any_of": [
                    {"all_of": [{"test": "is_family", "subject": "other", "value": "ant_wild"},
                                {"test": "is_family", "subject": "other", "operator": "!=", "value": f"ant_{k}"}]},
                    {"all_of": [{"test": "is_family", "subject": "other", "value": "monster"},
                                {"test": "is_family", "subject": "other", "operator": "!=", "value": "creeper"}]}]}}]},
            "minecraft:damage_sensor": {"triggers": [NO_FALL, NO_PLAYER_HITS]},   # you can't hurt your own ants by mistake
            "minecraft:persistent": {},
        }

        def become(side, sp=sp, k=k):
            keep = {f"ants:sp_{k}", f"ants:{side}_{k}"}
            return {"sequence": [
                {"remove": {"component_groups": [g for g in sp_groups + side_groups if g not in keep]}},
                {"add": {"component_groups": sorted(keep)}},
                {"set_property": {"ants:type": sp["id"]}},
            ]}
        events[f"ants:wild_{k}"] = become("wild")
        events[f"ants:colony_{k}"] = become("colony")
    groups["ants:follow"] = {
        "minecraft:behavior.follow_owner": {"priority": 4, "speed_multiplier": 1.3, "start_distance": 5, "stop_distance": 2,
                                            "can_teleport": True}}
    events["ants:tapped"] = {}
    events["ants:follow"] = {"add": {"component_groups": ["ants:follow"]}}
    events["ants:stay"] = {"remove": {"component_groups": ["ants:follow"]}}
    # an ant that just appears (spawn egg, /summon) is a wild ant of a random kind
    events["minecraft:entity_spawned"] = {"randomize": [
        {"weight": 1, "trigger": f"ants:wild_{k}"} for k in KEYS]}
    props = dict(PROPERTIES)
    props["ants:type"] = {"type": "int", "range": [1, 10], "default": 1, "client_sync": True}
    return {"format_version": FORMAT, "minecraft:entity": {
        "description": {"identifier": "ants:ant", "spawn_category": "creature", "is_spawnable": True,
                        "is_summonable": True, "properties": props},
        "component_groups": groups,
        "components": {
            "minecraft:type_family": {"family": ["ant", "mob"]},
            "minecraft:collision_box": {"width": 1.3, "height": 0.9},
            "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
            "minecraft:movement.basic": {}, "minecraft:jump.static": {}, "minecraft:can_climb": {},
            "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True, "avoid_damage_blocks": True},
            "minecraft:nameable": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
            "minecraft:damage_sensor": {"triggers": [NO_FALL]},
            "minecraft:tameable": {"probability": 1.0},
            "minecraft:interact": tap("action.ants.ant"),
            "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 2 : 0"},
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:behavior.owner_hurt_by_target": {"priority": 1},
            "minecraft:behavior.owner_hurt_target": {"priority": 2},
            "minecraft:behavior.hurt_by_target": {"priority": 1},
            # A "box" bite lands when the ant's body is next to the target's body. (The older melee_attack
            # bit an ant PLAYER once and then just stood under them: a shrunk player still counts as
            # human height in places.)
            "minecraft:behavior.melee_box_attack": {"priority": 2, "speed_multiplier": 1.25, "track_target": True,
                                                    "horizontal_reach": BITE_REACH, "cooldown_time": BITE_EVERY},
            "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.8},
            "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 6.0, "probability": 0.02},
            "minecraft:behavior.random_look_around": {"priority": 8},
        },
        "events": events,
    }}


def queen_behavior():
    groups, events = {}, {}
    for sp in SPECIES:
        k = sp["key"]
        groups[f"ants:sp_{k}"] = {
            "minecraft:scale": {"value": round(sp["scale"] * QUEEN_SCALE, 3)},
            "minecraft:type_family": {"family": ["ant", "ant_colony", "ant_queen", f"ant_{k}", "mob"]},
        }
        events["ants:tapped"] = {}
        events[f"ants:queen_{k}"] = {"sequence": [
            {"remove": {"component_groups": [f"ants:sp_{o}" for o in KEYS if o != k]}},
            {"add": {"component_groups": [f"ants:sp_{k}"]}},
            {"set_property": {"ants:type": sp["id"]}},
        ]}
    props = dict(PROPERTIES)
    props["ants:type"] = {"type": "int", "range": [1, 10], "default": 1, "client_sync": True}
    return {"format_version": FORMAT, "minecraft:entity": {
        "description": {"identifier": "ants:queen", "spawn_category": "creature", "is_spawnable": False,
                        "is_summonable": True, "properties": props},
        "component_groups": groups,
        "components": {
            "minecraft:type_family": {"family": ["ant", "ant_colony", "ant_queen", "mob"]},
            "minecraft:collision_box": {"width": 1.4, "height": 1.0},
            "minecraft:health": {"value": 80, "max": 80},
            "minecraft:movement": {"value": 0.0},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
            "minecraft:persistent": {}, "minecraft:nameable": {"always_show": False},
            "minecraft:interact": tap("action.ants.queen"),
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
            "minecraft:damage_sensor": {"triggers": [NO_FALL, NO_PLAYER_HITS]},
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 6.0, "probability": 0.05},
            "minecraft:behavior.random_look_around": {"priority": 8},
        },
        "events": events,
    }}


# ------------------------------------------------------------------ items
def item(identifier, name, icon, cooldown=None, category="items", extra=None):
    """extra: more item components (they win over the defaults)."""
    comp = {"minecraft:display_name": {"value": name}, "minecraft:icon": icon, "minecraft:max_stack_size": 1,
            "minecraft:can_destroy_in_creative": False}
    if cooldown:
        comp["minecraft:cooldown"] = {"category": cooldown[0], "duration": float(cooldown[1])}
    comp.update(extra or {})
    return {"format_version": FORMAT, "minecraft:item": {
        "description": {"identifier": identifier, "menu_category": {"category": category}}, "components": comp}}


def food_item(identifier, name, icon, nutrition, saturation=0.6, seconds=1.6, extra=None):
    """An item the player can eat (and stack to 64). nutrition: half drumsticks; saturation: 0.1 (snack) to 1.2 (feast).
    How much it is worth to the COLONY is a different number: scripts/colony.js addFoodValues()."""
    return item(identifier, name, icon, extra={
        "minecraft:max_stack_size": 64,
        "minecraft:food": {"nutrition": nutrition, "saturation_modifier": saturation, "can_always_eat": False},
        "minecraft:use_modifiers": {"use_duration": float(seconds), "movement_modifier": 0.35},
        "minecraft:use_animation": "eat",
        "minecraft:tags": {"tags": ["minecraft:is_food"]},
        **(extra or {})})


def species_js():
    rows = []
    for sp in SPECIES:
        rows.append({"id": sp["id"], "key": sp["key"], "name": sp["name"], "scale": sp["scale"], "health": sp["health"],
                     "speed": sp["speed"], "attack": sp["attack"], "armor": sp["armor"], "cooldown": sp["cooldown"],
                     "power": sp["power"], "powerText": sp["power_text"], "passive": sp["passive"], "fact": sp["fact"]})
    return ("// MADE BY tools/make_ants.py from tools/ants/species.py - change it there, not here.\n"
            f"export const SPECIES = {json.dumps(rows, indent=2)};\n"
            "export const BY_ID = Object.fromEntries(SPECIES.map((s) => [s.id, s]));\n"
            "export const BY_KEY = Object.fromEntries(SPECIES.map((s) => [s.key, s]));\n")


# Close-up cameras that circle the ant instead of floating up at human head height.
# How far behind the ant the camera can sit, in blocks: one camera preset for each length. The three
# views a player can choose (VIEWS in scripts/camera.js: 1.3, 2.2, 4.0) must be in this list; the
# others are the steps the camera takes when it slides in because ground or a wall is behind the ant.
CAMERA_LENGTHS = [0.15, 0.25, 0.35, 0.5, 0.7, 0.9, 1.1, 1.3, 1.6, 1.9, 2.2, 2.6, 3.0, 3.5, 4.0]
CAMERAS = {"ants:cam_%03d" % round(r * 100): r for r in CAMERA_LENGTHS}


def camera_table_js():
    rows = [{"id": identifier, "radius": radius} for identifier, radius in sorted(CAMERAS.items(), key=lambda kv: kv[1])]
    return ("// MADE BY tools/make_ants.py from CAMERA_LENGTHS in tools/ants/entities.py - change it there, not here.\n"
            f"export const CAMERA_PRESETS = {json.dumps(rows)};\n")


def camera_preset(identifier, radius):
    return {"format_version": "1.21.90", "minecraft:camera_preset": {
        "identifier": identifier, "inherit_from": "minecraft:follow_orbit",
        "radius": radius, "view_offset": [0.0, 0.0], "entity_offset": [0.0, 0.0, 0.0]}}


def _hook(features, name, *args):
    for f in features:
        fn = getattr(f, name, None)
        if fn:
            fn(*args)


def write_all(BP, RP, write_json, write_text, features=()):
    """features: the feature generator modules (tools/ants/*_gen.py). Each may define any of
    extend_player(entity) / extend_ant(entity) / extend_queen(entity)   - the "minecraft:entity" dict
    extend_client(kind, description)   - kind is "player", "ant" or "queen"
    extend_render_controllers(dict) / extend_animations(dict) / extend_animation_controllers(dict)
    LANG (list of "key=value" lines)."""
    manifests(BP, RP, write_json)
    for old in (BP / "cameras/presets").glob("*.json"):      # (presets of an older list of lengths)
        old.unlink()
    for identifier, radius in CAMERAS.items():
        write_json(BP / f"cameras/presets/{identifier.split(':')[1]}.json", camera_preset(identifier, radius))
    write_text(BP / "scripts/camera_table.js", camera_table_js())
    player, ant, queen = player_behavior(), ant_behavior(), queen_behavior()
    _hook(features, "extend_player", player["minecraft:entity"])
    _hook(features, "extend_ant", ant["minecraft:entity"])
    _hook(features, "extend_queen", queen["minecraft:entity"])
    write_json(BP / "entities/player.json", player)
    write_json(BP / "entities/ant.json", ant)
    write_json(BP / "entities/queen.json", queen)
    clients = {"player": player_client(),
               "ant": mob_client("ants:ant", "controller.render.ants.ant", egg=("#3f1c15", "#e3b440")),
               "queen": mob_client("ants:queen", "controller.render.ants.queen", queen=True)}
    for kind, data in clients.items():
        _hook(features, "extend_client", kind, data["minecraft:client_entity"]["description"])
        write_json(RP / f"entity/{'player' if kind == 'player' else kind}.entity.json", data)
    write_json(RP / "models/entity/ant_arm.geo.json", arm_geometry())
    anims, controllers, renders = animations(), animation_controllers(), render_controllers()
    _hook(features, "extend_animations", anims["animations"])
    _hook(features, "extend_animation_controllers", controllers["animation_controllers"])
    _hook(features, "extend_render_controllers", renders["render_controllers"])
    write_json(RP / "animations/ants.animation.json", anims)
    write_json(RP / "animation_controllers/ants.animation_controllers.json", controllers)
    write_json(RP / "render_controllers/ants.render_controllers.json", renders)
    for sp in SPECIES:
        arm_texture(sp).save(RP / f"textures/ants/arm_{sp['key']}.png")
        write_json(BP / f"items/power_{sp['key']}.json",
                   item(f"ants:power_{sp['key']}", f"{sp['power']} ({sp['name']})", f"ants_power_{sp['key']}",
                        cooldown=(f"ants_{sp['key']}", sp["cooldown"]), category="equipment"))
    write_json(BP / "items/guide.json", item("ants:guide", "Ant Guide", "ants_guide"))
    write_json(BP / "items/queen_egg.json", item("ants:queen_egg", "Queen Egg", "ants_queen_egg"))
    write_text(BP / "scripts/species.js", species_js())
    lang = ["entity.ants:ant.name=Ant", "entity.ants:queen.name=Queen Ant",
            "item.spawn_egg.entity.ants:ant.name=Wild Ant Spawn Egg",
            "action.ants.queen=Feed / Check", "action.ants.ant=Talk"]
    for f in features:
        lang += list(getattr(f, "LANG", []))
    from . import blocks
    lang += blocks.names()
    write_text(RP / "texts/en_US.lang", "\n".join(lang) + "\n")
    write_json(RP / "texts/languages.json", ["en_US"])
