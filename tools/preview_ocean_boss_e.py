"""Draws Stormcoil the sea serpent (tools/ocean/boss_models_e.py): the head, a body piece and the tail, at rest and in
the key poses of their animations (each pose baked by working out the animation's bone turns, moves and scales at one
moment), the whole serpent laid out the way the fight script strings it along (a straight line from the side and
from the top, and a tight ring from the top), and checks the models (animated bones exist and have no rest turn,
the `pitch` bone is never animated, the Molang works out, GLOW matches the skin, every box fits the texture).

Usage: python tools/preview_ocean_boss_e.py <out_folder> [<final_picture.png>]
   -> <out_folder>/serpent_head.png, serpent_body.png, serpent_tail.png, serpent_line.png, serpent_ring.png,
      serpent_skins.png; and the final picture (all of it on one sheet: default <out_folder>/boss_serpent_preview.png)
"""
import copy
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean import blocks  # noqa: E402
from ocean.boss_models_e import MODELS, GLOW, TEXTURE_WIDTH, NECK_GAP, SPACING, TAIL_GAP, SPINE_Y  # noqa: E402
from preview_ocean_boss_b import bake, channel, pose_of, picture  # noqa: E402  (also patches face_frames for scales)
from preview_ocean_dive import bones_for_render, solid  # noqa: E402

BODIES = 10


def build(key):
    """-> (geometry json, texture, model) like boss_gen.model_of, with the model's own texture width."""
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


def posed(key, anim, t, built=None):
    """-> (bones for the picture maker, extra turns, solid skin) of one model in one pose."""
    geo, image, model = built or build(key)
    base = bones_for_render(geo)
    if anim is None:
        return copy.deepcopy(base), {}, solid(image)
    bones, turns = bake(base, pose_of(model["anims"][anim], t))
    return bones, turns, solid(image)


# ---------------------------------------------------------------- one model, pose by pose
def sheet(key, poses, views, cell, zoom, ground, per_row, turn_top=False):
    built = build(key)
    blocks_ = []
    for label, anim, t in poses:
        bones, turns, image = posed(key, anim, t, built)
        row = Image.new("RGBA", (sum(cell[v][0] for v in views), cell[views[0]][1] + 16), (255, 255, 255, 255))
        x = 0
        for v in views:
            size = cell[v]
            if v == "top" and turn_top:
                pic = picture(copy.deepcopy(bones), image, v, (size[1], size[0]), zoom, 0.5, turns)
                pic = pic.rotate(90, expand=True)
            else:
                pic = picture(copy.deepcopy(bones), image, v, size, zoom, 0.5 if v == "top" else ground, turns)
            row.paste(pic, (x, 16))
            x += size[0]
        ImageDraw.Draw(row).text((4, 2), f"{key}: {label}", fill=(0, 0, 0, 255))
        blocks_.append(row)
    w, h = blocks_[0].size
    rows = (len(blocks_) + per_row - 1) // per_row
    out = Image.new("RGBA", (w * per_row + 4 * (per_row - 1), rows * (h + 4)), (90, 90, 100, 255))
    for n, b in enumerate(blocks_):
        out.paste(b, ((n % per_row) * (w + 4), (n // per_row) * (h + 4)))
    return out, built[1]


HEAD_POSES = [("rest", None, 0), ("swim", "swim", 1.3), ("windup 0.45 s", "windup", 0.45),
              ("windup end (0.9 s)", "windup", 0.9), ("lunge", "lunge", 0.5), ("tired", "tired", 1.0),
              ("roar", "roar", 0.7), ("coil (jaws open)", "coil", 0.15), ("coil (jaws shut)", "coil", 0.5)]
BODY_POSES = [("rest", None, 0), ("swim", "swim", 0.4), ("swim", "swim", 1.6), ("tired", "tired", 1.0)]
TAIL_POSES = [("rest", None, 0), ("swim", "swim", 0.3), ("swim", "swim", 1.6), ("tired", "tired", 1.0)]


# ---------------------------------------------------------------- the whole serpent
def serpent(places, anims):
    """All the pieces in one picture: places = [(key, (x, z), yaw degrees, pitch degrees)], anims = {key: (anim, t)}.
    -> (bones, turns, skin): the pieces' skins are stacked into one picture and their boxes point into it."""
    built = {k: build(k) for k in MODELS}
    skins, offset, y = {}, {}, 0
    for k, (geo, image, model) in built.items():
        skins[k] = solid(image)
        offset[k] = y
        y += image.height
    skin = Image.new("RGBA", (max(s.width for s in skins.values()), y), (0, 0, 0, 0))
    for k, s in skins.items():
        skin.paste(s, (0, offset[k]))
    all_bones, all_turns = [], {}
    for n, (key, (px, pz), yaw, pitch) in enumerate(places):
        anim, t = anims.get(key, (None, 0))
        bones, turns, _ = posed(key, anim, t, built[key])
        pre = f"p{n}:"
        holder = {"name": f"{pre}place", "parent": None, "pivot": [px, SPINE_Y, pz], "rotation": [0, yaw, 0], "cubes": []}
        all_bones.append(holder)
        for b in bones:
            b = copy.deepcopy(b)
            b["name"] = pre + b["name"]
            b["parent"] = pre + b["parent"] if b.get("parent") else holder["name"]
            b["pivot"] = [b["pivot"][0] + px, b["pivot"][1], b["pivot"][2] + pz]
            for c in b["cubes"]:
                c["origin"] = [c["origin"][0] + px, c["origin"][1], c["origin"][2] + pz]
                if "pivot" in c:
                    c["pivot"] = [c["pivot"][0] + px, c["pivot"][1], c["pivot"][2] + pz]
                c["uv"] = [c["uv"][0], c["uv"][1] + offset[key]]
            all_bones.append(b)
        for name, r in turns.items():
            all_turns[pre + name] = r
        if pitch:
            all_turns[pre + "pitch"] = (pitch, 0, 0)
    return all_bones, all_turns, skin


def line_places(shift=0.0):
    """Head at z = 0, body pieces NECK_GAP + 24 k behind, the tail TAIL_GAP behind the last (all moved by shift)."""
    places = [("boss_serpent", (0, -shift), 0, 0)]
    for k in range(BODIES):
        places.append(("serpent_body", (0, NECK_GAP + SPACING * k - shift), 0, 0))
    places.append(("serpent_tail", (0, NECK_GAP + SPACING * (BODIES - 1) + TAIL_GAP - shift), 0, 0))
    return places


def ring_places(radius):
    """The serpent swimming round a ring to its left (the middle at +x), the way `coil` swims: piece k sits at its
    distance s behind the head along the ring, turned along it."""
    def at(s):
        a = s / radius
        return (radius - radius * math.cos(a), radius * math.sin(a)), math.degrees(a)
    dists = [0] + [NECK_GAP + SPACING * k for k in range(BODIES)] + [NECK_GAP + SPACING * (BODIES - 1) + TAIL_GAP]
    keys = ["boss_serpent"] + ["serpent_body"] * BODIES + ["serpent_tail"]
    out = []
    for key, s in zip(keys, dists):
        (x, z), yaw = at(s)
        out.append((key, (x - radius, z), yaw, 0))
    return out


def wave_places(amp=14.0, length=220.0):
    """The serpent swimming up and down (a side view of the pitch the generator gives each piece)."""
    def y_of(s):
        return amp * math.sin(2 * math.pi * s / length)

    dists = [0] + [NECK_GAP + SPACING * k for k in range(BODIES)] + [NECK_GAP + SPACING * (BODIES - 1) + TAIL_GAP]
    keys = ["boss_serpent"] + ["serpent_body"] * BODIES + ["serpent_tail"]
    out = []
    for key, s in zip(keys, dists):
        slope = math.degrees(math.atan(2 * math.pi * amp / length * math.cos(2 * math.pi * s / length)))
        out.append((key, s, y_of(s), slope))
    return out


def lift(bones, name_prefix, dy):
    for b in bones:
        if b["name"].startswith(name_prefix):
            b["pivot"][1] += dy
            for c in b["cubes"]:
                c["origin"][1] += dy
                if "pivot" in c:
                    c["pivot"][1] += dy


def whole(anims, label):
    shift = (NECK_GAP + SPACING * (BODIES - 1) + TAIL_GAP + 60) / 2
    bones, turns, skin = serpent(line_places(shift), anims)
    side = picture(copy.deepcopy(bones), skin, "side", (1100, 150), 2.3, 0.8, turns)
    top = picture(copy.deepcopy(bones), skin, "top", (150, 1100), 2.3, 0.5, turns).rotate(90, expand=True)
    # a wave from the side: each piece raised to its place and tipped by `pitch` (what the generator will do)
    wav = wave_places()
    places = [(k, (0, s - shift), 0, p) for k, s, y, p in wav]
    wb, wt, wskin = serpent(places, anims)
    for n, (k, s, y, p) in enumerate(wav):
        lift(wb, f"p{n}:", y)
    wave = picture(copy.deepcopy(wb), wskin, "side", (1100, 190), 2.3, 0.62, wt)
    out = Image.new("RGBA", (1100, 150 + 150 + 190 + 3 * 16), (255, 255, 255, 255))
    d = ImageDraw.Draw(out)
    y = 0
    for pic, text in ((side, f"{label}: side (head at z 0, body pieces at {NECK_GAP} + 24 k, tail {TAIL_GAP} behind)"),
                      (top, f"{label}: from the top"), (wave, f"{label}: swimming up and down (pitch)")):
        d.text((4, y + 2), text, fill=(0, 0, 0, 255))
        out.paste(pic, (0, y + 16))
        y += pic.height + 16
    return out


def ring(anims, label, radius=68):
    bones, turns, skin = serpent(ring_places(radius), anims)
    top = picture(copy.deepcopy(bones), skin, "top", (560, 560), 2.6, 0.5, turns)
    tq = picture(copy.deepcopy(bones), skin, "three_quarter", (560, 560), 2.0, 0.62, turns)
    out = Image.new("RGBA", (1120, 576), (255, 255, 255, 255))
    out.paste(top, (0, 16))
    out.paste(tq, (560, 16))
    ImageDraw.Draw(out).text((4, 2), f"{label}: a ring {radius / 16:.1f} blocks across the middle, from the top and "
                                     f"three-quarter", fill=(0, 0, 0, 255))
    return out


# ---------------------------------------------------------------- checks
def check(key):
    geo, image, model = build(key)
    bones = {b["name"]: b for b in model["bones"]}
    problems = []
    if [b["name"] for b in model["bones"][:2]] != ["root", "pitch"] or bones["pitch"].get("parent") != "root":
        problems.append(f"{key}: the bone tree doesn't start root -> pitch")
    for b in model["bones"][2:]:
        p, chain = b.get("parent"), []
        while p:
            chain.append(p)
            p = bones[p].get("parent")
        if "pitch" not in chain:
            problems.append(f"{key}: {b['name']} is not under pitch")
    for name, anim in model["anims"].items():
        for b in anim["bones"]:
            if b not in bones:
                problems.append(f"{key}.{name}: no bone {b}")
            elif bones[b].get("rotation"):
                problems.append(f"{key}.{name}: {b} has a rest rotation")
            if b in ("pitch", "root"):
                problems.append(f"{key}.{name}: animates {b}")
        for b, chans in anim["bones"].items():
            for c, v in chans.items():
                for t in (0.0, 0.33, 0.9, 1.7):
                    channel(v, t)                       # (does the Molang work out?)
    for b in model["bones"]:
        for cu in b["cubes"]:
            w, d = (math.ceil(cu["size"][i]) for i in (0, 2))
            if 2 * (w + d) > TEXTURE_WIDTH[key]:
                problems.append(f"{key}: a box {cu['size']} is too wide for the texture")
    cubes = sum(len(b["cubes"]) for b in model["bones"])
    glow = any(0 < a < 8 for *_, a in image.getdata())
    print(f"{key}: {cubes} cubes, {len(model['bones'])} bones, texture {image.width} x {image.height}, "
          f"glow pixels: {glow} (GLOW says {GLOW[key]}), anims: "
          + ", ".join(f"{n}({a.get('animation_length', 'loop')})" for n, a in model["anims"].items()))
    for p in problems:
        print("  PROBLEM:", p)
    return not problems and glow == GLOW[key]


def main(out, final=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ok = all([check(k) for k in MODELS])
    head, head_skin = sheet("boss_serpent", HEAD_POSES, ["side", "three_quarter", "front", "top"],
                            {"side": (300, 230), "three_quarter": (260, 230), "front": (200, 230), "top": (230, 230)},
                            2.9, 0.78, 1)
    body, body_skin = sheet("serpent_body", BODY_POSES, ["side", "three_quarter", "front"],
                            {"side": (200, 170), "three_quarter": (200, 170), "front": (170, 170)}, 3.4, 0.82, 2)
    tail, tail_skin = sheet("serpent_tail", TAIL_POSES, ["side", "three_quarter", "top"],
                            {"side": (330, 190), "three_quarter": (260, 190), "top": (330, 190)}, 2.6, 0.75, 1,
                            turn_top=True)
    line = whole({"boss_serpent": ("swim", 1.3), "serpent_body": ("swim", 0.4), "serpent_tail": ("swim", 0.3)},
                 "swimming")
    tired = whole({"boss_serpent": ("tired", 1.0), "serpent_body": ("tired", 1.0), "serpent_tail": ("tired", 1.0)},
                  "tired")
    rng = ring({"boss_serpent": ("coil", 0.15), "serpent_body": ("swim", 0.4), "serpent_tail": ("swim", 0.3)},
               "coil")
    for name, pic in (("serpent_head", head), ("serpent_body", body), ("serpent_tail", tail),
                      ("serpent_line", line), ("serpent_tired", tired), ("serpent_ring", rng)):
        pic.save(out / f"{name}.png")
    skins = Image.new("RGBA", (head_skin.width + body_skin.width + tail_skin.width + 20,
                               max(head_skin.height, body_skin.height, tail_skin.height)), (90, 90, 100, 255))
    x = 0
    for s in (head_skin, body_skin, tail_skin):
        skins.paste(solid(s), (x, 0))
        x += s.width + 10
    skins.save(out / "serpent_skins.png")
    parts = [line, rng, head, body, tail]
    w = max(p.width for p in parts)
    final_pic = Image.new("RGBA", (w, sum(p.height for p in parts) + 8 * len(parts)), (90, 90, 100, 255))
    y = 0
    for p in parts:
        final_pic.paste(p, (0, y))
        y += p.height + 8
    final = Path(final) if final else out / "boss_serpent_preview.png"
    final.parent.mkdir(parents=True, exist_ok=True)
    final_pic.save(final)
    print("wrote", final, "| checks", "OK" if ok else "FAILED")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".", sys.argv[2] if len(sys.argv) > 2 else None)
