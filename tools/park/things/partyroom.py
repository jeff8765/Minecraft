"""The Party Room: a house like a giant present where birthday parties are held (scripts/party.js). With it, a party is much
bigger (party.PARTY["ROOM"]): up to fifteen people, a giant cake and a pinata. Sold on the desk's page "Park upgrades".

    HALL  the points scripts/party.js uses, in the thing's own squares: table (the middle of the cake table; everybody stands in a
          ring round it), pinata (where it hangs), hit (where the birthday child stands to hit it)
"""
from .. import upgrade_icons as I
from ..core_gen import SIGN_ID
from ..party import PARTY
from ..plan import AIR, boxes, facing, ring, sign, stairs, thing

C = lambda colour: f"minecraft:{colour}_concrete"
WALL, RIBBON, GLASS, LAMP = C("magenta"), C("yellow"), "minecraft:glass", "minecraft:sea_lantern"
W, D, TOP = 11, 13, 6                        # the walls stand on z 1 .. 12; the row in front of them is a porch;  TOP: the roof


def _floor():
    """White with coloured squares, like confetti."""
    cols = ["pink", "light_blue", "yellow", "lime", "orange"]
    out = [(C("white"), 0, 0, 0, W - 1, 0, D - 1)]
    for z in range(2, 12):
        out += [(C(cols[(x + 2 * z) % 5]), x, 0, z, x, 0, z) for x in range(1, 10) if (x + z) % 2]
    return out


def _gift(x, z, paper, bow):
    """A present on the floor."""
    return [(f"minecraft:{paper}_wool", x, 1, z, x, 1, z), (f"minecraft:{bow}_carpet", x, 2, z, x, 2, z)]


PARTY_ROOM = thing(
    "party_room", "Party Room", "upgrades", 2000, (W, D), [
        *_floor(),
        *boxes(WALL, ring(0, 1, W - 1, D - 1), 1, TOP - 1),
        (WALL, 0, TOP, 1, W - 1, TOP, D - 1),
        # windows
        (GLASS, 2, 2, 1, 2, 3, 1), (GLASS, 8, 2, 1, 8, 3, 1), (GLASS, 2, 2, 12, 3, 3, 12), (GLASS, 7, 2, 12, 8, 3, 12),
        *[(GLASS, x, 2, z, x, 3, z + 1) for x in (0, W - 1) for z in (3, 9)],
        # the ribbon goes all the way round, and a big bow sits on top
        *[(RIBBON, x, 1, 6, x, TOP, 7) for x in (0, W - 1)], (RIBBON, 0, TOP, 6, W - 1, TOP, 7),
        (RIBBON, 5, 1, 12, 5, TOP, 12), (RIBBON, 5, 4, 1, 5, TOP, 1), (RIBBON, 5, TOP, 1, 5, TOP, 12),
        (RIBBON, 5, 7, 6, 5, 7, 7),
        *[(RIBBON, *q) for q in ((3, 7, 6, 4, 7, 7), (2, 8, 6, 2, 8, 7), (3, 9, 6, 4, 9, 7), (6, 7, 6, 7, 7, 7), (8, 8, 6, 8, 8, 7), (6, 9, 6, 7, 9, 7), (5, 8, 6, 5, 8, 7))],
        # lamps in the ceiling
        *[(LAMP, x, TOP, z, x, TOP, z) for x in (2, 8) for z in (3, 10)],
        # the door
        (AIR, 4, 1, 1, 6, 3, 1),
        (sign("-z", "\u00a7lPARTY\nROOM"), 5, 4, 0, 5, 4, 0),
        # benches along the sides, presents in the corners
        (stairs("minecraft:birch_stairs", "-x"), 1, 1, 4, 1, 1, 8), (stairs("minecraft:birch_stairs", "+x"), 9, 1, 4, 9, 1, 8),
        *_gift(1, 11, "lime", "red"), *_gift(2, 11, "light_blue", "white"), *_gift(1, 10, "orange", "yellow"),
        *_gift(9, 11, "purple", "pink"), *_gift(8, 11, "red", "yellow"), *_gift(9, 10, "cyan", "lime"),
        # the porch: a present on each side, and the sign
        *_gift(1, 0, "light_blue", "yellow"), *_gift(9, 0, "lime", "magenta"),
        (facing(SIGN_ID, "-z"), 2, 1, 0, 2, 1, 0),
    ],
    f"A giant present with a party inside! Birthday parties are held here, and they are MUCH bigger: up to {max(PARTY['ROOM']['KIDS']) + max(PARTY['ROOM']['GROWN_UPS']) + 1} people, "
    "a giant cake, and a pi\u00f1ata full of sweets. Hit it! Their present is three times as big.",
    icon=I.party_room(), high=10, stars=2, fun=8, ONLY="party", rev=1,
    HALL={"table": [5.5, 1, 5.5], "pinata": [5.5, 2.2, 10.4], "hit": [5.5, 1, 9.2]})
THINGS = [PARTY_ROOM]
