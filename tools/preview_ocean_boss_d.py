"""Draws the ghost ship boss "The Foggy Dutchman" (tools/ocean/boss_models_d.py) at rest and in the key poses of its
animations (each pose baked by working out the animation's bone turns, moves and scales at one moment), with the
sea's surface drawn on the side views, and checks the model (animated bones exist and have no rest turn, the Molang
works out, cube count, texture size, GLOW matches the skin).

Usage: python tools/preview_ocean_boss_d.py <out_folder> [<scratch_folder>] [--only <pose label part>]
   -> <out_folder>/boss_ship_preview.png (the overview); the bigger sheets (boss_ship_surface.png,
      boss_ship_deep.png, boss_ship_skin.png) go to <scratch_folder> (or <out_folder> if none is given)
"""
import copy
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import bosses_gen  # noqa: E402
from ocean import blocks  # noqa: E402
from ocean.boss_models_d import MODELS, GLOW, TEXTURE_WIDTH, WL, PORT_Z, HW_MID, ROLL_OUT  # noqa: E402
from preview_ocean_dive import bones_for_render, solid  # noqa: E402
from preview_ocean_boss_b import molang, channel, pose_of, bake as _bake  # noqa: E402,F401  (the Kraken's pose maths)


def bake(bones, pose):
    """The Kraken preview's bake, but first unshares the pivot lists: bones_for_render gives a turned cube's bone and
    the cube itself the SAME pivot list, so a big move (the ship sinking 208 px) would move those pieces twice."""
    bones = copy.deepcopy(bones)
    for b in bones:
        b["pivot"] = list(b["pivot"])
        for c in b["cubes"]:
            for k in ("origin", "pivot"):
                if k in c:
                    c[k] = list(c[k])
    return _bake(bones, pose)

KEY = "boss_ship"
_face_frames = bosses_gen.face_frames


def _frames_keeping_skin(c):
    """A scaled box keeps its skin: lay its faces out with the size it had before the scale."""
    return _face_frames(dict(c, size=c["uv_size"])) if "uv_size" in c else _face_frames(c)


bosses_gen.face_frames = _frames_keeping_skin


# ---------------------------------------------------------------- the model as the game gets it
def build():
    model = MODELS[KEY]()
    cubes = [cu for b in model["bones"] for cu in b["cubes"]]
    image, width, height = blocks.texture(cubes, width=TEXTURE_WIDTH[KEY])
    bones = []
    for b in model["bones"]:
        out = {k: v for k, v in b.items() if k != "cubes"}
        out["cubes"] = [dict({"origin": cu["origin"], "size": cu["size"], "uv": cu["uv"]},
                             **({"rotation": cu["rotation"], "pivot": cu["pivot"]} if "rotation" in cu else {}))
                        for cu in b["cubes"]]
        bones.append(out)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ocean.{KEY}", "texture_width": width, "texture_height": height},
        "bones": bones}]}
    return geo, image, model


# ---------------------------------------------------------------- pictures
def picture(bones, image, view, size, zoom, ground, turns, sea=WL):
    for b in bones:
        b.setdefault("rotation", [0, 0, 0])
        b.setdefault("parent", None)
    pic = bosses_gen.render(bones, image, view=view, size=size, zoom=zoom, pose=turns, ground=ground)
    if view == "side" and sea is not None:
        y = size[1] * ground - sea * zoom
        over = Image.new("RGBA", size, (0, 0, 0, 0))
        d = ImageDraw.Draw(over)
        d.rectangle([0, y, size[0], size[1]], fill=(40, 110, 200, 70))
        d.line([(0, y), (size[0], y)], fill=(30, 80, 200, 255), width=2)
        pic = Image.alpha_composite(pic, over)
    return pic


def sheet(built, poses, views, height, zoom, ground, per_row):
    geo, image, model = built
    image = solid(image)
    base = bones_for_render(geo)
    widths = {"side": 340, "front": 170, "three_quarter": 320, "back_quarter": 320}
    blocks_ = []
    for label, anim, t in poses:
        if anim is None:
            bones, turns = copy.deepcopy(base), {}
        else:
            bones, turns = bake(base, pose_of(model["anims"][anim], t))
        row = Image.new("RGBA", (sum(widths[v] for v in views), height + 16), (255, 255, 255, 255))
        x = 0
        for v in views:
            size = (widths[v], height)
            row.paste(picture(copy.deepcopy(bones), image, v, size, zoom, ground, turns), (x, 16))
            x += size[0]
        ImageDraw.Draw(row).text((4, 2), label, fill=(0, 0, 0, 255))
        blocks_.append(row)
    w, h = blocks_[0].size
    rows = (len(blocks_) + per_row - 1) // per_row
    out = Image.new("RGBA", (w * per_row + 4 * (per_row - 1), rows * (h + 4)), (90, 90, 100, 255))
    for n, b in enumerate(blocks_):
        out.paste(b, ((n % per_row) * (w + 4), (n // per_row) * (h + 4)))
    return out


# poses that stay near the surface, and the ones that go deep (they need a tall picture)
SURFACE = [("rest", None, 0), ("sail 0.0 s", "sail", 0.0), ("sail 2.4 s", "sail", 2.4),
           ("aim 0.25 s (lids opening)", "aim", 0.25), ("aim 1.0 s (ready)", "aim", 1.0),
           ("fire 0.05 s (kick)", "fire", 0.05), ("fire 0.5 s (end)", "fire", 0.5),
           ("tired 0 s", "tired", 0.0), ("tired 3 s", "tired", 3.0), ("rise 1.2 s (end)", "rise", 1.2)]
DEEP = [("sink 0.55 s", "sink", 0.55), ("sink 1.0 s", "sink", 1.0), ("sink 1.5 s (end)", "sink", 1.5),
        ("under", "under", 1.0), ("rise 0.15 s", "rise", 0.15), ("rise 0.4 s", "rise", 0.4),
        ("rise 0.55 s (overshoot)", "rise", 0.55), ("rise 0.75 s (crash)", "rise", 0.75)]
OVERVIEW = [("rest", None, 0), ("aim 1.0 s: lids open, cannons out", "aim", 1.0),
            ("fire 0.05 s: the kick", "fire", 0.05), ("tired: listing, sails limp", "tired", 0.0),
            ("sink 1.0 s", "sink", 1.0), ("rise 0.55 s: overshoot", "rise", 0.55)]


# ---------------------------------------------------------------- checks
def check(built):
    geo, image, model = built
    bones = {b["name"]: b for b in model["bones"]}
    problems = []
    for name, anim in model["anims"].items():
        for b in anim["bones"]:
            if b not in bones:
                problems.append(f"{name}: no bone {b}")
            elif bones[b].get("rotation"):
                problems.append(f"{name}: {b} has a rest rotation")
        for b, chans in anim["bones"].items():
            for c, v in chans.items():
                for t in (0.0, 0.33, 1.7):
                    channel(v, t)
    for want in ("sail", "aim", "fire", "sink", "under", "rise", "tired"):
        if want not in model["anims"]:
            problems.append(f"no animation {want}")
    cubes = [cu for b in model["bones"] for cu in b["cubes"]]
    for cu in cubes:
        w = 2 * (math.ceil(cu["size"][0]) + math.ceil(cu["size"][2]))
        if w > TEXTURE_WIDTH[KEY]:
            problems.append(f"box {cu['origin']} {cu['size']} too wide for the texture ({w})")
    glow = any(0 < a < 8 for *_, a in image.getdata())
    clear = sum(1 for *_, a in image.getdata() if a == 0)
    print(f"{KEY}: {len(cubes)} cubes, {len(model['bones'])} bones, texture {image.width} x {image.height}, "
          f"glow pixels: {glow} (GLOW says {GLOW[KEY]}), anims: "
          + ", ".join(f"{n}({a.get('animation_length', 'loop')})" for n, a in model["anims"].items()))
    if image.height > 1024:
        problems.append(f"texture is {image.height} high (want at most 1024)")
    # the ship's size, and where the cannon muzzles end up when rolled out
    xs = [v for cu in cubes for v in (cu["origin"][0], cu["origin"][0] + cu["size"][0])]
    ys = [v for cu in cubes for v in (cu["origin"][1], cu["origin"][1] + cu["size"][1])]
    zs = [v for cu in cubes for v in (cu["origin"][2], cu["origin"][2] + cu["size"][2])]
    print(f"  extent x {min(xs)} .. {max(xs)}, y {min(ys)} .. {max(ys)}, z {min(zs)} .. {max(zs)}")
    pose = pose_of(model["anims"]["aim"], 1.0)
    rb, _ = bake(bones_for_render(geo), pose)
    for side in ("r", "l"):
        b = next(b for b in rb if b["name"] == f"cannons_{side}")
        ends = sorted({round(c["origin"][0] if side == "r" else c["origin"][0] + c["size"][0], 2) for c in b["cubes"]})
        mz = sorted({round(c["origin"][2] + c["size"][2] / 2, 1) for c in b["cubes"]})
        print(f"  cannons_{side} rolled out: muzzle x {ends[0] if side == 'r' else ends[-1]}, z {mz}")
    for p in problems:
        print("  PROBLEM:", p)
    return not problems and glow == GLOW[KEY]


def main(args):
    only = None
    if "--only" in args:
        i = args.index("--only")
        only = args[i + 1]
        args = args[:i] + args[i + 2:]
    out = Path(args[0] if args else ".")
    extra = Path(args[1]) if len(args) > 1 else out
    out.mkdir(parents=True, exist_ok=True)
    extra.mkdir(parents=True, exist_ok=True)
    built = build()
    ok = check(built)
    solid(built[1]).save(extra / "boss_ship_skin.png")
    if only:
        poses = [p for p in SURFACE + DEEP if only in p[0]]
        deep = any(p in DEEP for p in poses)
        img = sheet(built, poses, ["side", "front", "three_quarter"], 640 if deep else 330, 1.25 if not deep else 1.2,
                    0.42 if deep else 0.8, 1)
        img.save(extra / "boss_ship_only.png")
        print("wrote", extra / "boss_ship_only.png", "| checks", "OK" if ok else "FAILED")
        return
    surf = sheet(built, SURFACE, ["side", "front", "three_quarter", "back_quarter"], 330, 1.25, 0.8, 2)
    surf.save(extra / "boss_ship_surface.png")
    deep = sheet(built, DEEP, ["side", "front", "three_quarter"], 640, 1.2, 0.42, 2)
    deep.save(extra / "boss_ship_deep.png")
    over = sheet(built, OVERVIEW, ["side", "front", "three_quarter"], 330, 1.25, 0.8, 2)
    over.save(out / "boss_ship_preview.png")
    print("wrote", out / "boss_ship_preview.png", "| checks", "OK" if ok else "FAILED")


if __name__ == "__main__":
    main(sys.argv[1:])
