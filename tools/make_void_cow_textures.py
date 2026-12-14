"""Draws the Void Cow: the cow's skin, the calf's skin and the Bucket of Void Milk icon.

A Void Cow looks like an ordinary cow (brown with white patches) except for two things:
bright purple eyes, and purple spots on its pale horns.

The skins are painted face-by-face onto the boxes of our own models
(resource_pack/models/entity/void_cow.geo.json and void_cow_baby.geo.json). The script
reads the boxes straight from those files, so the paint always lands on the right face.
Repaint anything in Blockbench!

Usage: python tools/make_void_cow_textures.py EndAddon [--preview out_dir]
  --preview also writes big flattened skins with every box face outlined and named,
  and pictures of the cow and calf from the front, side, back, top and two corners,
  for checking the art without the game.
"""
import json
import math
import random
import sys
from collections import namedtuple
from pathlib import Path
from PIL import Image, ImageDraw

root = Path(sys.argv[1])
preview_dir = Path(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else None
rng = random.Random(7)


def hexc(s, a=255):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


def shade(c, amount):
    """Lighten (amount > 0) or darken (amount < 0) a colour."""
    return tuple(max(0, min(255, int(ch + amount))) for ch in c[:3]) + (c[3],)


def jitter(c, spread=5):
    return shade(c, rng.randint(-spread, spread))


CLEAR = (0, 0, 0, 0)

# ---------------------------------------------------------------- colours
BROWN = hexc("443626")       # an ordinary cow's hide
BROWN_DARK = hexc("382b1d")
WHITE = hexc("f4f4f4")       # the white patches
WHITE_SHADE = hexc("d9d9d9")
MUZZLE = hexc("d6cfcc")      # nose and mouth
MUZZLE_SHADE = hexc("b3aaa7")
NOSTRIL = hexc("4a3d3d")
HOOF = hexc("c4beb8")        # pale grey hooves
HOOF_SHADE = hexc("9a948e")
UDDER = hexc("e6a6b2")
UDDER_SHADE = hexc("c47f90")
HORN = hexc("ddd6c4")        # normal pale horn colour, so the spots show up as spots
HORN_SHADE = hexc("b9b09b")
# The two things that make it a VOID cow:
EYE_BRIGHT = hexc("d580ff")  # bright purple, where a cow's eye is white
EYE_DEEP = hexc("8a2be2")    # deep purple, where a cow's eye is black
HORN_SPOT = hexc("a23cf0")   # purple spots on the horns
HORN_SPOT_DARK = hexc("7a22c4")

# ---------------------------------------------------------------- the model's boxes
# One texel = one pixel of the skin on one face of one box.
#   part: which box ("head", "snout", "horn", "body", "udder", "leg")
#   face: "front" (towards where the cow looks), "back", "side_a", "side_b", "top", "bottom"
#         -- the face of the box as it sits on the skin, BEFORE the box is turned.
#         (The cow's body box is stored standing on end and turned 90 degrees, so its "front"
#         face ends up as the belly and its "back" face as the cow's back.)
#   i, j: pixel across and down on that face; fw, fh: the face's width and height
#   pos: where the pixel is on the finished cow (x: + is the cow's right... y: up, z: - is the head end)
#   quad: its four corners in the same space (for the preview pictures)
Texel = namedtuple("Texel", "part face i j fw fh tx ty pos quad normal")


def load_boxes(geo_file, names):
    """Boxes of a model: [(part name, origin, size, (u, v), mirror, pivot, x-turn in degrees)]."""
    geo = json.loads(geo_file.read_text())["minecraft:geometry"][0]
    size = (geo["description"]["texture_width"], geo["description"]["texture_height"])
    boxes = []
    for bone in geo["bones"]:
        for n, c in enumerate(bone.get("cubes", [])):
            rot = c.get("rotation", [0, 0, 0])
            assert rot[1] == 0 and rot[2] == 0, "only boxes turned around x are handled here"
            boxes.append((names[(bone["name"], n)], c["origin"], c["size"], tuple(c["uv"]),
                          c.get("mirror", bone.get("mirror", False)), c.get("pivot", [0, 0, 0]), rot[0]))
    return size, boxes


def box_texels(box):
    """Every skin pixel of a box (Bedrock "box UV" layout), with its place on the finished model."""
    part, (x0, y0, z0), (w, h, d), (u, v), mirror, (px, py, pz), turn = box
    w, h, d = int(w), int(h), int(d)
    # face: (where it is on the skin, corner point for pixel i, j) -- in the model file's own x, y, z.
    # The strip around the middle reads side_a | front | side_b | back; top and bottom sit above it.
    faces = {
        "top": ((u + d, v, w, d), lambda i, j: (x0 + i, y0 + h, z0 + d - j)),
        "bottom": ((u + d + w, v, w, d), lambda i, j: (x0 + i, y0, z0 + d - j)),
        "side_a": ((u, v + d, d, h), lambda i, j: (x0, y0 + h - j, z0 + d - i)),
        "front": ((u + d, v + d, w, h), lambda i, j: (x0 + i, y0 + h - j, z0)),
        "side_b": ((u + d + w, v + d, d, h), lambda i, j: (x0 + w, y0 + h - j, z0 + i)),
        "back": ((u + 2 * d + w, v + d, w, h), lambda i, j: (x0 + w - i, y0 + h - j, z0 + d)),
    }
    if mirror:  # a mirrored box swaps its two side faces and flips every face left-right
        faces["side_a"], faces["side_b"] = ((faces["side_b"][0], faces["side_a"][1]),
                                            (faces["side_a"][0], faces["side_b"][1]))
    cos, sin = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def place(p):
        x, y, z = p
        dy, dz = y - py, z - pz
        if turn:
            y, z = py + dy * cos + dz * sin, pz - dy * sin + dz * cos
        return (-x, y, z)  # the game flips x when it draws the model

    centre = place((x0 + w / 2, y0 + h / 2, z0 + d / 2))
    for face, ((fx, fy, fw, fh), corner) in faces.items():
        mid = place(corner(fw / 2, fh / 2))
        normal = tuple(a - b for a, b in zip(mid, centre))
        for j in range(fh):
            for i in range(fw):
                tx = fx + (fw - 1 - i if mirror else i)
                quad = [place(corner(i + a, j + b)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
                yield Texel(part, face, i, j, fw, fh, tx, fy + j, place(corner(i + 0.5, j + 0.5)), quad, normal)


def in_patch(pos, patches):
    """Is this spot of the cow inside one of the white patches? (patches are squashed balls)"""
    for (cx, cy, cz), (rx, ry, rz) in patches:
        if ((pos[0] - cx) / rx) ** 2 + ((pos[1] - cy) / ry) ** 2 + ((pos[2] - cz) / rz) ** 2 < 1 + rng.uniform(-0.12, 0.12):
            return True
    return False


def hide(t, patches):
    """Brown hide with white patches -- the look of an ordinary cow."""
    if in_patch(t.pos, patches):
        return jitter(WHITE_SHADE if rng.random() < 0.18 else WHITE, 4)
    return jitter(BROWN_DARK if rng.random() < 0.2 else BROWN, 4)


# ---------------------------------------------------------------- the grown-up cow
# Where the boxes are on the finished cow: body x -6..6, y 12..22, z -9..9 (head end is -z).
COW_NAMES = {("head", 0): "head", ("head", 1): "snout", ("head", 2): "horn", ("head", 3): "horn",
             ("body", 0): "body", ("body", 1): "udder",
             ("leg0", 0): "leg", ("leg1", 0): "leg", ("leg2", 0): "leg", ("leg3", 0): "leg"}
COW_PATCHES = [  # (middle), (how far it reaches in x, y, z)
    ((6, 19, -3), (4, 5, 4.5)),      # big patch on one flank, reaching up onto the back
    ((1, 22, 6), (4.5, 2.5, 3.5)),   # on the back, near the tail end
    ((-6, 15, 4), (3, 4, 4)),        # other flank, low and towards the back
    ((-6, 20, -6), (3, 3, 2.5)),     # other flank, small one near the shoulder
    ((-2, 12, -2), (4, 2, 5)),       # belly
    ((3, 17, 9), (3.5, 3.5, 2)),     # rump
]


def cow_head(t):
    if t.face == "front":
        # 8 x 8 face. The snout box covers the bottom three rows (columns 1-6).
        if t.j == 3 and t.i in (0, 7):
            return EYE_BRIGHT  # purple eyes: a bright pixel on the outside...
        if t.j == 3 and t.i in (1, 6):
            return EYE_DEEP    # ...and a deep purple one next to it
        if t.i in (3, 4) and t.j <= 4:
            return jitter(WHITE, 4)  # white blaze down the middle of the face
        if t.j == 0 and t.i in (2, 5):
            return jitter(WHITE, 4)
        return jitter(BROWN, 4)
    if t.face == "top":
        # 8 wide x 6 deep; the bottom row is the edge above the face.
        if t.i in (3, 4) and t.j >= 2 or (t.i in (2, 5) and t.j >= 4):
            return jitter(WHITE, 4)  # the blaze carries on over the top of the head
        return jitter(BROWN, 4)
    if t.face == "bottom":
        return jitter(BROWN_DARK, 4)
    return jitter(BROWN_DARK if rng.random() < 0.2 else BROWN, 4)


def cow_snout(t):
    if t.face == "front":
        # 6 x 3: two nostrils in the middle row
        if t.j == 1 and t.i in (1, 4):
            return NOSTRIL
        return MUZZLE if t.j < 2 else shade(MUZZLE, -14)
    return MUZZLE_SHADE


def cow_horn(t):
    # A 1 x 3 x 1 horn: pale like a normal cow's horn, with purple spots.
    # Strip (side_a | front | side_b | back), three rows each: one spot shows from every side.
    spots = {("front", 1), ("back", 1), ("side_a", 0), ("side_b", 2)}
    if (t.face, t.j) in spots:
        return HORN_SPOT if t.face in ("front", "side_a") else HORN_SPOT_DARK
    if t.face == "top":
        return shade(HORN, 12)  # the tip
    if t.face == "bottom":
        return HORN_SHADE
    return HORN if t.j < 2 else HORN_SHADE


def cow_body(t):
    return hide(t, COW_PATCHES)


def cow_udder(t):
    if t.face == "front":
        # 4 x 6, facing the ground once the body is turned: teats in the corners
        if t.i in (0, 3) and t.j in (1, 4):
            return UDDER_SHADE
        return UDDER
    return shade(UDDER, -10)


def cow_leg(t):
    # 4 x 12 x 4. All four legs share this bit of skin.
    if t.face == "bottom":
        return HOOF_SHADE
    if t.face == "top":
        return BROWN
    if t.j >= 9:
        return jitter(HOOF if t.j < 11 else HOOF_SHADE, 3)  # hooves
    return jitter(BROWN_DARK if rng.random() < 0.2 else BROWN, 4)


COW_PAINT = {"head": cow_head, "snout": cow_snout, "horn": cow_horn, "body": cow_body,
             "udder": cow_udder, "leg": cow_leg}

# ---------------------------------------------------------------- the calf
# The calf has its own little model: body x -4..4, y 6..12, z -6..6, stubby horns.
CALF_NAMES = {("head", 0): "head", ("head", 1): "horn", ("head", 2): "horn", ("head", 3): "snout",
              ("body", 0): "body",
              ("leg0", 0): "leg", ("leg1", 0): "leg", ("leg2", 0): "leg", ("leg3", 0): "leg"}
CALF_PATCHES = [
    ((4, 10, -2), (2.5, 3, 3)),      # one flank, up onto the back
    ((0, 12, 4), (3, 1.5, 2.5)),     # back, near the tail end
    ((-4, 8, 3), (2, 2.5, 2.5)),     # other flank
    ((-1, 6, -1), (2.5, 1.5, 3.5)),  # belly
]


def calf_head(t):
    if t.face == "front":
        # 6 x 6 face. The snout box covers the bottom three rows (columns 1-4).
        if t.i in (0, 5) and t.j == 1:
            return EYE_BRIGHT  # purple eyes, two pixels tall like a calf's
        if t.i in (0, 5) and t.j == 2:
            return EYE_DEEP
        if t.i in (2, 3) and t.j <= 2:
            return jitter(WHITE, 4)  # white blaze
        return jitter(BROWN, 4)
    if t.face == "top":
        if t.i in (2, 3) and t.j >= 2:
            return jitter(WHITE, 4)
        return jitter(BROWN, 4)
    if t.face == "bottom":
        return jitter(BROWN_DARK, 4)
    return jitter(BROWN_DARK if rng.random() < 0.2 else BROWN, 4)


def calf_snout(t):
    if t.face == "front":
        # 4 x 3
        if t.j == 1 and t.i in (0, 3):
            return NOSTRIL
        return MUZZLE if t.j < 2 else shade(MUZZLE, -14)
    return MUZZLE_SHADE


def calf_horn(t):
    # A stubby 1 x 2 x 1 horn with one purple spot on the front and one on the back
    # (on the top pixel, so the spot doesn't run into the purple eye just below).
    if t.face in ("front", "back") and t.j == 0:
        return HORN_SPOT
    if t.face == "top":
        return shade(HORN, 12)
    return HORN if t.j == 0 else HORN_SHADE


def calf_body(t):
    return hide(t, CALF_PATCHES)


def calf_leg(t):
    # 3 x 6 x 3
    if t.face == "bottom" or t.j == 5:
        return jitter(HOOF_SHADE, 3)
    if t.face == "top":
        return BROWN
    if t.j == 4:
        return jitter(HOOF, 3)  # hooves
    return jitter(BROWN_DARK if rng.random() < 0.2 else BROWN, 4)


CALF_PAINT = {"head": calf_head, "snout": calf_snout, "horn": calf_horn, "body": calf_body, "leg": calf_leg}


def make_skin(geo_file, names, painters):
    size, boxes = load_boxes(geo_file, names)
    img = Image.new("RGBA", size, CLEAR)
    for box in boxes:
        state = rng.getstate()  # boxes that share skin (legs, horns) get exactly the same paint
        for t in box_texels(box):
            img.putpixel((t.tx, t.ty), painters[t.part](t))
        if box[0] in ("leg", "horn"):
            rng.setstate(state)
    return img, boxes


models = root / "resource_pack/models/entity"
ent_dir = root / "resource_pack/textures/entity"
ent_dir.mkdir(parents=True, exist_ok=True)
cow, cow_boxes = make_skin(models / "void_cow.geo.json", COW_NAMES, COW_PAINT)
calf, calf_boxes = make_skin(models / "void_cow_baby.geo.json", CALF_NAMES, CALF_PAINT)
cow.save(ent_dir / "void_cow.png")
calf.save(ent_dir / "void_cow_baby.png")

# ---------------------------------------------------------------- Bucket of Void Milk icon (16x16)
# An iron bucket (our own drawing) full of purple milk.
BUCKET_ART = """
................
................
................
...oooooooooo...
..oPPpPPPPpPPo..
..oLPPPPpPPPSo..
..oLooooooooSo..
..oLLMMMMMMSSo..
...oLMMMMMMSo...
...oLMMMMMMSo...
...oLLMMMMSSo...
....oLMMMMSo....
....oLMMMMSo....
.....oooooo.....
................
................"""
BUCKET_COLORS = {"o": "33333a", "L": "e2e2ea", "M": "aeb0bc", "S": "74768a",
                 "P": "b45cf5", "p": "dba6ff"}

item_dir = root / "resource_pack/textures/items"
item_dir.mkdir(parents=True, exist_ok=True)
bucket = Image.new("RGBA", (16, 16), CLEAR)
for y, row in enumerate(BUCKET_ART.strip("\n").split("\n")):
    for x, ch in enumerate(row):
        if ch != ".":
            bucket.putpixel((x, y), hexc(BUCKET_COLORS[ch]))
bucket.save(item_dir / "void_milk_bucket.png")
print("wrote", ent_dir / "void_cow.png", ent_dir / "void_cow_baby.png", "and", item_dir / "void_milk_bucket.png")


# ---------------------------------------------------------------- previews (optional)
def flat_preview(img, boxes, scale):
    """The skin, enlarged, with every box face outlined and named."""
    big = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    bg = Image.new("RGBA", big.size, (60, 60, 60, 255))
    d = ImageDraw.Draw(bg)
    for y in range(0, big.height, scale * 2):  # checkerboard shows see-through pixels
        for x in range(0, big.width, scale * 2):
            d.rectangle([x, y, x + scale - 1, y + scale - 1], fill=(90, 90, 90, 255))
            d.rectangle([x + scale, y + scale, x + 2 * scale - 1, y + 2 * scale - 1], fill=(90, 90, 90, 255))
    bg.alpha_composite(big)
    d = ImageDraw.Draw(bg)
    for box in boxes:
        seen = {}
        for t in box_texels(box):
            x0, y0, x1, y1 = seen.get(t.face, (t.tx, t.ty, t.tx, t.ty))
            seen[t.face] = (min(x0, t.tx), min(y0, t.ty), max(x1, t.tx), max(y1, t.ty))
        for face, (x0, y0, x1, y1) in seen.items():
            d.rectangle([x0 * scale, y0 * scale, (x1 + 1) * scale - 1, (y1 + 1) * scale - 1], outline=(255, 255, 0, 255))
            if (x1 - x0 + 1) * scale >= 60 and (y1 - y0 + 1) * scale >= 12:
                d.text((x0 * scale + 3, y0 * scale + 2), f"{box[0]}.{face}", fill=(0, 255, 255, 255))
    return bg


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a):
    n = math.sqrt(dot(a, a))
    return (a[0] / n, a[1] / n, a[2] / n)


def render(img, boxes, forward, up_hint, scale=14, pad=12):
    """A picture of the model seen along `forward` (far pixels drawn first, back faces skipped)."""
    forward = norm(forward)
    right = norm(cross(forward, up_hint))
    up = cross(right, forward)
    quads = []
    for box in boxes:
        for t in box_texels(box):
            col = img.getpixel((t.tx, t.ty))
            if col[3] == 0 or dot(t.normal, forward) >= 0:
                continue
            pts = [(dot(p, right), -dot(p, up)) for p in t.quad]
            quads.append((dot(t.pos, forward), pts, col))
    xs = [p[0] for _, pts, _ in quads for p in pts]
    ys = [p[1] for _, pts, _ in quads for p in pts]
    can = Image.new("RGBA", (int((max(xs) - min(xs)) * scale) + 2 * pad, int((max(ys) - min(ys)) * scale) + 2 * pad),
                    (128, 150, 160, 255))
    d = ImageDraw.Draw(can)
    for _, pts, col in sorted(quads, key=lambda q: -q[0]):
        d.polygon([((x - min(xs)) * scale + pad, (y - min(ys)) * scale + pad) for x, y in pts], fill=col)
    return can


def views(img, boxes, scale=14):
    shots = [
        ("front", (0, 0, 1), (0, 1, 0)),
        ("side", (-1, 0, 0), (0, 1, 0)),
        ("other side", (1, 0, 0), (0, 1, 0)),
        ("back", (0, 0, -1), (0, 1, 0)),
        ("top (head up)", (0, -1, 0), (0, 0, -1)),
        ("underneath (head up)", (0, 1, 0), (0, 0, -1)),
        ("front corner", (-0.6, -0.45, 1), (0, 1, 0)),
        ("back corner", (0.7, -0.5, -1), (0, 1, 0)),
    ]
    pics = [(name, render(img, boxes, f, u, scale)) for name, f, u in shots]
    row_w = sum(p.width for _, p in pics[:4]) + 16 * 3
    row_w = max(row_w, sum(p.width for _, p in pics[4:]) + 16 * 3)
    h1 = max(p.height for _, p in pics[:4]) + 16
    h2 = max(p.height for _, p in pics[4:]) + 16
    sheet = Image.new("RGBA", (row_w, h1 + h2), (20, 20, 26, 255))
    d = ImageDraw.Draw(sheet)
    for row, y in ((pics[:4], 0), (pics[4:], h1)):
        x = 0
        for name, p in row:
            sheet.paste(p, (x, y + 14))
            d.text((x + 2, y + 1), name, fill=(255, 255, 255, 255))
            x += p.width + 16
    return sheet


if preview_dir:
    preview_dir.mkdir(parents=True, exist_ok=True)
    flat_preview(cow, cow_boxes, 16).save(preview_dir / "void_cow_flat.png")
    flat_preview(calf, calf_boxes, 16).save(preview_dir / "void_cow_baby_flat.png")
    views(cow, cow_boxes).save(preview_dir / "void_cow_views.png")
    views(calf, calf_boxes, 22).save(preview_dir / "void_cow_baby_views.png")
    bucket.resize((160, 160), Image.NEAREST).save(preview_dir / "void_milk_bucket_big.png")
    print("previews in", preview_dir)
