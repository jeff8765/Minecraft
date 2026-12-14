"""Draws the pufferfish boss, the boss shot and the ghost wisp (tools/ocean/boss_models_c.py) at rest and in the
key poses of their animations (each pose baked by working out the animation at one moment, as
preview_ocean_boss_b.py does), and checks the models (animated bones exist and have no rest turn, the Molang
works out, GLOW matches the skin, every box fits the texture width).

Usage: python tools/preview_ocean_boss_c.py <out_folder> [--all]
   -> <out_folder>/boss_puffer_preview.png (all three models); with --all also the skins and one sheet per model
"""
import copy
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import bosses_gen  # noqa: E402
from ocean import blocks  # noqa: E402
from ocean.boss_models_c import MODELS, GLOW, TEXTURE_WIDTH  # noqa: E402
from preview_ocean_boss_b import pose_of, channel, picture  # noqa: E402
from preview_ocean_dive import bones_for_render, solid  # noqa: E402

_rot = bosses_gen.model._rot


def world_points(bones, extra_rotation=None):
    """Like ants/model.world_points, but each bone also scales ("anim_scale") and moves ("anim_move") the way the
    game does it: scale and turn about the pivot, then move - and a parent's scale comes AFTER its children have
    turned (so a squashed body squashes its turned eyes too, which baking the scale into the boxes gets wrong)."""
    by_name = {b["name"]: b for b in bones}

    def place(b, p):
        while b:
            r = [a + e for a, e in zip(b["rotation"], (extra_rotation or {}).get(b["name"], (0, 0, 0)))]
            R, piv = _rot(*r), b["pivot"]
            s, mv = b.get("anim_scale", (1, 1, 1)), b.get("anim_move", (0, 0, 0))
            q = [(p[i] - piv[i]) * s[i] for i in range(3)]
            p = [sum(R[i][k] * q[k] for k in range(3)) + piv[i] + mv[i] for i in range(3)]
            b = by_name.get(b["parent"])
        return p

    out = []
    for b in bones:
        for c in b["cubes"]:
            o, s = c["origin"], c["size"]
            pts = [place(b, [o[0] + dx * s[0], o[1] + dy * s[1], o[2] + dz * s[2]])
                   for dx in (0, 1) for dy in (0, 1) for dz in (0, 1)]
            out.append((b, c, pts))
    return out


bosses_gen.model.world_points = world_points


def bake(bones, pose):
    """-> (bones carrying the pose's scales and moves, the pose's turns for the picture maker)."""
    bones = copy.deepcopy(bones)
    for b in bones:
        ch = pose.get(b["name"])
        if ch:
            if "scale" in ch:
                b["anim_scale"] = tuple(ch["scale"])
            if "position" in ch:
                m = ch["position"]
                b["anim_move"] = (-m[0], m[1], m[2])          # (the game's animation x is mirrored)
    return bones, {n: tuple(ch["rotation"]) for n, ch in pose.items() if "rotation" in ch}


def build(key):
    """-> (geometry json, texture, model) as boss_gen.model_of makes them."""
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


def sheet(key, poses, views, cell, zoom, ground, per_row):
    geo, image, model = build(key)
    image = solid(image)
    base = bones_for_render(geo)
    rows = []
    for label, anim, t in poses:
        if anim is None:
            bones, turns = copy.deepcopy(base), {}
        else:
            bones, turns = bake(base, pose_of(model["anims"][anim], t))
        row = Image.new("RGBA", (cell[0] * len(views), cell[1] + 16), (236, 242, 248, 255))
        for i, v in enumerate(views):
            row.paste(picture(copy.deepcopy(bones), image, v, cell, zoom, 0.5 if v == "top" else ground, turns),
                      (i * cell[0], 16))
        ImageDraw.Draw(row).text((4, 2), f"{key}: {label}", fill=(0, 0, 0, 255))
        rows.append(row)
    w, h = rows[0].size
    n = (len(rows) + per_row - 1) // per_row
    out = Image.new("RGBA", (w * per_row + 4 * (per_row - 1), n * (h + 4)), (90, 90, 100, 255))
    for k, r in enumerate(rows):
        out.paste(r, ((k % per_row) * (w + 4), (k // per_row) * (h + 4)))
    return out, image


PUFFER_POSES = [("rest", None, 0), ("swim", "swim", 1.3), ("aim 0.45 s (shiver)", "aim", 0.45),
                ("aim end", "aim", 0.9), ("shoot 0.07 s (recoil)", "shoot", 0.07), ("shoot end", "shoot", 0.4),
                ("puff 0.42 s (gulp)", "puff", 0.42), ("puff 0.58 s", "puff", 0.58), ("puff end", "puff", 1.3),
                ("burst 0.15 s (pop!)", "burst", 0.15), ("bounce", "bounce", 0.2), ("bounce", "bounce", 0.5),
                ("tired", "tired", 0.6), ("tired", "tired", 2.4)]
SHOT_POSES = [("spike", "spike", 0.3), ("ball", "ball", 0.0), ("ball", "ball", 0.5)]
WISP_POSES = [("float", "float", 0.3), ("float", "float", 1.1), ("pop 0.12 s", "pop", 0.12), ("pop 0.25 s", "pop", 0.25)]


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
            if key == "boss_shot" and b == "pitch":
                problems.append(f"{key}.{name}: animates the pitch bone (the generator's)")
        for b, chans in anim["bones"].items():
            for c, v in chans.items():
                for t in (0.0, 0.07, 0.33, 0.9, 1.7):
                    vals = channel(v, t)                    # (does the Molang work out?)
                    if len(vals) != 3 or any(math.isnan(x) for x in vals):
                        problems.append(f"{key}.{name}: {b}.{c} -> {vals}")
        if anim.get("loop") == "hold_on_last_frame" and "animation_length" not in anim:
            problems.append(f"{key}.{name}: one-shot without a length")
    # (every animation plays alone: each must set the same bones and channels, or a blend leaves a part behind)
    sets = {n: {(b, c) for b, chans in a["bones"].items() for c in chans} for n, a in model["anims"].items()}
    every = set().union(*sets.values())
    for n, s in sets.items():
        if s != every:
            problems.append(f"{key}.{n}: does not set {sorted(every - s)[:4]}...")
    for b in model["bones"]:
        for cu in b["cubes"]:
            w, d = (math.ceil(cu["size"][i]) for i in (0, 2))
            if 2 * (w + d) > image.width:
                problems.append(f"{key}: box {cu['size']} too wide for the texture")
    cubes = sum(len(b["cubes"]) for b in model["bones"])
    glow = any(0 < a < 8 for *_, a in image.getdata())
    print(f"{key}: {cubes} cubes, {len(model['bones'])} bones, texture {image.width} x {image.height}, "
          f"glow pixels: {glow} (GLOW says {GLOW[key]}), anims: "
          + ", ".join(f"{n}({a.get('animation_length', 'loop')})" for n, a in model["anims"].items()))
    for p in problems:
        print("  PROBLEM:", p)
    return not problems and glow == GLOW[key]


def main(out, everything=False):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ok = all([check(k) for k in MODELS])
    views = ["front", "three_quarter", "side"]
    puffer, puffer_skin = sheet("boss_puffer", PUFFER_POSES, views, (240, 260), 1.9, 0.86, 2)
    shot, shot_skin = sheet("boss_shot", SHOT_POSES, views, (150, 150), 9.0, 0.7, 3)
    wisp, wisp_skin = sheet("boss_wisp", WISP_POSES, views, (150, 150), 6.5, 0.8, 2)
    small = Image.new("RGBA", (max(shot.width, wisp.width), shot.height + wisp.height + 8), (90, 90, 100, 255))
    small.paste(shot, (0, 0))
    small.paste(wisp, (0, shot.height + 8))
    allp = Image.new("RGBA", (max(puffer.width, small.width), puffer.height + small.height + 8), (90, 90, 100, 255))
    allp.paste(puffer, (0, 0))
    allp.paste(small, (0, puffer.height + 8))
    allp.save(out / "boss_puffer_preview.png")
    if everything:
        puffer.save(out / "boss_puffer_sheet.png")
        small.save(out / "boss_shot_wisp_sheet.png")
        skins = Image.new("RGBA", (puffer_skin.width + shot_skin.width + wisp_skin.width + 20,
                                   max(puffer_skin.height, shot_skin.height, wisp_skin.height)), (90, 90, 100, 255))
        skins.paste(puffer_skin, (0, 0))
        skins.paste(shot_skin, (puffer_skin.width + 10, 0))
        skins.paste(wisp_skin, (puffer_skin.width + shot_skin.width + 20, 0))
        skins.save(out / "boss_puffer_skins.png")
    print("wrote", out / "boss_puffer_preview.png", "| checks", "OK" if ok else "FAILED")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0] if args else ".", "--all" in sys.argv)
