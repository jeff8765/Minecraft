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
COLOURS.update({"carved_pumpkin": "e08a1f", "snow": "f4fafa", "packed_ice": "9dbdf5", "spruce_log": "4a3520", "spruce_leaves": "3a5f3a", "moss_block": "5f7a30", "jungle_planks": "a87a55", "prismarine": "6aa89c", "dark_prismarine": "33594b",
                "sponge": "c8c34a", "blackstone": "2e282f", "shroomlight": "f8a04a", "quartz_slab": "ece6df", "crimson_slab": "7a3850", "prismarine_slab": "6aa89c", "purpur_slab": "a87aa8", "bamboo_slab": "d8bc50"})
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
    if spots:
        for s in r["spots"]:
            a, b = P(s["x"], s["y"], s["z"]), P(s["x"], s["y"] + .8, s["z"])
            d.line([a, b], fill=(255, 0, 90, 255), width=5)
            d.text((b[0] + 6, b[1] - 6), s["do"], fill=(0, 0, 0, 255))
        for b in r["bowls"]:
            a = P(b["x"], 1, b["z"])
            d.ellipse([a[0] - 6, a[1] - 6, a[0] + 6, a[1] + 6], fill=(0, 90, 255, 255))
    return im if spots else im.resize((size, size), Image.LANCZOS)


def tube_picture(t, size=64):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = size / 6
    for i, g in enumerate(t["glass"]):
        c = hexc(COLOURS[g])
        x = 3 + i * w
        d.rounded_rectangle([x, size * .22, x + w * 1.15, size * .8], 5, fill=c, outline=shade(c, -50), width=2)
        d.rectangle([x + 3, size * .28, x + 5, size * .5], fill=(255, 255, 255, 190))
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


def hamster_picture(look_i, pose="stand", t=.4, size=64, yaw=-28, dirty=False, model=None, bg=(0, 0, 0, 0)):
    bones, skins = model
    lk = mobs.LOOKS[look_i]
    k = 3
    sc = rm.Scene(yaw=yaw, pitch=14, zoom=size * k / 21, size=(size * k, size * k), centre=(.5, .84), bg=(1, 2, 3, 255))
    sc.model(bones, skins[look_i * 2 + dirty], rm._pose_at([mobs.hamster_anims()[pose]], t), mobs.hamster_hidden(lk, pose))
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
