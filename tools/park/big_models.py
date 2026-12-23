"""The big rides' looks (tools/park/things/big.py): the Ferris wheel and its eight gondolas, the dolphins, their
hoops and the Big Splash Bucket. They are the Fishing Shack water park's models (tools/ocean/waterpark_models.py:
the same bones, skins and animations) under this add-on's own names, so both add-ons can be in one world.

What they DO is in ParkAddon/behavior_pack/scripts/brains/big.js. This module writes their game files:
    park:ferris_wheel   the frame and the turning wheel (property park:angle turns it; park:lights lights the bulbs)
    park:gondola        two seats, a sprinkler over each seat (park:colour picks one of eight colours)
    park:lagoon_dolphin a dolphin you can ride (park:kind: its skin)
    park:dolphin_hoop   a striped hoop on a post (the dolphins leap through it)
    park:splash_bucket  the giant bucket (park:tip: 0 upright .. 1 tipped out)
"""
import json

from ocean import waterpark_gen as og
from ocean import waterpark_models as om

IDS = {"wheel": "park:ferris_wheel", "gondola": "park:gondola", "dolphin": "park:lagoon_dolphin",
       "hoop": "park:dolphin_hoop", "bucket": "park:splash_bucket"}
NAMES = {"wheel": "Ferris Wheel", "gondola": "Gondola", "dolphin": "Dolphin", "hoop": "Dolphin Hoop",
         "bucket": "Big Splash Bucket"}
RIDE_TEXT = "action.park.big_ride"
DOLPHIN_NAMES = om.DOLPHIN_NAMES[:2]       # Bubbles and Pearl
GONDOLA_COLOURS = len(om.GONDOLA_COLOURS)
TEX = "textures/park/entity/"


def _rename(obj):
    """The Fishing Shack's names in a piece of game JSON -> ours."""
    s = json.dumps(obj)
    s = s.replace("action.ocean.ride", RIDE_TEXT).replace("ocean_park_mob", "park_ride").replace('"ocean_park"', '"park_thing"')
    s = s.replace("ocean:", "park:").replace(".ocean.", ".park.")
    return json.loads(s)


def _short(key):
    return IDS[key].split(":")[1]


def _mob(key, box, props=None, seats=None):
    return _rename(og._mob(IDS[key], box, props=props, seats=seats))


def _client(key, textures, controller, materials=None, anims=None, scripts=None):
    return og._client(IDS[key], textures, f"geometry.park.{_short(key)}", controller, materials=materials, anims=anims,
                      scripts=scripts)


def build(pack):
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    anims, controllers = {}, {}
    prop_int = lambda hi, d=0: {"type": "int", "range": [0, hi], "default": d, "client_sync": True}
    prop_float = lambda hi: {"type": "float", "range": [0.0, hi], "default": 0.0, "client_sync": True}
    plain = "controller.render.park.big_plain"
    controllers[plain] = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}

    # ---- the Ferris wheel: the frame and the turning wheel; its bulbs blink in two sets
    s = _short("wheel")
    geo, img = om.geometry(f"geometry.park.{s}", om.wheel_bones(), om.WHEEL_BOUNDS, width=256)
    pack.json(pack.rp / f"models/entity/{s}.geo.json", geo)
    img.save(folder / f"{s}.png")
    pack.json(pack.bp / f"entities/{s}.json", _mob("wheel", (0.6, 0.6), props={
        "park:angle": prop_float(360.0), "park:lights": prop_int(1, 1)}))
    a, b = om.wheel_bulbs()
    on = "q.property('park:lights') > 0"
    blink = "math.mod(math.floor(q.life_time * 2.5), 2)"
    rc = f"controller.render.park.{s}"
    controllers[rc] = {
        "geometry": "Geometry.default", "textures": ["Texture.default"],
        "materials": [{"*": "Material.default"}] + [{name: "Material.glow"} for name in a + b],
        "part_visibility": [{"*": True}] + [{n: f"{on} && {blink} == 0"} for n in a] + [{n: f"{on} && {blink} == 1"} for n in b]}
    for name, an in om.wheel_anims().items():
        anims[f"animation.park.{s}.{name}"] = _rename(an)
    pack.json(pack.rp / f"entity/{s}.entity.json", _client(
        "wheel", {"default": TEX + s}, rc, materials={"default": "entity_alphatest", "glow": "entity_emissive_alpha"},
        anims={"turn": f"animation.park.{s}.turn"}, scripts={"animate": ["turn"]}))

    # ---- the gondolas: one model, eight colours; the roof's bulbs lit
    s = _short("gondola")
    n = GONDOLA_COLOURS
    geo = None
    for i, c in enumerate(om.GONDOLA_COLOURS):
        g, img = om.geometry(f"geometry.park.{s}", om.gondola_bones(c), om.GONDOLA_BOUNDS, width=128)
        geo = geo or g
        img.save(folder / f"{s}_{i}.png")
    pack.json(pack.rp / f"models/entity/{s}.geo.json", geo)
    pack.json(pack.bp / f"entities/{s}.json", _mob("gondola", (1.7, 2.6), props={
        "park:colour": prop_int(n - 1), "park:lights": prop_int(1, 1)}, seats=om.GONDOLA_SEATS))
    rc = f"controller.render.park.{s}"
    controllers[rc] = {
        "geometry": "Geometry.default",
        "arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(n)]}},
        "textures": [f"Array.skins[math.clamp(q.property('park:colour'), 0, {n - 1})]"],
        "materials": [{"*": "Material.default"}, {"lights": "Material.glow"}],
        "part_visibility": [{"*": True}, {"lights": "q.property('park:lights') > 0"}]}
    pack.json(pack.rp / f"entity/{s}.entity.json", _client(
        "gondola", {f"c{i}": f"{TEX}{s}_{i}" for i in range(n)}, rc,
        materials={"default": "entity_alphatest", "glow": "entity_emissive_alpha"}))

    # ---- the dolphins: two skins (park:kind)
    s = _short("dolphin")
    k = len(DOLPHIN_NAMES)
    geo = None
    for i, skin in enumerate(om.DOLPHIN_SKINS[:k]):
        g, img = om.geometry(f"geometry.park.{s}", om.dolphin_bones(skin), om.DOLPHIN_BOUNDS, width=128)
        geo = geo or g
        img.save(folder / f"{s}_{i}.png")
    pack.json(pack.rp / f"models/entity/{s}.geo.json", geo)
    beh = _mob("dolphin", (1.0, 0.8), props={"park:kind": prop_int(k - 1)}, seats=[om.DOLPHIN_SEAT])
    beh["minecraft:entity"]["components"]["minecraft:nameable"] = {"always_show": False, "allow_name_tag_renaming": False}
    pack.json(pack.bp / f"entities/{s}.json", beh)
    rc = f"controller.render.park.{s}"
    controllers[rc] = {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
        "arrays": {"textures": {"Array.skins": [f"Texture.k{i}" for i in range(k)]}},
        "textures": [f"Array.skins[math.clamp(q.property('park:kind'), 0, {k - 1})]"]}
    for name, an in om.dolphin_anims().items():
        anims[f"animation.park.{s}.{name}"] = an
    pack.json(pack.rp / f"entity/{s}.entity.json", _client(
        "dolphin", {f"k{i}": f"{TEX}{s}_{i}" for i in range(k)}, rc,
        anims={a2: f"animation.park.{s}.{a2}" for a2 in om.dolphin_anims()},
        scripts={"pre_animation": ["v.size = 1.0;"], "animate": list(om.dolphin_anims())}))

    # ---- the hoops and the bucket
    for key, bones, bounds, props in (("hoop", om.hoop_bones(), om.HOOP_BOUNDS, None),
                                      ("bucket", om.bucket_bones(), om.BUCKET_BOUNDS, {"park:tip": prop_float(1.0)})):
        s = _short(key)
        geo, img = om.geometry(f"geometry.park.{s}", bones, bounds)
        pack.json(pack.rp / f"models/entity/{s}.geo.json", geo)
        img.save(folder / f"{s}.png")
        pack.json(pack.bp / f"entities/{s}.json", _mob(key, (0.5, 0.5), props=props))
        extra = {}
        if key == "bucket":
            for name, an in om.bucket_anims().items():
                anims[f"animation.park.{s}.{name}"] = _rename(an)
            extra = {"anims": {"tip": f"animation.park.{s}.tip"}, "scripts": {"animate": ["tip"]}}
        pack.json(pack.rp / f"entity/{s}.entity.json", _client(key, {"default": TEX + s}, plain, **extra))

    pack.json(pack.rp / "render_controllers/big.render_controllers.json", {"format_version": "1.8.0", "render_controllers": controllers})
    pack.json(pack.rp / "animations/big.animation.json", {"format_version": "1.8.0", "animations": anims})
    for key, name in NAMES.items():
        pack.lang(f"entity.{IDS[key]}.name", name)
    pack.lang(RIDE_TEXT, "Ride")
