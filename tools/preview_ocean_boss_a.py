"""Draws the part-A bosses (ocean/boss_models_a.py: Big Pinch the crab, Old Gnasher the shark) without the game:
side, three-quarter and top views of the rest pose and of each animation's key pose, with their real skins. The
poses are baked by working out the animations' Molang (sines of q.life_time / q.anim_time) and keyframes in Python.
Also checks the models (animated bones exist and have no rest rotation, texture size, cube counts).

Usage: python tools/preview_ocean_boss_a.py <out_folder>     -> <out_folder>/boss_crab_preview.png, boss_shark_preview.png
"""
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import bosses_gen  # noqa: E402
from ocean import blocks  # noqa: E402
from ocean.boss_models_a import MODELS  # noqa: E402

# (label, animation or None for the rest pose, time in seconds)
POSES = {
    "boss_crab": [("rest", None, 0), ("idle (a snap)", "idle", 16.1), ("walk", "walk", 0.2),
                  ("pinch_windup (end)", "pinch_windup", 0.8), ("pinch (snapped)", "pinch", 0.4),
                  ("slam_windup (end)", "slam_windup", 1.5), ("slam (end)", "slam", 0.5), ("tired", "tired", 1.0),
                  ("spit", "spit", 0.3), ("spin", "spin", 0.06)],
    "boss_shark": [("rest", None, 0), ("swim", "swim", 0.6), ("windup (end)", "windup", 1.2),
                   ("charge", "charge", 0.15), ("tired", "tired", 1.0), ("swipe (mid whip)", "swipe", 0.3),
                   ("whirl", "whirl", 0.2)],
}
VIEWS = {"boss_crab": ("side", "three_quarter", "front", "top"), "boss_shark": ("side", "three_quarter", "top")}
CELL = {"boss_crab": (330, 270), "boss_shark": (480, 270)}
TURN_TOP = {"boss_shark"}     # long bosses: their top view is turned on its side
ZOOM = {"boss_crab": 2.9, "boss_shark": 2.4}


# ---------------------------------------------------------------- Molang and keyframes
def molang(expr, t):
    if isinstance(expr, (int, float)):
        return float(expr)
    e = expr.replace("q.life_time", "_t").replace("q.anim_time", "_t")
    e = e.replace("math.sin", "_sin").replace("math.cos", "_cos").replace("math.max", "max").replace("math.min", "min")
    e = e.replace("math.abs", "abs")
    if re.search(r"[a-zA-Z_]+\.", e):
        raise ValueError(f"can't work out Molang: {expr}")
    return float(eval(e, {"_sin": lambda d: math.sin(math.radians(d)), "_cos": lambda d: math.cos(math.radians(d)),
                          "max": max, "min": min, "abs": abs, "_t": t}))


def channel(value, t):
    """A bone channel (a [x, y, z] list or a keyframe dict) at time t -> [x, y, z]."""
    if isinstance(value, dict):
        frames = sorted((float(k), v) for k, v in value.items())
        if t <= frames[0][0]:
            return [molang(v, t) for v in frames[0][1]]
        for (t0, v0), (t1, v1) in zip(frames, frames[1:]):
            if t0 <= t <= t1:
                a = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
                return [molang(x, t) * (1 - a) + molang(y, t) * a for x, y in zip(v0, v1)]
        return [molang(v, t) for v in frames[-1][1]]
    if isinstance(value, (int, float, str)):
        v = molang(value, t)
        return [v, v, v]
    return [molang(v, t) for v in value]


def pose_of(anim, t):
    """-> {bone: (rotation, position)}"""
    out = {}
    for bone, ch in anim["bones"].items():
        rot = channel(ch["rotation"], t) if "rotation" in ch else [0, 0, 0]
        pos = channel(ch["position"], t) if "position" in ch else [0, 0, 0]
        out[bone] = (rot, pos)
    return out


# ---------------------------------------------------------------- bones for the picture maker
def render_bones(model, pose):
    """The model's bones, posed. A turned cube becomes a little bone of its own (the picture maker only turns
    bones). A bone's position offset moves it and everything under it."""
    bones = model["bones"]
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b["name"])
    shift = {b["name"]: [0.0, 0.0, 0.0] for b in bones}

    def push(name, d):
        shift[name] = [shift[name][i] + d[i] for i in range(3)]
        for k in kids.get(name, []):
            push(k, d)
    for name, (rot, pos) in pose.items():
        if any(pos):
            push(name, pos)
    out = []
    for b in bones:
        d = shift[b["name"]]
        mv = lambda p: [p[i] + d[i] for i in range(3)]
        rot = [a + e for a, e in zip(b.get("rotation", [0, 0, 0]), pose.get(b["name"], ([0, 0, 0], 0))[0])]
        bone = {"name": b["name"], "parent": b.get("parent"), "pivot": mv(b["pivot"]), "rotation": rot, "cubes": []}
        out.append(bone)
        for i, c in enumerate(b["cubes"]):
            cube = {"origin": mv(c["origin"]), "size": [max(v, 0.01) for v in c["size"]], "uv": c["uv"]}
            if "rotation" in c:
                out.append({"name": f"{b['name']}#{i}", "parent": b["name"], "pivot": mv(c["pivot"]),
                            "rotation": c["rotation"], "cubes": [cube]})
            else:
                bone["cubes"].append(cube)
    return out


# ---------------------------------------------------------------- checks
def check(key, model, image):
    names = {b["name"]: b for b in model["bones"]}
    problems = []
    for an, body in model["anims"].items():
        for bone in body["bones"]:
            if bone not in names:
                problems.append(f"{an}: no bone {bone}")
            elif names[bone].get("rotation"):
                problems.append(f"{an}: {bone} has a rest rotation")
        for t in [i * 0.05 for i in range(40)]:
            pose_of(body, t)               # (all the Molang can be worked out)
    for b in model["bones"]:
        for c in b["cubes"]:
            w, d = (math.ceil(c["size"][i]) for i in (0, 2))
            if 2 * (w + d) > image.width:
                problems.append(f"{b['name']}: a box too wide for the texture ({c['size']})")
    cubes = sum(len(b["cubes"]) for b in model["bones"])
    print(f"{key}: {cubes} cubes, {len(model['bones'])} bones, texture {image.width} x {image.height}, "
          f"animations {sorted(model['anims'])}")
    for p in problems:
        print("  PROBLEM:", p)
    return problems


def sheet(key, out_dir):
    model = MODELS[key]()
    cubes = [c for b in model["bones"] for c in b["cubes"]]
    image, w, h = blocks.texture(cubes)
    check(key, model, image)
    cw, chh = CELL[key]
    views = VIEWS[key]
    rows = POSES[key]
    pic = Image.new("RGBA", (cw * len(views) + 20, (chh + 18) * len(rows) + 10), (60, 110, 150, 255))
    d = ImageDraw.Draw(pic)
    for r, (label, anim, t) in enumerate(rows):
        pose = pose_of(model["anims"][anim], t) if anim else {}
        bones = render_bones(model, pose)
        y = r * (chh + 18)
        d.text((6, y + 2), f"{key}: {label}" + (f"  (t = {t})" if anim else ""), fill=(255, 255, 255, 255))
        for i, view in enumerate(views):
            if view == "top" and key in TURN_TOP:
                # a long boss: draw the top view tall and turn it on its side (head to the left, like the side view)
                img = bosses_gen.render(bones, image, view=view, size=(chh, cw), zoom=ZOOM[key], ground=0.5)
                img = img.transpose(Image.ROTATE_270)
            else:
                ground = 0.5 if view == "top" else 0.8
                img = bosses_gen.render(bones, image, view=view, size=(cw, chh), zoom=ZOOM[key], ground=ground)
            pic.paste(img, (10 + i * cw, y + 16))
    out = Path(out_dir) / f"{key}_preview.png"
    pic.save(out)
    image.save(Path(out_dir) / f"{key}_skin.png")
    print("wrote", out)
    return out


def main(out_dir):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    keys = sys.argv[2:] or list(MODELS)
    for key in keys:
        sheet(key, out_dir)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
