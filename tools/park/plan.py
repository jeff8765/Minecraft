"""How the things you can buy for the Water Park are written down: rides, food stands, decorations and the
Check-In Station. Every module in tools/park/things/ gives a list THINGS = [thing(...), ...] (and, if it has models
of its own, a build(pack)); tools/make_park.py gathers them into scripts/things_table.js.

A thing's own coordinates, in blocks:
    x = across, 0 .. width-1     z = front to back, 0 .. depth-1 (z 0 is the FRONT row)     y = up
    y 0 is the ground's top layer (the block you tap), so you stand at y 1. A pool's water is at y 0 or lower.
The thing is built so that its FRONT faces the player who places it, with its entrance square on the tapped block.
The entrance square ("enter", where guests walk to) is outside the thing, in front of it: (width // 2, -1) unless
given. Directions in a plan are written "+x", "-x", "+z" (toward the back), "-z" (toward the front).

Blocks: a list of boxes (block, x0, y0, z0, x1, y1, z1), placed in order. A block is a game block id, or one of
the helpers below (stairs, slab, facing, ladder, leaves, lantern, log, sign). Use AIR boxes to cut holes.
Before the plan is placed the builders clear the air over the whole footprint (y 1 .. high) and fill holes under it,
so a plan only lists what it adds. Boxes at y >= 3 may stick out up to "over" squares past the footprint (a roof,
palm leaves).

Points (spots, mobs, effects) are given as (x, y, z) with fractions: (3.5, 1, 3.5) is the middle of square (3, 3),
standing on the ground.
"""
import json

# How generous guests are: every ticket, entry fee, tip and reward is this many times the number written in the tables
# (things/*.py, core_gen.py). Turn this one number up or down to make the whole park's dollars come in faster or slower.
PAY = 3

# (what the old food stands say: every food and drink is an add-on of the Cafeteria since 2026-12-22)
ADDON_NOW = "It is a Cafeteria add-on now. Pack it up to get its dollars back."

AIR = "minecraft:air"
WATER = "minecraft:water"

GROUPS = ["rides", "food", "shops", "decor", "safety", "hotel", "upgrades"]  # the shop's pages ("start" things are never sold there: the Check-In
                                               # Stations, and the better levels of a building, reached with `up`)
BRAINS_CORE = ["none", "spots", "stall", "rest", "checkin"]


def stairs(id_, high, top=False):
    """Stairs whose HIGH side is toward `high` (so you walk up toward it; a chair faces the other way)."""
    return {"k": "stairs", "id": id_, "dir": high, "top": bool(top)}


def slab(id_, top=False):
    return {"k": "slab", "id": id_, "top": bool(top)}


def facing(id_, front):
    """A block with a front (ours, a chest, a furnace): its front toward `front`."""
    return {"k": "face", "id": id_, "dir": front}


def ladder(away):
    """A ladder on a wall, facing away from the wall toward `away`."""
    return {"k": "ladder", "id": "minecraft:ladder", "dir": away}


def sign(away, text, id_="minecraft:birch_wall_sign"):
    """A wall sign that faces `away` (put it in front of a wall)."""
    return {"k": "sign", "id": id_, "dir": away, "text": text}


def leaves(id_="minecraft:jungle_leaves"):
    """Leaves that never wither."""
    return {"k": "leaves", "id": id_}


def lantern(hanging=False, id_="minecraft:lantern"):
    return {"k": "lantern", "id": id_, "hanging": bool(hanging)}


def log(id_, axis):
    """A log lying along "x" or "z" (standing up: just give the id)."""
    return {"k": "log", "id": id_, "axis": axis}


def ring(x0, z0, x1, z1):
    """The four sides of a rectangle of squares, as (x0, z0, x1, z1) strips."""
    return [(x0, z0, x1, z0), (x0, z1, x1, z1), (x0, z0 + 1, x0, z1 - 1), (x1, z0 + 1, x1, z1 - 1)]


def boxes(block, strips, y0, y1=None):
    """One box per (x0, z0, x1, z1) strip, from y0 up to y1."""
    y1 = y0 if y1 is None else y1
    return [(block, a, y0, b, c, y1, d) for a, b, c, d in strips]


def thing(key, name, group, price, size, blocks, says, *, icon=None, brain="none", high=4, over=0, enter=None,
          stars=0, ticket=0, fun=0, beauty=0, cap=0, time=(6, 10), who="all", spots=(), pose=None, mobs=(), fx=(),
          walk=(), food=False, level=None, zone=None, **more):
    """One thing for the park.

    key, name      its short name and what players read
    group          "rides" | "food" | "decor" (the shop page), or "start" (given at the start, never sold)
    price          dollars for its kit;  stars: how many stars the park needs before the shop sells it
    size           (width, depth) of its footprint;  high: the air kept clear above the ground;
                   over: how far boxes at y >= 3 may stick out past the footprint
    blocks         the plan (see the top of this file);  says: the shop's words for it
    icon           a 16 x 16 picture (PIL image) for its kit; a plain crate if None
    brain          what guests do there: "spots" (go in, play at a spot), "stall" (buy a treat at the entrance),
                   "rest" (sit down), "checkin", "none" (just looks), or a brain of a scripts/brains/*.js file
    ticket         dollars a guest pays for a go, before PAY (3 times as much in the game);  fun: how much a go cheers a guest up (and what the thing adds to
                   the park's points);  beauty: points a decoration adds
    cap, time      guests at once, and (shortest, longest) seconds a go lasts;  who: "all" | "kids" | "grownups"
    spots          points guests go to;  pose: {"kid": pose, "big": pose} there (people.POSES)
    mobs           [{"id", "at": (x, y, z), "yaw": degrees (0 = looking at the back, 180 = at the front), "props": {...}}]
                   put there when it is built and taken away when it is packed up
    fx             [{"id": particle, "at": (x, y, z), "every": ticks, "sound": id or None}]
    walk           squares of the footprint guests may walk over (an archway): [(x0, z0, x1, z1), ...]
    food           True: it feeds a hungry guest
    retired        (words) the shop doesn't sell it any more (put it in group "start"): it goes on working in older parks, and
                   packing it up gives its price back instead of its kit
    rev            raise it when the plan changes: the thing is then built again by itself in older parks (kits.js)
    zone           "winter": it belongs to the winter park (things/winter_*.py, design/winter.md). Its price and ticket are
                   Winter Bucks (the ticket as given: no PAY), its `stars` are the snowflakes it needs
    more           anything else the thing's own brain wants; it lands in the table as given
    """
    w, d = size
    t = {"key": key, "name": name, "group": group, "price": int(price), "size": [int(w), int(d)], "high": int(high),
         "over": int(over), "says": says, "brain": brain, "stars": int(stars), "ticket": int(ticket) * (1 if zone else PAY), "fun": int(fun),
         "beauty": int(beauty), "cap": int(cap), "time": [float(time[0]), float(time[1])], "who": who,
         "enter": list(enter) if enter else [w // 2, -1],
         "spots": [list(map(float, s)) for s in spots], "pose": pose or {"kid": "happy", "big": "happy"},
         "mobs": [dict(m, at=list(map(float, m["at"]))) for m in mobs],
         "fx": [dict(f, at=list(map(float, f["at"]))) for f in fx],
         "walk": [list(r) for r in walk], "food": bool(food)}
    if level is not None:
        t["level"] = int(level)
    if zone:
        t["zone"] = zone
    t.update(more)
    t["_blocks"] = list(blocks)
    t["_icon"] = icon
    return t


def check(t):
    """Is the plan inside its own box? (Raises with the thing's name if not.)"""
    w, d = t["size"]
    key = t["key"]
    assert t["group"] in GROUPS + ["start"], key
    assert t["who"] in ("all", "kids", "grownups"), key
    lows = [0]
    for b in t["_blocks"]:
        assert len(b) == 7, f"{key}: a box needs (block, x0, y0, z0, x1, y1, z1): {b}"
        _, x0, y0, z0, x1, y1, z1 = b
        assert x0 <= x1 and y0 <= y1 and z0 <= z1, f"{key}: box the wrong way round: {b}"
        m = t["over"] if y0 >= 3 else 0
        assert -m <= x0 and x1 <= w - 1 + m and -m <= z0 and z1 <= d - 1 + m, f"{key}: box outside the footprint: {b}"
        assert -6 <= y0 and y1 <= t["high"], f"{key}: box too high or too deep: {b}"
        lows.append(y0)
    t["deep"] = -min(lows)                               # how far down the plan digs
    t["floor"] = any(b[2] <= 0 for b in t["_blocks"])    # does it change the ground itself?
    ex, ez = t["enter"]
    assert not (0 <= ex < w and 0 <= ez < d), f"{key}: the entrance square must be outside the footprint"
    assert -1 <= ex <= w and -1 <= ez <= d, f"{key}: the entrance square must touch the footprint"
    for s in t["spots"]:
        assert len(s) == 3 and 0 <= s[0] <= w and 0 <= s[2] <= d, f"{key}: spot outside: {s}"
    if t["brain"] in ("spots", "rest"):
        assert t["spots"] and t["cap"] >= 1, f"{key}: needs spots and cap"
        assert t["cap"] <= len(t["spots"]), f"{key}: more guests at once than spots"
    if t["group"] in ("rides", "food", "hotel"):
        assert t["fun"] > 0, f"{key}: a ride or stand needs fun"
    assert len(t["name"]) <= 26, f"{key}: name too long for a button"
    return t


class Table:
    """Gathers the things and their block kinds for the script's table."""

    def __init__(self):
        self.specs, self.things, self.seen = [], [], {}

    def spec(self, block):
        s = {"id": block} if isinstance(block, str) else dict(block)
        k = json.dumps(s, sort_keys=True)
        if k not in self.seen:
            self.seen[k] = len(self.specs)
            self.specs.append(s)
        return self.seen[k]

    def add(self, t):
        check(t)
        assert t["key"] not in [x["key"] for x in self.things], f"two things are called {t['key']}"
        out = {k: v for k, v in t.items() if not k.startswith("_")}
        out["blocks"] = [[self.spec(b[0]), *b[1:]] for b in t["_blocks"]]
        self.things.append(out)
        return out
