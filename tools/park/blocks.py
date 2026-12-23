"""Custom blocks made out of little boxes (shared by the feature generators).

    from . import blocks
    blocks.add(pack, "park:tool_stand", "Tool Stand",
               boxes=[{"origin": (-7, 0, -7), "size": (14, 1, 14), "paint": painter}], components={...})

Box coordinates are in block-model pixels: x and z run -8..8, y runs 0..16. A block's FRONT faces -z
(north) in the model; give it `turn=True` and it turns to face the player who places it (or set its
"minecraft:cardinal_direction" state from script).
painter(face, x, y, w, h) -> (r, g, b, a) is called for every pixel of every face
(face is "top", "bottom", "front", "back", "side_a" or "side_b"), or pass a flat colour tuple.
Each block gets ONE texture holding all its boxes, and its own model.
"""
import math
from PIL import Image

FORMAT = "1.21.90"
EMPTY_LOOT = "loot_tables/park/empty.json"   # written by core_gen.build
TURNS = {"north": 0, "east": 270, "south": 180, "west": 90}   # model front (-z) turned to face that way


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


def faces(b):
    u, v = b["uv"]
    w, h, d = (int(math.ceil(s)) for s in b["size"])
    return {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d), "side_a": (u, v + d, d, h),
            "front": (u + d, v + d, w, h), "side_b": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}


def texture(boxes, width=None):
    """Lay the boxes out on one texture and paint them. Returns (image, width, height)."""
    need = max(2 * (int(math.ceil(b["size"][0])) + int(math.ceil(b["size"][2]))) for b in boxes)
    width = width or (32 if need <= 32 else 64 if need <= 64 else 128 if need <= 128 else 256)
    height = _layout(boxes, width)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    px = img.load()
    for b in boxes:
        paint = b.get("paint", (200, 200, 200, 255))
        for face, (fx, fy, fw, fh) in faces(b).items():
            for yy in range(fh):
                for xx in range(fw):
                    px[fx + xx, fy + yy] = paint(face, xx, yy, fw, fh) if callable(paint) else paint
    return img, width, height


def geometry(identifier, boxes, width, height):
    cubes = [{"origin": [float(v) for v in b["origin"]], "size": [float(v) for v in b["size"]], "uv": b["uv"],
              **({"rotation": b["rotation"], "pivot": b["pivot"]} if "rotation" in b else {})} for b in boxes]
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": width, "texture_height": height,
                        "visible_bounds_width": 2, "visible_bounds_height": 2.5, "visible_bounds_offset": [0, 0.75, 0]},
        "bones": [{"name": "block", "pivot": [0, 0, 0], "cubes": cubes}]}]}


def box_of(boxes):
    """A selection/collision box that wraps all the little boxes (clamped inside the block)."""
    lo = [max(-8.0, min(b["origin"][i] for b in boxes)) for i in range(3)]
    hi = [min(16.0 if i == 1 else 8.0, max(b["origin"][i] + b["size"][i] for b in boxes)) for i in range(3)]
    lo[1] = max(0.0, lo[1])
    return {"origin": lo, "size": [max(1.0, hi[i] - lo[i]) for i in range(3)]}


def add(pack, identifier, name, boxes, collision=True, selection=True, components=None, states=None,
        permutations=None, sound="wood", category="items", light=0, material="alpha_test", image=None, turn=False,
        traits=None, group=None):
    """Write one block: behavior JSON, model, texture and its terrain_texture entry.

    collision / selection: True = a box wrapping the model, False = none, or {"origin": [...], "size": [...]}.
    components: extra block components (they win over the defaults). states / permutations go in as given.
    turn: the block faces the player who places it (state minecraft:cardinal_direction).
    Returns the short name (identifier without "park:").
    """
    short = identifier.split(":")[1]
    if image is None:
        image, width, height = texture(boxes)
    else:
        width, height = image.size
    folder = pack.rp / "textures/park/blocks"
    folder.mkdir(parents=True, exist_ok=True)
    image.save(folder / f"{short}.png")
    pack.terrain[f"park_{short}"] = {"textures": f"textures/park/blocks/{short}"}
    pack.json(pack.rp / f"models/blocks/{short}.geo.json", geometry(f"geometry.park.{short}", boxes, width, height))
    wrap = box_of(boxes)
    comp = {
        "minecraft:geometry": f"geometry.park.{short}",
        "minecraft:material_instances": {"*": {"texture": f"park_{short}", "render_method": material}},
        "minecraft:collision_box": wrap if collision is True else collision,
        "minecraft:selection_box": wrap if selection is True else selection,
        "minecraft:light_dampening": 0,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.6},
        "minecraft:destructible_by_explosion": False,
        "minecraft:loot": EMPTY_LOOT,      # a park block never drops itself: it belongs to the thing it was built with
    }
    if light:
        comp["minecraft:light_emission"] = light
    comp.update(components or {})
    desc = {"identifier": identifier, "menu_category": {"category": category, **({"group": group} if group else {})}}
    if states:
        desc["states"] = states
    perms = list(permutations or [])
    if turn:
        desc["traits"] = {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"]}}
        for side, deg in TURNS.items():
            perms.append({"condition": f"q.block_state('minecraft:cardinal_direction') == '{side}'",
                          "components": {"minecraft:transformation": {"rotation": [0, deg, 0]}}})
    if traits:
        desc.setdefault("traits", {}).update(traits)
    block = {"description": desc, "components": comp}
    if perms:
        block["permutations"] = perms
    pack.json(pack.bp / f"blocks/{short}.json", {"format_version": FORMAT, "minecraft:block": block})
    pack.sounds[identifier] = {"sound": sound}
    pack.lang(f"tile.{identifier}.name", name)
    return short


def extra_texture(pack, name, image):
    """Another texture for a block that swaps looks with permutations. Returns its terrain name."""
    folder = pack.rp / "textures/park/blocks"
    folder.mkdir(parents=True, exist_ok=True)
    image.save(folder / f"{name}.png")
    pack.terrain[f"park_{name}"] = {"textures": f"textures/park/blocks/{name}"}
    return f"park_{name}"


# ---- painters
def wood(base, grain=-18, edge=-30, plank=4):
    """Planks: rows of boards with darker edges and a little grain."""
    def paint(face, x, y, w, h):
        k = base
        if face in ("front", "back", "side_a", "side_b") and plank and y % plank == plank - 1:
            k = _sh(base, grain)
        if (x * 7 + y * 13) % 11 == 0:
            k = _sh(k, grain // 2)
        if x in (0, w - 1) or y in (0, h - 1):
            k = _sh(k, edge // 2)
        return k
    return paint


def _sh(c, amount):
    return tuple(max(0, min(255, int(ch + amount))) for ch in c[:3]) + (c[3] if len(c) > 3 else 255,)
