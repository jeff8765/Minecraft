"""16x16 pictures of every fish and sea creature (drawn by code; repaint any PNG in a paint program if you like,
but running make_ocean.py again draws them over - keep hand-painted ones safe).

draw(row) -> PIL image, using row["art"] = (kind, colours) from catches.py.
Grid letters: B body, D dark, E eye (or ear / light), k black, F fin, etc. - see each drawer's palette.
"""
import math
from PIL import Image

from .common import grid, hexc, shade, outline, CLEAR

INK = (24, 22, 34, 255)


def _c(c, key, default):
    return hexc(c[key]) if key in c else hexc(default)


# ---------------------------------------------------------------- an ordinary fish, side view, facing left
def fish(c):
    body, belly, fin = hexc(c["body"]), hexc(c["belly"]), hexc(c["fin"])
    length, height = c.get("length", 11), c.get("height", 4)
    bill, tail = c.get("bill", 0), c.get("tail", "fork")
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    total = bill + length + 3
    x0 = max(0, (16 - total) // 2) + bill
    cy = 8.0
    H = height / 2 + 0.5
    tops = {}
    for i in range(length):
        t = (i + 0.5) / length
        if t < 0.35:
            half = H * math.sqrt(max(0.0, 1 - ((t - 0.35) / 0.38) ** 2))
        else:
            half = H * (1 - 0.72 * ((t - 0.35) / 0.65) ** 1.4)
        half = max(half, 0.9)
        top, bot = int(round(cy - half)), int(round(cy + half)) - 1
        tops[i] = top
        for y in range(top, bot + 1):
            v = (y - top) / max(1, bot - top)
            k = body if v < 0.55 else belly
            if c.get("stripe") and abs(y - (cy - 0.5)) < 0.6 and 1 < i < length - 1:
                k = hexc(c["stripe"])
            if c.get("bars") and v < 0.6 and i % 3 == 1 and 2 < i < length - 2:
                k = hexc(c["bars"])
            if c.get("spots") and v < 0.7 and (i * 5 + y * 3) % 7 == 0 and 1 < i < length - 1:
                k = hexc(c["spots"])
            px[x0 + i, y] = k
    # tail
    tx = x0 + length
    if tail == "fork":
        shape = [(0, -1), (0, 0), (1, -2), (1, 1), (2, -3), (2, 2)]
    elif tail == "lunate":
        shape = [(0, -1), (0, 0), (1, -2), (1, -1), (1, 0), (1, 1), (2, -3), (2, -2), (2, 1), (2, 2)]
    else:
        shape = [(0, -1), (0, 0), (1, -2), (1, -1), (1, 0), (1, 1), (2, -2), (2, -1), (2, 0), (2, 1)]
    for dx, dy in shape:
        if 0 <= tx + dx < 16:
            px[tx + dx, int(cy) + dy] = fin
    # fins: back (or a big sail), and a little one underneath
    mid = length // 2
    if c.get("sail"):
        tall = 2 if c["sail"] is True else int(c["sail"])     # sail=True: 2 pixels; a number: that many (sailfish)
        for i in range(1, length - 3):
            h = tall if 2 <= i <= length - 6 else max(1, tall // 2)
            for k in range(1, h + 1):
                px[x0 + i, tops[i] - k] = fin
    else:
        for dx, h in ((-1, 1), (0, 2), (1, 1)):
            i = mid + dx
            for k in range(1, h + 1):
                px[x0 + i, tops[i] - k] = fin
    px[x0 + mid - 1, int(cy + H) - 1 + 1 if int(cy + H) < 15 else 15] = fin
    # bill (swordfish, marlin)
    for i in range(1, bill + 1):
        px[x0 - i, int(cy) - 1] = shade(body, -20)
    if c.get("trident"):                                  # the bill is a golden trident (Poseidon's Marlin)
        gold = hexc(c["trident"])
        for i in range(1, bill + 1):
            px[x0 - i, int(cy) - 1] = gold
        for i in range(max(1, bill - 1), bill + 1):
            px[x0 - i, int(cy) - 3] = px[x0 - i, int(cy) + 1] = gold
        px[x0 - max(1, bill - 1), int(cy) - 2] = px[x0 - max(1, bill - 1), int(cy)] = gold
    # eye
    ex = x0 + (2 if length > 9 else 1)
    px[ex, int(cy) - 1] = (250, 250, 250, 255)
    px[ex, int(cy) - 2 if height > 4 else int(cy) - 1] = INK if height > 4 else INK
    if height > 4:
        px[ex, int(cy) - 1] = (250, 250, 250, 255)
        px[ex, int(cy) - 2] = INK
    # mouth line
    px[x0, int(cy)] = shade(belly, -60)
    if c.get("beak"):                                     # a pale beak (the parrotfish)
        px[x0, int(cy)] = px[x0, int(cy) - 1] = hexc(c["beak"])
    img = outline(img, shade(body, -90))
    if c.get("shine"):
        _sparkle(img)
    return img


def _sparkle(img):
    px = img.load()
    for x, y in ((2, 2), (13, 3), (12, 13), (3, 12)):
        if px[x, y][3] == 0:
            px[x, y] = (255, 255, 230, 255)


def _art(rows, pal, edge=None, shine=False):
    img = grid(rows, pal)
    if edge:
        img = outline(img, edge)
    if shine:
        _sparkle(img)
    return img


# ---------------------------------------------------------------- the others, as little drawings
def angelfish(c):
    return _art([
        "........F.......",
        ".......FF.......",
        "......FFF.......",
        ".....BBBF.......",
        "....BBbBBF......",
        "...BBBbBBbF.....",
        "..BkBBbBBbBB.F..",
        ".BBBBBbBBbBBBFF.",
        "..BBBBbBBbBB.F..",
        "...BBBbBBbF.....",
        "....BBbBBF......",
        ".....BBBF.......",
        "......FFF.......",
        ".......FF.......",
        "........F.......",
        "................",
    ], {"B": c["body"], "b": c["bars"], "F": c["fin"], "k": INK}, shade(hexc(c["body"]), -110))


def squid(c):
    return _art([
        ".......BB.......",
        "......BBBB......",
        ".....BBBBBB.....",
        "....DBBBBBBD....",
        "...DDBBDBBBDD...",
        "....BBBBBBBB....",
        ".....BBBDBB.....",
        ".....BBBBBB.....",
        ".....BEBBEB.....",
        ".....BBBBBB.....",
        "....B.B..B.B....",
        "...B..B..B..B...",
        "...B.B....B.B...",
        "..B..B....B..B..",
        "..B...B..B...B..",
        ".B.....BB.....B.",
    ], {"B": c["body"], "D": c["dark"], "E": c["eye"]}, shade(hexc(c["dark"]), -60))


def octopus(c):
    return _art([
        "................",
        ".....BBBBBB.....",
        "....BBBBBBBB....",
        "...BBBBDBBBBB...",
        "...BBBBBBBDBB...",
        "...BEEBBBBEEB...",
        "...BEkBBBBEkB...",
        "....BBBBBBBB....",
        "...BBBBBBBBBB...",
        "..BB.BB..BB.BB..",
        ".BB.BB.BB.BB.BB.",
        ".B..B..BB..B..B.",
        ".BB.BB.B..BB.BB.",
        "..B..B.BB.B..B..",
        "...........B....",
        "................",
    ], {"B": c["body"], "D": c["dark"], "E": c["eye"], "k": INK}, shade(hexc(c["dark"]), -60))


def stingray(c):
    return _art([
        "................",
        "................",
        ".......BB.......",
        "......BkBk......",
        ".....BBBBBB.....",
        "...BBBBsBBBBB...",
        ".BBBBsBBBBBsBBB.",
        "BBBBBBBBsBBBBBBB",
        ".BBBsBBBBBBBsBB.",
        "...BBBBBsBBBB...",
        ".....BBBBBB.....",
        "......BBBB......",
        ".......BB.......",
        ".......B........",
        "........B.......",
        ".........B......",
    ], {"B": c["body"], "s": c["spots"], "k": INK}, shade(hexc(c["body"]), -80))


def eel(c):
    body, belly, fin = hexc(c["body"]), hexc(c["belly"]), hexc(c["fin"])
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    for x in range(1, 16):
        yc = 8 + 2.6 * math.sin((x - 1) * 0.55)
        thick = 2 if x < 13 else 1
        top = int(round(yc - 1))
        for k in range(thick + (1 if x < 4 else 0)):
            y = top + k
            if 0 <= y < 16:
                px[x, y] = body if k == 0 else belly
                if c.get("spots") and 2 < x < 14 and (x * 3 + k * 2) % 4 == 0:
                    px[x, y] = hexc(c["spots"])        # (the moray's speckles)
        if 3 < x < 15 and 0 <= top - 1 < 16:
            px[x, top - 1] = fin
    px[1, int(round(8 - 1))] = body
    px[2, 7] = (250, 250, 250, 255)
    img = outline(img, shade(body, -70))
    return img


def anglerfish(c):
    return _art([
        "..LL............",
        "..LL............",
        "...d............",
        "....d...........",
        ".....dBBBBB.....",
        "....BBBBBBBBB...",
        "...BBBEBBBBBBB.D",
        "..BBBBBBBBBBBBDD",
        ".TBTBTBBBBBBBBDD",
        "..kkkkkBBDBBBBDD",
        ".TBTBTBBBBBBBB.D",
        "..BBBBBBBBBBB...",
        "...BBBBBDBBB....",
        ".....BBBBB......",
        "................",
        "................",
    ], {"B": c["body"], "D": c["dark"], "L": c["light"], "d": c["dark"], "T": c["teeth"], "k": INK,
        "E": "f2f2f2"}, shade(hexc(c["dark"]), -30))


def hammerhead(c):
    return _art([
        "................",
        ".kBBBBBBBBBBBBk.",
        ".BBBBBBBBBBBBBB.",
        "......BBBB......",
        "......BBBB......",
        ".....BBBBBB.....",
        "..DD.BBBBBB.DD..",
        ".DDDBBBBBBBBDDD.",
        "....BBBBBBBB....",
        ".....BBBBBB.....",
        "......BBBB......",
        ".....DBBBBD.....",
        "......BBBB......",
        ".......BB.......",
        "......DBBD......",
        ".....DD..DD.....",
    ], {"B": c["body"], "D": c["dark"], "k": INK}, shade(hexc(c["dark"]), -60))


def shrimp(c):
    return _art([
        "................",
        ".A..............",
        "..A.............",
        "...A..BBBB......",
        "....ABBDBBDB....",
        "....kBBDBBDBB...",
        "...BBBBDBBDBBB..",
        "....BBBDBBDBBB..",
        ".....L.L.L.BBD..",
        ".....L.L.L.BBD..",
        "..........DBB...",
        ".........BBBD...",
        "........BB.BB...",
        "................",
        "................",
        "................",
    ], {"B": c["body"], "D": c["dark"], "A": c["dark"], "L": c["dark"], "k": INK}, shade(hexc(c["dark"]), -70))


def starfish(c):
    return _art([
        "................",
        ".......B........",
        "......BBB.......",
        "......BdB.......",
        ".....BBBBB......",
        "BBBBBBBdBBBBBBB.",
        ".BBdBBBBBBBdBB..",
        "..BBBBBdBBBBB...",
        "....BBBBBBB.....",
        "....BBBdBBB.....",
        "...BBBB.BBBB....",
        "...BBd...dBB....",
        "..BBB.....BBB...",
        "..BB.......BB...",
        ".B...........B..",
        "................",
    ], {"B": c["body"], "d": c["dots"]}, shade(hexc(c["dark"]), -40))


def hermit(c):
    return _art([
        "................",
        "................",
        "........SSSS....",
        "......SSsSSSS...",
        ".....SSsSSSsSS..",
        "....SSsSSssSsSS.",
        "....SsSSsSSsSSS.",
        "....SsSSSssSSSS.",
        "....SSsSSSSSSS..",
        ".k..BSSsssSSSS..",
        ".B.BBBSSSSSSS...",
        "CCBBBBB.........",
        "CC.BB.L.L.......",
        "...L.L..........",
        "................",
        "................",
    ], {"S": c["shell"], "s": c["swirl"], "B": c["body"], "C": c["body"], "L": shade(hexc(c["body"]), -50),
        "k": INK}, shade(hexc(c["swirl"]), -60))


def jellyfish(c):
    return _art([
        "................",
        ".....BBBBBB.....",
        "...BBGGBBBBBB...",
        "..BBGGBBBBBBBB..",
        "..BGBBBBBBBBBB..",
        ".BBBBBBBBBBBBBB.",
        ".DDBDDBDDBDDBDD.",
        "..D..D..D..D....",
        "..D...D.D...D...",
        "...D..D..D..D...",
        "...D...D.D...D..",
        "..D...D..D..D...",
        "..D..D...D...D..",
        "...D.D..D....D..",
        "................",
        "................",
    ], {"B": c["body"], "D": c["dark"], "G": c["glow"]}, shade(hexc(c["dark"]), -50))


def seahorse(c):
    return _art([
        "......BB........",
        ".....BBBB.......",
        "....BBkBBF......",
        "BBBBBBBBB.......",
        "....BBBBBF......",
        ".....BBBBBF.....",
        ".....BDBBBF.....",
        "......BDBBF.....",
        "......BBDBB.....",
        ".......BDBB.....",
        ".......BBDB.....",
        "........BBB.....",
        "....BB..BBB.....",
        "...B..B.BB......",
        "....B..BB.......",
        ".....BBB........",
    ], {"B": c["body"], "D": c["dark"], "F": c["dark"], "k": INK}, shade(hexc(c["dark"]), -60))


def sand_dollar(c):
    body, dark = hexc(c["body"]), hexc(c["dark"])
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 6.8:
                px[x, y] = shade(body, -18) if d > 5.9 else body
    for a in range(5):
        ang = math.radians(-90 + a * 72)
        for r in (1.5, 2.5, 3.5):
            for side in (-0.35, 0.35):
                x = 7.5 + r * math.cos(ang + side / r * 1.6)
                y = 7.5 + r * math.sin(ang + side / r * 1.6)
                px[int(x), int(y)] = dark
    px[7, 7] = px[8, 8] = shade(dark, -20)
    return outline(img, shade(dark, -50))


def sea_bunny(c):
    return _art([
        "................",
        "................",
        "................",
        "....E....E......",
        "....EE..EE......",
        "....BEBBEB......",
        "...BBBBBBBBB....",
        "..BBkBkBBkBBB...",
        ".BBBBBBkBBBkBB..",
        ".BkBBkBBBBBBBBB.",
        ".BBBBBBBkBBkBBB.",
        "..BBkBBBBBBBBB..",
        "...BBBBBBBBB....",
        "................",
        "................",
        "................",
    ], {"B": c["body"], "E": c["ear"], "k": c["dark"]}, (150, 150, 140, 255))


def crab(c):
    rows = [
        "................",
        ".CC..........CC.",
        "CCCC........CCCC",
        "CC.C........C.CC",
        ".CCC........CCC.",
        "..CC..k..k..CC..",
        "...C..D..D..C...",
        "...CBBBBBBBBC...",
        "...BBBBBBBBBB...",
        "..BBBBBBBBBBBB..",
        "..BBBBBBBBBBBB..",
        ".LBBBBBBBBBBBBL.",
        "L.LDDDDDDDDDDL.L",
        "L.L.L......L.L.L",
        "..L.L......L.L..",
        "................",
    ]
    if c.get("spider"):          # a spider crab: a small shell high up on very long, thin legs
        rows = [
            "................",
            "..CC........CC..",
            "...C........C...",
            "...C..k..k..C...",
            "....C.D..D.C....",
            ".....BBBBBB.....",
            "LLLLBBBBBBBBLLLL",
            "L...BBBBBBBB...L",
            "L...BBBBBBBB...L",
            "L..LLBBBBBBLL..L",
            "L..L..DDDD..L..L",
            "L..L........L..L",
            "L..L........L..L",
            "L..L........L..L",
            "L..L........L..L",
            "L..L........L..L",
        ]
        if c.get("spikes"):
            rows[7] = "L...BSBBBBSB...L"
            rows[8] = "L...BBBSSBBB...L"
        if c.get("spots"):       # pale blotches on the shell (the Japanese spider crab)
            rows[7] = "L...BWBBBBWB...L"
            rows[8] = "L...BBBWWBBB...L"
        return _art(rows, {"B": c["body"], "C": c["body"], "D": c["dark"], "L": c["body"], "k": c["eye"],
                           "S": shade(hexc(c["body"]), 70), "W": c.get("spots", c["body"])},
                    shade(hexc(c["dark"]), -50), c.get("shine"))
    if c.get("long"):
        rows[13] = "L.L.L......L.L.L"
        rows[14] = "L.L.L......L.L.L"
        rows[15] = "L...L......L...L"
    if c.get("spikes"):
        rows[8] = "...BSBBSBBSBB..."
        rows[9] = "..BBBBSBBSBBBB.."
    return _art(rows, {"B": c["body"], "C": c["body"], "D": c["dark"], "L": c["dark"], "k": c["eye"],
                       "S": shade(hexc(c["body"]), 70)}, shade(hexc(c["dark"]), -50), c.get("shine"))


def lobster(c):
    return _art([
        "..C..........C..",
        ".CCC........CCC.",
        ".C.C........C.C.",
        ".CCC.A....A.CCC.",
        "..CC..A..A..CC..",
        "...CC.BBBB.CC...",
        "....CBkBBkBC....",
        ".....BBBBBB.....",
        "....LBBBBBBL....",
        "...L.BBBBBB.L...",
        "....LBDDDDBL....",
        "......BBBB......",
        "......DDDD......",
        "......BBBB......",
        ".....BBBBBB.....",
        "....BB.BB.BB....",
    ], {"B": c["body"], "C": c["body"], "D": c["dark"], "A": c["dark"], "L": c["dark"], "k": c["eye"]},
        shade(hexc(c["dark"]), -50), c.get("shine"))


def shark(c):
    """A shark seen from the side, nose to the left: tall back fin, crescent tail, white belly.
    Colours: body, belly, fin, and tip (fin tips, e.g. the reef shark's dark tips; default = fin)."""
    rows = [
        "................",
        "................",
        "......T.........",
        ".....FF........T",
        "....FFF.......F.",
        "...BBBBBBBBB.FF.",
        "..BBBBBBBBBBBF..",
        ".BkBgBBBBBBBB...",
        "BBBBgBBBBBBBB...",
        ".WWWgWWWWWBBF...",
        "..WWWWWWWB..FF..",
        "....FF.......T..",
        ".....T..........",
        "................",
        "................",
        "................",
    ]
    if c.get("bars"):            # dark stripes down its back (the tiger shark)
        rows[5] = "...BBsBBsBBs.FF."
        rows[6] = "..BBBsBBsBBsBF.."
        rows[7] = ".BkBgsBBsBBsB..."
    return _art(rows, {"B": c["body"], "W": c["belly"], "F": c["fin"], "T": c.get("tip", c["fin"]),
                       "g": "%02x%02x%02x" % shade(hexc(c["body"]), -35)[:3], "k": INK, "s": c.get("bars", c["body"])},
                shade(hexc(c["fin"]), -70))


def butterflyfish(c):
    """A round reef fish with a dark band over its eye and a fake eye-spot near its tail."""
    return _art([
        "................",
        "................",
        "......FFFF......",
        ".....YYYYYF.....",
        "....WDYYYYYF....",
        "...WWDYYYYYYF...",
        "..WkWDYYYYYSY.F.",
        ".WWWWDYYYYYYYFF.",
        "..WWWDYYYYYYY.F.",
        "...WWDYYYYYYF...",
        "....WDYYYYYF....",
        ".....YYYYYF.....",
        "......FFFF......",
        "................",
        "................",
        "................",
    ], {"Y": c["body"], "W": c["face"], "D": c["band"], "S": c["band"], "F": c["fin"], "k": INK},
        shade(hexc(c["fin"]), -90))


def school(c):
    """Lots of little fish swimming together."""
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    body, belly, tail = hexc(c["body"]), hexc(c["belly"]), hexc(c["fin"])
    for ox, oy in ((1, 1), (9, 2), (4, 5), (10, 7), (0, 9), (6, 11), (10, 13)):
        mini = [(1, 0, body), (2, 0, body), (3, 0, body), (5, 0, tail),
                (0, 1, body), (1, 1, INK), (2, 1, body), (3, 1, body), (4, 1, body), (5, 1, tail),
                (1, 2, belly), (2, 2, belly), (3, 2, belly), (5, 2, tail)]
        for dx, dy, k in mini:
            if 0 <= ox + dx < 16 and 0 <= oy + dy < 16:
                px[ox + dx, oy + dy] = k
    return outline(img, shade(body, -80))


def goby(c):
    """The bumblebee goby: a tiny round-headed fish with yellow and black bands, facing left."""
    return _art([
        "................",
        "................",
        "................",
        "................",
        "......F.F.......",
        "....YYKYYKYYF...",
        "...YYYKYYKYYYFF.",
        "..YkYYKYYKYYYFFF",
        "..YYYYKYYKYYYFFF",
        "...YYYKYYKYYYFF.",
        "....YYKYYKYYF...",
        ".....F...F......",
        "................",
        "................",
        "................",
        "................",
    ], {"Y": c["body"], "K": c["band"], "F": c["fin"], "k": "1c1c1c"}, shade(hexc(c["band"]), 10))


def pistol_shrimp(c):
    """A little shrimp with one giant snapping claw, facing left."""
    return _art([
        "................",
        "................",
        "..A.............",
        "...A............",
        ".CCCC.A.........",
        "CCCCCC.ABBBB....",
        "CCCCCCCBBDBBDB..",
        ".CCCCC.kBBDBBDBB",
        "...CC.BBBBDBBDBB",
        "......BBBBDBBBDB",
        ".......L.L.L.BBD",
        ".......L.L.L.BBD",
        "............DBB.",
        "...........BBBD.",
        "..........BB.BB.",
        "................",
    ], {"B": c["body"], "D": c["dark"], "A": c["dark"], "L": c["dark"], "C": c["claw"], "k": INK},
        shade(hexc(c["dark"]), -60))


def whale_shark(c):
    """The whale shark from the side, nose to the left: a wide flat head with the mouth right at the front,
    white spots on its grey-blue back, a big tail."""
    return _art([
        "................",
        "................",
        "................",
        ".......FF.......",
        "......FFF......F",
        "..BBBBBBBBBBB.FF",
        ".BBsBBsBBsBBBBF.",
        "BkBBBsBBsBBsBBB.",
        "mmBsBBsBBsBBBBF.",
        "WWWWWWWWWWBBB.FF",
        ".WWWWWWWWBB....F",
        "...FF...........",
        "................",
        "................",
        "................",
        "................",
    ], {"B": c["body"], "W": c["belly"], "F": c["fin"], "s": c["spots"], "k": INK,
        "m": "%02x%02x%02x" % shade(hexc(c["body"]), -45)[:3]}, shade(hexc(c["fin"]), -60))


# ---------------------------------------------------------------- added 2026-12-06 ("more fish!")
def _inside(x, y, cx, cy, rx, ry):
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1


def _blank():
    img = Image.new("RGBA", (16, 16), CLEAR)
    return img, img.load()


def clownfish(c):
    """Orange with three white bands edged in black, round black-edged fins, facing left."""
    body, band, edge = hexc(c["body"]), hexc(c["band"]), hexc(c["edge"])
    img, px = _blank()
    cx, cy, rx, ry = 6.5, 8.0, 5.6, 3.3
    for y in range(16):
        for x in range(16):
            if _inside(x, y, cx, cy, rx, ry):
                px[x, y] = body
    for bx in (3, 7, 10):                        # behind the eye, the middle, by the tail
        for y in range(16):
            if px[bx, y][3]:
                px[bx, y] = band
                if px[bx + 1, y][3] and bx < 10:
                    px[bx + 1, y] = edge
    for x, y in ((5, 4), (6, 4), (7, 3), (8, 4), (9, 4), (6, 12), (7, 12)):   # back fin, belly fin
        px[x, y] = body if y != 3 else edge
    for dx, ys in ((0, (6, 7, 8, 9)), (1, (5, 6, 7, 8, 9, 10)), (2, (5, 6, 9, 10))):   # a round tail
        for y in ys:
            px[12 + dx, y] = body if dx < 2 else edge
    px[2, 7] = (250, 250, 250, 255)
    px[2, 6] = INK
    return outline(img, shade(edge, 10))


def tang(c):
    """The blue tang: a tall, oval blue fish with a black swoosh on its side and a yellow tail, facing left."""
    body, mark, tail = hexc(c["body"]), hexc(c["mark"]), hexc(c["tail"])
    img, px = _blank()
    cx, cy, rx, ry = 7.0, 8.0, 5.6, 4.6
    for y in range(16):
        for x in range(16):
            if _inside(x, y, cx, cy, rx, ry):
                px[x, y] = body
    # the black "painter's palette" mark: from behind the eye along the back, looping down to the tail
    for x, y in ((3, 6), (4, 5), (5, 5), (6, 5), (7, 5), (8, 6), (9, 6), (10, 7), (11, 8),
                 (4, 7), (5, 8), (6, 8), (7, 9), (8, 9), (9, 9), (10, 9), (11, 9), (12, 8)):
        if px[x, y][3]:
            px[x, y] = mark
    for x in range(4, 11):                        # a dark edge along the back fin
        px[x, 3] = shade(body, -40)
    for dx, ys in ((0, (7, 8, 9)), (1, (6, 7, 8, 9, 10)), (2, (5, 6, 10, 11))):
        for y in ys:
            px[12 + dx, y] = tail
    px[2, 7] = (250, 250, 250, 255)
    px[2, 6] = INK
    return outline(img, shade(body, -100))


def lionfish(c):
    """A striped lionfish with long spiky fins fanning out above it and big fan fins below, facing left."""
    body, stripe, fin = hexc(c["body"]), hexc(c["stripe"]), hexc(c["fin"])
    img, px = _blank()
    cx, cy, rx, ry = 7.0, 8.5, 4.6, 2.6
    for y in range(16):
        for x in range(16):
            if _inside(x, y, cx, cy, rx, ry):
                px[x, y] = stripe if x % 2 == 0 else body
    for dx, ys in ((0, (7, 8, 9, 10)), (1, (6, 7, 10, 11))):          # little tail
        for y in ys:
            px[12 + dx, y] = fin
    px[3, 8] = (250, 250, 250, 255)
    px[3, 7] = INK
    img = outline(img, shade(body, -80))
    px = img.load()
    # long striped spines along the back, leaning back (drawn over, thin)
    for i, x0 in enumerate((4, 5, 6, 7, 8, 9, 10)):
        top = 6
        for k in range(1, 6 if i % 2 == 0 else 5):
            x, y = x0 + k // 2, top - k
            if 0 <= y < 16 and 0 <= x < 16:
                px[x, y] = stripe if k % 2 else body
    # the big fan fins below, spreading down and back
    for x1, y1 in ((3, 14), (5, 15), (7, 15), (9, 15), (11, 14)):
        x0, y0 = 6, 10
        n = max(abs(x1 - x0), abs(y1 - y0))
        for t in range(1, n + 1):
            x = round(x0 + (x1 - x0) * t / n)
            y = round(y0 + (y1 - y0) * t / n)
            if px[x, y][3] == 0 or y > 11:
                px[x, y] = fin if t % 2 else stripe
    return img


def flounder(c):
    """A flatfish seen from above: a flat oval with a frilly fin all round, both eyes on its top side, a tail."""
    body, dark, edge, eye = hexc(c["body"]), hexc(c["dark"]), hexc(c["edge"]), hexc(c["eye"])
    img, px = _blank()
    cx, cy, rx, ry = 7.0, 8.0, 6.2, 4.6
    for y in range(16):
        for x in range(16):
            if _inside(x, y, cx, cy, rx, ry):
                px[x, y] = edge if not _inside(x, y, cx, cy, rx - 1.2, ry - 1.2) else body
                if px[x, y] == body and (x * 7 + y * 3) % 9 == 0:
                    px[x, y] = dark
    for dx, ys in ((0, (7, 8)), (1, (6, 7, 8, 9)), (2, (5, 6, 9, 10))):
        for y in ys:
            px[13 + dx, y] = edge
    for x, y in ((3, 6), (4, 5)):           # both eyes on top, one above the other
        px[x, y] = (250, 250, 250, 255)
    px[3, 5] = eye
    px[4, 4] = eye
    px[2, 8] = shade(dark, -30)            # the crooked mouth
    return outline(img, shade(dark, -50))


def cuttlefish(c):
    """A cuttlefish from the side, head to the left: a plump body with zebra stripes on its back, a thin wavy fin
    all round its edge, a big eye, and its arms bunched up in front."""
    return _art([
        "................",
        "................",
        "................",
        "................",
        "......FFFFFFFF..",
        ".....BBDBBDBBDB.",
        "....BBBDBBDBBDBF",
        "..BBWWBBBBBBBBBF",
        ".BBBkWBBBBBBBBBF",
        "AABBBBBBLLLLLLBF",
        "AAAABBLLLLLLLLF.",
        "A.A.A.FFFFFFFF..",
        ".A.A............",
        "................",
        "................",
        "................",
    ], {"B": c["body"], "D": c["dark"], "F": c["fin"], "L": "%02x%02x%02x" % shade(hexc(c["body"]), 35)[:3],
        "A": "%02x%02x%02x" % shade(hexc(c["body"]), -25)[:3], "W": "fafafa", "k": c["eye"]},
        shade(hexc(c["dark"]), -40))


def sunfish(c):
    """The ocean sunfish from the side: a round, flat body with a very tall fin on top and underneath, no real tail
    (just a frilly edge), a little mouth, facing left."""
    body, belly, fin = hexc(c["body"]), hexc(c["belly"]), hexc(c["fin"])
    img, px = _blank()
    cx, cy, rx, ry = 7.0, 8.0, 5.4, 4.2
    for y in range(16):
        for x in range(16):
            if _inside(x, y, cx, cy, rx, ry):
                px[x, y] = body if y < 9 else belly
                if y < 9 and (x * 5 + y * 3) % 11 == 0:
                    px[x, y] = shade(body, 14)
    for y in range(0, 5):                       # the tall top fin
        for x in (9, 10):
            if y >= (1 if x == 10 else 0):
                px[x + (1 if y < 2 else 0), y] = fin
    for y in range(11, 16):                     # and the one underneath
        for x in (9, 10):
            px[x + (1 if y > 13 else 0), y] = fin
    for y in range(5, 11):                      # the frilly back edge (the "clavus")
        px[12, y] = fin if y % 2 else shade(fin, 20)
    px[3, 6] = (250, 250, 250, 255)
    px[3, 7] = INK
    px[1, 8] = shade(belly, -70)                # the little round mouth
    px[6, 8] = shade(body, -30)                 # the little side fin
    return outline(img, shade(fin, -70))


def manta(c):
    """A manta ray seen from above, head up: huge wide wings, two curly horn fins at the front, white shoulder
    patches, a thin tail."""
    return _art([
        "................",
        "................",
        "................",
        "......H..H......",
        "......HBBH......",
        ".....BBBBBB.....",
        "...BBBWBBWBBB...",
        ".BBBBWWBBWWBBBB.",
        "BBBBBBBBBBBBBBBB",
        ".BBBBBBBBBBBBBB.",
        "...BBBBBBBBBB...",
        ".....BBDDBB.....",
        ".......BB.......",
        ".......D........",
        "........D.......",
        "................",
    ], {"B": c["body"], "W": c["patch"], "H": c["dark"], "D": c["dark"]}, shade(hexc(c["dark"]), 30))


def eggs(c):
    """A clump of round fish eggs, each with a tiny baby fish's dark eye inside."""
    body, light, eye = hexc(c["body"]), hexc(c["light"]), hexc(c["eye"])
    img, px = _blank()
    spots = ((5, 5), (9, 4), (12, 7), (4, 9), (8, 8), (11, 11), (6, 12), (2, 6))
    for ex, ey in spots:
        for y in range(ey - 2, ey + 2):
            for x in range(ex - 2, ex + 2):
                if 0 <= x < 16 and 0 <= y < 16 and (x + 0.5 - ex) ** 2 + (y + 0.5 - ey) ** 2 <= 2.9:
                    px[x, y] = body
    for ex, ey in spots:
        px[ex - 1, ey - 1] = light              # the shine
        px[ex, ey] = eye                        # a tiny eye
    return outline(img, shade(body, -90))


def fry(c):
    """Three tiny see-through baby fish with big eyes and a little yolk sac under each."""
    body, dark, yolk = hexc(c["body"]), hexc(c["dark"]), hexc(c["yolk"])
    img, px = _blank()
    for ox, oy in ((2, 3), (8, 7), (3, 11)):
        for dx, dy, k in ((0, 0, INK), (1, 0, INK), (0, 1, INK), (1, 1, body), (2, 0, body), (2, 1, body),
                          (3, 0, body), (3, 1, body), (4, 0, body), (4, 1, dark), (5, 0, dark), (6, 0, dark),
                          (5, 1, dark), (6, -1, dark), (7, -1, dark), (6, 1, dark), (7, 1, dark),
                          (1, 2, yolk), (2, 2, yolk)):
            x, y = ox + dx, oy + dy
            if 0 <= x < 16 and 0 <= y < 16:
                px[x, y] = k
    return outline(img, shade(dark, -60))


def _shell_rings(px, cx, cy, rx, ry, body, dark, top_cut=0):
    for y in range(16):
        for x in range(16):
            if _inside(x, y, cx, cy, rx, ry) and y >= top_cut:
                d = math.hypot((x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry)
                ring = int(d * 4.5)
                px[x, y] = dark if ring in (2, 4) and (x + y) % 5 else body


def clam(c):
    """A closed clam: two puffy shells with growth ridges, shut tight along a wavy line across the middle."""
    body, dark = hexc(c["body"]), hexc(c["dark"])
    img, px = _blank()
    cx, cy, rx, ry = 7.5, 8.0, 7.4, 4.6
    for y in range(16):
        for x in range(16):
            t = (x + 0.5 - cx) / rx
            if abs(t) > 1:
                continue
            half = ry * (1 - t * t) ** 0.8                     # a lens shape: round in the middle, pointed at the ends
            dy = y + 0.5 - cy
            if abs(dy) > half:
                continue
            ridge = int((half - abs(dy)) * 1.6)
            px[x, y] = dark if ridge in (1, 4) else shade(body, 22) if ridge >= 6 else body
    for x in range(1, 15):                                     # where the two shells meet
        y = int(cy) + (0 if x % 3 else -1)
        if px[x, y][3]:
            px[x, y] = shade(dark, -45)
    return outline(img, shade(dark, -55))


def pearl_clam(c):
    """An open clam with a big shiny pearl inside."""
    return _art([
        "................",
        "...SSSSSSSSSS...",
        "..SsSSsSSsSSsS..",
        ".SSSSSSSSSSSSSS.",
        ".IIIIIIIIIIIIIS.",
        "..IIIIIIIIIIIS..",
        "..............S.",
        ".......PP.....S.",
        "......PWPP....S.",
        ".IIIIIPPPpIIIIS.",
        ".IIIIIIppIIIIII.",
        ".SIIIIIIIIIIIIS.",
        "..SSSSSSSSSSSS..",
        "...SsSSsSSsSSS..",
        ".....SSSSSS.....",
        "................",
    ], {"S": c["body"], "s": c["dark"], "I": c["inside"], "P": c["pearl"], "W": "ffffff",
        "p": "%02x%02x%02x" % shade(hexc(c["pearl"]), -40)[:3]}, shade(hexc(c["dark"]), -50), True)


def oyster(c):
    """An oyster on its half shell: a rough, lumpy grey rim, shiny pearly inside, and the oyster in the middle."""
    body, light, dark = hexc(c["body"]), hexc(c["light"]), hexc(c["dark"])
    pearly, meat = hexc(c["pearly"]), hexc(c["meat"])
    img, px = _blank()
    cx, cy = 7.5, 8.0
    for y in range(16):
        for x in range(16):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            ang = math.atan2(dy, dx)
            edge = 1 + 0.12 * math.sin(ang * 5 + 1) + 0.06 * math.sin(ang * 9)   # a wobbly, lumpy outline
            d = math.hypot(dx / 7.2, dy / 5.6 * (1.15 if dx < 0 else 1.0)) / edge
            if d > 1:
                continue
            if d > 0.74:
                px[x, y] = (body, light, dark)[(x * 2 + y * 3) % 3] if d < 0.9 else dark     # the rough rim
            elif d > 0.5:
                px[x, y] = pearly if (x + y) % 4 else shade(pearly, -25)
            else:
                px[x, y] = meat if d < 0.4 else shade(meat, -45)                          # the frilly edge
    return outline(img, shade(dark, -45))


def scallop(c):
    """A scallop shell: a fan of ribs with two little 'ears' at the hinge."""
    body, dark, light = hexc(c["body"]), hexc(c["dark"]), hexc(c["light"])
    img, px = _blank()
    hx, hy = 7.5, 13.0
    for y in range(16):
        for x in range(16):
            dx, dy = x + 0.5 - hx, hy - (y + 0.5)
            r = math.hypot(dx, dy)
            if dy < 0 or r > 11.5:
                continue
            ang = math.degrees(math.atan2(dx, dy))
            if abs(ang) <= 52:
                rib = int((ang + 52) / 9)
                px[x, y] = dark if (ang + 52) % 9 < 2.2 else (light if rib % 2 else body)
    for y in (12, 13, 14):                         # the ears
        for x in range(4, 12):
            px[x, y] = body if y < 14 else dark
    return outline(img, shade(dark, -50))


def urchin(c):
    """A spiky sea urchin: a round body bristling with long spines."""
    body, spine, tip = hexc(c["body"]), hexc(c["spine"]), hexc(c["tip"])
    img, px = _blank()
    cx = cy = 7.5
    for k in range(16):
        a = k * math.pi / 8 + 0.2
        for r in range(4, 8):
            x, y = int(round(cx + r * math.cos(a))), int(round(cy + r * math.sin(a)))
            if 0 <= x < 16 and 0 <= y < 16:
                px[x, y] = tip if r == 7 else spine
    for y in range(16):
        for x in range(16):
            if math.hypot(x - cx, y - cy) <= 4.0:
                px[x, y] = shade(body, 25) if (x + y) % 4 == 0 else body
    px[6, 6] = shade(body, 50)
    return img


def horseshoe_crab(c):
    """A horseshoe crab from above: a round helmet of a shell, a spiky middle, a long pointed tail."""
    return _art([
        "................",
        ".....BBBBBB.....",
        "...BBBBBBBBBB...",
        "..BBkBBDDBBkBB..",
        ".BBBBBBDDBBBBBB.",
        ".BBBBBBDDBBBBBB.",
        "BBBBBBBDDBBBBBBB",
        "BBBBBDDDDDDBBBBB",
        "BB..AAAAAAAA..BB",
        "B..SAAADDAAAS..B",
        "....SAADDAAS....",
        "......AAAA......",
        ".......TT.......",
        ".......TT.......",
        ".......TT.......",
        ".......T........",
    ], {"B": c["body"], "A": "%02x%02x%02x" % shade(hexc(c["body"]), -12)[:3], "D": c["dark"], "S": c["dark"],
        "T": c["dark"], "k": c["eye"]}, shade(hexc(c["dark"]), -40))


def nautilus(c):
    """A nautilus from the side: a round, coiled shell with tiger stripes, its hood and lots of little arms poking
    out on the left."""
    body, stripe, dark, skin = hexc(c["body"]), hexc(c["stripe"]), hexc(c["dark"]), hexc(c["skin"])
    img, px = _blank()
    cx, cy, R = 9.0, 7.5, 6.3
    for y in range(16):
        for x in range(16):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            r = math.hypot(dx, dy)
            if r > R:
                continue
            ang = math.atan2(dy, dx)
            if dy < -0.2 and r > 2.2 and int((ang + math.pi) / 0.42) % 2 == 0:
                px[x, y] = stripe                            # stripes on the top half of the shell
            else:
                px[x, y] = body
            spiral = 1.0 + (ang + math.pi) / (2 * math.pi) * 2.2  # the coil in the middle
            if abs(r - spiral) < 0.45 or r < 1.0:
                px[x, y] = dark
    for y in range(8, 13):                                    # the hood and arms, out of the opening
        for x in range(1, 5):
            if x >= 3 or y in (9, 11):
                px[x, y] = skin if x >= 3 else shade(skin, -25)
    px[0, 9] = px[0, 11] = shade(skin, -25)
    px[4, 9] = INK                                            # an eye
    return outline(img, shade(dark, -20))


# ---------------------------------------------------------------- the super-rare tiers (rarity 6-10)
def _tri(px, a, b, c, colour):
    """Fill a triangle (corners a, b, c) on a 16 x 16 picture."""
    def side(p, q, r):
        return (p[0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[1] - r[1])
    for y in range(16):
        for x in range(16):
            pt = (x + 0.5, y + 0.5)
            d1, d2, d3 = side(pt, a, b), side(pt, b, c), side(pt, c, a)
            if not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0)):
                px[x, y] = colour


def kraken(c):
    """A baby kraken: a round purple head with big yellow eyes and glowing spots, curly tentacles."""
    return _art([
        "................",
        ".....BBBBBB.....",
        "....BBGBBGBB....",
        "...BBBBBBBBBB...",
        "...BBGBBBBBBB...",
        "...BEEkBBEEkB...",
        "...BEEEBBEEEB...",
        "....BBBBBBBB....",
        "...DBBBBBBBBD...",
        "..DD.DB..BD.DD..",
        ".DD..D.BB.D..DD.",
        ".D..DD.D.D.DD..D",
        ".DD.D..D..D.D.DD",
        "..D.DD.DD.DD.D..",
        "....D...D...D...",
        "................",
    ], {"B": c["body"], "D": c["dark"], "E": c["eye"], "G": c["glow"], "k": INK}, shade(hexc(c["dark"]), -40))


def serpent(c):
    """A sea serpent: its head and neck up out of the waves, a big hump behind, the tip of its tail. horns: two horns
    on its head (the Leviathan)."""
    rows = [
        "................",
        "..FF............",
        ".BBBF...........",
        "BkBBBF..........",
        "BBBBBB..........",
        "mm.BBB...FFF....",
        "...BBB..BBBBF...",
        "...BBL.BBLLBBF..",
        "...BBL.BBL.LBB.F",
        "...BBL.BBL..BBBF",
        "...BBL.BBL..LBB.",
        "wWwWwWwWwWwWwWwW",
        ".w.w.w.w.w.w.w.w",
        "................",
        "................",
        "................",
    ]
    if c.get("horns"):
        rows[0], rows[1] = ".H..H...........", "..HH.F.........."
    return _art(rows, {"B": c["body"], "L": c["belly"], "F": c["fin"], "H": c["fin"], "k": c["eye"],
                       "m": "%02x%02x%02x" % shade(hexc(c["body"]), -50)[:3], "W": "5ab0e8", "w": "a8dcf8"},
                shade(hexc(c["body"]), -60))


def purse(c):
    """A glowing mermaid's purse: a little pillow-shaped egg case with a curly tendril at each corner."""
    return _art([
        "................",
        ".TT..........TT.",
        "..T..........T..",
        "...T........T...",
        "....BBBBBBBB....",
        "...BBGGGGGGBB...",
        "...BGGLLLLGGB...",
        "...BGLLLLLLGB...",
        "...BGLLLLLLGB...",
        "...BGGLLLLGGB...",
        "...BBGGGGGGBB...",
        "....BBBBBBBB....",
        "...T........T...",
        "..T..........T..",
        ".TT..........TT.",
        "................",
    ], {"B": c["body"], "G": c["glow"], "L": c["light"], "T": c["body"]}, shade(hexc(c["body"]), -40))


def comet(c):
    """A comet fish: a little star-spotted fish shooting along with a long glowing tail behind it."""
    body, spots, tail, glow = hexc(c["body"]), hexc(c["spots"]), hexc(c["tail"]), hexc(c["glow"])
    img, px = _blank()
    for k, (dx, dy) in enumerate(((0, 0), (1, -1), (-1, 1))):       # the tail streaks, down and back
        for t in range(9):
            x, y = 8 + dx + t, 7 + dy + t * 0.8
            if 0 <= x < 16 and 0 <= int(y) < 16:
                px[x, int(y)] = glow if (t + k) % 3 == 0 else tail
    for y in range(16):
        for x in range(16):
            if _inside(x, y, 5.0, 6.0, 4.0, 3.0):
                px[x, y] = spots if (x * 3 + y * 5) % 7 == 0 else body
    px[2, 5] = (250, 250, 250, 255)
    px[2, 4] = INK
    return outline(img, shade(body, -20))


def barreleye(c):
    """The barreleye: a dark little fish with a see-through dome of a head and green eyes inside it."""
    head = hexc(c["head"])
    head = (head[0], head[1], head[2], 150)                          # see-through
    return _art([
        "................",
        "................",
        "................",
        "...HHHHH........",
        "..HHEHHHH.......",
        "..HHEHHHHH......",
        ".BBBBBBBBBBBB..F",
        "BBBBBBBBBBBBBFFF",
        "mBBBBBBBBBBBBBFF",
        "..BBBBBBBBBBB..F",
        "...FFF...FFF....",
        "....FFF...FF....",
        ".....FF.........",
        "................",
        "................",
        "................",
    ], {"B": c["body"], "H": head, "E": c["eye"], "F": c["fin"], "m": "1b1b1b"}, shade(hexc(c["body"]), -40))


def sea_pig(c):
    """A sea pig: a chubby pink sea cucumber walking on little legs, with feelers on its back."""
    return _art([
        "................",
        "................",
        "................",
        "................",
        "...D...D....D...",
        "...DD..DD..DD...",
        "..BBBBBBBBBBBB..",
        ".BBLLBBBBBBBBBB.",
        ".BkBBBBBBBBBBBB.",
        ".BBBBBBBBBBBBBB.",
        "..BBBBBBBBBBBBB.",
        "..D.D.D.D.D.D...",
        "..D.D.D.D.D.D...",
        "................",
        "................",
        "................",
    ], {"B": c["body"], "D": c["dark"], "k": c["eye"], "L": "%02x%02x%02x" % shade(hexc(c["body"]), 30)[:3]},
        shade(hexc(c["dark"]), -60))


def moonfish(c):
    """The moonfish (opah): round and silver like the full moon, white-spotted, with bright red fins."""
    body, spots, fin = hexc(c["body"]), hexc(c["spots"]), hexc(c["fin"])
    img, px = _blank()
    for y in range(16):
        for x in range(16):
            if _inside(x, y, 7.0, 8.0, 5.6, 5.0):
                px[x, y] = spots if (x, y) in ((4, 9), (6, 5), (8, 7), (10, 5), (9, 11), (11, 9), (6, 11), (8, 4)) else body
    for x, y in ((5, 2), (6, 2), (6, 1), (7, 1), (7, 2), (8, 2), (9, 3), (12, 7), (13, 6), (13, 7), (14, 5), (14, 6),
                 (12, 9), (13, 9), (13, 10), (14, 10), (14, 11), (6, 9), (7, 9), (6, 13), (7, 14)):
        px[x, y] = fin
    px[3, 6] = (250, 250, 250, 255)
    px[3, 7] = INK
    px[1, 8] = fin                                                 # the red mouth
    return outline(img, shade(body, -90))


def flyingfish(c):
    """A flying fish gliding along, its big wing fins spread wide."""
    img = fish(dict(c, length=10, height=3, tail="fork"))
    px = img.load()
    wing, under = hexc(c["fin"]), shade(hexc(c["fin"]), 35)
    _tri(px, (5.5, 7.5), (13.5, 1.5), (10.5, 7.5), wing)
    _tri(px, (6.5, 8.5), (12.5, 13.5), (10.5, 8.5), under)
    for k in range(5):                                             # the wing's ribs
        px[7 + k, 6 - k] = shade(wing, -50)
    return img


def sea_dragon(c):
    """A sea dragon: a seahorse cousin covered in leafy flaps."""
    return _art([
        "......BB.L......",
        ".....BBBBL......",
        "....BBkBB.L.....",
        "BBBBBBBBB.......",
        "....BBBBBL..L...",
        "..L..BBBBBLL....",
        ".LL..BDBBBL.....",
        "..L.LLBDBBB.LL..",
        "......BBDBBLL...",
        ".......BDBB.....",
        "....L..BBDB.L...",
        "...LL...BBBLL...",
        "....BB..BBB.....",
        "...B..B.BB......",
        "....B..BB.LL....",
        ".....BBB..L.....",
    ], {"B": c["body"], "D": c["dark"], "L": c["leaf"], "k": c["eye"]}, shade(hexc(c["dark"]), -50))


def leviathan(c):
    return serpent(dict(c, horns=True))


# ---------------------------------------------------------------- added 2026-12-18 ("more fish in the higher tiers")
def sawfish(c):
    """A sawfish from the side, nose to the left: a long flat saw with teeth along both edges."""
    return _art([
        "................",
        "................",
        "................",
        "..........F....T",
        ".........FF...F.",
        "t.t.t.BBBBBB.FF.",
        "SSSSSSBkBBBBBF..",
        "t.t.t.BBBBBBB...",
        "......WWWWWBF...",
        ".......WWWB.FF..",
        ".........F...T..",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], {"B": c["body"], "W": c["belly"], "F": c["fin"], "T": c["fin"], "S": c["saw"], "t": "f4f4ec", "k": INK},
        shade(hexc(c["fin"]), -70))


def goblin_shark(c):
    """The goblin shark, nose to the left: pink, a long flat blade of a nose over jaws that stick out, full of teeth."""
    return _art([
        "................",
        "................",
        "................",
        ".........FF....F",
        "........FFF...F.",
        "SSSSSBBBBBBB.FF.",
        ".SSSBBBBBBBBBF..",
        "...BkBBBBBBBB...",
        ".tWWWBBBBBBBB...",
        ".ttWWWWWWWBBF...",
        "....WWWWWB..FF..",
        ".....FF......F..",
        "................",
        "................",
        "................",
        "................",
    ], {"B": c["body"], "W": c["belly"], "F": c["fin"], "S": c["body"], "t": "f4f4ec", "k": INK},
        shade(hexc(c["fin"]), -70))


def blobfish(c):
    """A blobfish, face on: a saggy pink blob with a big droopy nose, little eyes and a wide sad mouth."""
    return _art([
        "................",
        "................",
        "....BBBBBBBB....",
        "...BBBBBBBBBB...",
        "..BBBBBBBBBBBB..",
        "..BkBBBBBBBBkB..",
        ".BBBBBNNNNBBBBB.",
        ".BBBBNNNNNNBBBB.",
        ".BBBBNNNNNNBBBB.",
        ".BBBBBNNNNBBBBB.",
        "..BBDDDDDDDDBB..",
        "..BDBBBBBBBBDB..",
        "...BBBBBBBBBB...",
        "....BBBBBBBB....",
        "................",
        "................",
    ], {"B": c["body"], "N": c["nose"], "D": c["dark"], "k": INK}, shade(hexc(c["dark"]), -50))


def boxfish(c):
    """A boxfish, facing left: a spotted yellow box with puckered lips and a little tail."""
    return _art([
        "................",
        "................",
        "................",
        "...BBBBBBBBB....",
        "..BBsBBsBBsBB...",
        "..BBBBBBBBBBB.F.",
        ".BEBBsBBsBBBBFF.",
        "mBkBBBBBBBsBBFF.",
        "mBBBsBBsBBBBBFF.",
        ".BBBBBBBBBsBB.F.",
        "..BBsBBsBBBBB...",
        "...BBBBBBBBB....",
        "....F....F......",
        "................",
        "................",
        "................",
    ], {"B": c["body"], "s": c["spots"], "F": c["fin"], "E": "fafafa", "k": INK,
        "m": "%02x%02x%02x" % shade(hexc(c["body"]), -70)[:3]}, shade(hexc(c["body"]), -110))


TIER_GLOW = {6: "ff6a6a", 7: "7af0ff", 8: "c07aff", 9: "fff07a", 10: "ffd84a"}


def _tier_magic(img, row):
    """Super-rare catches (rarity 6+) shine: a soft glow round the creature and sparkles (more for higher tiers)."""
    c = row["art"][1]
    glow = hexc(c.get("glow", TIER_GLOW[row["rarity"]]))
    px = img.load()
    src = img.copy().load()
    for y in range(16):
        for x in range(16):
            if src[x, y][3] == 0 and any(0 <= x + dx < 16 and 0 <= y + dy < 16 and src[x + dx, y + dy][3] > 0
                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = (glow[0], glow[1], glow[2], 120)
    spots = [(1, 1), (14, 1), (14, 14), (1, 14), (8, 0), (0, 8), (15, 7), (7, 15)][:row["rarity"] - 2]
    for x, y in spots:
        if px[x, y][3] < 200:
            px[x, y] = (255, 255, 255, 255) if (x + y) % 2 else (glow[0], glow[1], glow[2], 255)
    return img


DRAWERS = {"fish": fish, "angelfish": angelfish, "squid": squid, "octopus": octopus, "stingray": stingray, "eel": eel,
           "anglerfish": anglerfish, "hammerhead": hammerhead, "shrimp": shrimp, "starfish": starfish, "hermit": hermit,
           "jellyfish": jellyfish, "seahorse": seahorse, "sand_dollar": sand_dollar, "sea_bunny": sea_bunny,
           "crab": crab, "lobster": lobster, "shark": shark, "butterflyfish": butterflyfish, "school": school,
           "goby": goby, "pistol_shrimp": pistol_shrimp, "whale_shark": whale_shark,
           "clownfish": clownfish, "tang": tang, "lionfish": lionfish, "flounder": flounder, "cuttlefish": cuttlefish,
           "sunfish": sunfish, "manta": manta, "eggs": eggs, "fry": fry, "clam": clam, "pearl_clam": pearl_clam,
           "oyster": oyster, "scallop": scallop, "urchin": urchin, "horseshoe_crab": horseshoe_crab,
           "nautilus": nautilus, "kraken": kraken, "serpent": serpent, "purse": purse, "comet": comet,
           "barreleye": barreleye, "sea_pig": sea_pig, "moonfish": moonfish, "flyingfish": flyingfish,
           "sea_dragon": sea_dragon, "leviathan": leviathan,
           "sawfish": sawfish, "goblin_shark": goblin_shark, "blobfish": blobfish, "boxfish": boxfish}


def draw(row):
    kind, c = row["art"]
    img = DRAWERS[kind](c)
    px = img.load()
    if c.get("stars"):                                   # little white stars (the cosmic ones)
        for x, y in ((4, 8), (9, 6), (11, 9), (6, 10), (8, 8), (13, 8), (3, 7), (7, 4), (10, 11)):
            if px[x, y][3] == 255:
                px[x, y] = hexc(c["stars"])
    if c.get("ghost"):                                   # see-through (the ghost octopus); eyes stay solid
        for y in range(16):
            for x in range(16):
                if px[x, y][3] == 255 and px[x, y][:3] != hexc(c.get("eye", "000000"))[:3]:
                    px[x, y] = px[x, y][:3] + (165,)
    if c.get("crown"):                                   # a golden crown with red jewels (Neptune's crab)
        gold, jewel = hexc(c["crown"]), hexc(c.get("jewel", "ff3a5a"))
        for x, y in ((5, 2), (7, 2), (8, 2), (10, 2), *((x, 3) for x in range(5, 11)), *((x, 4) for x in range(5, 11))):
            px[x, y] = gold
        px[6, 4] = px[9, 4] = jewel
        px[7, 1] = px[8, 1] = jewel
    if c.get("ears"):                                    # two big ear fins (the dumbo octopus)
        ear, edge = hexc(c["ears"]), shade(hexc(c["dark"]), -60)
        for sx in (1, -1):
            for x, y, k in ((2, 2, edge), (1, 3, edge), (2, 3, ear), (0, 4, edge), (1, 4, ear), (2, 4, ear),
                            (1, 5, edge), (2, 5, edge)):
                px[x if sx > 0 else 15 - x, y] = k
    if row.get("rarity", 1) >= 6:
        img = _tier_magic(img, row)
    return img


def sheet(rows, scale=8):
    """A picture of every drawing side by side (for checking them): returns a PIL image."""
    n = len(rows)
    cols = 8
    out = Image.new("RGBA", (cols * (16 * scale + 8), ((n + cols - 1) // cols) * (16 * scale + 8)), (70, 120, 160, 255))
    for i, row in enumerate(rows):
        img = draw(row).resize((16 * scale, 16 * scale), Image.NEAREST)
        out.paste(img, ((i % cols) * (16 * scale + 8) + 4, (i // cols) * (16 * scale + 8) + 4), img)
    return out
