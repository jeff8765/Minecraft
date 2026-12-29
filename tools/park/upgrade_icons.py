"""16 x 16 pictures for the desk's page "Park upgrades" (core_gen.UPGRADES) and the Party Room's kit."""
from .common import grid, outline

PAL = {"R": "e8463c", "Y": "ffd23f", "y": "d9a520", "W": "fbfbf4", "w": "c9ced6", "B": "3f8fe0", "b": "26304a", "G": "3fae4a", "g": "2c7a36", "P": "ff7fb8", "M": "bd44b3",
       "m": "8e2f86", "S": "9aa4ab", "s": "6a747c", "O": "ff8a2a", "o": "8a5a2e", "T": "f2cfae", "L": "7be04a", "V": "9a6ae0"}


def _i(*rows):
    rows = ["." * 16, *(r.center(16, ".") for r in rows)]
    return outline(grid(rows + ["." * 16] * (16 - len(rows)), PAL))


def party_room():
    return _i("...YY....YY...", "..YYYY..YYYY..", "..YY.YYYY.YY..", "...YYYYYYYY...", "MMMMMMYYMMMMMM", "MMMMMMYYMMMMMM", "MMMMMMYYMMMMMM", "YYYYYYYYYYYYYY", "YYYYYYYYYYYYYY",
              "MMMMMMYYMMMMMM", "mMMMbbbbbbMMMm", "mMMMbbbbbbMMMm", "mMMMbbbbbbMMMm")


ICONS = {
    # a megaphone
    "ads": lambda: _i("..........RR..", "........RRRR..", "......WWWWRR.Y", "....WWWWWWRRY.", "SSWWWWWWWWRR..", "SSWWWWWWWWRRYY", "SSWWWWWWWWRR..", "....WWWWWWRRY.", "...ooWWWWWRR.Y",
                      "...oo...RRRR..", "...oo.....RR.."),
    # a path with room for everybody
    "room": lambda: _i("BB..........BB", "BBB...YY...BBB", "BB....YY....BB", "GGGGGGYYGGGGGG", "GGGGGWWWWGGGGG", "GGGGGWwWWGGGGG", "GGGGWWWWWWGGGG", "GGGGWWWwWWGGGG", "GGGWWwWWWWWGGG",
                       "GGWWWWWWWwWWGG", "GGWWWwWWWWWWGG", "GWWWWWWWWWWWWG"),
    # a golden ticket
    "rides": lambda: _i("", "", "YYYYYYYYYYYYYY", "YWWWWWWWWWWWWY", ".YWWWWOWWWWWY.", ".YWWOOOOOWWWY.", ".YWWWOOOWWWWY.", ".YWWWOWOWWWWY.", "YWWWWWWWWWWWWY", "YYYYYYYYYYYYYY"),
    # a wristband
    "entry": lambda: _i("", "....VVVVVV....", "..VVVVVVVVVV..", ".VVV......VVV.", ".VV........VV.", "VVV........VVV", ".VVV......VVV.", ".VVVVYYYYVVVV.", "..VVYYWWYYVV..", "....YWWWWY....", "....YYWWYY....",
                        ".....YYYY....."),
    # a chef's hat
    "food": lambda: _i("....WWWWW.....", "..WWWWWWWWW...", ".WWWWWWWWWWWW.", ".WWWWWWWWWWWW.", ".WWWWWWWWWWWW.", "..WWWWWWWWWW..", "...WWWWWWWW...", "...WwWWwWWw...", "...WwWWwWWw...", "...RRRRRRRR...",
                       "...WWWWWWWW..."),
    # a card with stamps
    "stay": lambda: _i("", "BBBBBBBBBBBBBB", "BWWWWWWWWWWWWB", "BWRRWRRWRRWWWB", "BWRRWRRWRRWWWB", "BWWWWWWWWWWWWB", "BWRRWwwWwwWWWB", "BWRRWwwWwwWWWB", "BWWWWWWWWWWWWB", "BBBBBBBBBBBBBB"),
    # a smile
    "mood": lambda: _i("....YYYYYY....", "..YYYYYYYYYY..", ".YYYYYYYYYYYY.", ".YYbbYYYYbbYY.", "YYYbbYYYYbbYYY", "YYYYYYYYYYYYYY", "YYPYYYYYYYYPYY", "YYYbYYYYYYbYYY", ".YYYbbYYbbYYY.", ".YYYYYbbYYYYY.",
                       "..YYYYYYYYYY..", "....YYYYYY...."),
    # a birthday cake
    "party": lambda: _i(".....Y..Y.....", "...Y.R..B.Y...", "...B.R..B.R...", "...B.R..B.R...", "..PPPPPPPPPP..", "..PWPPWPPWPP..", "..WWWWWWWWWW..", ".TTTTTTTTTTTT.", ".PPPPPPPPPPPP.", ".TTTTTTTTTTTT.",
                        ".TTTTTTTTTTTT.", "SSSSSSSSSSSSSS"),
    # a safe
    "safe": lambda: _i("SSSSSSSSSSSSSS", "SssssssssssssS", "SsSSSSSSSSSSsS", "SsSSSYYYSSSSsS", "SsSSYYbYYSSSsS", "SsSSYbYbYSSSsS", "SsSSYYbYYSSwsS", "SsSSSYYYSSSwsS", "SsSSSSSSSSSwsS", "SsSSSSSSSSSSsS",
                       "SssssssssssssS", "SSSSSSSSSSSSSS", ".bb........bb."),
}
