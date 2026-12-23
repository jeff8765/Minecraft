"""The Water Park (a Shack Desk upgrade): the numbers and words the script uses -> scripts/waterpark_table.js, and
(through waterpark_models.py) the Ferris wheel, its gondolas, the dolphins, the hoops, the slide's chute and seat,
the Big Splash Bucket, the guests, the Water Park Desk, the splash nozzle and the water particles.

Change things here, then run `python tools/make_ocean.py` and deploy:
    WP           guests: how often they come, how many at once, what they pay; the wheel, the sprinklers, the
                 dolphins, the Splash Pad, the bucket and the slide (times in seconds unless it says ticks)
    LIKE, STARS  how much guests like the park (points) and how many points make one to five stars
    WP_UPGRADES  the Water Park Desk's own upgrades and their prices
    SAYS, HINTS  what guests say, and the desk's tips
Where things are built: tools/ocean/waterpark_plan.py. The price of the park itself: tools/ocean/upgrades.py.
The game: OceanAddon/behavior_pack/scripts/waterpark.js.  Design notes: OceanAddon/design/waterpark.md.
"""
import json

from . import blocks
from . import restaurant_models as rm
from . import waterpark_models as M
from . import waterpark_plan as P
from . import workers_gen as wg
from .common import grid, outline

UPGRADE = "waterpark"
ENTITY_FORMAT = "1.21.40"
IDS = {"wheel": "ocean:park_wheel", "gondola": "ocean:park_gondola", "dolphin": "ocean:park_dolphin",
       "hoop": "ocean:park_hoop", "slide": "ocean:park_slide", "seat": "ocean:park_seat",
       "bucket": "ocean:park_bucket", "guest": M.GUEST_ID, "desk": P.DESK_ID, "nozzle": P.NOZZLE_ID}
PARTICLES = {"spray": "ocean:park_spray", "fountain": "ocean:park_fountain", "pour": "ocean:park_pour",
             "splash": "ocean:park_splash"}

# ---- the guests (one list entry for each number of stars, 1 to 5)
WP = {
    "NEAR": 48,             # guests come only while a player is this close to the park's middle...
    "AWAY": 20,             # ...and when nobody has been near for this long, the ones there go home
    "FIRST": 5,             # seconds after somebody comes near before the first guest walks up
    "EVERY": [[60, 90], [50, 80], [44, 70], [38, 60], [32, 50]],   # time between guests
    "MOST": [2, 3, 3, 4, 5],    # guests in the park at once
    "PAY": [4, 6, 9, 13, 18],   # Sand Dollars a guest pays on the way out
    "TIP": {"wheel": 1, "slide": 2},   # ...and this much more for each ride they had
    "KIDS": 0.55,           # how many guests are kids
    "WALK": 2.5,            # blocks a second
    "WATCH": [5, 9],        # seconds watching the dolphins
    "PLAY": [8, 13],        # seconds playing on the Splash Pad
    "WHEEL_GO": 0.6,        # chance a guest rides the Ferris wheel (kids: always)
    "SLIDES": [1, 2],       # times a kid goes down the Water Slide
    "CLIMB": 2.2,           # seconds up the slide tower's ladder
    "SWIM": 2.5,            # seconds swimming to a ladder after the slide
    "ACTIVE": 72,           # the rides move while a player is this close (blocks)
    "NO_BOSS": 12,          # no boss may be called this close to the park (blocks round its box)
    # ---- the Ferris wheel
    "REV": 40,              # seconds for one turn of the wheel
    "SPIN_UP": 2.5,         # seconds to get going (and to slow down)
    "BOARD_ARC": 4,         # a guest gets on a gondola this close (degrees) to the bottom
    "SPRAY": 45,            # ticks between little sprays from a ridden gondola's sprinklers
    "TOP": 20,              # within this many degrees of the top, the sprinklers give a big shower
    # ---- the dolphins
    "BREATHE": 15,          # seconds of water breathing (riding a dolphin, in the lagoon), given again every 2 s
    "SWIM_AGAIN": 3,        # seconds after getting off a dolphin before tapping one gets you on again
    # ---- the Splash Pad
    "PAD_EVERY": 6,         # ticks between nozzle sprays
    "PAD_JETS": 2,          # nozzles spraying at once
    # ---- the Big Splash Bucket
    "BUCKET_EVERY": 45,     # seconds between tips
    "BUCKET_WARN": 3,       # it wobbles and rings this long before
    "BUCKET_TIP": 0.6,      # seconds to tip over
    "BUCKET_HOLD": 1.2,     # ...pouring
    "BUCKET_BACK": 2.0,     # ...and to come back up
    # ---- the Water Slide
    "SEAT_UP": 0.0,         # the slide's seat this far above the chute (blocks)
    "AGAIN": 30,            # ticks after a slide before stepping onto the top sits you down again
}

# ---- how much guests like it (points for what the park has), and how many points make 1..5 stars
LIKE = {"wheel": 10, "dolphin": 6, "lights": 6, "splash": 8, "hoops": 8, "slide": 12, "bucket": 12}
STARS = [1, 14, 30, 46, 62]
STAR_WORDS = ["Nobody comes yet", "A little water park", "A fun water park", "A great water park",
              "An amazing water park", "The best water park in the world!"]

# ---- the Water Park Desk's upgrades (bought with the shack's Sand Dollars; one price and one line per level)
#      "part": what gets built for it (waterpark_plan.py); "needs": bought first
WP_UPGRADES = [
    {"key": "lights", "name": "Wheel Lights", "icon": "textures/items/glowstone_dust", "prices": [450], "part": "wp_lights",
     "says": ["Twinkling lights all round the Ferris wheel and its gondolas, lanterns round the park and glowing "
              "lights in the platform. So pretty at night!"]},
    {"key": "splash", "name": "Splash Pad", "icon": "textures/items/bucket_water", "prices": [700], "part": "wp_splash",
     "says": ["A bright, tiled play floor with water jets that shoot up out of the ground. Kids love it!"]},
    {"key": "dolphins", "name": "More Dolphins", "icon": "textures/ocean/items/up_dolphin", "prices": [600, 1500],
     "says": ["A second dolphin, Pearl, comes to live in the lagoon. Two dolphins leaping together!",
              "A baby dolphin, Little Fin, is born! It swims along behind its mum."]},
    {"key": "hoops", "name": "Dolphin Hoops", "icon": "textures/ocean/items/up_hoops", "prices": [1000],
     "says": ["Two big striped hoops over the lagoon. The dolphins leap high right through them - and so do you, "
              "if you ride one!"]},
    {"key": "slide", "name": "Water Slide", "icon": "textures/ocean/items/up_slide", "prices": [1800], "part": "wp_slide",
     "says": ["A tall slide tower with a ladder. Whoosh down the chute and SPLASH into the dolphin lagoon!"]},
    {"key": "bucket", "name": "Big Splash Bucket", "icon": "textures/items/bucket_empty", "prices": [2600],
     "part": "wp_bucket", "needs": "splash",
     "says": ["A giant bucket high over the Splash Pad. It fills up, rings a bell... and tips a huge SPLOOSH of "
              "water on everyone under it!"]},
]
# what each upgrade adds to the park's points (per level)
UP_POINTS = {"lights": LIKE["lights"], "splash": LIKE["splash"], "dolphins": LIKE["dolphin"], "hoops": LIKE["hoops"],
             "slide": LIKE["slide"], "bucket": LIKE["bucket"]}

SAYS = {
    "come": ["A water park!", "Yay, the water park!", "Let's go to the water park!", "I've got my swimsuit on!"],
    "wheel": ["Up we go!", "I can see the whole sea!", "Wheee, so high!", "Hello down there!", "I can see the shack!"],
    "spray": ["SPLASH! Hee hee!", "The sprinkler got me!", "Ooh, cold water!", "I'm all wet!"],
    "dolphin": ["Look at the dolphins!", "A dolphin jumped!", "Wow, so high!", "Hello, dolphin!", "They're so fast!"],
    "hoop": ["Right through the hoop!", "Did you see that jump?!", "Again! Again!"],
    "splash": ["Water fight!", "Splashy splashy!", "The jets tickle!", "I'm a fountain!"],
    "bucket": ["Here it comes!", "SPLOOOSH!", "It's going to tip!", "Again, again!"],
    "climb": ["Up the tower!", "Slide time!", "Me first!"],
    "slide": ["Wheeee!", "WHOOSH!", "Yaaay!"],
    "land": ["SPLASH! Again!", "Best slide ever!", "That was so fast!"],
    "bye": {1: ["Nice, but there's not much to do.", "A bit small, but fun."],
            2: ["A nice little water park!", "That was fun. Thank you!"],
            3: ["What a fun water park!", "I'll come back soon!"],
            4: ["So much to do! I love it!", "I'm telling all my friends!"],
            5: ["The best water park in the whole world!", "AMAZING! Five stars!"]},
}
HINTS = {
    "lagoon": "The Dolphin Lagoon has lost its water! Tap the Water Park Desk and choose Mend the park.",
    "broken": "Something in the park is broken. Tap the Water Park Desk and choose Mend the park.",
    "lights": "Buy the Wheel Lights at the Water Park Desk: guests love a park that twinkles.",
    "splash": "Buy a Splash Pad: kids want somewhere to splash about.",
    "dolphins": "More Dolphins: guests come to see dolphins leap!",
    "hoops": "Dolphin Hoops: the dolphins leap right through them.",
    "slide": "A Water Slide into the lagoon: the kids' favourite!",
    "bucket": "The Big Splash Bucket: everybody waits under it for the SPLOOSH!",
    "best": "Your water park has everything. Five stars!",
}


# ---------------------------------------------------------------- the mobs
def _mob(identifier, box, props=None, seats=None, family="ocean_park_mob", persistent=True):
    desc = {"identifier": identifier, "is_spawnable": False, "is_summonable": True}
    if props:
        desc["properties"] = props
    comp = {
        "minecraft:type_family": {"family": ["ocean_park", family, "inanimate"]},
        "minecraft:collision_box": {"width": box[0], "height": box[1]},
        "minecraft:health": {"value": 20, "max": 20},
        "minecraft:damage_sensor": {"triggers": [{"cause": "void", "deals_damage": "yes"},
                                                 {"cause": "all", "deals_damage": "no"}]},
        "minecraft:fire_immune": {},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:physics": {"has_gravity": False, "has_collision": False},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True, "breathes_air": True,
                                 "breathes_solids": True},
        "minecraft:conditional_bandwidth_optimization": {},
    }
    if seats:
        comp["minecraft:rideable"] = {"seat_count": len(seats), "family_types": ["player"], "pull_in_entities": False,
                                      "crouching_skip_interact": True, "interact_text": "action.ocean.ride",
                                      "seats": [{"position": s, "min_rider_count": 0, "max_rider_count": len(seats)} for s in seats]}
    if persistent:
        comp["minecraft:persistent"] = {}
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {"description": desc, "components": comp}}


def _client(identifier, textures, geometry, controller, materials=None, anims=None, scripts=None):
    desc = {"identifier": identifier, "materials": materials or {"default": "entity_alphatest"},
            "textures": textures, "geometry": {"default": geometry}, "render_controllers": [controller]}
    if anims:
        desc["animations"] = anims
    if scripts:
        desc["scripts"] = scripts
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": desc}}


def build_mobs(pack):
    folder = pack.rp / "textures/ocean/entity"
    folder.mkdir(parents=True, exist_ok=True)
    anims, controllers = {}, {}
    prop_int = lambda hi: {"type": "int", "range": [0, hi], "default": 0, "client_sync": True}
    prop_float = lambda hi: {"type": "float", "range": [0.0, hi], "default": 0.0, "client_sync": True}
    plain = "controller.render.ocean.park_plain"
    controllers[plain] = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}

    # the Ferris wheel: the frame and the turning wheel; its bulbs blink in two sets with the Wheel Lights
    geo, img = M.geometry("geometry.ocean.park_wheel", M.wheel_bones(), M.WHEEL_BOUNDS, width=256)
    pack.json(pack.rp / "models/entity/park_wheel.geo.json", geo)
    img.save(folder / "park_wheel.png")
    pack.json(pack.bp / "entities/park_wheel.json", _mob(IDS["wheel"], (0.6, 0.6), props={
        "ocean:angle": prop_float(360.0), "ocean:lights": prop_int(1)}))
    a, b = M.wheel_bulbs()
    on = "q.property('ocean:lights') > 0"
    blink = "math.mod(math.floor(q.life_time * 2.5), 2)"
    controllers["controller.render.ocean.park_wheel"] = {
        "geometry": "Geometry.default", "textures": ["Texture.default"],
        "materials": [{"*": "Material.default"}] + [{name: "Material.glow"} for name in a + b],
        "part_visibility": [{"*": True}] + [{n: f"{on} && {blink} == 0"} for n in a] + [{n: f"{on} && {blink} == 1"} for n in b]}
    for name, an in M.wheel_anims().items():
        anims[f"animation.ocean.park_wheel.{name}"] = an
    pack.json(pack.rp / "entity/park_wheel.entity.json", _client(
        IDS["wheel"], {"default": "textures/ocean/entity/park_wheel"}, "geometry.ocean.park_wheel",
        "controller.render.ocean.park_wheel", materials={"default": "entity_alphatest", "glow": "entity_emissive_alpha"},
        anims={"turn": "animation.ocean.park_wheel.turn"}, scripts={"animate": ["turn"]}))

    # the gondolas: one model, eight colours (ocean:colour); the roof's bulbs with the Wheel Lights
    n = len(M.GONDOLA_COLOURS)
    geo = None
    for i, c in enumerate(M.GONDOLA_COLOURS):
        g, img = M.geometry("geometry.ocean.park_gondola", M.gondola_bones(c), M.GONDOLA_BOUNDS, width=128)
        geo = geo or g
        img.save(folder / f"park_gondola_{i}.png")
    pack.json(pack.rp / "models/entity/park_gondola.geo.json", geo)
    pack.json(pack.bp / "entities/park_gondola.json", _mob(IDS["gondola"], (1.7, 2.6), props={
        "ocean:colour": prop_int(n - 1), "ocean:lights": prop_int(1)}, seats=M.GONDOLA_SEATS))
    controllers["controller.render.ocean.park_gondola"] = {
        "geometry": "Geometry.default",
        "arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(n)]}},
        "textures": [f"Array.skins[math.clamp(q.property('ocean:colour'), 0, {n - 1})]"],
        "materials": [{"*": "Material.default"}, {"lights": "Material.glow"}],
        "part_visibility": [{"*": True}, {"lights": "q.property('ocean:lights') > 0"}]}
    pack.json(pack.rp / "entity/park_gondola.entity.json", _client(
        IDS["gondola"], {f"c{i}": f"textures/ocean/entity/park_gondola_{i}" for i in range(n)}, "geometry.ocean.park_gondola",
        "controller.render.ocean.park_gondola", materials={"default": "entity_alphatest", "glow": "entity_emissive_alpha"}))

    # the dolphins: three skins (ocean:kind), the baby smaller
    k = len(M.DOLPHIN_SKINS)
    geo = None
    for i, skin in enumerate(M.DOLPHIN_SKINS):
        g, img = M.geometry("geometry.ocean.park_dolphin", M.dolphin_bones(skin), M.DOLPHIN_BOUNDS, width=128)
        geo = geo or g
        img.save(folder / f"park_dolphin_{i}.png")
    pack.json(pack.rp / "models/entity/park_dolphin.geo.json", geo)
    beh = _mob(IDS["dolphin"], (1.0, 0.8), props={"ocean:kind": prop_int(k - 1)}, seats=[M.DOLPHIN_SEAT])
    beh["minecraft:entity"]["components"]["minecraft:nameable"] = {"always_show": False, "allow_name_tag_renaming": False}
    pack.json(pack.bp / "entities/park_dolphin.json", beh)
    controllers["controller.render.ocean.park_dolphin"] = {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
        "arrays": {"textures": {"Array.skins": [f"Texture.k{i}" for i in range(k)]}},
        "textures": [f"Array.skins[math.clamp(q.property('ocean:kind'), 0, {k - 1})]"]}
    for name, an in M.dolphin_anims().items():
        anims[f"animation.ocean.park_dolphin.{name}"] = an
    pack.json(pack.rp / "entity/park_dolphin.entity.json", _client(
        IDS["dolphin"], {f"k{i}": f"textures/ocean/entity/park_dolphin_{i}" for i in range(k)}, "geometry.ocean.park_dolphin",
        "controller.render.ocean.park_dolphin",
        anims={a2: f"animation.ocean.park_dolphin.{a2}" for a2 in M.dolphin_anims()},
        scripts={"pre_animation": [f"v.size = q.property('ocean:kind') == 2 ? {M.BABY_SIZE} : 1.0;"],
                 "animate": list(M.dolphin_anims())}))

    # the hoops, the slide's chute, its seat, the bucket
    for key, bones, bounds, box, props in (("hoop", M.hoop_bones(), M.HOOP_BOUNDS, (0.5, 0.5), None),
                                           ("slide", M.chute_bones(), M.CHUTE_BOUNDS, (0.5, 0.5), None),
                                           ("bucket", M.bucket_bones(), M.BUCKET_BOUNDS, (0.5, 0.5), {"ocean:tip": prop_float(1.0)})):
        geo, img = M.geometry(f"geometry.ocean.park_{key}", bones, bounds)
        pack.json(pack.rp / f"models/entity/park_{key}.geo.json", geo)
        img.save(folder / f"park_{key}.png")
        pack.json(pack.bp / f"entities/park_{key}.json", _mob(IDS[key], box, props=props))
        extra = {}
        if key == "bucket":
            for name, an in M.bucket_anims().items():
                anims[f"animation.ocean.park_bucket.{name}"] = an
            extra = {"anims": {"tip": "animation.ocean.park_bucket.tip"}, "scripts": {"animate": ["tip"]}}
        pack.json(pack.rp / f"entity/park_{key}.entity.json", _client(
            IDS[key], {"default": f"textures/ocean/entity/park_{key}"}, f"geometry.ocean.park_{key}", plain, **extra))
    geo, img = M.geometry("geometry.ocean.park_seat", M.seat_bones(), (1, 1, 0.5))
    pack.json(pack.rp / "models/entity/park_seat.geo.json", geo)
    img.save(folder / "park_seat.png")
    pack.json(pack.bp / "entities/park_seat.json", _mob(IDS["seat"], (0.3, 0.3), seats=[M.SEAT_SEAT], persistent=False))
    pack.json(pack.rp / "entity/park_seat.entity.json", _client(
        IDS["seat"], {"default": "textures/ocean/entity/park_seat"}, "geometry.ocean.park_seat", plain))

    pack.json(pack.rp / "render_controllers/waterpark.render_controllers.json", {"format_version": "1.8.0",
                                                                                  "render_controllers": controllers})
    pack.json(pack.rp / "animations/waterpark.animation.json", {"format_version": "1.8.0", "animations": anims})

    # the guests (the aquarium's visitors under their own id)
    bones, height, skins = rm.customer_model()
    pack.json(pack.bp / "entities/park_guest.json", M.guest_behavior())
    pack.json(pack.rp / "models/entity/park_guest.geo.json", rm._geometry("geometry.ocean.park_guest", bones, wg.SKIN_W, height))
    rm._save_skins(pack, "park_guest", dict(enumerate(skins)))
    pack.json(pack.rp / "entity/park_guest.entity.json", M.guest_client())
    pack.json(pack.rp / "render_controllers/park_guest.render_controllers.json", M.guest_render_controller())
    pack.json(pack.rp / "animations/park_guest.animation.json", rm._anim_file("animation.ocean.park_guest.", M.guest_anims()))
    pack.json(pack.rp / "animation_controllers/park_guest.animation_controllers.json", M.guest_controller())

    for key, name in (("wheel", "Ferris Wheel"), ("gondola", "Gondola"), ("dolphin", "Dolphin"), ("hoop", "Dolphin Hoop"),
                      ("slide", "Water Slide"), ("seat", "Water Slide"), ("bucket", "Big Splash Bucket"), ("guest", "Park Guest")):
        pack.lang(f"entity.{IDS[key]}.name", name)


# ---------------------------------------------------------------- water particles
def _particle(identifier, size, count, components, lifetime):
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": identifier, "basic_render_parameters": {
            "material": "particles_alpha", "texture": "textures/ocean/particle/park_drop"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": count},
            "minecraft:emitter_lifetime_once": {"active_time": 0.1},
            **components,
            "minecraft:particle_lifetime_expression": {"max_lifetime": lifetime},
            "minecraft:particle_appearance_billboard": {
                "size": [f"{size} * (0.7 + v.particle_random_1 * 0.6)", f"{size} * (0.7 + v.particle_random_1 * 0.6)"],
                "facing_camera_mode": "lookat_xyz",
                "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}},
            "minecraft:particle_appearance_lighting": {}}}}


def particles():
    return {
        # a sprinkler head: a shower of drops straight down, spreading a little
        PARTICLES["spray"]: _particle(PARTICLES["spray"], 0.09, 26, {
            "minecraft:emitter_shape_disc": {"radius": 0.15, "plane_normal": "y",
                                             "direction": ["math.random(-0.35, 0.35)", -1, "math.random(-0.35, 0.35)"]},
            "minecraft:particle_initial_speed": "math.random(1.5, 3.5)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -14, 0], "linear_drag_coefficient": 0.5}},
            "math.random(0.5, 0.8)"),
        # a Splash Pad nozzle: a jet shooting up and falling back
        PARTICLES["fountain"]: _particle(PARTICLES["fountain"], 0.1, 22, {
            "minecraft:emitter_shape_point": {"direction": ["math.random(-0.12, 0.12)", 1, "math.random(-0.12, 0.12)"]},
            "minecraft:particle_initial_speed": "math.random(5.0, 7.0)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -18, 0]}},
            "math.random(0.7, 1.0)"),
        # the Big Splash Bucket: a thick sheet of water pouring down
        PARTICLES["pour"]: _particle(PARTICLES["pour"], 0.14, 90, {
            "minecraft:emitter_shape_disc": {"radius": 1.3, "plane_normal": "y", "direction": [0, -1, 0]},
            "minecraft:particle_initial_speed": "math.random(1.0, 3.0)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -20, 0]}},
            "math.random(0.6, 0.9)"),
        # landing in the water: a ring of splashes thrown up and out
        PARTICLES["splash"]: _particle(PARTICLES["splash"], 0.12, 40, {
            "minecraft:emitter_shape_disc": {"radius": 0.5, "plane_normal": "y", "direction": "outwards"},
            "minecraft:particle_initial_speed": "math.random(2.0, 4.0)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -10, 0]},
            "minecraft:particle_initial_spin": {"rotation": 0}},
            "math.random(0.5, 0.9)"),
    }


def build_particles(pack):
    folder = pack.rp / "textures/ocean/particle"
    folder.mkdir(parents=True, exist_ok=True)
    M.drop_texture().save(folder / "park_drop.png")
    for pid, body in particles().items():
        pack.json(pack.rp / f"particles/{pid.split(':')[1]}.json", body)


# ---------------------------------------------------------------- blocks and pictures
def dolphin_icon():
    return outline(grid([
        "................",
        "................",
        ".........DD.....",
        "........DD......",
        "....DDDDDDDD....",
        "..DDDDDDDDDDD...",
        ".DDeDDDDDDDDDD..",
        "DDDDDDDDDDDDDDD.",
        ".bbbbbbbbbbbDD.D",
        "..bbbbbbbb...DDD",
        "...........D..D.",
        "................",
        "..w...w...w...w.",
        "BBBBBBBBBBBBBBBB",
        "bBBBbBBBbBBBbBBB",
        "................",
    ], {"D": "6f8fb0", "b": "e2ebf2", "e": "1d1d24", "w": "ffffff", "B": "3f8fe0"}))


def hoops_icon():
    return outline(grid([
        "................",
        ".....OOWWOO.....",
        "....W......W....",
        "...O........O...",
        "...O...DD...O...",
        "..W...DDDD...W..",
        "..W..DDDDDD..W..",
        "...O.DDDDDD.O...",
        "...O..DD.DD.O...",
        "....W......W....",
        ".....OOWWOO.....",
        ".......RR.......",
        ".......WW.......",
        "BBBBBBBRRBBBBBBB",
        "bBBBbBBBbBBBbBBB",
        "................",
    ], {"O": "ff8a2a", "W": "ffffff", "D": "6f8fb0", "R": "e8463c", "B": "3f8fe0", "b": "6fc8ff"}))


def slide_icon():
    return outline(grid([
        "................",
        ".TTT............",
        ".TYT............",
        ".TTTCC..........",
        ".T.T.CC.........",
        ".T.T..CC........",
        ".T.T...CC.......",
        ".T.T....CC......",
        ".T.T.....CC.....",
        ".T.T......CC....",
        ".T.T.......CC...",
        ".T.T........CCw.",
        ".T.T.........ww.",
        "BBBBBBBBBBBBwwwB",
        "bBBBbBBBbBBBbBBB",
        "................",
    ], {"T": "6fc8ff", "Y": "ffd23f", "C": "2f7fd0", "w": "ffffff", "B": "3f8fe0", "b": "6fc8ff"}))


def build_blocks(pack):
    blocks.add(pack, P.DESK_ID, "Water Park Desk", M.desk_boxes(), turn=True, light=4)
    blocks.add(pack, P.NOZZLE_ID, "Splash Nozzle", M.nozzle_boxes(), collision=False, category="none", sound="metal",
               selection={"origin": [-3, 0, -3], "size": [6, 2, 6]})
    pack.icon("up_waterpark", M.park_icon())
    pack.icon("up_dolphin", dolphin_icon())
    pack.icon("up_hoops", hoops_icon())
    pack.icon("up_slide", slide_icon())


# ---------------------------------------------------------------- the table for the script
def check():
    P.check()
    keys = [u["key"] for u in WP_UPGRADES]
    assert len(set(keys)) == len(keys)
    for u in WP_UPGRADES:
        assert len(u["says"]) == len(u["prices"]), u["key"]
        assert not u.get("part") or u["part"] in P.WP_PARTS, u["key"]
        assert not u.get("needs") or u["needs"] in keys, u["key"]
        assert u["key"] in UP_POINTS
    for k in ("EVERY", "MOST", "PAY"):
        assert len(WP[k]) == 5, k
    assert STARS == sorted(STARS) and len(STARS) == 5
    base = LIKE["wheel"] + LIKE["dolphin"]
    assert STARS[1] <= base < STARS[2], "the park as bought should have two stars"
    full = base + sum(UP_POINTS[u["key"]] * len(u["prices"]) for u in WP_UPGRADES)
    assert full >= STARS[4], "everything bought should make five stars"
    assert 1 + len(next(u for u in WP_UPGRADES if u["key"] == "dolphins")["prices"]) == len(M.DOLPHIN_SKINS)
    return True


def table_js():
    check()
    track_loop = P.dolphin_track(False)
    track_hoops = P.dolphin_track(True)
    slide, hit = P.chute_track()
    gondola = {"seats": M.GONDOLA_SEATS, "kid": M.GONDOLA_KID, "nozzles": [[x / 16, y / 16, z / 16] for x, y, z in M.NOZZLES],
               "colours": len(M.GONDOLA_COLOURS)}
    return ("// MADE BY tools/make_ocean.py from tools/ocean/waterpark_gen.py (and waterpark_plan.py) - change it there, not here.\n"
            f"export const UPGRADE = {json.dumps(UPGRADE)};\n"
            f"export const WP = {json.dumps(WP)};\n"
            f"export const LIKE = {json.dumps(LIKE)};\n"
            f"export const STARS = {json.dumps(STARS)};\n"
            f"export const STAR_WORDS = {json.dumps(STAR_WORDS)};\n"
            f"export const WP_UPGRADES = {json.dumps(WP_UPGRADES, indent=1)};\n"
            f"export const UP_POINTS = {json.dumps(UP_POINTS)};\n"
            f"export const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const HINTS = {json.dumps(HINTS, indent=1)};\n"
            f"export const PLAN = {json.dumps(P.SPOTS)};\n"
            f"export const BASE_PARTS = {json.dumps(P.BASE_PARTS)};\n"
            f"export const IDS = {json.dumps(IDS)};\n"
            f"export const PARTICLES = {json.dumps(PARTICLES)};\n"
            f"export const POSES = {json.dumps(M.POSES)};\n"
            f"export const KIDS = {json.dumps(M.am.KIDS)};\n"
            f"export const GROWN_UPS = {json.dumps(M.am.GROWN_UPS)};\n"
            f"export const DOLPHIN_NAMES = {json.dumps(M.DOLPHIN_NAMES)};\n"
            f"export const GONDOLA = {json.dumps(gondola)};\n"
            f"export const DOLPHIN_KID = {M.DOLPHIN_KID};\n"
            "// one lap of the dolphins' loop, a row a tick: [x, y, z, heading (plan degrees, 0 = +x), pitch (+ = nose up)]\n"
            f"export const LOOP = {json.dumps(track_loop)};\n"
            f"export const LOOP_HOOPS = {json.dumps(track_hoops)};\n"
            "// down the Water Slide, a row a tick: [x, y, z]; SLIDE_HIT: the tick the rider hits the water\n"
            f"export const SLIDE = {json.dumps(slide)};\n"
            f"export const SLIDE_HIT = {hit};\n")


def build(pack):
    build_blocks(pack)
    build_mobs(pack)
    build_particles(pack)
    pack.text(pack.bp / "scripts/waterpark_table.js", table_js())
