"""16x16 item pictures for the Ant Colony add-on (drawn by code; repaint them in any paint program).

Every icon is listed in ICONS: name -> function that draws it. write_all() saves
resource_pack/textures/ants/items/<name>.png and textures/item_texture.json.
"""
import json
from PIL import Image

from .model import hexc, shade
from .species import SPECIES

CLEAR = (0, 0, 0, 0)


def grid(rows, palette):
    """Turn 16 strings of 16 characters into a picture; '.' is see-through."""
    img = Image.new("RGBA", (16, 16), CLEAR)
    px = img.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != "." and ch in palette:
                px[x, y] = palette[ch]
    return img


def ant_face(sp):
    """The ant's face, looking at you: head, eyes, feelers and jaws in its own colours."""
    c = {k: hexc(v) for k, v in sp["colors"].items()}
    wide_jaws = sp["shape"]["mandible_angle"] < 0
    long_jaws = sp["shape"]["mandible"] >= 4
    big_eyes = sp["shape"]["eye"] >= 2
    rows = [
        "..a..........a..",
        "..a..........a..",
        "...a........a...",
        "....a......a....",
        "....aHHHHHHa....",
        "...HHHHHHHHHH...",
        "..HHHhhhhhhHHH..",
        "..HEEhhhhhhEEH..",
        "..HEEhhhhhhEEH..",
        "..HHhhhhhhhhHH..",
        "..HHhhhhhhhhHH..",
        "...HHhhhhhhHH...",
        "....HHHHHHHH....",
        "................",
        "................",
        "................",
    ]
    if big_eyes:
        rows[6] = "..EEEhhhhhhEEE.."
        rows[7] = "..EEEhhhhhhEEE.."
        rows[8] = "..EEEhhhhhhEEE.."
    if wide_jaws:      # trap-jaw: jaws held wide open, sideways
        rows[12] = "MMMMHHHHHHHHMMMM"
        rows[13] = "M..............M"
    elif long_jaws:
        rows[13] = "....M......M...."
        rows[14] = "....MM....MM...."
        rows[15] = ".....MM..MM....."
    else:
        rows[13] = ".....M....M....."
        rows[14] = "......M..M......"
    pal = {"H": shade(c["head"], -30), "h": c["head"], "E": c["eye"], "a": c["antenna"], "M": c["mandible"]}
    img = grid(rows, pal)
    px = img.load()
    for (x, y) in ((3, 7), (11, 7)):   # eye shine
        if px[x, y] == c["eye"]:
            px[x, y] = shade(c["eye"], 110)
    # a hint of the body colour under the chin so each species reads differently
    for x in range(6, 10):
        px[x, 11] = shade(c["abdomen"], 0)
    return img


def guide_book():
    return grid([
        "................",
        "..BBBBBBBBBBB...",
        ".BbbbbbbbbbbbB..",
        ".Bbba....abbbBp.",
        ".Bbbba..abbbbBp.",
        ".BbbbHHHHbbbbBp.",
        ".BbbHEHHEHbbbBp.",
        ".BbbHHHHHHbbbBp.",
        ".BbbbHHHHbbbbBp.",
        ".BbbMb..bMbbbBp.",
        ".BbbbbbbbbbbbBp.",
        ".BbggggggggbbBp.",
        ".BbbbbbbbbbbbBp.",
        ".BBBBBBBBBBBBBp.",
        "..ppppppppppppp.",
        "................",
    ], {"B": hexc("5a3312"), "b": hexc("8a5a22"), "p": hexc("efe6c8"), "H": hexc("1e1410"), "E": hexc("f2d14a"),
        "a": hexc("1e1410"), "M": hexc("1e1410"), "g": hexc("f2c230")})


def queen_egg():
    return grid([
        "................",
        "....y.y.y.......",
        "....yyyyy.......",
        ".....WWWWW......",
        "...WWwwwwwWW....",
        "..WwwwwwwwwwW...",
        "..WwwwwwwwwwsW..",
        ".WwwwwwwwwwwsW..",
        ".WwwwwwwwwwssW..",
        ".WwwwwwwwwwssW..",
        ".WwwwwwwwwsssW..",
        "..WwwwwwwsssW...",
        "..WWwwwssssWW...",
        "....WWWWWWW.....",
        "................",
        "................",
    ], {"W": hexc("b9ad8c"), "w": hexc("fbf6e4"), "s": hexc("ddd3b4"), "y": hexc("f6c83a")})


ICONS = {"guide": guide_book, "queen_egg": queen_egg}
for _sp in SPECIES:
    ICONS[f"power_{_sp['key']}"] = (lambda sp=_sp: ant_face(sp))


def pack_icon(rp):
    """Pack picture: the bullet ant's face, big, on a leafy green square."""
    face = ant_face(next(s for s in SPECIES if s["key"] == "bullet")).resize((192, 192), Image.NEAREST)
    img = Image.new("RGBA", (256, 256), hexc("7fb24a"))
    px = img.load()
    for y in range(256):
        for x in range(256):
            if (x // 16 + y // 16) % 2:
                px[x, y] = hexc("76a843")
    img.paste(face, (32, 40), face)
    return img


def write_all(rp, extra=None):
    """extra: more {name: draw function} entries from other modules."""
    table = dict(ICONS)
    table.update(extra or {})
    folder = rp / "textures/ants/items"
    folder.mkdir(parents=True, exist_ok=True)
    data = {}
    for name, draw in table.items():
        draw().save(folder / f"{name}.png")
        data[f"ants_{name}"] = {"textures": f"textures/ants/items/{name}"}
    (rp / "textures/item_texture.json").write_text(json.dumps({
        "resource_pack_name": "ant_colony", "texture_name": "atlas.items", "texture_data": data}, indent=2) + "\n")
    icon = pack_icon(rp)
    for pack in (rp, rp.parent / "behavior_pack"):
        pack.mkdir(parents=True, exist_ok=True)
        icon.save(pack / "pack_icon.png")
