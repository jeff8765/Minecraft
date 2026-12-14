"""Draws the Fishing Shack's swimming sea creatures, the sea friends, the harpoon bolt and the flippers (side, three-quarter and
top views, with their real skins) plus the diving items' icons, so a change can be looked at without the game.

Usage: python tools/preview_ocean_dive.py out.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import bosses_gen  # noqa: E402
from ocean import dive_gen, friends_gen  # noqa: E402


def bones_for_render(geo):
    """The model's bones for the picture maker. A turned cube becomes a little bone of its own (the picture
    maker only turns bones), and flat, zero-thick fins get a hair of thickness."""
    g = geo["minecraft:geometry"][0]
    out = []
    for b in g["bones"]:
        bone = {"name": b["name"], "parent": b.get("parent"), "pivot": b["pivot"], "rotation": b.get("rotation", [0, 0, 0]),
                "cubes": []}
        out.append(bone)
        for i, c in enumerate(b.get("cubes", [])):
            cube = dict(c, size=[max(v, 0.01) for v in c["size"]])
            if "rotation" in c:
                out.append({"name": f"{b['name']}#{i}", "parent": b["name"], "pivot": c["pivot"],
                            "rotation": c["rotation"], "cubes": [cube]})
            else:
                bone["cubes"].append(cube)
    return out


def solid(image):
    """Glowing pixels (alpha almost 0, see dive_models.GLOW_ALPHA) drawn solid, so they show in the picture."""
    out = image.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if 0 < a < 8:
                px[x, y] = (r, g, b, 255)
    return out


def views(geo, image, cell=220):
    image = solid(image)
    bones = bones_for_render(geo)
    span = max(max(abs(c["origin"][i]) + c["size"][i] for i in (0, 1, 2)) for b in bones for c in b["cubes"])
    zoom = cell * 0.42 / max(span, 4)
    out = Image.new("RGBA", (cell * 3, cell), (0, 0, 0, 0))
    for i, view in enumerate(("side", "three_quarter", "top")):
        pic = bosses_gen.render(bones, image, view=view, size=(cell, cell), zoom=zoom, ground=0.75 if view != "top" else 0.5)
        out.paste(pic, (i * cell, 0))
    return out


def main(path):
    rows = []
    for key in dive_gen.SWIMMERS:
        geo, image, _ = dive_gen.model_of(key)
        rows.append((key, views(geo, image)))
    for key in friends_gen.FRIENDS:
        geo, image, _ = friends_gen.model_of(key)
        rows.append((f"{key} (sea friend)", views(geo, image)))
    geo, image = dive_gen.bolt_model()
    rows.append(("harpoon_bolt", views(geo, image)))
    geo, image = dive_gen.flipper_model()
    rows.append(("flippers", views(geo, image)))
    cell = 220
    icons = [dive_gen.harpoon_icon(), dive_gen.helmet_icon(), dive_gen.flippers_icon(), dive_gen.wetsuit_icon()]
    icons += [friends_gen.icon(k) for k in friends_gen.FRIENDS]
    helm, suit = dive_gen.armour_textures()
    sheet = Image.new("RGBA", (cell * 3 + 20, (cell + 18) * len(rows) + 310), (60, 110, 150, 255))
    d = ImageDraw.Draw(sheet)
    y = 0
    for name, pic in rows:
        d.text((6, y + 2), name, fill=(255, 255, 255, 255))
        sheet.paste(pic, (10, y + 16))
        y += cell + 18
    for i, ic in enumerate(icons):
        big = ic.resize((96, 96), Image.NEAREST)
        sheet.paste(big, (10 + (i % 6) * 110, y + 10 + (i // 6) * 106), big)
    for i, tex in enumerate((helm, suit)):
        big = tex.resize((128, 64), Image.NEAREST)
        sheet.paste(big, (10 + i * 140, y + 230), big)
    sheet.save(path)
    print("wrote", path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "ocean_dive_preview.png")
