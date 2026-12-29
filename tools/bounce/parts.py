"""The Trampoline Park's own blocks (mats, inflatable walls, foam, hoops, bells...), items (dodgeball, Bouncy Socks), mobs
(ball, kangaroo, the unseen seat) and particles. Their names begin with "park:" here; make_bounce.py turns that into "bounce:".
"""
import math

from PIL import Image

from park import blocks
from park import slides_models as SM
from park import thrill_models as TM
from park.common import grid, hexc, outline, shade
from park.things import coasters as CO
from park.things import slides as SL

BALL, ROO, SEAT = "park:ball", "park:kangaroo", "park:seat"
DODGEBALL, SOCKS = "park:dodgeball", "park:bouncy_socks"
POOF, SPARK, FLAME = "park:poof", "park:sparkle", "park:blast"
EMBER, POPS, BEAM, SLIME = "park:ember", "park:popcorn_pop", "park:beam", "park:slime"
HOOP, BELL, RACK, SOCK_STAND = "park:hoop", "park:big_bell", "park:ball_rack", "park:sock_stand"

COLOURS = {"red": "e8463c", "orange": "ff8a2a", "yellow": "ffd23f", "lime": "7be04a", "blue": "3f9be8", "purple": "9a6ae0", "pink": "ff6fb5",
           "white": "f6f6f0", "teal": "23c2b4", "grey": "9aa0aa"}
MATS = {"black": "2a2c34", "blue": "2f6fd0", "pink": "e0559a", "lime": "55b83a", "purple": "7a4ac8", "orange": "f07a1a", "grey": "b9bdc8",
        "white": "f0f0ea", "red": "e04a5a", "yellow": "f2c230", "teal": "1fb0a2"}
GLOW = {"pink": "ff4fb8", "lime": "8cff3a", "blue": "3ad8ff", "yellow": "ffe83a", "orange": "ff7a14"}
mat = lambda c: f"park:mat_{c}"                 # a whole block: a trampoline let into the floor (you bounce on its top)
low = lambda c: f"park:low_mat_{c}"             # half a block high
puff = lambda c: f"park:puff_{c}"               # inflatable walls and pads
half = lambda c: f"park:low_puff_{c}"
glow = lambda c: f"park:glow_{c}"
foam = lambda i: f"park:foam_{i % 4}"
lava = lambda i: f"park:lava_foam_{i % 2}"      # orange foam that glows a little
HOLDS = {"red": "e8463c", "yellow": "ffd23f", "lime": "7be04a", "blue": "3f9be8", "pink": "ff6fb5"}
hold = lambda c: f"park:hold_{c}"               # a grip on the climbing wall (its back, +z, sits on the wall)
POPCORN = "park:giant_popcorn"
CLOUD, FUZZ = "park:cloud", "park:fuzz"         # a cloud to bounce on; the Sticky Wall's fuzzy side


# ---------------------------------------------------------------- painting
def _mat(c):
    k = hexc(c)

    def paint(face, x, y, w, h):
        if face == "top":
            weave = 9 if (x + y) % 2 else -7
            return shade(k, weave + (10 if x % 8 == 0 or y % 8 == 0 else 0))
        return shade(k, -26 if y % 3 == 0 else -14)
    return paint


def _puff(c):
    """Blown-up plastic: light in the middle, darker at the seams, a shine."""
    k = hexc(c)

    def paint(face, x, y, w, h):
        edge = min(x, w - 1 - x, y, h - 1 - y)
        a = -26 if edge == 0 else -8 if edge == 1 else 4 if edge < 4 else 12
        if face != "bottom" and (x, y) in ((3, 3), (4, 3), (3, 4)):
            a = 60
        return shade(k, a - (10 if face in ("side_a", "side_b") else 0))
    return paint


def _fuzz(face, x, y, w, h):
    n = (x * 7 + y * 13 + x * y) % 5
    return shade(hexc("6a3fb8"), n * 9 - 18)


def _cloud(face, x, y, w, h):
    n = (x * 5 + y * 11 + (x * y) % 7) % 6
    return shade(hexc("f4f8ff"), -3 * n - (10 if face != "top" else 0))


def _popcorn(face, x, y, w, h):
    """Popped corn: white puffs with buttery yellow between them."""
    a, b = (x + 2 * (y // 5)) % 5 - 2, y % 5 - 2
    r = a * a + b * b
    return shade(hexc("fffbe8"), 0 if r < 3 else -10) if r < 5 else shade(hexc("ffd86a"), -14 if (x + y) % 3 == 0 else 0)


def _glow(c):
    k = hexc(c)
    return lambda face, x, y, w, h: shade(k, -70) if min(x, w - 1 - x, y, h - 1 - y) == 0 else shade(k, 20 if (x + y) % 4 == 0 else 0)


def _flat(c, d=0):
    k = hexc(c)
    return lambda face, x, y, w, h: shade(k, {"top": 10, "bottom": -30, "side_a": -14, "side_b": -14}.get(face, 0) + d)


def foam_boxes(i):
    """A heap of loose foam cubes in two colours; every kind lies a little differently."""
    cols = [("ff8a2a", "3f9be8"), ("7be04a", "ff6fb5"), ("ffd23f", "9a6ae0"), ("23c2b4", "e8463c")][i]
    spots = [[(-8, 0, -8), (0, 1, -7), (-7, 0, 1), (1, 0, 0), (-4, 8, -5), (0, 7, 1), (-8, 8, 2)],
             [(-7, 0, -7), (1, 0, -8), (-8, 1, 0), (0, 0, 1), (-1, 8, -6), (-6, 8, 0), (1, 7, 0)],
             [(-8, 0, -6), (0, 0, -8), (-6, 0, 1), (1, 1, 0), (-7, 8, -7), (0, 8, -1), (-5, 7, 1)],
             [(-7, 1, -8), (1, 0, -7), (-8, 0, 0), (0, 0, 1), (-3, 8, -8), (-7, 8, 0), (1, 8, 0)]][i]
    return [{"origin": s, "size": (7, 7, 7), "paint": _flat(cols[n % 2], (n * 7) % 13 - 6)} for n, s in enumerate(spots)]


def lava_boxes(i):
    """The Lava Foam Pit's cubes: the same heaps in orange, with a hot yellow or a red one here and there."""
    cols = [["ff8a1a", "ff6a10", "ffb02a", "ff7a14", "ff8a1a", "e8461c", "ff9a22"], ["ff7a14", "ffc83a", "ff8a1a", "e8461c", "ff9a22", "ff6a10", "ff8a1a"]][i]
    return [{**b, "paint": _flat(cols[n], (n * 7) % 13 - 6)} for n, b in enumerate(foam_boxes(i))]


def hold_boxes(colour, i):
    """A climbing grip: a fat knob with a lip to hold on to. Every colour has its own shape."""
    k, dark = _flat(colour), _flat(colour, -34)
    o, s = [((-5, 4, 5), (10, 7, 3)), ((-4, 3, 5), (8, 9, 3)), ((-6, 5, 5), (12, 5, 3)), ((-3, 4, 5), (7, 8, 3)), ((-5, 5, 5), (9, 6, 3))][i]
    o2, s2 = [((-4, 8, 2), (8, 3, 3)), ((-3, 9, 2), (6, 3, 3)), ((-5, 7, 2), (10, 3, 3)), ((-3, 9, 1), (7, 3, 4)), ((-4, 8, 2), (7, 3, 3))][i]
    return [{"origin": o, "size": s, "paint": dark}, {"origin": o2, "size": s2, "paint": k}]


def hoop_boxes():
    o, n = _flat("ff6a1a"), _flat("f4f4f4")
    ring = [{"origin": (-7, 9, -7), "size": (14, 2, 2), "paint": o}, {"origin": (-7, 9, 5), "size": (14, 2, 2), "paint": o},
            {"origin": (-7, 9, -5), "size": (2, 2, 10), "paint": o}, {"origin": (5, 9, -5), "size": (2, 2, 10), "paint": o},
            {"origin": (-2, 9, 7), "size": (4, 2, 1), "paint": o}]
    net = [{"origin": (x, 1, z), "size": (1, 8, 1), "paint": n} for x, z in ((-6, -6), (-2, -6), (2, -6), (5, -6), (-6, 5), (-2, 5), (2, 5), (5, 5), (-6, -2), (-6, 2), (5, -2), (5, 2))]
    return ring + net


def bell_boxes():
    g = _flat("ffcf2e")
    return [{"origin": (-1, 12, -1), "size": (2, 4, 2), "paint": _flat("8a5a34")}, {"origin": (-3, 9, -3), "size": (6, 3, 6), "paint": g},
            {"origin": (-5, 4, -5), "size": (10, 5, 10), "paint": g}, {"origin": (-6, 2, -6), "size": (12, 2, 12), "paint": _flat("f0b81e")},
            {"origin": (-1, 0, -1), "size": (2, 2, 2), "paint": _flat("6a6a72")}]


def rack_boxes():
    wood = blocks.wood(hexc("c9a46a"))
    out = [{"origin": (-8, 0, -4), "size": (2, 14, 8), "paint": wood}, {"origin": (6, 0, -4), "size": (2, 14, 8), "paint": wood},
           {"origin": (-6, 1, -4), "size": (12, 1, 8), "paint": wood}, {"origin": (-6, 8, -4), "size": (12, 1, 8), "paint": wood}]
    for i, (x, y) in enumerate(((-6, 2), (-1, 2), (-4, 9), (1, 9))):
        out.append({"origin": (x + .5, y, -2.5), "size": (4, 4, 4), "paint": _flat(["e8463c", "3f9be8", "ffd23f", "7be04a"][i])})
    return out


def sock_boxes():
    """The Sock Shop's counter with a row of socks on a line."""
    wood, light = blocks.wood(hexc("8a5a9a")), blocks.wood(hexc("f0d8f4"))
    out = [{"origin": (-8, 0, -6), "size": (16, 10, 12), "paint": wood}, {"origin": (-8, 10, -7), "size": (16, 1, 14), "paint": light}]
    for i, c in enumerate(("ff6fb5", "7be04a", "ffd23f")):
        x = -7 + i * 5
        out += [{"origin": (x, 12, -2), "size": (2, 4, 2), "paint": _flat(c)}, {"origin": (x, 11, -4), "size": (2, 2, 4), "paint": _flat(c, -12)}]
    return out


# ---------------------------------------------------------------- blocks
def build_blocks(pack):
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.0}}
    add = lambda *a, **k: blocks.add(pack, *a, **{"category": "none", "components": tap, **k})
    whole, low_box = {"origin": (-8, 0, -8), "size": (16, 16, 16)}, {"origin": (-8, 0, -8), "size": (16, 8, 16)}
    for c, h in MATS.items():
        add(mat(c), "Trampoline Mat", [{**whole, "paint": _mat(h)}], sound="slime", material="opaque")
        add(low(c), "Trampoline Mat", [{**low_box, "paint": _mat(h)}], sound="slime")
    for c, h in COLOURS.items():
        add(puff(c), "Bouncy Wall", [{**whole, "paint": _puff(h)}], sound="cloth", material="opaque")
        add(half(c), "Soft Edge", [{**low_box, "paint": _puff(h)}], sound="cloth")
    for c, h in GLOW.items():
        add(glow(c), "Glowing Mat", [{**whole, "paint": _glow(h)}], sound="slime", light=9, material="opaque")
    for i in range(4):
        add(foam(i), "Foam Cubes", foam_boxes(i), collision=False, sound="cloth")
    for i in range(2):
        add(lava(i), "Lava Foam", lava_boxes(i), collision=False, sound="cloth", light=9)
    for i, (c, h) in enumerate(HOLDS.items()):
        add(hold(c), "Climbing Grip", hold_boxes(h, i), collision=False, turn=True, sound="stone")
    add(POPCORN, "Giant Popcorn", [{**whole, "paint": _popcorn}], sound="cloth", material="opaque")
    add(CLOUD, "Bouncy Cloud", [{**whole, "paint": _cloud}], sound="snow", light=3, material="opaque")
    add(FUZZ, "Sticky Wall", [{**whole, "paint": _fuzz}], sound="cloth", material="opaque")
    add(HOOP, "Hoop", hoop_boxes(), collision=False, turn=True, sound="metal")
    add(BELL, "Big Bell", bell_boxes(), collision=False, sound="metal", light=5)
    add(RACK, "Ball Rack", rack_boxes(), turn=True)
    add(SOCK_STAND, "Sock Stand", sock_boxes(), turn=True)


# ---------------------------------------------------------------- items
def ball_icon():
    return outline(grid([
        "................", "................", ".....rrrrrr.....", "...rrrrrrrrrr...", "..rrwwrrrrrrrr..", "..rwwrrrrrrrrr..", ".rrwrrrrrrrrrrr.",
        ".rrrrrrrrrrrrrr.", ".dddddddddddddd.", ".rrrrrrrrrrrrrr.", ".rrrrrrrrrrrrdr.", "..rrrrrrrrrrdr..", "..rrrrrrrrrddr..", "...rrrrrdddr....",
        ".....rrrrrr.....", "................"], {"r": "e8463c", "w": "ffb0a8", "d": "b02a22"}))


def sock_icon(a="ff6fb5", b="ffd23f"):
    return outline(grid([
        "................", "...bbbbb........", "...aaaaa.bbbbb..", "...bbbbb.aaaaa..", "...aaaaa.bbbbb..", "...aawaa.aaaaa..", "...aaaaa.aawaa..",
        "...awaaa.aaaaa..", "...aaaaa.awaaa..", "...aawaaaaaaaa..", "..baaaaaaaaawaaa", ".bbaaaaaabaaaaaa", ".bbbaaaabbbaaaab", "..bbbbbbbbbbbbb.",
        "................", "................"], {"a": a, "b": b, "w": "ffffff"}))


def build_items(pack):
    pack.item(DODGEBALL, "Dodgeball", icon=ball_icon(), stack=16)
    pack.item(SOCKS, "Bouncy Socks", icon=sock_icon(), stack=1, components={"minecraft:wearable": {"slot": "slot.armor.feet", "protection": 0}})
    # (what they look like on your feet: the game's own boots, painted as socks)
    img = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    px, pink, yellow, white = img.load(), hexc("ff6fb5"), hexc("ffd23f"), hexc("ffffff")
    for x in range(16):
        for y in range(26, 32):
            px[x, y] = yellow if y in (26, 31) else white if (x * 3 + y * 5) % 7 == 0 else pink
    for x in range(8, 12):
        for y in range(16, 20):
            px[x, y] = white if (x + y) % 2 else yellow                 # the grippy dots under the foot
    (pack.rp / "textures/park/models").mkdir(parents=True, exist_ok=True)
    img.save(pack.rp / "textures/park/models/bouncy_socks.png")
    # (two of them, as the End add-on's boots: one for mobs and armor stands, one for players)
    for name, ident, geo, more in (("bouncy_socks", SOCKS, "geometry.humanoid.armor.boots", {}),
                                   ("bouncy_socks.player", SOCKS + ".player", "geometry.player.armor.boots", {"animate": ["offset"]})):
        d = {"identifier": ident, "materials": {"default": "armor", "enchanted": "armor_enchanted"},
             "textures": {"default": "textures/park/models/bouncy_socks", "enchanted": "textures/misc/enchanted_actor_glint"},
             "geometry": {"default": geo}, "scripts": {"parent_setup": "variable.boot_layer_visible = 0.0;", **more}, "render_controllers": ["controller.render.armor"]}
        if more:
            d |= {"item": {SOCKS: "query.owner_identifier == 'minecraft:player'"}, "animations": {"offset": "animation.armor.boots.offset"}}
        pack.json(pack.rp / f"attachables/{name}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": d}})


# ---------------------------------------------------------------- mobs
def ball_bones():
    red, dark = hexc("ffffff"), hexc("dcdcdc")
    B = lambda *a: a
    r = .24
    return [TM.bone("ball", pivot=(0, r, 0), boxes=[
        B(-r, .08, -.16, r, .4, .16, red), B(-.16, 0, -.16, .16, .48, .16, red), B(-.16, .08, -r, .16, .4, r, red),
        B(-r - .01, .22, -.17, r + .01, .26, .17, dark), B(-.17, .22, -r - .01, .17, .26, r + .01, dark)])]


def roo_bones():
    """A kangaroo, looking toward +z; in blocks from the middle of its feet. With a joey in the pouch."""
    fur, light, dark, pink, eye = (hexc(c) for c in ("c98a4e", "f0d0a0", "8a5a30", "f0a0a8", "1a1a20"))
    B = lambda *a: a
    body = [B(-.32, .55, -.45, .32, 1.15, .28, fur), B(-.27, .8, .1, .27, 1.55, .5, fur), B(-.22, .6, .27, .22, 1.35, .52, light),
            B(-.2, .72, .5, .2, 1.0, .6, dark)]                                                               # the pouch
    joey = [B(-.12, .98, .46, .12, 1.2, .64, fur), B(-.12, 1.2, .5, -.05, 1.34, .55, dark), B(.05, 1.2, .5, .12, 1.34, .55, dark),
            B(-.08, 1.09, .64, -.03, 1.14, .65, eye), B(.03, 1.09, .64, .08, 1.14, .65, eye)]
    head = [B(-.17, 1.5, .32, .17, 1.85, .68, fur), B(-.11, 1.5, .68, .11, 1.7, .92, light), B(-.05, 1.62, .92, .05, 1.7, .95, eye),
            B(-.18, 1.68, .54, -.17, 1.77, .62, eye), B(.17, 1.68, .54, .18, 1.77, .62, eye)]
    ears = [B(-.17, 1.85, .4, -.05, 2.2, .48, fur), B(.05, 1.85, .4, .17, 2.2, .48, fur), B(-.14, 1.9, .48, -.08, 2.14, .49, pink), B(.08, 1.9, .48, .14, 2.14, .49, pink)]
    arms = [B(-.34, .95, .4, -.24, 1.3, .52, fur), B(-.34, .9, .5, -.24, 1.02, .74, dark), B(.24, .95, .4, .34, 1.3, .52, fur), B(.24, .9, .5, .34, 1.02, .74, dark)]
    legs = lambda s: [B(*sorted((s * .3, s * .48))[:1], .32, -.4, sorted((s * .3, s * .48))[1], .9, .06, fur),
                      B(sorted((s * .3, s * .46))[0], .12, -.34, sorted((s * .3, s * .46))[1], .36, -.12, fur),
                      B(sorted((s * .27, s * .47))[0], 0, -.34, sorted((s * .27, s * .47))[1], .12, .42, dark)]
    tail = [B(-.11, .5, -.75, .11, .8, -.4, fur), B(-.09, .28, -1.1, .09, .55, -.7, fur), B(-.07, .1, -1.55, .07, .32, -1.05, fur)]
    saddle = [B(-.35, 1.13, -.4, .35, 1.2, .1, hexc("e8463c")), B(-.35, .85, -.4, -.32, 1.14, .1, hexc("ffd23f")), B(.32, .85, -.4, .35, 1.14, .1, hexc("ffd23f"))]
    return [TM.bone("body", pivot=(0, .8, 0), boxes=body + saddle), TM.bone("joey", "body", (0, 1, .5), boxes=joey), TM.bone("head", "body", (0, 1.5, .4), boxes=head),
            TM.bone("ears", "head", (0, 1.85, .44), boxes=ears), TM.bone("arms", "body", (0, 1.25, .45), boxes=arms),
            TM.bone("leg_r", None, (-.38, .7, -.15), boxes=legs(-1)), TM.bone("leg_l", None, (.38, .7, -.15), boxes=legs(1)), TM.bone("tail", "body", (0, .7, -.45), boxes=tail)]


ROO_SEAT = [0.0, 0.75, -0.15]


def build_mobs(pack):
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    plain = "controller.render.park.bounce_plain"
    tint = "controller.render.park.bounce_ball"
    base = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}
    # the ball: one white model, painted by its colour number
    balls = ["e8463c", "ff8a2a", "3f9be8", "ffd23f", "7be04a"]
    pal = SM.Palette()
    geo, _ = TM.model("geometry.park.ball", ball_bones(), pal, reach=(1, 0, 1))
    for i, c in enumerate(balls):
        k = hexc(c)
        pal.image(lambda key, k=k: tuple(int(a * b / 255) for a, b in zip(key[:3], k[:3])) + (255,)).save(folder / f"ball_{i}.png")
    pack.json(pack.rp / "models/entity/ball.geo.json", geo)
    pack.json(pack.bp / "entities/ball.json", SL._mob(BALL, (.4, .4), persistent=False, props={
        "park:colour": {"type": "int", "range": [0, len(balls) - 1], "default": 0, "client_sync": True}}))
    pack.json(pack.rp / "entity/ball.entity.json", CO._client(BALL, {f"c{i}": f"textures/park/entity/ball_{i}" for i in range(len(balls))}, "geometry.park.ball", tint,
                                                             anims={"roll": "animation.park.ball.roll"}, scripts={"animate": ["roll"]}))
    # the kangaroo
    pal = SM.Palette()
    geo, _ = TM.model("geometry.park.kangaroo", roo_bones(), pal, reach=(2, 0, 2.6))
    pal.image().save(folder / "kangaroo.png")
    pack.json(pack.rp / "models/entity/kangaroo.geo.json", geo)
    pack.json(pack.bp / "entities/kangaroo.json", SL._mob(ROO, (.9, 1.6), seats=[ROO_SEAT], interact="action.park.roo", props={
        "park:hop": {"type": "bool", "default": False, "client_sync": True}}))
    pack.json(pack.rp / "entity/kangaroo.entity.json", CO._client(ROO, {"default": "textures/park/entity/kangaroo"}, "geometry.park.kangaroo", plain,
                                                                  anims={"idle": "animation.park.kangaroo.idle", "hop": "animation.park.kangaroo.hop"},
                                                                  scripts={"animate": ["idle", {"hop": "q.property('park:hop')"}]}))
    # the seat you sit on at the Sticky Wall: nothing to see
    pack.json(pack.rp / "models/entity/seat.geo.json", SM.empty_model("geometry.park.seat"))
    pack.json(pack.bp / "entities/seat.json", SL._mob(SEAT, (.1, .1), seats=[[0, 0, 0]], persistent=False))
    pack.json(pack.rp / "entity/seat.entity.json", CO._client(SEAT, {"default": "textures/park/entity/kangaroo"}, "geometry.park.seat", plain))
    pack.json(pack.rp / "render_controllers/bounce.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        plain: base, tint: {**base, "arrays": {"textures": {"Array.skins": [f"Texture.c{i}" for i in range(len(balls))]}}, "textures": ["Array.skins[q.property('park:colour')]"]}}})
    sin = lambda a, sp, ph=0: f"math.sin(q.life_time * {sp} + {ph}) * {a}"
    # the player's flips: the same turn as the guests' (core.py), on the player's own skeleton ("root" is its bone at the feet)
    from .core import FLIP
    steps = 15

    def spin(axis, sign):
        rot, pos, mid = {}, {}, 14.0
        for i in range(steps + 1):
            t, a = round(FLIP * i / steps, 3), sign * 2 * math.pi * i / steps
            deg = round(math.degrees(a), 2)
            rot[str(t)] = [deg, 0, 0] if axis == "x" else [0, deg, 0]
            pos[str(t)] = [0, round(mid - mid * math.cos(a), 3), round(-mid * math.sin(a), 3)] if axis == "x" else [0, 0, 0]
        tuck = {"leftLeg": {"rotation": [-55, 0, 0]}, "rightLeg": {"rotation": [-55, 0, 0]}, "leftArm": {"rotation": [-60, 0, 0]}, "rightArm": {"rotation": [-60, 0, 0]}}
        if axis == "y":
            tuck = {"leftArm": {"rotation": [0, 0, -100]}, "rightArm": {"rotation": [0, 0, 100]}}
        return {"animation_length": FLIP, "bones": {"root": {"rotation": rot, "position": pos}, **tuck}}
    pack.json(pack.rp / "animations/bounce.animation.json", {"format_version": "1.8.0", "animations": {
        "animation.park.ball.roll": {"loop": True, "bones": {"ball": {"rotation": ["q.life_time * 540", 0, 0]}}},
        "animation.park.kangaroo.idle": {"loop": True, "bones": {"ears": {"rotation": [sin(6, 160), 0, sin(4, 230)]}, "tail": {"rotation": [sin(5, 90), sin(9, 120), 0]},
                                                                 "joey": {"position": [0, sin(.5, 140), 0]}, "head": {"rotation": [sin(3, 70), sin(10, 45), 0]}}},
        "animation.park.kangaroo.hop": {"loop": True, "bones": {"leg_r": {"rotation": [sin(26, 600), 0, 0]}, "leg_l": {"rotation": [sin(26, 600), 0, 0]},
                                                                "arms": {"rotation": [sin(14, 600, 90), 0, 0]}, "ears": {"rotation": [sin(18, 600), 0, 0]}}},
        "animation.park.player.front": spin("x", -1), "animation.park.player.back": spin("x", 1), "animation.park.player.twist": spin("y", 1),
        "animation.park.player.star": {"loop": True, "bones": {"leftArm": {"rotation": [0, 0, -120]}, "rightArm": {"rotation": [0, 0, 120]},
                                                               "leftLeg": {"rotation": [70, 0, -28]}, "rightLeg": {"rotation": [70, 0, 28]}}}}})
    for ident, name in ((BALL, "Ball"), (ROO, "Kangaroo"), (SEAT, "Sticky Wall")):
        pack.lang(f"entity.{ident}.name", name)
    pack.lang("action.park.roo", "Ride")


# ---------------------------------------------------------------- particles
def _particle(ident, n, speed, life, size, colours, gravity=-5.0, radius=0.4, drag=1.0):
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": ident, "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/park/particle/dot"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": n}, "minecraft:emitter_lifetime_once": {"active_time": 0.1},
            "minecraft:emitter_shape_sphere": {"radius": radius, "direction": "outwards"},
            "minecraft:particle_initial_speed": f"math.random({speed[0]}, {speed[1]})",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, gravity, 0], "linear_drag_coefficient": drag},
            "minecraft:particle_lifetime_expression": {"max_lifetime": f"math.random({life[0]}, {life[1]})"},
            "minecraft:particle_appearance_billboard": {"size": [size, size], "facing_camera_mode": "rotate_xyz",
                                                        "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}},
            "minecraft:particle_appearance_tinting": {"color": {"interpolant": "v.particle_random_3", "gradient": {
                str(round(i / max(1, len(colours) - 1), 2)): "#FF" + c.upper() for i, c in enumerate(colours)}}}}}}


def build_particles(pack):
    folder = pack.rp / "textures/park/particle"
    folder.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (8, 8), (255, 255, 255, 255)).save(folder / "dot.png")
    pack.json(pack.rp / "particles/poof.json", _particle(POOF, 22, (2.0, 5.0), (0.6, 1.2), 0.11, list(COLOURS.values())[:7], gravity=-9.0))
    pack.json(pack.rp / "particles/sparkle.json", _particle(SPARK, 14, (1.0, 3.0), (0.4, 0.9), 0.05, ["ffffff", "ffd23f", "ff6fb5", "6fd8ff"], gravity=-1.0))
    pack.json(pack.rp / "particles/ember.json", _particle(EMBER, 24, (3.0, 8.0), (0.7, 1.5), 0.12, ["fff2a0", "ffb01f", "ff7a14", "e8463c"], gravity=-9.0, radius=0.5))
    pack.json(pack.rp / "particles/popcorn_pop.json", _particle(POPS, 14, (3.0, 6.5), (0.6, 1.3), 0.14, ["ffffff", "fffbe8", "ffe9a0", "ffffff"], gravity=-11.0, radius=0.6))
    pack.json(pack.rp / "particles/beam.json", _particle(BEAM, 8, (0.2, 1.0), (0.8, 1.6), 0.07, ["d8ffc0", "8cff3a", "3affb0"], gravity=5.0, radius=1.2))
    pack.json(pack.rp / "particles/slime.json", _particle(SLIME, 20, (2.0, 5.0), (0.5, 1.0), 0.1, ["7be04a", "b8f08a", "55b83a", "e8f8d8"], gravity=-9.0))
    pack.json(pack.rp / "particles/blast.json", _particle(FLAME, 26, (2.0, 6.0), (0.3, 0.8), 0.13, ["fff2a0", "ffb01f", "e8463c", "8a8a92"], gravity=-2.0, radius=0.8))


def build(pack):
    build_blocks(pack)
    build_items(pack)
    build_mobs(pack)
    build_particles(pack)
