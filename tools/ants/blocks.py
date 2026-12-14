"""Helper for making custom blocks out of little boxes (shared by the feature generators).

    from . import blocks
    blocks.add(BP, RP, write_json, "ants:mess", "Tunnel Mess",
               boxes=[{"origin": (-7, 0, -7), "size": (14, 1, 14), "paint": painter}],
               collision=False, components={...})
    ...
    blocks.finish(RP, write_json)      # make_ants.py calls this once, after every feature

Box coordinates are in block-model pixels: x and z run -8..8, y runs 0..16.
painter(face, x, y, w, h) -> (r, g, b, a) is called for every pixel of every face
(face is "top", "bottom", "front", "back", "side_a" or "side_b"), or pass a flat colour tuple.
Each block gets ONE texture (16 wide or more) holding all its boxes, and its own model.
"""
import math
from PIL import Image

FORMAT = "1.21.40"
_terrain = {}
_sounds = {}
_names = []


def _layout(boxes, width):
    x = y = row = 0
    for b in sorted(boxes, key=lambda b: -(b["size"][1] + b["size"][2])):
        w, h, d = (int(math.ceil(v)) for v in b["size"])
        bw, bh = 2 * (w + d), d + h
        if x + bw > width:
            x, y, row = 0, y + row, 0
        b["uv"] = [x, y]
        x += bw
        row = max(row, bh)
    height = 16
    while height < y + row:
        height *= 2
    return height


def _faces(b):
    u, v = b["uv"]
    w, h, d = (int(math.ceil(s)) for s in b["size"])
    return {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d), "side_a": (u, v + d, d, h),
            "front": (u + d, v + d, w, h), "side_b": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}


def texture(boxes, width=None):
    """Lay the boxes out on one texture and paint them. Returns (image, width, height)."""
    need = max(2 * (int(math.ceil(b["size"][0])) + int(math.ceil(b["size"][2]))) for b in boxes)
    width = width or (32 if need <= 32 else 64 if need <= 64 else 128)
    height = _layout(boxes, width)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    px = img.load()
    for b in boxes:
        paint = b.get("paint", (200, 200, 200, 255))
        for face, (fx, fy, fw, fh) in _faces(b).items():
            for yy in range(fh):
                for xx in range(fw):
                    px[fx + xx, fy + yy] = paint(face, xx, yy, fw, fh) if callable(paint) else paint
    return img, width, height


def geometry(identifier, boxes, width, height):
    cubes = [{"origin": [float(v) for v in b["origin"]], "size": [float(v) for v in b["size"]], "uv": b["uv"],
              **({"rotation": b["rotation"], "pivot": b["pivot"]} if "rotation" in b else {})} for b in boxes]
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": width, "texture_height": height,
                        "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]},
        "bones": [{"name": "block", "pivot": [0, 0, 0], "cubes": cubes}]}]}


def box_of(boxes):
    """A selection/collision box that wraps all the little boxes (clamped inside the block)."""
    lo = [max(-8.0, min(b["origin"][i] for b in boxes)) for i in range(3)]
    hi = [min(16.0 if i == 1 else 8.0, max(b["origin"][i] + b["size"][i] for b in boxes)) for i in range(3)]
    lo[1] = max(0.0, lo[1])
    return {"origin": lo, "size": [max(1.0, hi[i] - lo[i]) for i in range(3)]}


def add(BP, RP, write_json, identifier, name, boxes, collision=True, selection=True, components=None,
        states=None, permutations=None, sound="gravel", category="nature", light=0, material="alpha_test",
        texture_name=None, image=None, fmt=None):
    """Write one block: behavior JSON, model, texture and its terrain_texture entry.

    collision / selection: True = a box wrapping the model, False = none, or {"origin": [...], "size": [...]}.
    components: extra block components (they win over the defaults). states / permutations go in as given.
    image: a ready-made PIL image to use instead of painting the boxes (boxes still need "uv" then).
    fmt: another format_version for this block's file ("1.21.90" for a block with a script component).
    Returns the short name (identifier without "ants:").
    """
    short = identifier.split(":")[1]
    tex = texture_name or short
    if image is None:
        image, width, height = texture(boxes)
    else:
        width, height = image.size
    (RP / "textures/ants/blocks").mkdir(parents=True, exist_ok=True)
    image.save(RP / f"textures/ants/blocks/{tex}.png")
    _terrain[f"ants_{tex}"] = {"textures": f"textures/ants/blocks/{tex}"}
    write_json(RP / f"models/blocks/{short}.geo.json", geometry(f"geometry.ants.block.{short}", boxes, width, height))
    wrap = box_of(boxes)
    comp = {
        "minecraft:geometry": f"geometry.ants.block.{short}",
        "minecraft:material_instances": {"*": {"texture": f"ants_{tex}", "render_method": material}},
        "minecraft:collision_box": wrap if collision is True else collision,
        "minecraft:selection_box": wrap if selection is True else selection,
        "minecraft:light_dampening": 0,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.3},
    }
    if light:
        comp["minecraft:light_emission"] = light
    comp.update(components or {})
    desc = {"identifier": identifier, "menu_category": {"category": category}}
    if states:
        desc["states"] = states
    block = {"description": desc, "components": comp}
    if permutations:
        block["permutations"] = permutations
    write_json(BP / f"blocks/{short}.json", {"format_version": fmt or FORMAT, "minecraft:block": block})
    _sounds[identifier] = {"sound": sound}
    _names.append(f"tile.{identifier}.name={name}")
    return short


def extra_texture(RP, name, image):
    """Another texture for a block that swaps looks with permutations. Returns its terrain name."""
    (RP / "textures/ants/blocks").mkdir(parents=True, exist_ok=True)
    image.save(RP / f"textures/ants/blocks/{name}.png")
    _terrain[f"ants_{name}"] = {"textures": f"textures/ants/blocks/{name}"}
    return f"ants_{name}"


def names():
    return list(_names)


def finish(RP, write_json):
    if not _terrain:
        return
    write_json(RP / "textures/terrain_texture.json", {
        "resource_pack_name": "ant_colony", "texture_name": "atlas.terrain", "padding": 8, "num_mip_levels": 4,
        "texture_data": _terrain})
    write_json(RP / "blocks.json", {"format_version": "1.21.40", **_sounds})
