"""Models for the pools, food and decorations module (tools/park/things/pools.py): the Ice Cream Stand's counter and
its giant cone, the Snack Bar's counter, the two treats (an ice cream cone, a hot dog), the Wave Pool's wave (a mob
the script slides along the pool) and the water particles (hot-tub bubbles and steam, the wave's foam).

Block models are little boxes in pixels (x and z -8..8, y 0..16, the front toward -z): see tools/park/blocks.py.
"""
import math

from ocean import cafe_gen

from . import blocks
from .common import grid, hexc, outline, shade

ICE_STAND_ID = "park:ice_cream_stand"
CONE_ID = "park:giant_cone"
SNACK_ID = "park:snack_counter"
ICE_CREAM_ID = "park:ice_cream"
HOT_DOG_ID = "park:hot_dog"
WAVE_ID = "park:wave"
PARTICLES = {"bubbles": "park:bubbles", "steam": "park:steam", "foam": "park:foam"}

PINK, MINT, CREAM, CHOC = hexc("f7a8c8"), hexc("a8e8c8"), hexc("fff3c8"), hexc("8a5230")
WAFFLE, WAFFLE_D = hexc("e0a452"), hexc("b87a30")
WHITE = hexc("fbfbf4")
RED, RED_D = hexc("e8463c"), hexc("b83028")
STEEL = hexc("b8c0c8")


def _flat(c):
    return lambda face, x, y, w, h: c


def _edge(c, k=-26):
    def paint(face, x, y, w, h):
        return shade(c, k) if x in (0, w - 1) or y in (0, h - 1) else c
    return paint


def _waffle(face, x, y, w, h):
    return WAFFLE_D if (x + y) % 3 == 0 or (x - y) % 3 == 0 else WAFFLE


# ---------------------------------------------------------------- the Ice Cream Stand
def _ice_cabinet(face, x, y, w, h):
    """Pastel stripes on the front with a wavy cream top, white sides."""
    if face == "front":
        if y in (0, h - 1) or x in (0, w - 1):
            return shade(PINK, -40)
        if y <= 2 + (1 if x % 4 < 2 else 0):
            return CREAM                                         # the wavy "dripping cream" top
        return (PINK, WHITE, MINT, WHITE)[(x // 2) % 4]
    if face in ("top", "bottom"):
        return WHITE
    return shade(WHITE, -14) if y in (0, h - 1) or y % 5 == 4 else WHITE


def ice_stand_boxes():
    return [
        {"origin": (-8, 0, -6), "size": (16, 10, 12), "paint": _ice_cabinet},
        {"origin": (-8, 10, -7), "size": (16, 1, 14), "paint": _edge(hexc("f4f4ee"), -18)},
        # four tubs of ice cream in the display
        {"origin": (-7, 11, -4), "size": (3, 1.5, 3), "paint": _flat(PINK)},
        {"origin": (-3.5, 11, -4), "size": (3, 1.5, 3), "paint": _flat(MINT)},
        {"origin": (0, 11, -4), "size": (3, 1.5, 3), "paint": _flat(CHOC)},
        {"origin": (3.5, 11, -4), "size": (3, 1.5, 3), "paint": _flat(CREAM)},
        # the glass guard's frame
        {"origin": (-7.5, 11, -5.5), "size": (0.5, 3.5, 0.5), "paint": _flat(STEEL)},
        {"origin": (7, 11, -5.5), "size": (0.5, 3.5, 0.5), "paint": _flat(STEEL)},
        {"origin": (-7.5, 14.5, -5.5), "size": (15, 0.5, 2.5), "paint": _flat(hexc("d8f0f8"))},
        # a cone with a scoop at the back
        {"origin": (-5, 11, 2), "size": (1.5, 2.5, 1.5), "paint": _waffle},
        {"origin": (-5.5, 13.5, 1.5), "size": (2.5, 2, 2.5), "paint": _flat(PINK)},
        {"origin": (2, 11, 2), "size": (1.5, 2.5, 1.5), "paint": _waffle},
        {"origin": (1.5, 13.5, 1.5), "size": (2.5, 2, 2.5), "paint": _flat(MINT)},
    ]


def _scoop(face, x, y, w, h):
    if face == "bottom":
        return shade(PINK, -20)
    if face != "top" and y >= h - 2 - (1 if (x // 2) % 2 else 0):
        return WHITE if face != "top" else PINK                     # a white drip round the bottom
    return hexc("ffd0e2") if (x + 2 * y) % 7 == 0 else PINK


def cone_boxes():
    """A giant ice cream cone for the stand's roof: a waffle cone, a pink scoop, a cherry."""
    return [
        {"origin": (-1.5, 0, -1.5), "size": (3, 2, 3), "paint": _waffle},
        {"origin": (-2.5, 2, -2.5), "size": (5, 2.5, 5), "paint": _waffle},
        {"origin": (-3.5, 4.5, -3.5), "size": (7, 2.5, 7), "paint": _waffle},
        {"origin": (-4.5, 7, -4.5), "size": (9, 1.5, 9), "paint": _flat(CREAM)},
        {"origin": (-4.5, 8.5, -4.5), "size": (9, 5, 9), "paint": _scoop},
        {"origin": (-3.5, 13.5, -3.5), "size": (7, 1.5, 7), "paint": _flat(PINK)},
        {"origin": (-1, 15, -1), "size": (2, 1, 2), "paint": _flat(hexc("d8283a"))},
    ]


# ---------------------------------------------------------------- the Snack Bar
def _snack_cabinet(face, x, y, w, h):
    if face == "front":
        if y in (0, h - 1) or x in (0, w - 1):
            return hexc("f2c230")
        return RED if (x // 2) % 2 == 0 else WHITE
    if face in ("top", "bottom"):
        return shade(WHITE, -10)
    return RED if y % 4 < 2 else WHITE


def _grill(face, x, y, w, h):
    if face == "top":
        return hexc("2a2a2e") if x % 2 else hexc("55555c")
    return hexc("3a3a40")


def _bun(face, x, y, w, h):
    return hexc("e8b060") if face != "bottom" else hexc("c08840")


def _sausage(face, x, y, w, h):
    return hexc("b04a30") if (x + y) % 3 else hexc("8a3420")


def snack_boxes():
    out = [
        {"origin": (-8, 0, -6), "size": (16, 10, 12), "paint": _snack_cabinet},
        {"origin": (-8, 10, -7), "size": (16, 1, 14), "paint": _edge(STEEL, -20)},
        {"origin": (-7, 11, -4), "size": (9, 0.5, 7), "paint": _grill},
    ]
    for i, z in enumerate((-3.5, -1.2, 1.1)):
        out.append({"origin": (-6.5, 11.5, z), "size": (7, 1, 1.8), "paint": _bun})
        out.append({"origin": (-7, 12, z + 0.5), "size": (8, 0.8, 0.8), "paint": _sausage})
        out.append({"origin": (-5.5 + i, 12.8, z + 0.6), "size": (5, 0.2, 0.6), "paint": _flat(hexc("f2d020"))})
    out += [
        {"origin": (3.5, 11, -2.5), "size": (1.6, 3.5, 1.6), "paint": _flat(RED)},            # ketchup
        {"origin": (3.9, 14.5, -2.1), "size": (0.8, 1, 0.8), "paint": _flat(WHITE)},
        {"origin": (5.8, 11, -2.5), "size": (1.6, 3.5, 1.6), "paint": _flat(hexc("f2d020"))},  # mustard
        {"origin": (6.2, 14.5, -2.1), "size": (0.8, 1, 0.8), "paint": _flat(RED_D)},
        {"origin": (3.5, 11, 1), "size": (3.5, 2.5, 3), "paint": _edge(hexc("f0e0b0"), -30)},  # a box of buns
    ]
    return out


# ---------------------------------------------------------------- the treats
def ice_cream_icon():
    return cafe_gen.ice_cream_icon()


def hot_dog_icon():
    return outline(grid([
        "................",
        "................",
        "................",
        "............ss..",
        "..........sSSs..",
        "........bsSSSb..",
        "......bbSSySbb..",
        ".....bbSSySSbb..",
        "....bbSySSSbb...",
        "...bbSSySSbb....",
        "..bbSSSSSbb.....",
        "..bSSySSbbb.....",
        "..sSSSbbbb......",
        "..ssbbbbb.......",
        "....bbb.........",
        "................",
    ], {"b": "e8b060", "S": "c05030", "s": "9a3a24", "y": "f2d020"}), hexc("4a2a10"))


# ---------------------------------------------------------------- the wave (a mob the script slides along the pool)
WAVE_W = 11                      # blocks across (the Wave Pool's water is this wide)


def _wave_body(face, x, y, w, h):
    t = y / max(1, h - 1)
    base = (int(60 + 50 * (1 - t)), int(150 + 50 * (1 - t)), int(220 + 20 * (1 - t)), 175)
    if (x * 7 + y * 3) % 23 == 0:
        return (200, 236, 250, 190)
    return base


def _wave_crest(face, x, y, w, h):
    return (150, 214, 245, 185) if (x + y) % 9 else (230, 248, 255, 205)


def _foam(face, x, y, w, h):
    return (250, 253, 255, 225) if (x * 5 + y) % 7 else (210, 236, 250, 210)


def wave_boxes():
    half = WAVE_W * 8
    return [
        {"origin": (-half, 0, -3), "size": (WAVE_W * 16, 9, 10), "paint": _wave_body},
        {"origin": (-half, 9, -5), "size": (WAVE_W * 16, 4, 8), "paint": _wave_crest},
        {"origin": (-half, 12, -8), "size": (WAVE_W * 16, 2.5, 5), "paint": _foam},        # the curling lip
        {"origin": (-half, 9.5, -9), "size": (WAVE_W * 16, 2.5, 2), "paint": _foam},
        {"origin": (-half, 0, -6), "size": (WAVE_W * 16, 1.5, 4), "paint": _foam},         # foam on the water
    ]


def build_wave(pack):
    boxes = wave_boxes()
    img, width, height = blocks.texture(boxes, width=512)
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    img.save(folder / "wave.png")
    cubes = [{"origin": [float(v) for v in b["origin"]], "size": [float(v) for v in b["size"]], "uv": b["uv"]} for b in boxes]
    pack.json(pack.rp / "models/entity/wave.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.park.wave", "texture_width": width, "texture_height": height,
                        "visible_bounds_width": WAVE_W + 2, "visible_bounds_height": 3, "visible_bounds_offset": [0, 0.5, 0]},
        "bones": [{"name": "wave", "pivot": [0, 0, 0], "cubes": cubes}]}]})
    pack.json(pack.rp / "animations/wave.animation.json", {"format_version": "1.8.0", "animations": {
        "animation.park.wave.roll": {"loop": True, "bones": {"wave": {
            "rotation": ["math.sin(q.anim_time * 260) * 4", 0, 0],
            "position": [0, "math.sin(q.anim_time * 190) * 0.8", 0]}}}}})
    pack.json(pack.rp / "render_controllers/wave.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.park.wave": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                        "textures": ["Texture.default"],
                                        "part_visibility": [{"*": "q.property('park:up')"}]}}})
    pack.json(pack.rp / "entity/wave.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": WAVE_ID, "materials": {"default": "entity_alphablend"},
        "textures": {"default": "textures/park/entity/wave"}, "geometry": {"default": "geometry.park.wave"},
        "render_controllers": ["controller.render.park.wave"],
        "animations": {"roll": "animation.park.wave.roll"}, "scripts": {"animate": ["roll"]}}}})
    pack.json(pack.bp / "entities/wave.json", {"format_version": "1.21.40", "minecraft:entity": {
        "description": {"identifier": WAVE_ID, "is_spawnable": False, "is_summonable": True,
                        "properties": {"park:up": {"type": "bool", "default": False, "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": ["park_wave"]},
            "minecraft:collision_box": {"width": 0.1, "height": 0.1},
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:persistent": {}}}})
    pack.lang(f"entity.{WAVE_ID}.name", "Wave")


# ---------------------------------------------------------------- particles
def _particle(identifier, components, texture="textures/park/particle/drop"):
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": identifier, "basic_render_parameters": {"material": "particles_alpha", "texture": texture}},
        "components": components}}


def _billboard(size):
    return {"size": [size, size], "facing_camera_mode": "lookat_xyz",
            "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}}


def particles():
    bubbles = _particle(PARTICLES["bubbles"], {
        "minecraft:emitter_rate_instant": {"num_particles": 7},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_box": {"half_dimensions": [1.3, 0.1, 1.3], "direction": [0, 1, 0]},
        "minecraft:particle_initial_speed": "math.random(0.8, 1.4)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.6, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.5, 0.8)"},
        "minecraft:particle_appearance_billboard": _billboard("0.09 * (0.6 + v.particle_random_1 * 0.8)"),
        "minecraft:particle_appearance_tinting": {"color": [0.92, 0.98, 1.0, 0.85]},
        "minecraft:particle_appearance_lighting": {}})
    steam = _particle(PARTICLES["steam"], {
        "minecraft:emitter_rate_instant": {"num_particles": 3},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_box": {"half_dimensions": [1.2, 0.05, 1.2], "direction": [0, 1, 0]},
        "minecraft:particle_initial_speed": "math.random(0.3, 0.6)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.15, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.2, 1.8)"},
        "minecraft:particle_appearance_billboard": _billboard("0.18 + v.particle_age * 0.25"),
        "minecraft:particle_appearance_tinting": {"color": [1.0, 1.0, 1.0, "0.45 - v.particle_age * 0.22"]},
        "minecraft:particle_appearance_lighting": {}})
    foam = _particle(PARTICLES["foam"], {
        "minecraft:emitter_rate_instant": {"num_particles": 6},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_box": {"half_dimensions": [0.5, 0.05, 0.25], "direction": [0, 1, -0.6]},
        "minecraft:particle_initial_speed": "math.random(1.5, 3.0)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -9, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.4, 0.7)"},
        "minecraft:particle_appearance_billboard": _billboard("0.11 * (0.7 + v.particle_random_1 * 0.6)"),
        "minecraft:particle_appearance_tinting": {"color": [0.97, 0.99, 1.0, 0.95]},
        "minecraft:particle_appearance_lighting": {}})
    return [bubbles, steam, foam]


# ---------------------------------------------------------------- everything
def build_food(pack):
    """The counters and treats of the Cafeteria's add-ons (the Trampoline Park sells them too: tools/make_bounce.py)."""
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}}
    blocks.add(pack, ICE_STAND_ID, "Ice Cream Stand", ice_stand_boxes(), turn=True, category="none", components=tap)
    blocks.add(pack, SNACK_ID, "Hot Dog Counter", snack_boxes(), turn=True, category="none", components=tap)
    pack.item(ICE_CREAM_ID, "Ice Cream Cone", icon=ice_cream_icon(), stack=16, components=pack.food(3, saturation=0.3, seconds=1.4, always=True))
    pack.item(HOT_DOG_ID, "Hot Dog", icon=hot_dog_icon(), stack=16, components=pack.food(5, saturation=0.6, seconds=1.6, always=True))


def build(pack):
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}}
    build_food(pack)
    blocks.add(pack, CONE_ID, "Giant Ice Cream", cone_boxes(), collision=False, category="none", light=6, components=tap)
    build_wave(pack)
    for p in particles():
        short = p["particle_effect"]["description"]["identifier"].split(":")[1]
        pack.json(pack.rp / f"particles/{short}.json", p)


if __name__ == "__main__":
    assert math.isclose(len(wave_boxes()), 5)
