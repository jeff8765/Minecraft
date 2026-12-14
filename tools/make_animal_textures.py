"""Draws the End Animals: Void Boar, Chorus Hen + Ender Chicken skins and their item icons.

The skins are painted face-by-face onto the box layout of our own models
(resource_pack/models/entity/void_boar.geo.json, chorus_hen.geo.json and ender_chicken.geo.json),
so if you change a cube's size or "uv" there, change the matching CUBES entry here.
Repaint anything in Blockbench!

Usage: python tools/make_animal_textures.py EndAddon [--preview out_dir]
  --preview also writes big flattened textures with every cube face outlined, and
  front/side/top pictures of each animal, for checking the art without the game.
"""
import random
import sys
from pathlib import Path
from PIL import Image, ImageDraw

root = Path(sys.argv[1])
preview_dir = Path(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else None
rng = random.Random(42)


def hexc(s, a=255):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


def shade(c, amount):
    """Lighten (amount > 0) or darken (amount < 0) a colour."""
    return tuple(max(0, min(255, int(ch + amount))) for ch in c[:3]) + (c[3],)


def jitter(c, spread=10):
    return shade(c, rng.randint(-spread, spread))


CLEAR = (0, 0, 0, 0)


def box_faces(u, v, size):
    """Where each face of a cube sits on the texture (Bedrock "box UV" layout).
    size = (w, h, d) = (x, y, z) size of the cube. The strip around the middle is
    side_a | front | side_b | back; front is the side facing where the mob looks."""
    w, h, d = size
    return {
        "top": (u + d, v, w, d),
        "bottom": (u + d + w, v, w, d),
        "side_a": (u, v + d, d, h),
        "front": (u + d, v + d, w, h),
        "side_b": (u + d + w, v + d, d, h),
        "back": (u + 2 * d + w, v + d, w, h),
    }


def paint(img, u, v, size, painter):
    """painter(face, x, y, fw, fh) -> colour, called for every pixel of every face.
    On the sides, x counts from the edge nearest the front of the mob."""
    for face, (fx, fy, fw, fh) in box_faces(u, v, size).items():
        for y in range(fh):
            for x in range(fw):
                lx = fw - 1 - x if face == "side_a" else x  # side_a's front edge is its right edge
                img.putpixel((fx + x, fy + y), painter(face, lx, y, fw, fh))


# ---------------------------------------------------------------- Void Boar
# Purple pig-like grazer: speckled purple hide, lavender belly, a glowing teal
# crystal crest down its back, teal spots, teal eyes and hooves, pale tusks.
PURPLE = hexc("7b3fb0")
DARK_PURPLE = hexc("4e2478")
LAVENDER = hexc("b58ad8")
TEAL = hexc("3fe0c8")
DEEP_TEAL = hexc("1c7f78")
HOOF = hexc("1f2d3a")
SNOUT = hexc("c98fe0")
TUSK = hexc("ece4f7")

BOAR_CUBES = {  # name: (u, v, size) -- must match void_boar.geo.json
    "head": (0, 0, (8, 8, 8)),
    "snout": (32, 0, (4, 3, 1)),
    "tusk": (44, 0, (1, 3, 1)),
    "ear": (50, 0, (2, 2, 1)),
    "leg": (0, 16, (4, 6, 4)),
    "crest": (16, 16, (2, 2, 12)),
    "body": (0, 32, (10, 8, 16)),
}


def boar_head(face, x, y, w, h):
    c = jitter(PURPLE, 8)
    if face == "top":
        return jitter(DARK_PURPLE, 6) if (x + y) % 3 == 0 else c
    if face == "bottom":
        return jitter(LAVENDER, 6)
    if face == "front":
        # 8x8 face; the snout covers rows 4-6 in the middle. Glowing teal eyes on row 3.
        if y == 3 and x in (1, 6):
            return TEAL
        if y == 3 and x in (2, 5):
            return hexc("120a1e")
        if y == 2 and x in (1, 2, 5, 6):
            return shade(DARK_PURPLE, -10)  # brow
        if y >= 6:
            return jitter(LAVENDER, 6)  # chin
        return c
    if face in ("side_a", "side_b"):
        if y >= 6:
            return jitter(LAVENDER, 6)
        if y == 3 and x == 0:
            return TEAL  # eye glint seen from the side
        return c
    return jitter(DARK_PURPLE, 6) if y < 2 else c  # back of head


def boar_snout(face, x, y, w, h):
    if face == "front":
        if y == 1 and x in (0, 3):
            return hexc("5a2470")  # nostrils
        return SNOUT
    return shade(SNOUT, -25)


def boar_tusk(face, x, y, w, h):
    return TUSK if y > 0 or face != "top" else shade(TUSK, -15)


def boar_ear(face, x, y, w, h):
    if face == "front":
        return hexc("d79ae6")  # pinkish inside
    return DARK_PURPLE


def boar_leg(face, x, y, w, h):
    if face == "bottom":
        return HOOF
    if face == "top":
        return PURPLE
    if y >= 4:
        return DEEP_TEAL if y == 4 else HOOF  # teal band above dark hooves
    return jitter(PURPLE, 8)


def boar_crest(face, x, y, w, h):
    # The crest is a 2x2x12 bar of glowing crystal along the spine.
    if face == "top":
        return hexc("9ffff0") if y % 3 == 1 else TEAL
    if face == "bottom":
        return DEEP_TEAL
    if face in ("side_a", "side_b"):
        if y == h - 1:
            return DEEP_TEAL
        return hexc("8af5e6") if x % 3 == 0 else TEAL
    return TEAL


def boar_body(face, x, y, w, h):
    c = jitter(PURPLE, 9)
    if face == "top":
        if x in (4, 5):
            return jitter(DARK_PURPLE, 5)  # dark stripe under the crest
        return jitter(DARK_PURPLE, 6) if rng.random() < 0.18 else c
    if face == "bottom":
        return jitter(LAVENDER, 6)
    if face in ("side_a", "side_b"):
        # 16 wide x 8 tall. x = 0 is the front end of the boar.
        if y >= 6:
            return jitter(LAVENDER, 6)  # belly
        if y == 2 and x % 4 == 2 and 1 < x < 15:
            return TEAL  # row of glowing spots
        if y == 0:
            return jitter(DARK_PURPLE, 5)
        return c
    if face == "front":
        return jitter(DARK_PURPLE, 6)  # hidden behind the head
    # back: little curly teal tail in the middle
    if (x, y) in ((4, 2), (5, 2), (5, 3), (4, 3)):
        return TEAL if (x, y) != (4, 3) else DEEP_TEAL
    return jitter(LAVENDER, 6) if y >= 6 else c


BOAR_PAINT = {"head": boar_head, "snout": boar_snout, "tusk": boar_tusk, "ear": boar_ear,
              "leg": boar_leg, "crest": boar_crest, "body": boar_body}

# ---------------------------------------------------------------- Chorus Hen
# Lavender chicken with teal wings and tail, a chorus-flower plume on its head,
# an End-stone-yellow beak, magenta wattle and thin teal legs.
HEN = hexc("c9a2f0")
HEN_DARK = hexc("a27ad0")
HEN_LIGHT = hexc("e6d4fa")
WING = hexc("3fc4b0")
WING_DARK = hexc("217f75")
BEAK = hexc("e9dc8a")
WATTLE = hexc("d43f9a")
LEG = hexc("2f9e93")

HEN_CUBES = {  # name: (u, v, size) -- must match chorus_hen.geo.json
    "head": (0, 0, (4, 6, 3)),
    "beak": (14, 0, (4, 2, 2)),
    "wattle": (14, 4, (2, 2, 2)),
    "plume": (26, 0, (1, 3, 2)),
    "leg": (32, 0, (3, 5, 3)),
    "tail": (44, 0, (4, 4, 1)),
    "body": (0, 10, (6, 6, 8)),
    "wing": (28, 10, (1, 4, 6)),
}


def hen_head(face, x, y, w, h):
    c = jitter(HEN_LIGHT, 6)
    if face == "front" and y == 1 and x in (0, 3):
        return hexc("1a0f26")  # eyes
    if face in ("side_a", "side_b") and y == 1 and x == 0:
        return hexc("1a0f26")
    if face == "top":
        return jitter(HEN, 6)
    return c


def hen_beak(face, x, y, w, h):
    return BEAK if face != "bottom" else shade(BEAK, -30)


def hen_wattle(face, x, y, w, h):
    return WATTLE if y > 0 or face == "front" else shade(WATTLE, -25)


def hen_plume(face, x, y, w, h):
    # A tiny chorus flower: pale bud on top of a purple stalk.
    if face == "top":
        return hexc("f1e3ff")
    if y == 0:
        return hexc("e2c6f7")
    return hexc("8a55b0") if y == h - 1 else hexc("b07ad6")


def hen_leg(face, x, y, w, h):
    # Mostly see-through: a 1-pixel leg down the middle of each side, toes at the bottom.
    if face == "top":
        return CLEAR
    if face == "bottom":
        return LEG if (x == 1 or y == 1) else CLEAR
    if x == 1 or y == h - 1:
        return LEG if y < h - 1 else shade(LEG, -25)
    return CLEAR


def hen_tail(face, x, y, w, h):
    if face in ("front", "back"):
        if y == 0:
            return WING if x % 2 == 0 else hexc("9b6ad0")
        return jitter(WING_DARK if (x + y) % 2 else WING, 6)
    return WING_DARK


def hen_body(face, x, y, w, h):
    c = jitter(HEN, 8)
    if face == "top":
        return jitter(HEN_DARK, 6) if rng.random() < 0.25 else c
    if face == "bottom":
        return jitter(HEN_LIGHT, 5)
    if face == "front":
        return jitter(HEN_LIGHT, 6)  # fluffy chest
    if face in ("side_a", "side_b"):
        return jitter(HEN_DARK, 6) if (x + 2 * y) % 5 == 0 else c  # feather pattern
    return c


def hen_wing(face, x, y, w, h):
    if face in ("side_a", "side_b"):
        # 6 wide x 4 tall; lighter at the shoulder (top), darker tips at the bottom/back.
        if y == 0:
            return shade(WING, 30)
        if y == h - 1 or x == w - 1:
            return WING_DARK
        return jitter(WING, 8)
    if face == "top":
        return shade(WING, 30)
    return WING_DARK


HEN_PAINT = {"head": hen_head, "beak": hen_beak, "wattle": hen_wattle, "plume": hen_plume,
             "leg": hen_leg, "tail": hen_tail, "body": hen_body, "wing": hen_wing}

# ---------------------------------------------------------------- Ender Chicken
# A black chicken with purple SQUARE eyes, like a tiny enderman: black feathers with a
# faint purple shine, a dark purple mohawk comb, grey beak and legs, purple tail tips.
# The eyes are 2x2 squares on the front of the head. They are also drawn alone on
# ender_chicken_eyes.png, which the game paints on top at full brightness so they glow.
BLACK = hexc("17131f")
BLACK_DARK = hexc("0e0b14")
BLACK_LIGHT = hexc("2a2338")
SHINE = hexc("3d2a5c")  # faint purple shine on some feathers
ENDER_EYE = hexc("e070ff")
ENDER_COMB = hexc("6a2fa3")
ENDER_BEAK = hexc("6f6883")
ENDER_LEG = hexc("5d5672")
TAIL_TIP = hexc("8a4fd0")

ENDER_CUBES = {  # name: (u, v, size) -- must match ender_chicken.geo.json
    "head": (0, 0, (5, 6, 3)),
    "beak": (16, 0, (3, 2, 2)),
    "wattle": (16, 4, (1, 2, 1)),
    "comb": (26, 0, (1, 2, 3)),
    "leg": (36, 0, (3, 5, 3)),
    "tail": (48, 0, (4, 4, 1)),
    "tail_tip": (58, 0, (2, 3, 1)),
    "body": (0, 10, (6, 6, 8)),
    "wing": (28, 10, (1, 4, 6)),
}
# The eyes on the 5x6 front of the head: two 2x2 squares with one black pixel between them.
ENDER_EYE_PIXELS = [(x, y) for x in (0, 1, 3, 4) for y in (1, 2)]


def ender_head(face, x, y, w, h):
    if face == "front" and (x, y) in ENDER_EYE_PIXELS:
        return ENDER_EYE
    if face == "top":
        return jitter(BLACK_LIGHT, 4) if (x + y) % 3 == 0 else jitter(BLACK, 4)
    return jitter(BLACK, 4)


def ender_beak(face, x, y, w, h):
    return ENDER_BEAK if face != "bottom" else shade(ENDER_BEAK, -30)


def ender_wattle(face, x, y, w, h):
    return shade(ENDER_COMB, -20) if y > 0 or face == "front" else shade(ENDER_COMB, -40)


def ender_comb(face, x, y, w, h):
    if face == "top":
        return shade(ENDER_COMB, 35)
    return ENDER_COMB if y == 0 else shade(ENDER_COMB, -25)


def ender_leg(face, x, y, w, h):
    # Mostly see-through, like the hen's: a 1-pixel leg down the middle, toes at the bottom.
    if face == "top":
        return CLEAR
    if face == "bottom":
        return ENDER_LEG if (x == 1 or y == 1) else CLEAR
    if x == 1 or y == h - 1:
        return ENDER_LEG if y < h - 1 else shade(ENDER_LEG, -25)
    return CLEAR


def ender_tail(face, x, y, w, h):
    if face in ("front", "back"):
        if y == 0:
            return SHINE if x % 2 == 0 else BLACK_LIGHT
        return jitter(BLACK_DARK if (x + y) % 2 else BLACK, 3)
    return BLACK_DARK


def ender_tail_tip(face, x, y, w, h):
    if face == "top" or (face != "bottom" and y == 0):
        return TAIL_TIP  # purple tips on the highest tail feathers
    return jitter(BLACK, 3) if face in ("front", "back") else BLACK_DARK


def ender_body(face, x, y, w, h):
    c = jitter(BLACK, 4)
    if face == "top":
        return jitter(BLACK_LIGHT, 4) if rng.random() < 0.25 else c
    if face == "bottom":
        return jitter(BLACK_DARK, 3)
    if face == "front":
        return jitter(BLACK_LIGHT, 4) if (x + y) % 2 == 0 else c  # fluffy chest
    if face in ("side_a", "side_b"):
        if (x + 2 * y) % 5 == 0:
            return jitter(SHINE if (x + y) % 3 == 0 else BLACK_LIGHT, 4)  # feather pattern
        return c
    return c


def ender_wing(face, x, y, w, h):
    if face in ("side_a", "side_b"):
        # 6 wide x 4 tall; a lighter shoulder (top), purple-tinted tips at the bottom/back.
        if y == 0:
            return BLACK_LIGHT
        if y == h - 1 or x == w - 1:
            return SHINE
        return jitter(hexc("1e1929"), 4)
    if face == "top":
        return BLACK_LIGHT
    return BLACK_DARK


ENDER_PAINT = {"head": ender_head, "beak": ender_beak, "wattle": ender_wattle, "comb": ender_comb,
               "leg": ender_leg, "tail": ender_tail, "tail_tip": ender_tail_tip, "body": ender_body,
               "wing": ender_wing}


def make_skin(size, cubes, painters):
    img = Image.new("RGBA", size, CLEAR)
    for name, (u, v, cube) in cubes.items():
        paint(img, u, v, cube, painters[name])
    return img


boar = make_skin((64, 64), BOAR_CUBES, BOAR_PAINT)
hen = make_skin((64, 32), HEN_CUBES, HEN_PAINT)
ent_dir = root / "resource_pack/textures/entity"
ent_dir.mkdir(parents=True, exist_ok=True)
boar.save(ent_dir / "void_boar.png")
hen.save(ent_dir / "chorus_hen.png")

# The Ender Chicken is painted after the others so their random speckles stay the same.
ender = make_skin((64, 32), ENDER_CUBES, ENDER_PAINT)
ender.save(ent_dir / "ender_chicken.png")
# Glow layer: nothing but the eyes (everything else see-through).
ender_eyes = Image.new("RGBA", (64, 32), CLEAR)
_hx, _hy, _, _ = box_faces(*ENDER_CUBES["head"])["front"]
for ex, ey in ENDER_EYE_PIXELS:
    ender_eyes.putpixel((_hx + ex, _hy + ey), ENDER_EYE)
ender_eyes.save(ent_dir / "ender_chicken_eyes.png")

# ---------------------------------------------------------------- item icons (16x16)
ICONS = {
    # A chunky chop: meat (M/m), fat rim (F), teal speckles (T).
    "raw_void_pork": ("""
................
................
.....FFFFF......
...FFMMMMMFF....
..FMMmMMMMMMF...
..FMMMMTMMmMMF..
.FMMmMMMMMMMMF..
.FMMMMMMTMMMMMF.
.FMTMMMmMMMMMMF.
.FMMMMMMMMMTMMF.
..FMMMmMMMMMMF..
..FFMMMMMMMFF...
....FFFFFFF.....
................
................
................""", {"F": "e9c9f2", "M": "b5459a", "m": "8f2f7c", "T": "4fe3cf"}),
    "cooked_void_pork": ("""
................
................
.....FFFFF......
...FFMMMMMFF....
..FMMmMMmMMMF...
..FMMMMDMMmMMF..
.FMMmMMMMMMDMF..
.FMMMDMMmMMMMMF.
.FMmMMMmMMDMMMF.
.FMMMMDMMMMmMMF.
..FMMmMMMDMMMF..
..FFMMMMMMMFF...
....FFFFFFF.....
................
................
................""", {"F": "b98a5a", "M": "7a3f52", "m": "5c2c3f", "D": "3a1d2a"}),
    # A drumstick: meat (M/m) on a bone (B).
    "raw_chorus_chicken": ("""
................
................
.......MMMM.....
.....MMMmMMM....
....MMmMMMMMM...
....MMMMMMmMM...
....MMmMMMMMM...
.....MMMMMMM....
......MMMmM.....
.......MMB......
........BB......
........BB......
.......BBBB.....
.......BB.BB....
................
................""", {"M": "e3b8e8", "m": "c98fd6", "B": "f4f0e6"}),
    "cooked_chorus_chicken": ("""
................
................
.......MMMM.....
.....MMMmMMM....
....MMmMMMDMM...
....MDMMMMmMM...
....MMmMMDMMM...
.....MMDMMMM....
......MMMmM.....
.......MMB......
........BB......
........BB......
.......BBBB.....
.......BB.BB....
................
................""", {"M": "c8874a", "m": "a5683a", "D": "7a4a8a", "B": "f4f0e6"}),
    # Ender Chicken drumsticks. The MEAT IS BLACK (M/m: plain charcoal, no purple), with a slightly
    # lighter charcoal rim (r) and a small shine (h) so the shape still shows on a dark inventory slot.
    # The BONE IS A NORMAL BONE (B, off-white) -- keep it that way, it's how you spot the meat.
    # Cooked, the meat turns a very dark roast brown with black grill marks (D); same normal bone.
    "raw_ender_chicken": ("""
................
................
.......rrrr.....
.....rrMhMrr....
....rMhmMMMMr...
....rhMMMMmMr...
....rMmMMMMMr...
.....rMMMMMr....
......rMMmr.....
.......rMB......
........BB......
........BB......
.......BBBB.....
.......BB.BB....
................
................""", {"M": "24222a", "m": "121116", "r": "3d3b46", "h": "5a5864", "B": "f4f0e6"}),
    "cooked_ender_chicken": ("""
................
................
.......MMMM.....
.....MMMmMMM....
....MMmMMMDMM...
....MDMMMMmMM...
....MMmMMDMMM...
.....MMDMMMM....
......MMMmM.....
.......MMB......
........BB......
........BB......
.......BBBB.....
.......BB.BB....
................
................""", {"M": "5c3d2b", "m": "432b1f", "D": "17131f", "B": "f4f0e6"}),
    # End Feather: a black feather (F/f) with a purple spine (S), a bright tip (P) and a pale quill (Q).
    "end_feather": ("""
................
...........PP...
.........fFFP...
........FFFSF...
.......FFFSFF...
......FFFSFFf...
.....fFFSFFF....
.....FFSFFFf....
....fFSFFF......
....FSFFFf......
....SFFf........
...S.ff.........
..Q.............
.Q..............
................
................""", {"F": "221b30", "f": "3a2f52", "S": "a05ce6", "P": "e070ff", "Q": "c9bde0"}),
}

item_dir = root / "resource_pack/textures/items"
item_dir.mkdir(parents=True, exist_ok=True)
icons = {}
for name, (art, colors) in ICONS.items():
    rows = art.strip("\n").split("\n")
    img = Image.new("RGBA", (16, 16), CLEAR)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x, y), hexc(colors[ch]))
    # dark outline around the shape so it reads well in the inventory
    out = img.copy()
    for y in range(16):
        for x in range(16):
            if img.getpixel((x, y))[3] == 0 and any(
                    0 <= x + dx < 16 and 0 <= y + dy < 16 and img.getpixel((x + dx, y + dy))[3]
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.putpixel((x, y), (40, 18, 48, 255))
    out.save(item_dir / f"{name}.png")
    icons[name] = out
print("wrote", ent_dir / "void_boar.png", ent_dir / "chorus_hen.png", ent_dir / "ender_chicken.png",
      "(+ _eyes) and", len(ICONS), "icons")


# ---------------------------------------------------------------- previews (optional)
def flat_preview(img, cubes, scale):
    big = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    bg = Image.new("RGBA", big.size, (60, 60, 60, 255))
    for y in range(0, big.height, scale * 2):  # checkerboard shows see-through pixels
        for x in range(0, big.width, scale * 2):
            ImageDraw.Draw(bg).rectangle([x, y, x + scale - 1, y + scale - 1], fill=(90, 90, 90, 255))
            ImageDraw.Draw(bg).rectangle([x + scale, y + scale, x + 2 * scale - 1, y + 2 * scale - 1], fill=(90, 90, 90, 255))
    bg.alpha_composite(big)
    d = ImageDraw.Draw(bg)
    for name, (u, v, size) in cubes.items():
        for face, (fx, fy, fw, fh) in box_faces(u, v, size).items():
            d.rectangle([fx * scale, fy * scale, (fx + fw) * scale - 1, (fy + fh) * scale - 1], outline=(255, 255, 0, 255))
            if fw * scale >= 28 and fh * scale >= 10:
                d.text((fx * scale + 2, fy * scale + 1), f"{name}.{face[:5]}", fill=(255, 255, 255, 255))
    return bg


def model_views(img, geo_cubes, scale=10):
    """Front, side and top orthographic pictures of the model (painter's algorithm).
    geo_cubes: list of (origin, size, u, v). The front view looks at the mob's face (-z side)."""
    xs = [o[0] for o, s, *_ in geo_cubes] + [o[0] + s[0] for o, s, *_ in geo_cubes]
    ys = [o[1] for o, s, *_ in geo_cubes] + [o[1] + s[1] for o, s, *_ in geo_cubes]
    zs = [o[2] for o, s, *_ in geo_cubes] + [o[2] + s[2] for o, s, *_ in geo_cubes]
    x0, x1, y0, y1, z0, z1 = min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)
    views = []
    # (view name, face name, horizontal axis, vertical axis, depth sort key)
    for view in ("front", "side", "top"):
        if view == "front":
            W, H = x1 - x0, y1 - y0
        elif view == "side":
            W, H = z1 - z0, y1 - y0
        else:
            W, H = x1 - x0, z1 - z0
        can = Image.new("RGBA", (int(W * scale) + 1, int(H * scale) + 1), (30, 30, 40, 255))
        d = ImageDraw.Draw(can)
        if view == "front":
            order = sorted(geo_cubes, key=lambda c: -c[0][2])  # far (big z) first
        elif view == "side":
            order = sorted(geo_cubes, key=lambda c: c[0][0])  # looking at the side_a (-x?) face from -x... far first
        else:
            order = sorted(geo_cubes, key=lambda c: c[0][1])  # low first
        for (o, s, u, v) in order:
            w, h, dd = s
            faces = box_faces(u, v, (int(w), int(h), int(dd)))
            fname = {"front": "front", "side": "side_b", "top": "top"}[view]
            fx, fy, fw, fh = faces[fname]
            for py in range(fh):
                for px in range(fw):
                    col = img.getpixel((fx + px, fy + py))
                    if col[3] == 0:
                        continue
                    if view == "front":
                        # front face: texture left -> model +x? draw texture as-is, mirrored doesn't matter (symmetric art)
                        X = (o[0] - x0 + px * w / fw)
                        Y = (y1 - (o[1] + h) + py * h / fh)
                        pw, ph = w / fw, h / fh
                    elif view == "side":
                        # side_b: texture x=0 is the front end (small z)
                        X = (o[2] - z0 + px * dd / fw)
                        Y = (y1 - (o[1] + h) + py * h / fh)
                        pw, ph = dd / fw, h / fh
                    else:
                        # top: bottom row of the texture is the front (small z) edge
                        X = (o[0] - x0 + px * w / fw)
                        Y = (o[2] - z0 + py * dd / fh)
                        pw, ph = w / fw, dd / fh
                    d.rectangle([X * scale, Y * scale, (X + pw) * scale - 1, (Y + ph) * scale - 1], fill=col)
        views.append(can)
    total_w = sum(v.width for v in views) + 20 * (len(views) - 1)
    out = Image.new("RGBA", (total_w, max(v.height for v in views)), (15, 15, 20, 255))
    x = 0
    for v in views:
        out.paste(v, (x, 0))
        x += v.width + 20
    return out


if preview_dir:
    import json
    preview_dir.mkdir(parents=True, exist_ok=True)
    flat_preview(boar, BOAR_CUBES, 12).save(preview_dir / "void_boar_flat.png")
    flat_preview(hen, HEN_CUBES, 16).save(preview_dir / "chorus_hen_flat.png")
    flat_preview(ender, ENDER_CUBES, 16).save(preview_dir / "ender_chicken_flat.png")
    flat_preview(ender_eyes, ENDER_CUBES, 16).save(preview_dir / "ender_chicken_eyes_flat.png")
    for name, img in (("void_boar", boar), ("chorus_hen", hen), ("ender_chicken", ender)):
        geo = json.loads((root / f"resource_pack/models/entity/{name}.geo.json").read_text())
        cubes = [(c["origin"], c["size"], c["uv"][0], c["uv"][1])
                 for b in geo["minecraft:geometry"][0]["bones"] for c in b.get("cubes", [])]
        model_views(img, cubes).save(preview_dir / f"{name}_views.png")
    sheet = Image.new("RGBA", (len(icons) * 138 - 10, 16 * 8), (60, 60, 60, 255))
    for i, icon in enumerate(icons.values()):
        sheet.alpha_composite(icon.resize((128, 128), Image.NEAREST), (i * 138, 0))
    sheet.save(preview_dir / "food_icons.png")
    print("previews in", preview_dir)
