"""Kids' rides at the Aquarium (2026-12-12, the young designer: "is there any way to make the slide more smooth as well
as adding more rides for kids?"): every number and word -> scripts/rides_table.js, plus the rides' blocks and mobs.

Change things here, then run `python tools/make_ocean.py` and deploy:
    RIDES     the rides: names, prices (bought once at the Aquarium Desk -> Rides), points, kids' tips, words
    PHYS      how a rider goes down each slide (pull of the slope, rubbing, top speed, the soft stop at the bottom)
    R         the other rides' numbers (bounce, carousel speed, rocking...)
    SAYS      what the rides say to you
The building: tools/ocean/rides_plan.py (parts and the slides' shapes). The looks: tools/ocean/rides_models.py.
The game: OceanAddon/behavior_pack/scripts/rides.js. Design notes: OceanAddon/design/rides.md.
"""
import json
import math

from . import blocks, rides_models as M, rides_plan as P

ENTITY_FORMAT = "1.21.40"
SEAT_ID = "ocean:ride_seat"
SEAHORSE_ID = "ocean:seahorse_ride"
WHALE_ID = "ocean:rocking_whale"
RIDERS = ["player"]          # only players sit on the rides' seats; kid visitors are carried along by the script

# ---- the rides, bought once each at the Aquarium Desk (Rides) with the shack's Sand Dollars. "points": how much more
# visitors like the aquarium while it works; "tip": what a kid who had a go pays on top. The smooth slide is free (it
# replaces the old one; the aquarium already counts the slide and its tip).
RIDES = [
    {"key": "slide", "name": "Smooth Slide", "price": 0, "floor": "ground", "points": 0, "tip": 0, "part": "ride_slide",
     "icon": "textures/items/gold_ingot",
     "says": "The kids' corner slide, now a smooth yellow chute with two lanes. Walk onto the top (or tap it) and down you go!"},
    {"key": "trampoline", "name": "Jelly Trampoline", "price": 400, "floor": "floor2", "points": 3, "tip": 1,
     "part": "ride_trampoline", "icon": "textures/items/slimeball",
     "says": "A big wobbly jellyfish pad on the Play Floor. Stand on it and BOING! - up you go, again and again. "
             "Hold sneak to stop."},
    {"key": "whale", "name": "Rocking Whales", "price": 500, "floor": "floor2", "points": 3, "tip": 1,
     "part": "ride_whale", "icon": "textures/items/bucket_water",
     "says": "Two smiley blue whales that rock to and fro when you sit on them. Tap one to climb on."},
    {"key": "carousel", "name": "Seahorse Carousel", "price": 900, "floor": "floor2", "points": 5, "tip": 2,
     "part": "ride_carousel", "icon": "textures/items/gold_nugget",
     "says": "Four seahorses going round and round under a striped roof, bobbing up and down to a music box tune. "
             "Tap a seahorse to ride it."},
    {"key": "giant", "name": "Giant Slide", "price": 1200, "floor": "floor2", "points": 6, "tip": 3,
     "part": "ride_giant", "icon": "textures/items/diamond",
     "says": "The star of the show! A rainbow slide from a door on the Play Floor, all along the outside of the aquarium, "
             "round a big U-turn and down to a deck by the water. A back door takes you inside again."},
]
NEEDS = {"floor2": "the Play Floor"}      # what a ride's floor needs first (bought at the Aquarium Desk)

# ---- how a rider goes down a slide (blocks, seconds). Worked out here, once, into a place for every tick (TRACKS):
#   G      how hard the slope pulls (blocks/s/s at a straight drop; a slope pulls by how steep it is)
#   F      rubbing: slows you all the time (blocks/s/s); TURN_F more of it in the Giant Slide's U-turn
#   V0     the gentle push at the top; VMAX the fastest you go
#   BRAKE  the soft stop: never faster than a stop at BRAKE blocks/s/s would allow at the end (VEND at the very end)
PHYS = {
    "little": {"G": 11.0, "F": 1.5, "TURN_F": 0.0, "V0": 0.6, "VMAX": 5.5, "BRAKE": 6.0, "VEND": 0.4},
    "giant": {"G": 11.0, "F": 1.3, "TURN_F": 1.2, "V0": 0.6, "VMAX": 7.5, "BRAKE": 4.5, "VEND": 0.4},
}
TURN = (7.5, 7.5 + math.pi)               # (the Giant Slide's U-turn: rides_plan.SLIDES["giant"]["keys"])

# ---- the other rides
R = {
    "SEAT_UP": 0.0,          # a slide rider's seat is this far above the chute's surface (blocks)
    "BOUNCE": 0.55,         # Jelly Trampoline: how hard it throws a player up (about 2.5 blocks; less than 3 = no bump)
    "BOUNCE_EVERY": 6,       # ...ticks between two bounces at most
    "HOPS": 4,               # a kid's turn: this many hops...
    "HOP_HIGH": 1.4,         # ...this high (blocks)...
    "HOP_TIME": 0.7,         # ...this long each (seconds)
    "SPIN": 50.0,            # Seahorse Carousel: degrees a second at full speed
    "SPIN_UP": 20.0,         # ...speeding up and slowing down (degrees a second, each second)
    "BOB": 0.22,             # ...how far the seahorses bob up and down (blocks)
    "ROUNDS": 2,             # a kid's turn: this many times round
    "NOTE_EVERY": 8,         # ticks between the music box's notes
    "ROCK": 14.0,            # Rocking Whale: how far it tips (degrees)...
    "ROCK_TIME": 1.6,        # ...seconds to rock forward and back
    "KID_ROCK": 6.0,         # a kid's turn on a whale (seconds)
    "KID_RIDES": [1, 2],     # a kid visitor has a go on this many of the rides there are (at random)
    "STEP_TIME": {"slide": 35, "trampoline": 35, "whale": 35, "carousel": 50, "giant": 50},
                             # ...and gives up on one after this many seconds at most (walking there included)
    "TRIES": 4,              # someone else on it: wait a moment this many times, then do something else
    "CLIMB": 1.6,            # seconds a kid takes to climb the smooth slide's ladder
    "LAND": 1.5,             # seconds a kid cheers at the bottom of a slide before getting up
    "WALK": 2.5,             # how fast kids walk round the Giant Slide's deck (blocks a second)
    "AGAIN": 30,             # ticks after a slide before stepping onto it sits you down again
    "SAFE_FALL": 2.0,        # a rider who gets off this high up floats down gently (Slow Falling)
    "NEAR": 40,              # the rides keep going while a player is this close to the aquarium
}
# the music box's tune (Twinkle Twinkle Little Star): note block steps (0 = F#, 6 = C ... 24 = F# two octaves up),
# None = a rest
MUSIC = [6, 6, 13, 13, 15, 15, 13, None, 11, 11, 10, 10, 8, 8, 6, None,
         13, 13, 11, 11, 10, 10, 8, None, 13, 13, 11, 11, 10, 10, 8, None]
SOUNDS = {"wheee": ["mob.bat.takeoff", 1.3, 0.8], "land": ["random.pop", 1.3, 0.8], "boing": ["mob.slime.big", 1.2, 0.8],
          "music": ["note.bell", 1.0, 0.5], "coin": ["random.orb", 1.4, 0.6], "splash": ["random.splash", 1.4, 0.4]}

SAYS = {
    "on_slide": "§eWheee!§r §7(sneak to get off)",
    "on_giant": "§eWHEEEEEE!§r §7(sneak to get off)",
    "landed": ["§aAgain! Again!", "§aThat was fun!", "§aBest slide ever!"],
    "on_carousel": "§dRound and round you go!§r §7(sneak to get off)",
    "on_whale": "§bRock-a-bye whale!§r §7(sneak to get off)",
    "boing": ["§dBOING!", "§dBoing!", "§dWheee!", "§dHigher!"],
    "kid_slide": ["Wheee!", "Weeeee!", "Yaaay!"],
    "kid_giant": ["WHEEEEEE!", "SO FAST!", "Look at me!"],
    "kid_bounce": ["Boing!", "Boing boing!", "I can fly!"],
    "kid_carousel": ["Round and round!", "I'm riding a seahorse!", "Wheee!"],
    "kid_whale": ["Rock-a-bye!", "My whale is blue!", "Whoa!"],
    "kid_climb": ["Up I go!", "Me first!", "Climb, climb, climb..."],
    "kid_land": ["Again! Again!", "That was the best!", "Did you see me?", "Yay!"],
    "kid_wait": ["My turn next!", "Waiting for a go...", "Is it my turn yet?"],
    "kid_busy": ["Too busy - next time!", "Oh well, maybe later."],
    "need_floor": "needs the Play Floor first (Aquarium Desk -> Aquarium Upgrades).",
}
HINTS = {
    "buy": "Kids would love a {name}! (Aquarium Desk -> Rides)",
    "broken": "The {name} is broken - mend the aquarium at the Aquarium Desk.",
}


# ---------------------------------------------------------------- a ride down a slide, tick by tick
def track(key, lane=None):
    """Where a rider is on every tick (plan [x, y, z] on the chute's surface), and their speed (blocks/s)."""
    slide = P.SLIDES[key]
    line = slide["lines"][lane if lane is not None else next(iter(slide["lines"]))]
    ph = PHYS[key]
    keys = slide["keys"]
    s, end = slide["ride_from"], slide["ride_to"]
    v = ph["V0"]
    dt = 0.05 / 10
    pts, speeds = [], []

    def place(s):
        (x, z), _ = P.point_at(line, s)
        return [round(x, 3), round(P.height_at(keys, s), 3), round(z, 3)]
    pts.append(place(s))
    speeds.append(v)
    for _ in range(2000):
        for _ in range(10):
            dh = (P.height_at(keys, s + 0.01) - P.height_at(keys, s - 0.01)) / 0.02
            cos, sin = 1 / math.sqrt(1 + dh * dh), -dh / math.sqrt(1 + dh * dh)
            a = ph["G"] * sin - ph["F"] - (ph["TURN_F"] if key == "giant" and TURN[0] <= s <= TURN[1] else 0.0)
            v = min(ph["VMAX"], max(ph["VEND"], v + a * dt))
            v = min(v, math.sqrt(2 * ph["BRAKE"] * max(0.0, end - s)) + ph["VEND"])
            s = min(end, s + v * cos * dt)
        pts.append(place(s))
        speeds.append(round(v, 3))
        if s >= end - 1e-6:
            break
    return pts, speeds


def tracks():
    out = {}
    for z in P.LITTLE_LANES:
        out[f"little:{z}"] = track("little", z)[0]
    out["giant"] = track("giant")[0]
    return out


# ---------------------------------------------------------------- the blocks
def piece_boxes(key, piece):
    """A slide piece's boxes in block-model pixels. The piece faces the plan's -x (rides_plan.slide_part); the game
    mirrors a model's x, so the model's x is the plan's z and the model's z the plan's x (front = toward -x)."""
    length = P.line_length(next(iter(P.SLIDES[key]["lines"].values())))
    out = []
    for u0, u1, w0, w1, b, t, kind, s in piece["boxes"]:
        out.append({"origin": (w0 - 8, b, u0 - 8), "size": (w1 - w0, t - b, u1 - u0),
                    "paint": M.piece_paint(key, kind, s, length)})
    return out


def build_blocks(pack):
    for key in P.SLIDES:
        _, info = P.pieces(key)
        for name, piece in info.items():
            top = piece["floor_top"]
            collision = {"origin": [-8, 0, -8], "size": [16, top, 16]} if top > 0 else False
            blocks.add(pack, f"ocean:{name}", "Slide", piece_boxes(key, piece), collision=collision, turn=True,
                       category="none", sound="stone")
    blocks.add(pack, P.PAD, "Jelly Trampoline", M.pad_boxes(), sound="slime", category="none",
               collision={"origin": [-8, 0, -8], "size": [16, M.PAD_HIGH, 16]})
    blocks.add(pack, P.POLE, "Carousel Pole", M.pole_boxes(), category="none", sound="metal")


# ---------------------------------------------------------------- the mobs
def _behavior(identifier, seat, box, props=None, family="ocean_ride_mob", interact=True):
    desc = {"identifier": identifier, "is_spawnable": False, "is_summonable": True}
    if props:
        desc["properties"] = props
    rideable = {"seat_count": 1, "family_types": RIDERS, "pull_in_entities": False, "crouching_skip_interact": True,
                "seats": [{"position": seat, "min_rider_count": 0, "max_rider_count": 1}]}
    if interact:
        rideable["interact_text"] = "action.ocean.ride"
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {"description": desc, "components": {
        "minecraft:type_family": {"family": ["ocean_ride", family, "inanimate"]},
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
        "minecraft:rideable": rideable,
        "minecraft:conditional_bandwidth_optimization": {},
        **({"minecraft:persistent": {}} if identifier != SEAT_ID else {}),
    }}}


def build_mobs(pack):
    folder = pack.rp / "textures/ocean/entity"
    folder.mkdir(parents=True, exist_ok=True)
    anims = {}
    # the carousel's seahorses: one model, four skins (ocean:colour)
    geo = None
    for i, colours in enumerate(M.SEAHORSE_COLOURS):
        model = M.seahorse(colours)
        g, image = M.geometry("geometry.ocean.seahorse_ride", model, bounds=(3, 6, 1.5))
        geo = geo or g
        image.save(folder / f"seahorse_ride_{i}.png")
    pack.json(pack.rp / "models/entity/seahorse_ride.geo.json", geo)
    for name, a in M.anim_json(M.seahorse(M.SEAHORSE_COLOURS[0])).items():
        anims[f"animation.ocean.seahorse_ride.{name}"] = a
    n = len(M.SEAHORSE_COLOURS)
    pack.json(pack.bp / "entities/seahorse_ride.json", _behavior(SEAHORSE_ID, M.SEAHORSE_SEAT, (0.8, 1.5), props={
        "ocean:colour": {"type": "int", "range": [0, n - 1], "default": 0, "client_sync": True}}))
    pack.json(pack.rp / "entity/seahorse_ride.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {
        "description": {
            "identifier": SEAHORSE_ID, "materials": {"default": "entity_alphatest"},
            "textures": {f"c{i}": f"textures/ocean/entity/seahorse_ride_{i}" for i in range(n)},
            "geometry": {"default": "geometry.ocean.seahorse_ride"},
            "render_controllers": ["controller.render.ocean.seahorse_ride"],
            "animations": {"alive": "animation.ocean.seahorse_ride.alive"},
            "scripts": {"animate": ["alive"]}}}})
    # the Rocking Whale
    model = M.whale()
    g, image = M.geometry("geometry.ocean.rocking_whale", model, bounds=(3, 3, 0.8))
    image.save(folder / "rocking_whale.png")
    pack.json(pack.rp / "models/entity/rocking_whale.geo.json", g)
    for name, a in M.anim_json(model).items():
        anims[f"animation.ocean.rocking_whale.{name}"] = a
    pack.json(pack.bp / "entities/rocking_whale.json", _behavior(WHALE_ID, M.WHALE_SEAT, (1.0, 1.2)))
    pack.json(pack.rp / "entity/rocking_whale.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {
        "description": {
            "identifier": WHALE_ID, "materials": {"default": "entity_alphatest"},
            "textures": {"default": "textures/ocean/entity/rocking_whale"},
            "geometry": {"default": "geometry.ocean.rocking_whale"},
            "render_controllers": ["controller.render.ocean.ride"],
            "animations": {"rock": "animation.ocean.rocking_whale.rock", "alive": "animation.ocean.rocking_whale.alive"},
            "scripts": {"animate": ["rock", "alive"]}}}})
    # the slide rider's seat: nothing to see
    g, image = M.geometry("geometry.ocean.ride_seat", M.seat(), bounds=(1, 1, 0.5))
    pack.json(pack.rp / "models/entity/ride_seat.geo.json", g)
    pack.json(pack.bp / "entities/ride_seat.json", _behavior(SEAT_ID, M.SEAT_SEAT, (0.3, 0.3), interact=False))
    pack.json(pack.rp / "entity/ride_seat.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {
        "description": {
            "identifier": SEAT_ID, "materials": {"default": "entity_alphatest"},
            "textures": {"default": "textures/ocean/entity/rocking_whale"},
            "geometry": {"default": "geometry.ocean.ride_seat"},
            "render_controllers": ["controller.render.ocean.ride"]}}})
    pack.json(pack.rp / "render_controllers/rides.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.ocean.ride": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                         "textures": ["Texture.default"]},
        "controller.render.ocean.seahorse_ride": {
            "arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(n)]}},
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": [f"Array.skins[math.clamp(q.property('ocean:colour'), 0, {n - 1})]"]}}})
    pack.json(pack.rp / "animations/rides.animation.json", {"format_version": "1.8.0", "animations": anims})
    pack.lang(f"entity.{SEAHORSE_ID}.name", "Carousel Seahorse")
    pack.lang(f"entity.{WHALE_ID}.name", "Rocking Whale")
    pack.lang(f"entity.{SEAT_ID}.name", "Slide")
    pack.lang("action.ocean.ride", "Ride")


# ---------------------------------------------------------------- the table for the script
def check():
    keys = [r["key"] for r in RIDES]
    assert len(set(keys)) == len(keys) and keys[0] == "slide"
    for r in RIDES:
        assert r["part"] in P.RIDE_PARTS, r["key"]
        assert r["floor"] in ("ground", "floor2") and r["key"] in P.SPOTS
        assert r["price"] >= 0 and r["points"] >= 0 and r["tip"] >= 0
    for key in P.SLIDES:
        pts, speeds = track(key, next(iter(P.SLIDES[key]["lines"])))
        steps = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
        assert max(steps) < 0.45, (key, max(steps))                 # (no jumps)
        assert speeds.index(max(speeds)) > 2 and speeds[-1] <= PHYS[key]["VEND"] + 0.6, (key, speeds[-4:])
    # a bounce must stay under the Play Floor's ceiling and below a bump (3 blocks)
    assert R["BOUNCE"] <= 0.62
    assert all(m is None or 0 <= m <= 24 for m in MUSIC)


def table_js():
    check()
    pieces = {}
    for key in P.SLIDES:
        where, _ = P.pieces(key)
        pieces[key] = [[x, y, z, name] for (x, y, z), name in sorted(where.items())]
    ids = {"seat": SEAT_ID, "seahorse": SEAHORSE_ID, "whale": WHALE_ID, "pad": P.PAD, "pole": P.POLE,
           "piece": "ocean:slide_"}
    kid = {"seahorse": M.SEAHORSE_KID, "whale": M.WHALE_KID}
    return ("// MADE BY tools/make_ocean.py from tools/ocean/rides_gen.py (and rides_plan.py) - change it there, not here.\n"
            f"export const RIDES = {json.dumps(RIDES, indent=1)};\n"
            f"export const NEEDS = {json.dumps(NEEDS)};\n"
            f"export const R = {json.dumps(R)};\n"
            f"export const MUSIC = {json.dumps(MUSIC)};\n"
            f"export const SOUNDS = {json.dumps(SOUNDS)};\n"
            f"export const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const HINTS = {json.dumps(HINTS)};\n"
            f"export const SPOTS = {json.dumps(P.SPOTS)};\n"
            f"export const PIECES = {json.dumps(pieces)};\n"
            f"export const TRACKS = {json.dumps(tracks())};\n"
            f"export const IDS = {json.dumps(ids)};\n"
            f"export const KID_UP = {json.dumps(kid)};\n"
            f"export const SEAHORSES = {len(M.SEAHORSE_COLOURS)};\n")


def build(pack):
    build_blocks(pack)
    build_mobs(pack)
    pack.text(pack.bp / "scripts/rides_table.js", table_js())
