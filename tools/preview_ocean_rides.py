"""Draw the kids' rides (pictures for looking at, not used by the game) into OceanAddon/design/:

    rides_slides.png     the smooth slide and the Giant Slide, built of their pixel-step pieces (plan space)
    rides_profile.png    each slide's height along it, and how fast a rider goes (from rides_gen.track)
    rides_models.png     the carousel's seahorses, the Rocking Whale (level and tipped), the jelly pad, the pole
    rides_carousel.png   the carousel as built: floor, pole, canopy (cut away) and the four seahorses

Run: python tools/preview_ocean_rides.py
"""
import copy
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from PIL import Image, ImageDraw  # noqa: E402

from ocean import blocks, rides_gen as G, rides_models as M, rides_plan as P  # noqa: E402
from ocean.restaurant_models import Scene, _label, _sheet  # noqa: E402
from ocean.common import hexc, shade  # noqa: E402

OUT = pathlib.Path(__file__).parent.parent / "OceanAddon" / "design"


def flat(c):
    return lambda face, x, y, w, h: shade(c, -18) if face != "top" else c


def slide_cubes(key):
    """Every box of a slide, in plan pixels (x along the plan's x, z along its z, y up)."""
    where, info = P.pieces(key)
    length = P.line_length(next(iter(P.SLIDES[key]["lines"].values())))
    cubes = []
    for (x, y, z), name in where.items():
        for u0, u1, w0, w1, b, t, kind, s in info[name]["boxes"]:
            cubes.append({"origin": (x * 16 + u0, y * 16 + b, z * 16 + w0), "size": (u1 - u0, t - b, w1 - w0),
                          "paint": M.piece_paint(key, kind, s, length)})
    return cubes


def block_cubes(cells):
    return [{"origin": (x * 16, y * 16, z * 16), "size": (16, 16, 16), "paint": flat(hexc(c))} for x, y, z, c in cells]


def scene_of(cubes, yaw, pitch, zoom, centre, size=(520, 400)):
    img, _, _ = blocks.texture(cubes, width=256)
    sc = Scene(yaw=yaw, pitch=pitch, zoom=zoom, size=size, centre=centre)
    sc.boxes(cubes, img)
    return sc.draw()


def draw_slides():
    # the smooth slide, with the tower it starts from and the mat it lands on
    little = slide_cubes("little")
    around = [(x, y, z, "e8463c" if (x + z) % 2 else "ffd23f") for x in (-12, -11) for z in (21, 22) for y in (1, 2)]
    around += [(x, 0, z, "c9b08a") for x in range(-18, -10) for z in (20, 21, 22)]
    mat = [{"origin": (x * 16, 16, z * 16), "size": (16, 1, 16), "paint": flat(hexc("ffffff") if x == -17 else hexc("ffd8e8"))}
           for x in (-18, -17, -16) for z in (21, 22)]
    cubes = little + block_cubes(around) + mat
    shift = lambda cs, dx, dy, dz: [dict(c, origin=(c["origin"][0] + dx, c["origin"][1] + dy, c["origin"][2] + dz)) for c in cs]
    centre = (14.5 * 16, -2 * 16, -21.5 * 16)
    pics = []
    for yaw, pitch in ((-35, 25), (40, 20), (0, 0)):
        pics.append(_label(scene_of(shift(copy.deepcopy(cubes), *centre), yaw, pitch, 3.2, (0.5, 0.6)),
                           f"smooth slide (yaw {yaw}, pitch {pitch})"))
    # the Giant Slide with its deck
    giant = slide_cubes("giant")
    deck = [(x, 0, z, "8a6a48") for x0, x1, z0, z1 in P.ANNEX for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)]
    wall = [(x, y, 23, "9fc7e0") for x in range(-22, -11) for y in range(0, 7) if (x, y) not in ((-17, 1), (-17, 2))]
    gcubes = giant + block_cubes(deck) + block_cubes(wall)
    gcentre = (17 * 16, -4 * 16, -25 * 16)
    for yaw, pitch in ((150, 30), (-150, 30), (180, 22)):     # (from the sea: the wall is behind the slide)
        pics.append(_label(scene_of(shift(copy.deepcopy(gcubes), *gcentre), yaw, pitch, 1.9, (0.5, 0.58)),
                           f"Giant Slide (yaw {yaw}, pitch {pitch})"))
    _sheet(pics, 3).save(OUT / "rides_slides.png")


def draw_profile():
    W, H = 1040, 560
    img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    for row, key in enumerate(("little", "giant")):
        slide = P.SLIDES[key]
        line = next(iter(slide["lines"].values()))
        total = max(P.line_length(line), slide["ride_to"])
        pts, speeds = G.track(key, next(iter(slide["lines"])))
        top = row * 280
        # left: the height along the slide (the curve) and the rider's places, one dot a tick
        x0, y0, w, h = 40, top + 30, 440, 220
        d.text((x0, top + 8), f"{key}: height along the slide (dots: the rider, one a tick)", fill=(0, 0, 0))
        d.rectangle([x0, y0, x0 + w, y0 + h], outline=(180, 180, 180))
        hmax = slide["keys"][0][1] + 0.5
        X = lambda s: x0 + w * s / total
        Y = lambda v: y0 + h - h * v / hmax
        d.line([(X(s / 50), Y(P.height_at(slide["keys"], s / 50))) for s in range(int(total * 50) + 1)], fill=(230, 120, 30), width=3)
        for s0, s1 in [G.TURN] if key == "giant" else []:
            d.rectangle([X(s0), y0 + h - 4, X(s1), y0 + h], fill=(120, 160, 255))
        acc = 0.0
        prev = None
        for p in pts:
            if prev:
                acc += math.hypot(p[0] - prev[0], p[2] - prev[2])
            prev = p
            s = slide["ride_from"] + acc
            d.ellipse([X(s) - 2, Y(p[1]) - 2, X(s) + 2, Y(p[1]) + 2], fill=(40, 90, 200))
        for v in range(int(hmax) + 1):
            d.text((x0 - 14, Y(v) - 5), str(v), fill=(90, 90, 90))
        # right: speed against time
        x1 = 560
        d.text((x1, top + 8), f"{key}: speed (blocks a second) against time - {len(pts) / 20:.2f} s, top {max(speeds):.1f}", fill=(0, 0, 0))
        d.rectangle([x1, y0, x1 + w, y0 + h], outline=(180, 180, 180))
        vmax = 8.0
        tmax = max(5.0, len(pts) / 20)
        d.line([(x1 + w * (i / 20) / tmax, y0 + h - h * v / vmax) for i, v in enumerate(speeds)], fill=(200, 40, 80), width=3)
        for v in range(0, 9, 2):
            d.text((x1 - 14, y0 + h - h * v / vmax - 5), str(v), fill=(90, 90, 90))
        for t in range(int(tmax) + 1):
            d.text((x1 + w * t / tmax - 3, y0 + h + 4), f"{t}s", fill=(90, 90, 90))
    img.save(OUT / "rides_profile.png")


def bones_of(model):
    bones = copy.deepcopy(model["bones"])
    for b in bones:
        b.setdefault("rotation", [0, 0, 0])
    return bones


def model_pic(model, pose, yaw, text, zoom=9.0, centre=(0.5, 0.75), extra=None):
    m = copy.deepcopy(model)
    _, img = M.geometry("geometry.preview", m)
    sc = Scene(yaw=yaw, pitch=18, zoom=zoom, size=(300, 300), centre=centre)
    sc.model(bones_of(m), img, pose)
    if extra:
        cubes, image, offset = extra
        sc.boxes(cubes, image, offset=offset)
    return _label(sc.draw(), text)


def draw_models():
    pics = []
    for i, c in enumerate(M.SEAHORSE_COLOURS):
        pics.append(model_pic(M.seahorse(c), {}, -50 + i * 40, f"seahorse {i}", zoom=6.0, centre=(0.5, 0.82)))
    w = M.whale()
    for pitch in (0, M.__dict__.get("ROCK", 14), -14):
        pics.append(model_pic(w, {"pitch": {"rotation": (pitch, 0, 0)}}, -60, f"Rocking Whale, tipped {pitch}", zoom=8.0))
    pics.append(model_pic(w, {}, 150, "Rocking Whale from behind", zoom=8.0))
    pad = M.pad_boxes()
    img, _, _ = blocks.texture(pad)
    sc = Scene(yaw=-35, pitch=30, zoom=8.0, size=(300, 300), centre=(0.5, 0.6))
    for dx in (-16, 0, 16):
        for dz in (-16, 0, 16):
            sc.boxes(pad, img, offset=(dx, 0, dz))
    pics.append(_label(sc.draw(), "Jelly Trampoline pads (3 x 3)"))
    pole = M.pole_boxes()
    img, _, _ = blocks.texture(pole)
    sc = Scene(yaw=-35, pitch=20, zoom=4.0, size=(300, 300), centre=(0.5, 0.85))
    for y in range(4):
        sc.boxes(pole, img, offset=(0, y * 16, 0))
    pics.append(_label(sc.draw(), "carousel pole (4 blocks)"))
    _sheet(pics, 5).save(OUT / "rides_models.png")


def draw_carousel():
    C = P.CAROUSEL
    cx, cz = C["centre"]
    floor = [(x, 6, z, "d6c2a0") for x in range(C["box"][0], C["box"][1] + 1) for z in range(C["box"][2], C["box"][3] + 1)]
    cubes = block_cubes(floor)
    for spec, x, y, z, *_ in P.RIDE_CAROUSEL:
        if isinstance(spec, str) and spec.endswith("carpet"):
            cubes.append({"origin": (x * 16, y * 16, z * 16), "size": (16, 1, 16),
                          "paint": flat(hexc("ffffff") if "white" in spec else hexc("7fc8f0"))})
    pole = M.pole_boxes()
    for y in range(7, 11):
        for b in pole:
            cubes.append(dict(b, origin=(b["origin"][0] + (C["pole"][0] * 16 + 8), b["origin"][1] + y * 16, b["origin"][2] + (C["pole"][1] * 16 + 8))))
    # (half the canopy, cut away so the seahorses show)
    for spec, x, y, z, *_ in P.RIDE_CAROUSEL:
        if isinstance(spec, str) and spec.endswith("wool") and z <= C["pole"][1]:
            cubes.append({"origin": (x * 16, y * 16, z * 16), "size": (16, 16, 16), "paint": flat(hexc("e8463c") if "red" in spec else hexc("fbfbf4"))})
    pics = []
    for angle in (0, 30):
        sc = Scene(yaw=-30, pitch=28, zoom=3.0, size=(520, 420), centre=(0.5, 0.7))
        img, _, _ = blocks.texture(cubes, width=256)
        off = (-cx * 16, -7 * 16, -cz * 16)
        sc.boxes([dict(c) for c in cubes], img, offset=off)
        for i, colours in enumerate(M.SEAHORSE_COLOURS):
            a = math.radians(angle + i * 90)
            bob = math.sin(math.radians(angle * 3 + i * 90)) * G.R["BOB"]
            px, pz = C["radius"] * math.cos(a) * 16, C["radius"] * math.sin(a) * 16
            m = M.seahorse(colours)
            _, skin = M.geometry("geometry.preview", m)
            # the model's front is -z; it faces along the way round (-sin a, cos a)
            turn = math.degrees(math.atan2(math.sin(a), math.cos(a)))
            sc.model(bones_of(m), skin, {}, offset=(px, (C["base"] - 7 + bob) * 16, pz), turn=turn)
        pics.append(_label(sc.draw(), f"Seahorse Carousel, turned {angle} degrees"))
    _sheet(pics, 2).save(OUT / "rides_carousel.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    what = sys.argv[1:] or ["slides", "profile", "models", "carousel"]
    for w in what:
        globals()[f"draw_{w}"]()
        print("drew", w)
