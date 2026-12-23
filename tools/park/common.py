"""Shared helpers for the Water Park generator: colours, 16x16 pixel pictures, and the Pack that
collects items, blocks, pictures and names while the feature modules run (see tools/make_park.py).

    pack.item("park:sardine", "Sardine", icon=draw_sardine(), components={...})
    pack.icon("tool_net", image)            -> "park_tool_net" (the name items use as "minecraft:icon")
    pack.lang("action.park.stand", "Take a tool")
    pack.block(...)                         -> see blocks.py
"""
import json
import math
from PIL import Image

NS = "park"
ITEM_FORMAT = "1.21.40"
CLEAR = (0, 0, 0, 0)


def hexc(s, a=255):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


def shade(c, amount):
    return tuple(max(0, min(255, int(ch + amount))) for ch in c[:3]) + (c[3] if len(c) > 3 else 255,)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def grid(rows, palette, size=16):
    """Turn strings of characters into a picture; '.' (or any letter not in the palette) is see-through.
    palette values may be "rrggbb" strings or colour tuples."""
    img = Image.new("RGBA", (size, size), CLEAR)
    px = img.load()
    pal = {k: (hexc(v) if isinstance(v, str) else v) for k, v in palette.items()}
    for y, row in enumerate(rows[:size]):
        for x, ch in enumerate(row[:size]):
            if ch in pal:
                px[x, y] = pal[ch]
    return img


def outline(img, colour=(20, 20, 30, 255)):
    """A one-pixel dark edge around everything drawn (makes small pictures read better)."""
    src = img.load()
    out = img.copy()
    px = out.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            if src[x, y][3]:
                continue
            if any(0 <= x + dx < w and 0 <= y + dy < h and src[x + dx, y + dy][3]
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = colour
    return out


class Pack:
    def __init__(self, bp, rp):
        self.bp, self.rp = bp, rp
        self.items_atlas = {}
        self.terrain = {}
        self.sounds = {}
        self.names = []

    # ---- files
    def json(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        # (a model has thousands of boxes: without the spaces its file is a fifth of the size)
        style = {"separators": (",", ":")} if path.name.endswith(".geo.json") else {"indent": 2}
        path.write_text(json.dumps(data, **style) + "\n", encoding="utf-8")

    def text(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def lang(self, key, value):
        self.names.append(f"{key}={value}")

    # ---- items
    def icon(self, name, image):
        folder = self.rp / "textures/park/items"
        folder.mkdir(parents=True, exist_ok=True)
        image.save(folder / f"{name}.png")
        key = f"{NS}_{name}"
        self.items_atlas[key] = {"textures": f"textures/park/items/{name}"}
        return key

    def item(self, identifier, name, icon=None, components=None, category="items", stack=64, group=None, tags=None):
        """icon: an atlas name from pack.icon() (or a PIL image: saved under the item's short name)."""
        short = identifier.split(":")[1]
        if isinstance(icon, Image.Image):
            icon = self.icon(short, icon)
        comp = {"minecraft:icon": icon or f"{NS}_{short}", "minecraft:max_stack_size": stack}
        if tags:
            comp["minecraft:tags"] = {"tags": list(tags)}
        comp.update(components or {})
        desc = {"identifier": identifier, "menu_category": {"category": category, **({"group": group} if group else {})}}
        self.json(self.bp / f"items/{short}.json", {"format_version": ITEM_FORMAT, "minecraft:item": {
            "description": desc, "components": comp}})
        self.lang(f"item.{identifier}", name)
        return identifier

    @staticmethod
    def food(nutrition, saturation=0.4, seconds=1.6, always=False):
        return {
            "minecraft:food": {"nutrition": nutrition, "saturation_modifier": saturation, "can_always_eat": always},
            "minecraft:use_modifiers": {"use_duration": float(seconds), "movement_modifier": 0.35},
            "minecraft:use_animation": "eat",
        }

    # ---- written at the very end
    def finish(self, header_lang=()):
        self.json(self.rp / "textures/item_texture.json", {
            "resource_pack_name": "water_park", "texture_name": "atlas.items", "texture_data": self.items_atlas})
        if self.terrain:
            self.json(self.rp / "textures/terrain_texture.json", {
                "resource_pack_name": "water_park", "texture_name": "atlas.terrain", "padding": 8,
                "num_mip_levels": 4, "texture_data": self.terrain})
        self.json(self.rp / "blocks.json", {"format_version": "1.21.40", **self.sounds})
        lines = list(header_lang) + self.names
        seen, out = set(), []
        for line in lines:
            key = line.split("=", 1)[0]
            if key in seen:
                raise ValueError(f"two names for {key}")
            seen.add(key)
            out.append(line)
        self.text(self.rp / "texts/en_US.lang", "\n".join(out) + "\n")
        self.json(self.rp / "texts/languages.json", ["en_US"])


def circle_mask(size, cx, cy, r):
    return [[math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= r for x in range(size)] for y in range(size)]
