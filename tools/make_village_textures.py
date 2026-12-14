"""Draws the textures for Endurn and the End Village mobs.

- Endurn Ore / Endurn Block / Endurn Bricks / Endurn Ingot: 16x16 pixel art drawn in code.
- End Villager and Endurn Golem: recolored copies of the vanilla wandering trader and
  iron golem pictures (in tools/vanilla_ref), so they fit the vanilla 3D models exactly.

Repaint any of these in Blockbench afterwards if you like!
Usage: python tools/make_village_textures.py EndAddon
"""
import colorsys
import random
import sys
from pathlib import Path
from PIL import Image

root = Path(sys.argv[1] if len(sys.argv) > 1 else "EndAddon")
rp = root / "resource_pack/textures"
ref = Path(__file__).resolve().parent / "vanilla_ref"
for sub in ("blocks", "items", "entity"):
    (rp / sub).mkdir(parents=True, exist_ok=True)
rng = random.Random(7)  # same picture every time

# Endurn colors: bright sky blue, so it stands out from purple purpur and teal leaves.
BLUE_DARK = (18, 52, 150)
BLUE = (40, 110, 235)
BLUE_LIGHT = (95, 175, 255)
BLUE_SHINE = (200, 238, 255)
END_STONE = [(221, 223, 165), (230, 232, 178), (210, 212, 150), (226, 226, 170)]
END_STONE_DARK = (190, 190, 128)


def px(img, x, y, c):
    img.putpixel((x, y), (*c, 255))


# --- Endurn Ore: End stone with blue crystals poking out ---
img = Image.new("RGBA", (16, 16))
for x in range(16):
    for y in range(16):
        c = rng.choice(END_STONE)
        if rng.random() < 0.08:
            c = END_STONE_DARK
        px(img, x, y, c)
for cx, cy in [(3, 4), (10, 2), (12, 9), (5, 11), (8, 7)]:
    for dx, dy in [(0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)]:
        if rng.random() < 0.85:
            px(img, (cx + dx) % 16, (cy + dy) % 16, BLUE)
    px(img, cx % 16, cy % 16, BLUE_LIGHT)
    px(img, (cx + 1) % 16, (cy + 1) % 16, BLUE_DARK)
    px(img, (cx - 1) % 16, (cy - 1) % 16, BLUE_SHINE)
img.save(rp / "blocks/endurn_ore.png")

# --- Endurn Block: shiny blue metal with a darker frame and a light streak ---
img = Image.new("RGBA", (16, 16))
for x in range(16):
    for y in range(16):
        edge = min(x, y, 15 - x, 15 - y)
        if edge == 0:
            c = BLUE_DARK
        elif edge == 1:
            c = BLUE
        else:
            c = BLUE_LIGHT if rng.random() < 0.7 else BLUE
        if 2 <= edge and (x + y) in (9, 10, 11):
            c = BLUE_SHINE
        px(img, x, y, c)
img.save(rp / "blocks/endurn_block.png")

# --- Endurn Bricks: blue bricks with dark mortar ---
img = Image.new("RGBA", (16, 16))
for y in range(16):
    row = y // 4
    for x in range(16):
        shift = 4 if row % 2 else 0
        mortar = y % 4 == 3 or (x + shift) % 8 == 7
        if mortar:
            c = (12, 30, 90)
        else:
            c = rng.choice([BLUE, BLUE, BLUE_LIGHT, (35, 95, 215)])
            if y % 4 == 0:
                c = BLUE_LIGHT  # top edge of each brick catches the light
        px(img, x, y, c)
img.save(rp / "blocks/endurn_bricks.png")

# --- Endurn Ingot (item) ---
img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
outline = (10, 25, 80)
for y in range(5, 12):
    inset = (11 - y) // 2  # slanted ingot shape
    for x in range(2 + inset, 14 - (y - 5) // 3):
        c = BLUE
        if y == 5 or x == 2 + inset:
            c = BLUE_LIGHT
        if y == 11 or x == 13 - (y - 5) // 3:
            c = BLUE_DARK
        px(img, x, y, c)
for x, y in [(6, 6), (7, 6), (8, 6), (5, 7)]:
    px(img, x, y, BLUE_SHINE)
# dark outline around the shape
alpha = img.split()[3]
for x in range(16):
    for y in range(16):
        if alpha.getpixel((x, y)) == 0:
            for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                nx, ny = x + dx, y + dy
                if 0 <= nx < 16 and 0 <= ny < 16 and alpha.getpixel((nx, ny)) > 0:
                    px(img, x, y, outline)
                    break
img.save(rp / "items/endurn_ingot.png")


# --- Recoloring helpers for the mobs ---
def hsv(c):
    r, g, b = (v / 255 for v in c[:3])
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return h * 360, s, v


def from_hsv(h, s, v, a=255):
    r, g, b = colorsys.hsv_to_rgb((h % 360) / 360, max(0, min(1, s)), max(0, min(1, v)))
    return (round(r * 255), round(g * 255), round(b * 255), a)


def ramp(colors, t):
    """Pick a color along a dark->light list (t from 0 to 1)."""
    t = max(0.0, min(1.0, t)) * (len(colors) - 1)
    i = min(int(t), len(colors) - 2)
    f = t - i
    a, b = colors[i], colors[i + 1]
    return tuple(round(a[k] + (b[k] - a[k]) * f) for k in range(3))


def recolor(src, dst, rule):
    img = Image.open(ref / src).convert("RGBA")
    for x in range(img.width):
        for y in range(img.height):
            c = img.getpixel((x, y))
            if c[3] == 0:
                continue
            img.putpixel((x, y), (*rule(c, *hsv(c))[:3], c[3]))
    img.save(rp / "entity" / dst)


# --- End Villager: purple robe, lavender skin, glowing teal eyes, Endurn-blue trim ---
LAVENDER = [(95, 70, 130), (165, 135, 205), (215, 195, 240)]
PLUM = [(35, 18, 50), (75, 40, 95)]


def villager_rule(c, h, s, v):
    if 70 <= h <= 170 and s > 0.6 and v > 0.5:      # green eyes -> glowing teal
        return (90, 255, 230)
    if 70 <= h <= 170:                              # green coat -> dark teal
        return from_hsv(178, s * 0.9, v * 1.05)
    if 185 <= h <= 260:                             # blue robe -> deep purple
        return from_hsv(282, min(1, s * 1.1), v * 0.95)
    if 35 <= h < 65 and s > 0.55:                   # gold trim -> Endurn blue
        return ramp([BLUE_DARK, BLUE, BLUE_SHINE], v)
    if (h < 12 or h > 340) and s > 0.6:             # red sash -> teal
        return from_hsv(176, 0.75, v * 1.4)
    if h < 45 and v > 0.55:                         # skin -> lavender
        return ramp(LAVENDER, (v - 0.45) / 0.45)
    if h < 45:                                      # brown leather/hair -> dark plum
        return ramp(PLUM, v / 0.55)
    return c


recolor("wandering_trader.png", "end_villager.png", villager_rule)

# --- Endurn Golem: Endurn-blue body, purple chorus vines, pink flowers, cyan eyes ---
GOLEM = [(10, 25, 80), (22, 62, 170), (42, 118, 235), (120, 190, 255)]


def golem_rule(c, h, s, v):
    if (h < 15 or h > 330) and s > 0.5 and v < 0.75:  # red eyes -> glowing cyan
        return (120, 255, 245)
    if 65 <= h <= 160 and s > 0.3:                   # green vines -> chorus purple
        return from_hsv(285, 0.55, v * 1.1)
    if 40 <= h < 65 and s > 0.5:                     # yellow flowers -> pink
        return (255, 130, 230)
    return ramp(GOLEM, (v - 0.3) / 0.7)             # iron -> Endurn


recolor("iron_golem.png", "endurn_golem.png", golem_rule)
print("Drew Endurn + End Village textures.")
