"""Little pictures of rooms and hamsters: for the shop's buttons and for tools/preview_hamster.py."""
from PIL import Image, ImageDraw

from ocean import restaurant_models as rm
from park.common import hexc, shade

from . import mobs, rooms

DYE = {"white": "e9ecec", "orange": "f07613", "magenta": "bd44b3", "light_blue": "3aafd9", "yellow": "f8c527", "lime": "70b919", "pink": "ed8dac", "gray": "3e4447", "light_gray": "8e8e86",
       "cyan": "158991", "purple": "792aac", "blue": "35399d", "brown": "724728", "green": "546d1b", "red": "a12722", "black": "15151a"}
COLOURS = {"birch_planks": "c8b77a", "oak_planks": "a88754", "spruce_planks": "7a5a36", "barrel": "8a6538", "hay_block": "c9a227", "lantern": "ffc45a", "smooth_quartz": "ece6df", "quartz_slab": "ece6df", "quartz_block": "ece6df",
           "cake": "fdf0ee", "furnace": "7a7a7a", "iron_block": "dcdcdc", "flower_pot": "985e44", "melon_block": "6fa02a", "pumpkin": "e08a1f", "smooth_sandstone": "dbcf9f", "smooth_sandstone_slab": "dccf9a", "bookshelf": "8a5f3a",
           "grass_block": "6fae45", "moss_carpet": "596d2d", "azalea": "6f9a3a", "flowering_azalea": "c878c0", "dandelion": "ffd23f", "poppy": "e8463c", "cornflower": "4f7fe0", "oak_log": "8a6a3f", "oak_leaves": "4a8a2a",
           "jungle_log": "7a5a2a", "jungle_leaves": "3f9a2a", "jukebox": "7a4a30", "noteblock": "8a5638", "gold_block": "f7d33a", "diamond_block": "62ece6", "emerald_block": "2fcf5f", "stone_bricks": "7d7d7d", "stone_brick_slab": "8a8a8a",
           "polished_andesite": "88908e", "end_stone": "dfe0a8", "end_rod": "fff6e6", "sea_lantern": "dff0ee", "ochre_froglight": "fff0b0", "verdant_froglight": "dff7dc", "pearlescent_froglight": "f3e2f0", "glass": "d8eef4",
           "nest": "e0bb62", "bowl": "e8463c", "bottle": "8fd0f0", "computer": "ff9f3a", "bubbles": "bfe6ff", "shower": "c9cfd4", "puddle": "5fb8f0", "balls": "ff5fa8", "veg_patch": "6b4a2c", "berry_patch": "8a3f5a", "nut_branch": "a8763a",
           "cheese_maker": "c9cfd4", "cheese_block": "ffcf3a", "disco_ball": "d8d8f0", "big_screen": "ffffff", "statue": "ffc82a", "port": "5fd06a"}
COLOURS.update({"arcade": "8a3fd0", "slime": "7ac46a", "brick_block": "96604f", "bone_block": "e3dfcb", "blue_ice": "74a8fd", "polished_blackstone": "35313a", "raw_gold_block": "dda93a", "purpur_block": "a87aa8", "amethyst_block": "8a63c4", "obsidian": "1a1226", "crying_obsidian": "3a1270",
                "calcite": "dfe0dc", "redstone_block": "b01a0a", "waxed_copper": "c26b4f", "polished_deepslate": "48484a", "lapis_block": "1f4a9e", "warped_wart_block": "177a7a", "netherite_block": "433f41"})
COLOURS.update({"carved_pumpkin": "e08a1f", "snow": "f4fafa", "packed_ice": "9dbdf5", "spruce_log": "4a3520", "spruce_leaves": "3a5f3a", "moss_block": "5f7a30", "jungle_planks": "a87a55", "prismarine": "6aa89c", "dark_prismarine": "33594b",
                "sponge": "c8c34a", "blackstone": "2e282f", "shroomlight": "f8a04a", "quartz_slab": "ece6df", "crimson_slab": "7a3850", "prismarine_slab": "6aa89c", "purpur_slab": "a87aa8", "bamboo_slab": "d8bc50"})
COLOURS.update({"web": "f0f0f0", "lit_pumpkin": "ffb23f", "honeycomb_block": "e5941e", "honey_block": "f5b53a", "iron_bars": "9a9da0", "bamboo_planks": "d8bc50", "birch_log": "e0ddd0", "cherry_log": "4a2a38", "cherry_leaves": "f3b0cf"})
for d, h in DYE.items():
    for kind in ("concrete", "wool", "carpet", "stained_glass"):
        COLOURS[f"{d}_{kind}"] = h
LOW = {"carpet": .08, "slab": .5, "nest": .3, "bowl": .35, "bubbles": .7, "puddle": .7, "cake": .5, "patch": .45, "balls": .75}


def cells(r):
    out = {}
    for spec, x0, y0, z0, x1, y1, z1 in r["blocks"]:
        name = (spec if isinstance(spec, str) else spec["id"]).split(":")[1]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    out[(x, y, z)] = name
    return out


def room_picture(r, size=64, spots=False, bg=(0, 0, 0, 0)):
    """The room without its roof and its two near walls, from above corner D."""
    S = size * 4
    im = Image.new("RGBA", (S, S), bg)
    d = ImageDraw.Draw(im)
    u = S / 23.5
    P = lambda x, y, z: (S / 2 + (x - z) * u, S * .40 + (x + z) * u * .5 - y * u * 1.05)
    have = cells(r)
    for (x, y, z), name in sorted(have.items(), key=lambda kv: (kv[0][0] + kv[0][2] + kv[0][1], kv[0][1])):
        if y == 6 or (y > 0 and (x == 10 or z == 10)):
            continue
        if name == "glass" and (x == 0 or z == 0):
            c = (*hexc("bfe2f0")[:3], 70)
        else:
            c = hexc(COLOURS[name])
        top = next((v for k, v in LOW.items() if k in name), 1.0)
        big = (13 / 16) if name == "big_screen" else 0
        x0, x1 = x - big, x + 1 + big
        y1 = y + top
        layer = d
        if c[3] < 255:
            over = Image.new("RGBA", im.size, (0, 0, 0, 0))
            layer = ImageDraw.Draw(over)
        layer.polygon([P(x0, y1, z), P(x1, y1, z), P(x1, y1, z + 1), P(x0, y1, z + 1)], fill=shade(c, 16)[:3] + (c[3],))
        layer.polygon([P(x0, y1, z + 1), P(x1, y1, z + 1), P(x1, y, z + 1), P(x0, y, z + 1)], fill=shade(c, -14)[:3] + (c[3],))
        layer.polygon([P(x1, y1, z), P(x1, y1, z + 1), P(x1, y, z + 1), P(x1, y, z)], fill=shade(c, -36)[:3] + (c[3],))
        if c[3] < 255:
            im.alpha_composite(over)
            d = ImageDraw.Draw(im)
    for p in r["props"]:
        if p["id"] == "hamster:lane":           # (a ball and its pins)
            for px, pz in ((0, 1.5), (.35, 1.5), (-.35, 1.5), (0, 2.1)):
                a, b = P(p["x"] + px, 1, pz), P(p["x"] + px, 1.85, pz)
                d.line([a, b], fill=hexc("ffffff"), width=int(u * .34)), d.line([(b[0], b[1] + u * .24), (b[0], b[1] + u * .42)], fill=hexc("e8463c"), width=int(u * .34))
            a = P(p["x"], 1.35, 5.2)
            d.ellipse([a[0] - u * .42, a[1] - u * .42, a[0] + u * .42, a[1] + u * .42], fill=hexc("5a45e8"), outline=hexc("17141c"), width=max(1, int(u * .07)))
    if spots:
        for s in r["spots"]:
            way = [P(p["x"], p["y"], p["z"]) for p in s.get("loop", [])]
            if way:
                d.line([*way, way[0]], fill=(255, 0, 90, 150), width=3)
            a, b = P(s["x"], s["y"], s["z"]), P(s["x"], s["y"] + .8, s["z"])
            d.line([a, b], fill=(255, 0, 90, 255), width=5)
            d.text((b[0] + 6, b[1] - 6), s["do"], fill=(0, 0, 0, 255))
        for b in r["bowls"]:
            a = P(b["x"], 1, b["z"])
            d.ellipse([a[0] - 6, a[1] - 6, a[0] + 6, a[1] + 6], fill=(0, 90, 255, 255))
    return im if spots else im.resize((size, size), Image.LANCZOS)


def toy_picture(t, size=64, bg=(0, 0, 0, 0)):
    """A toy of the Grand Playroom from its front, with little hamsters where they play."""
    S = size * 4
    im = Image.new("RGBA", (S, S), bg)
    d = ImageDraw.Draw(im)
    tall = max(b[5] for b in t["blocks"])          # (a tall toy is drawn smaller, so that all of it is on the picture)
    u = S / max(11.5, 6.6 + 1.12 * (tall + 1))
    base = S - 3.2 * u
    P = lambda x, y, z: (S / 2 + (x - z) * u, base + (x + z) * u * .5 - y * u * 1.05)
    floor = {(x, 0, z): "white_concrete" for x in range(-2, 3) for z in range(-2, 3)}
    have = {**floor, **cells(t)}
    things = [((x + z + y, y), "block", (x, y, z), name) for (x, y, z), name in have.items()]
    for p in t["props"]:
        things.append(((p["x"] + p["z"] + 1.1, 1), "wheel", (p["x"], 2.2, p["z"]), None))
    for i, s in enumerate(t["spots"]):
        n = len(s.get("loop", [])) or 1
        x, y, z = s["loop"][i * n // max(1, len(t["spots"]))] if "loop" in s else (s["x"], s["y"] + (.9 * (i % 3) if s["do"] == "bounce" else 0), s["z"])
        things.append(((x + z + y + .6, y), "ham", (x, y, z), None))
    for _, kind, (x, y, z), name in sorted(things, key=lambda q: q[0]):
        if kind == "block":
            c = hexc(COLOURS[name])
            top = next((v for k, v in LOW.items() if k in name), 1.7 if name == "arcade" else 1.0)
            x0, x1, z0, z1, y1 = x - .5, x + .5, z - .5, z + .5, y + top
            a = 130 if "glass" in name else 255
            over = Image.new("RGBA", im.size, (0, 0, 0, 0))
            e = ImageDraw.Draw(over)
            e.polygon([P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)], fill=(*shade(c, 16)[:3], a))
            e.polygon([P(x0, y1, z1), P(x1, y1, z1), P(x1, y, z1), P(x0, y, z1)], fill=(*shade(c, -14)[:3], a))
            e.polygon([P(x1, y1, z0), P(x1, y1, z1), P(x1, y, z1), P(x1, y, z0)], fill=(*shade(c, -36)[:3], a))
            if name == "arcade":
                e.polygon([P(x0 + .15, y + 1.4, z1), P(x1 - .15, y + 1.4, z1), P(x1 - .15, y + .8, z1), P(x0 + .15, y + .8, z1)], fill=(23, 20, 44, 255))
            im.alpha_composite(over)
        elif kind == "wheel":
            a, b_ = P(x, y, z)
            d.ellipse([a - u * 1.0, b_ - u * 1.2, a + u * 1.0, b_ + u * 1.2], outline=hexc("3f9be8"), width=int(u * .22))
        else:
            a, b_ = P(x, y + .4, z)
            r = u * .46
            d.ellipse([a - r, b_ - r * .9, a + r, b_ + r * .9], fill=hexc("e8a050"), outline=hexc("8a5a20"), width=max(1, int(u * .06)))
            d.ellipse([a - r * .5, b_ - r * .4, a - r * .2, b_], fill=hexc("17141c")), d.ellipse([a + r * .2, b_ - r * .4, a + r * .5, b_], fill=hexc("17141c"))
    return im.resize((size, size), Image.LANCZOS)


COLOURS.update({"cherry_planks": "e2b3ac"})


def tube_picture(t, size=64):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = size / 6
    for i, g in enumerate(t["glass"]):
        c = hexc(COLOURS[g.split(":")[-1]])
        x = 3 + i * w
        d.rounded_rectangle([x, size * .22, x + w * 1.15, size * .8], 5, fill=c, outline=shade(c, -50), width=2)
        d.rectangle([x + 3, size * .28, x + 5, size * .5], fill=(255, 255, 255, 190))
        floor = t["floor"] if isinstance(t["floor"], list) else [t["floor"]]
        d.rectangle([x + 2, size * .66, x + w * 1.15 - 2, size * .77], fill=hexc(COLOURS[floor[i % len(floor)].split(":")[-1]]))
    d.ellipse([size - w * 1.6, size * .2, size - 2, size * .82], fill=hexc("fbfbf4"), outline=hexc("3a3f4c"), width=2)
    d.ellipse([size - w * 1.35, size * .3, size - 6, size * .72], fill=hexc("4a4032"))
    return im


def spiral_picture(up, size=64):
    """A tower with a ramp winding round it, and an arrow that says which way."""
    k = 4
    S = size * k
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, x1, e = S * .08, S * .66, S * .07
    d.rounded_rectangle([x0, S * .05, x1, S * .95], S * .08, fill=(191, 226, 240, 150), outline=hexc("5f9ab8"), width=k * 2)
    d.rectangle([(x0 + x1) / 2 - S * .03, S * .08, (x0 + x1) / 2 + S * .03, S * .92], fill=hexc("fff6d8"))
    for i in range(3):
        y = S * (.16 + i * .27)
        d.line([(x1 - e, y), (x0 + e, y + S * .13)], fill=hexc("a87aa8"), width=int(S * .035))
        d.line([(x0 + e, y + S * .13), (x1 - e, y + S * .27)], fill=hexc("e85fa8"), width=int(S * .075))
    a, b = (S * .12, S * .88) if up else (S * .88, S * .12)
    m, w, h = S * .84, S * .13, (S * .22 if up else -S * .22)
    d.line([(m, a + h * .8), (m, b)], fill=hexc("4faa3a"), width=int(S * .1))
    d.polygon([(m, a), (m - w, a + h), (m + w, a + h)], fill=hexc("4faa3a"))
    return im.resize((size, size), Image.LANCZOS)


def hamster_picture(look_i, pose="stand", t=.4, size=64, yaw=-28, dirty=False, model=None, bg=(0, 0, 0, 0), item=None):
    bones, skins = model
    lk = mobs.LOOKS[look_i]
    k = 3
    sc = rm.Scene(yaw=yaw, pitch=14, zoom=size * k / (27 if item else 21), size=(size * k, size * k), centre=(.5, .92 if item else .84), bg=(1, 2, 3, 255))
    sc.model(bones, skins[look_i * 2 + dirty], rm._pose_at([mobs.hamster_anims()[pose]], t), mobs.hamster_hidden(lk, pose, item))
    im = sc.draw().convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y][:3] == (1, 2, 3):
                px[x, y] = bg
    return im.resize((size, size), Image.LANCZOS)


def robber_picture(i, model, size=64):
    """A robber's head and shoulders."""
    bones, skins = model
    lk = mobs.MEN[i]
    k = 3
    sc = rm.Scene(yaw=-26, pitch=8, zoom=size * k / 17, size=(size * k, size * k), centre=(.5, 2.02), bg=(1, 2, 3, 255))
    sc.model(bones, skins[i], rm._pose_at([mobs.man_anims()["stand"]], .4), mobs.man_hidden(lk))
    im = sc.draw().convert("RGBA")
    im.putdata([(0, 0, 0, 0) if p[:3] == (1, 2, 3) else p for p in im.getdata()])
    return im.resize((size, size), Image.LANCZOS)


ALL_ROOMS = rooms.ROOMS
