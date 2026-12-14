"""Draws the Kraken boss (tools/ocean/boss_models_b.py): its head and one arm, at rest and in the key poses of
their animations (each pose baked by working out the animation's bone turns, moves and scales at one moment),
and checks the models (animated bones exist and have no rest turn, cube counts, texture sizes).

Usage: python tools/preview_ocean_boss_b.py <out_folder>
   -> <out_folder>/boss_kraken_preview.png (both models), boss_kraken_head.png, kraken_arm.png
"""
import copy
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import bosses_gen  # noqa: E402
from ocean import blocks  # noqa: E402
from ocean.boss_models_b import MODELS, GLOW, TEXTURE_WIDTH  # noqa: E402
from preview_ocean_dive import bones_for_render, solid  # noqa: E402

SEA = {"boss_kraken": 80, "kraken_arm": 64}      # where the sea's surface is, in model pixels (drawn on side views)

_face_frames = bosses_gen.face_frames


def _frames_keeping_skin(c):
    """A scaled box keeps its skin: lay its faces out with the size it had before the scale."""
    return _face_frames(dict(c, size=c["uv_size"])) if "uv_size" in c else _face_frames(c)


bosses_gen.face_frames = _frames_keeping_skin


# ---------------------------------------------------------------- the model as the game gets it
def build(key):
    """-> (geometry json, texture, model) like dive_gen.model_of, but with the wide texture the boss needs."""
    model = MODELS[key]()
    cubes = [cu for b in model["bones"] for cu in b["cubes"]]
    image, width, height = blocks.texture(cubes, width=TEXTURE_WIDTH[key])
    bones = []
    for b in model["bones"]:
        out = {k: v for k, v in b.items() if k != "cubes"}
        out["cubes"] = [dict({"origin": cu["origin"], "size": cu["size"], "uv": cu["uv"]},
                             **({"rotation": cu["rotation"], "pivot": cu["pivot"]} if "rotation" in cu else {}))
                        for cu in b["cubes"]]
        bones.append(out)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ocean.{key}", "texture_width": width, "texture_height": height},
        "bones": bones}]}
    return geo, image, model


# ---------------------------------------------------------------- working out an animation at one moment
def molang(v, t):
    """The value of a number or a simple Molang string (math.sin/cos in degrees, q.life_time / q.anim_time)."""
    if isinstance(v, (int, float)):
        return float(v)
    ns = {"M_sin": lambda d: math.sin(math.radians(d)), "M_cos": lambda d: math.cos(math.radians(d)),
          "M_abs": abs, "M_max": max, "M_min": min, "Q_life_time": t, "Q_anim_time": t}
    return float(eval(v.replace("math.", "M_").replace("q.", "Q_"), {"__builtins__": {}}, ns))


def vec(v, t):
    if isinstance(v, (list, tuple)):
        return [molang(x, t) for x in v]
    x = molang(v, t)
    return [x, x, x]


def channel(ch, t):
    if not isinstance(ch, dict):
        return vec(ch, t)
    times = sorted(ch, key=float)
    if t <= float(times[0]):
        return vec(ch[times[0]], t)
    for a, b in zip(times, times[1:]):
        if t <= float(b):
            k = (t - float(a)) / (float(b) - float(a))
            va, vb = vec(ch[a], t), vec(ch[b], t)
            return [x + (y - x) * k for x, y in zip(va, vb)]
    return vec(ch[times[-1]], t)


def pose_of(anim, t):
    """-> {bone: {"rotation": [...], "position": [...], "scale": [...]}} at time t."""
    return {b: {c: channel(v, t) for c, v in chans.items()} for b, chans in anim["bones"].items()}


def bake(bones, pose):
    """Moves and scales from the pose put straight into the boxes (the picture maker only turns bones); returns
    (bones, extra turns for the picture maker)."""
    bones = copy.deepcopy(bones)
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b)

    def subtree(b):
        out = [b]
        for k in kids.get(b["name"], []):
            out += subtree(k)
        return out

    depth = {}
    by = {b["name"]: b for b in bones}
    for b in bones:
        d, p = 0, b.get("parent")
        while p:
            d, p = d + 1, by[p].get("parent")
        depth[b["name"]] = d
    for name in sorted(pose, key=lambda n: -depth.get(n, 0)):
        if name not in by:
            continue
        ch = pose[name]
        piv = list(by[name]["pivot"])
        s = ch.get("scale")
        mv = ch.get("position")
        for b in subtree(by[name]):
            pts = [b["pivot"]] + [c["origin"] for c in b["cubes"]] + [c["pivot"] for c in b["cubes"] if "pivot" in c]
            if s:
                for p in pts:
                    for i in range(3):
                        p[i] = piv[i] + s[i] * (p[i] - piv[i])
                for c in b["cubes"]:
                    c.setdefault("uv_size", list(c["size"]))      # (the skin stays the same: see face_frames below)
                    c["size"] = [c["size"][i] * s[i] for i in range(3)]
            if mv:
                for p in pts:
                    for i in range(3):
                        p[i] += (-mv[0] if i == 0 else mv[i])     # (the game's animation x is mirrored)
    turns = {n: tuple(ch["rotation"]) for n, ch in pose.items() if "rotation" in ch}
    return bones, turns


# ---------------------------------------------------------------- pictures
def picture(bones, image, view, size, zoom, ground, turns, sea=None):
    for b in bones:                       # (the picture maker wants every key)
        b.setdefault("rotation", [0, 0, 0])
        b.setdefault("parent", None)
    pic = bosses_gen.render(bones, image, view=view, size=size, zoom=zoom, pose=turns, ground=ground)
    if sea is not None and view == "side":
        y = size[1] * ground - sea * zoom
        over = Image.new("RGBA", size, (0, 0, 0, 0))
        d = ImageDraw.Draw(over)
        d.rectangle([0, y, size[0], size[1]], fill=(40, 110, 200, 60))
        d.line([(0, y), (size[0], y)], fill=(30, 80, 200, 255), width=2)
        pic = Image.alpha_composite(pic, over)
    return pic


def sheet(key, poses, views, cell, zoom, ground, per_row):
    geo, image, model = build(key)
    image = solid(image)
    base = bones_for_render(geo)
    blocks_ = []
    for label, anim, t in poses:
        if anim is None:
            bones, turns = copy.deepcopy(base), {}
        else:
            bones, turns = bake(base, pose_of(model["anims"][anim], t))
        row = Image.new("RGBA", (sum(c[0] for c in cell.values()) if isinstance(cell, dict) else cell[0] * len(views),
                                 (cell[views[0]][1] if isinstance(cell, dict) else cell[1]) + 16), (255, 255, 255, 255))
        x = 0
        for v in views:
            size = cell[v] if isinstance(cell, dict) else cell
            row.paste(picture(copy.deepcopy(bones), image, v, size, zoom, 0.5 if v == "top" else ground, turns,
                              SEA[key]), (x, 16))
            x += size[0]
        ImageDraw.Draw(row).text((4, 2), f"{key}: {label}", fill=(0, 0, 0, 255))
        blocks_.append(row)
    w, h = blocks_[0].size
    rows = (len(blocks_) + per_row - 1) // per_row
    out = Image.new("RGBA", (w * per_row + 4 * (per_row - 1), rows * (h + 4)), (90, 90, 100, 255))
    for n, b in enumerate(blocks_):
        out.paste(b, ((n % per_row) * (w + 4), (n // per_row) * (h + 4)))
    return out, image


KRAKEN_POSES = [("rest", None, 0), ("idle", "idle", 1.3), ("rise 1.3 s (overshoot)", "rise", 1.3),
                ("roar 0.45 s", "roar", 0.45), ("ink 0.3 s (squeeze)", "ink", 0.3), ("ink 0.45 s (puff)", "ink", 0.45),
                ("dizzy", "dizzy", 0.7), ("roar end", "roar", 1.2)]
ARM_POSES = [("rest", None, 0), ("rise 0.55 s", "rise", 0.55), ("sway", "sway", 0.0), ("sway", "sway", 2.0),
             ("windup end", "windup", 1.0), ("slam 0.12 s", "slam", 0.12), ("slam end", "slam", 0.4),
             ("recover 0.3 s", "recover", 0.3), ("sink 0.3 s", "sink", 0.3), ("sink 0.6 s", "sink", 0.6)]


# ---------------------------------------------------------------- checks
def check(key):
    geo, image, model = build(key)
    bones = {b["name"]: b for b in model["bones"]}
    problems = []
    for name, anim in model["anims"].items():
        for b in anim["bones"]:
            if b not in bones:
                problems.append(f"{key}.{name}: no bone {b}")
            elif bones[b].get("rotation"):
                problems.append(f"{key}.{name}: {b} has a rest rotation")
        for b, chans in anim["bones"].items():
            for c, v in chans.items():
                for t in (0.0, 0.33, 1.7):
                    channel(v, t)                       # (does the Molang work out?)
    cubes = sum(len(b["cubes"]) for b in model["bones"])
    glow = any(0 < a < 8 for *_, a in image.getdata())
    used = max(cu["uv"][1] + math.ceil(cu["size"][1]) + math.ceil(cu["size"][2])
               for b in model["bones"] for cu in b["cubes"])
    print(f"{key}: {cubes} cubes, {len(model['bones'])} bones, texture {image.width} x {image.height} ({used} rows used), "
          f"glow pixels: {glow} (GLOW says {GLOW[key]}), anims: "
          + ", ".join(f"{n}({a.get('animation_length', 'loop')})" for n, a in model["anims"].items()))
    for p in problems:
        print("  PROBLEM:", p)
    return not problems and glow == GLOW[key]


def arm_reach():
    """Where the arm's top ends up when slammed: works the chain out by hand (model px)."""
    from ocean.boss_models_b import ARM_L, ARM_SLAMMED, ARM_WINDUP
    for name, angles in (("slam end", ARM_SLAMMED), ("windup", ARM_WINDUP)):
        y = z = a = 0.0
        pts = []
        for L, d in zip(ARM_L, angles):
            a += d
            y += L * math.cos(math.radians(a))
            z -= L * math.sin(math.radians(a))
            pts.append((round(z, 1), round(y, 1)))
        print(f"kraken_arm {name}: joints (z, y) {pts}")


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ok = all([check("boss_kraken"), check("kraken_arm")])
    arm_reach()
    head, head_skin = sheet("boss_kraken", KRAKEN_POSES, ["front", "three_quarter", "side"], (250, 250), 1.75, 0.82, 2)
    arm, arm_skin_ = sheet("kraken_arm", ARM_POSES, ["side", "three_quarter"], {"side": (330, 300), "three_quarter": (220, 300)},
                           1.85, 0.86, 2)
    head.save(out / "boss_kraken_head.png")
    arm.save(out / "kraken_arm.png")
    skins = Image.new("RGBA", (head_skin.width + arm_skin_.width + 10, max(head_skin.height, arm_skin_.height)), (90, 90, 100, 255))
    skins.paste(head_skin, (0, 0))
    skins.paste(arm_skin_, (head_skin.width + 10, 0))
    skins.save(out / "kraken_skins.png")
    w = max(head.width, arm.width)
    both = Image.new("RGBA", (w, head.height + arm.height + 8), (90, 90, 100, 255))
    both.paste(head, (0, 0))
    both.paste(arm, (0, head.height + 8))
    both.save(out / "boss_kraken_preview.png")
    print("wrote", out / "boss_kraken_preview.png", "| checks", "OK" if ok else "FAILED")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
