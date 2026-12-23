"""The water coasters' paths, track models and cars (tools/park/things/coasters.py has the plans and numbers; what the
parts DO is in ParkAddon/behavior_pack/scripts/brains/coasters.js).

A coaster's centre line is a list of pieces, one after the other (a thing's own blocks: x across, z front to back,
y up; you stand at y 1):
    {"kind": "plan", "segs": [Fishing Shack centre-line segments (tools/ocean/rides_plan.py)], "h": [(s, y, slope)],
     "bank": degrees on its arcs, "marks": [(s0, s1, tag)]}       - seen from above it follows segs; its height
                                                                    follows the hermite keys h (s = plan distance)
Tags: "sea" (inside a tank of water: ride()'s SEA and CURRENT), "lift" (the chain), "push" (a conveyor), "bare" (no track: the boat floats in water), "ring", "noposts".
The line is cut into samples a few hundredths of a block apart, each with a frame: f (forward), u (the track's up:
banked in turns), l (left), and the car's yaw / pitch (nose up +) / roll (left side down +) in degrees.

The track model is that line swept with a trough's cross-section (a floor and two side walls) into little cubes
(VR to a block), stacked into columns and merged into as few boxes as can be, like the slides' chutes
(tools/park/slides_models.py): only boxes that are not turned, so there is no rotation sign to get wrong.

A car is a little boat. Its model's bones "tilt" (pitch, round x) and "bank" (roll, round z) turn it about the
riders' hips (HP above its floor); the script sets the mob's properties park:pitch / park:roll every tick and moves
the mob so that its floor lands on the track (pos = P + u * HP - (0, HP, 0)). A rider's seat does not turn with
the bones, so a rider stays upright.
"""
import math

from ocean import rides_plan as RP

from . import slides_models as SM
from .common import hexc, shade

VR = 8                  # track model: little cubes to a block (2 pixels each)
PX = 16
UP = (0.0, 1.0, 0.0)


# ---------------------------------------------------------------- small vector helpers
def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    n = math.sqrt(dot(a, a))
    return (a[0] / n, a[1] / n, a[2] / n)


def yaw_deg(dx, dz):
    """Minecraft yaw: 0 = toward +z, 90 = toward -x."""
    return math.degrees(math.atan2(-dx, dz))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- the centre line
def _seg_starts(segs):
    out, s = [], 0.0
    for seg in segs:
        out.append(s)
        s += RP.seg_length(seg)
    return out


def build_path(pieces, step=0.02):
    """-> samples [{p, f, u, l, yaw, pitch, roll, s, tags}] along the whole line (s = distance along it in 3D)."""
    raw = []            # (p, f, u or None, yaw or None, pitch or None, bank, tags)
    for pc in pieces:
        assert pc["kind"] == "plan", pc
        if True:
            segs = pc["segs"]
            n = RP.line_length(segs)
            H = SM.hermite(pc["h"])
            starts = _seg_starts(segs)
            m = max(2, round(n / step))
            for i in range(m + 1):
                if i == 0 and raw:
                    assert math.dist(raw[-1][0], (RP.point_at(segs, 0)[0][0], H(0), RP.point_at(segs, 0)[0][1])) < 1e-3, \
                        ("pieces do not meet", pc)
                    continue
                sp = n * i / m
                (x, z), (dx, dz) = RP.point_at(segs, sp)
                e = 1e-3
                dy = (H(min(n, sp + e)) - H(max(0.0, sp - e))) / (min(n, sp + e) - max(0.0, sp - e))
                f = norm((dx, dy, dz))
                k = max(j for j, s0 in enumerate(starts) if s0 <= sp + 1e-9)
                seg = segs[k]
                bank = 0.0
                if seg[0] == "arc":
                    # (angles going up = a right turn seen from above with +x east, +z south: lean right = -)
                    bank = -pc.get("bank", 0.0) if seg[4] > seg[3] else pc.get("bank", 0.0)
                tags = {t for s0, s1, t in pc.get("marks", []) if s0 - 1e-9 <= sp <= s1 + 1e-9}
                raw.append(((x, H(sp), z), f, None, None, None, bank, tags))
    # distance along, smoothed banking, frames
    s = [0.0]
    for a, b in zip(raw, raw[1:]):
        s.append(s[-1] + math.dist(a[0], b[0]))
    banks = [r[5] for r in raw]
    win = 1.4
    smoothed = []
    j0 = j1 = 0
    total = 0.0
    for i in range(len(raw)):      # a moving average over +-win blocks
        while j1 < len(raw) and s[j1] <= s[i] + win:
            total += banks[j1]
            j1 += 1
        while s[j0] < s[i] - win:
            total -= banks[j0]
            j0 += 1
        smoothed.append(total / (j1 - j0))
    out = []
    for i, (p, f, u, yaw, pitch, bank, tags) in enumerate(raw):
        if u is None:              # a plan piece: up is straight up (tipped by the slope), then leaned by the banking
            u0 = norm(sub(UP, mul(f, dot(UP, f))))
            l0 = cross(u0, f)
            phi = math.radians(smoothed[i])
            u = add(mul(u0, math.cos(phi)), mul(l0, math.sin(phi)))
            yaw = yaw_deg(f[0], f[2])
            pitch = math.degrees(math.atan2(f[1], math.hypot(f[0], f[2])))
            roll = smoothed[i]
        else:
            roll = 0.0
        l = cross(u, f)
        out.append({"p": p, "f": f, "u": u, "l": l, "yaw": yaw, "pitch": pitch, "roll": roll, "s": s[i], "tags": tags})
    return out


def frame_at(path, s, _cache={}):
    """The frame at distance s along the path (wraps round: the line is closed). Linear between samples."""
    key = id(path)
    if key not in _cache:
        _cache[key] = [q["s"] for q in path]
    ss = _cache[key]
    L = ss[-1]
    s = s % L if s < 0 or s > L else s
    lo, hi = 0, len(ss) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if ss[mid] <= s:
            lo = mid
        else:
            hi = mid
    a, b = path[lo], path[hi]
    t = 0.0 if ss[hi] == ss[lo] else (s - ss[lo]) / (ss[hi] - ss[lo])
    lerp = lambda u, v: tuple(x + (y - x) * t for x, y in zip(u, v))
    ang = lambda u, v: u + (((v - u + 180) % 360) - 180) * t
    return {"p": lerp(a["p"], b["p"]), "f": lerp(a["f"], b["f"]), "u": norm(lerp(a["u"], b["u"])),
            "yaw": ang(a["yaw"], b["yaw"]), "pitch": ang(a["pitch"], b["pitch"]), "roll": ang(a["roll"], b["roll"]),
            "tags": a["tags"] | b["tags"]}


# ---------------------------------------------------------------- a ride, tick by tick
def ride(path, ph):
    """The front car's distance along the line on every tick, from standing at the station (s 0) round to the
    station again (s = the line's length). ph: G pull, F rubbing, D air (x v^2), WATER (extra rubbing in water and
    WATER_D x v^2), LIFT speed up the lift (tag "lift"), PUSH the conveyor's speed (tag "push"), LAUNCH speed leaving the station, VMIN, VMAX, IN (speed
    coming into the station), BRAKE (slowing there, blocks/s^2), water_top.
    A coaster that goes through a tank has SEA (drag x v^2) and CURRENT (it never gets slower than this) for the tag "sea".
    A coaster without a lift may have LAUNCH_AT {s, ticks, a, v, end}: it rolls at LAUNCH as far as s, stands still there
    for so many ticks, and is then pushed at a (blocks/s^2) to at most v until `end`.
    -> (s per tick, speed per tick)"""
    L = path[-1]["s"]
    s, v = 0.0, 0.0
    dt = 0.05 / 10
    out, speeds = [0.0], [0.0]
    lift = [q["s"] for q in path if "lift" in q["tags"]]
    lift0, lift1 = (min(lift), max(lift)) if lift else (-1, -1)
    shot, stood = ph.get("LAUNCH_AT"), 0
    for _ in range(20000):
        if shot and s >= shot["s"] and stood < shot["ticks"]:
            stood += 1
            v = 0.0
            out.append(s)
            speeds.append(v)
            continue
        for _ in range(10):
            fr = frame_at(path, s)
            if shot and s < shot["s"]:                      # rolling to the launch...
                v = min(ph["LAUNCH"], v + 3.0 * dt)
            elif shot and s < shot["end"]:                  # ...and off
                v = min(shot["v"], v + shot["a"] * dt)
            elif s < lift0:                                   # pushed out of the station
                v = min(ph["LAUNCH"], v + 3.0 * dt)
            elif s <= lift1:                                # the chain
                v = ph["LIFT"]
            else:
                a = -ph["G"] * fr["f"][1] - ph["F"] - ph["D"] * v * v
                if fr["p"][1] < ph["water_top"]:
                    a -= ph["WATER"] + ph["WATER_D"] * v * v
                if "sea" in fr["tags"]:
                    a -= ph["SEA"] * v * v
                v = min(ph["VMAX"], max(ph["VMIN"], v + a * dt))
                if "sea" in fr["tags"]:
                    v = max(v, ph["CURRENT"])
                if "push" in fr["tags"]:                  # a conveyor out of the water
                    v = max(v, ph["PUSH"])
                left = L - s
                if left < ph["BRAKE_LEN"]:                  # brakes, then a crawl into the station
                    v = min(v, max(ph["CRAWL"], math.sqrt(ph["IN"] ** 2 + 2 * ph["BRAKE"] * left)))
            s += v * dt
        if s >= L:
            out.append(L)
            speeds.append(0.0)
            break
        out.append(s)
        speeds.append(v)
    return out, speeds


def car_frames(path, svals, cars, gap, hp):
    """Every car's place on every tick: [[x, y, z, yaw, pitch, roll] per car] per tick. Car 0 is the front one, the
    others `gap` blocks behind it. The mob goes where the car's floor sits on the track, moved so that its bones turn
    the car about the riders' hips: pos = P + u * hp - (0, hp, 0)."""
    out = []
    for s in svals:
        row = []
        for c in range(cars):
            fr = frame_at(path, s - c * gap)
            p = add(fr["p"], add(mul(fr["u"], hp), (0.0, -hp, 0.0)))
            wrap = lambda a: round(((a + 180) % 360) - 180, 1)
            row.append([round(p[0], 3), round(p[1], 3), round(p[2], 3), wrap(fr["yaw"]), wrap(fr["pitch"]),
                        round(fr["roll"], 1)])
        out.append(row)
    return out


# ---------------------------------------------------------------- the track's model
def track_voxels(path, spec):
    """Sweep the trough's cross-section along the line into little cubes: {(vx, vy, vz): (rank, colour)}.
    spec: hw half width, th floor thickness, rw wall thickness, rh wall height (all blocks), colour(kind, s, tags)."""
    vox = {}
    d = 1.0 / (2 * VR)
    hw, th, rw, rh = spec["hw"], spec["th"], spec["rw"], spec["rh"]
    across = [-hw + d * (i + 0.5) for i in range(int(round(2 * hw / d)))]
    deep = [-th + d * (i + 0.5) for i in range(int(round(th / d)))]
    wall_up = [-th + d * (i + 0.5) for i in range(int(round((th + rh) / d)))]
    L = path[-1]["s"]
    n = int(L / d)
    for i in range(n + 1):
        fr = frame_at(path, min(L, i * d))
        if "bare" in fr["tags"]:
            continue
        P, l, u = fr["p"], cross(fr["u"], norm(fr["f"])), fr["u"]
        for a in across:
            wall = abs(a) > hw - rw
            kind = "wall" if wall else ("lift" if "lift" in fr["tags"] else "floor")
            rank = 2 if wall else 1
            col = spec["colour"](kind, i * d, fr["tags"])
            for b in (wall_up if wall else deep):
                q = add(P, add(mul(l, a), mul(u, b)))
                k = (math.floor(q[0] * VR), math.floor(q[1] * VR), math.floor(q[2] * VR))
                if vox.get(k, (0,))[0] < rank:
                    vox[k] = (rank, col)
    return vox


def add_posts(vox, path, spec):
    """Posts holding the track up: every spec["post_gap"] blocks along it, from the ground (y 1) to the underside of
    the track (stopping on any track below). Not in the water, under steep bits or low track."""
    gap, size, colour, th = spec["post_gap"], spec.get("post_size", 2), spec["post_colour"], spec["th"]
    L = path[-1]["s"]
    ground = round(spec.get("ground", 1.0) * VR)
    s = gap / 2
    n = 0
    while s < L:
        fr = frame_at(path, s)
        s += gap
        if fr["tags"] & {"bare", "noposts"} or fr["u"][1] < 0.75:
            continue
        under = fr["p"][1] - th / fr["u"][1]
        if under - spec.get("ground", 1.0) < 0.35:
            continue
        cx, cz = math.floor(fr["p"][0] * VR), math.floor(fr["p"][2] * VR)
        cols = [(cx + i - size // 2, cz + j - size // 2) for i in range(size) for j in range(size)]
        top = math.floor(under * VR) - 1
        low = ground
        for (x, z) in cols:
            for y in range(top, ground - 1, -1):
                if (x, y, z) in vox:
                    low = max(low, y + 1)
                    break
        if top - low < 2:
            continue
        for (x, z) in cols:
            for y in range(low, top + 1):
                vox.setdefault((x, y, z), (0, colour))
        n += 1
    return n


def voxel_model(identifier, vox, origin, palette, res=VR):
    """Little cubes -> as few boxes as can be (columns, then equal neighbouring columns merged). -> (geo, n)"""
    cols = {}
    for (x, y, z), (_, c) in vox.items():
        cols.setdefault((x, z), []).append((y, c))
    layers = {}
    for key, ys in cols.items():
        ys.sort()
        runs = []
        for y, c in ys:
            if runs and runs[-1][1] == y and runs[-1][2] == c:
                runs[-1][1] = y + 1
            else:
                runs.append([y, y + 1, c])
        for i, (b, t, c) in enumerate(runs):
            layers.setdefault(i, {})[key] = (b, t, c)
    cubes = []
    for cells in layers.values():
        for x0, z0, x1, z1, (b, t, c) in SM.merge(cells):
            o, size = SM.to_model(origin, (x0 / res, b / res, z0 / res, x1 / res, t / res, z1 / res))
            cubes.append((o, size, SM.faces_of(c)))
    for keys in [k for _, _, k in cubes]:
        for k in keys:
            palette(k)
    xs = [c[0][0] for c in cubes] + [c[0][0] + c[1][0] for c in cubes]
    zs = [c[0][2] for c in cubes] + [c[0][2] + c[1][2] for c in cubes]
    ys = [c[0][1] for c in cubes] + [c[0][1] + c[1][1] for c in cubes]
    reach = max(max(abs(v) for v in xs), max(abs(v) for v in zs)) / PX
    lo, hi = min(ys) / PX, max(ys) / PX
    return SM.geometry(identifier, cubes, palette, (2 * reach + 2, hi - lo + 2, (hi + lo) / 2)), len(cubes)


# ---------------------------------------------------------------- a car (a little boat)
HP = 0.42               # the riders' hips above the car's floor: the car turns about this point
BENCH = 0.32            # the top of a bench (a guest sits here)
SEAT_Y = 0.20           # a player's seat (a rider's place is a little under the seat: see the Ocean gondolas)


def car_parts(rows):
    """The boat's boxes in its own blocks: (f0, f1, l0, l1, u0, u1, colour key). f forward, l left, u up."""
    length = 1.3 if rows == 1 else 1.95
    hl, hw = length / 2, 0.5
    parts = [
        (-hl, hl, -hw, hw, 0.0, 0.1, "D"),                                # the bottom
        (-hl, hl, hw - 0.12, hw, 0.1, 0.46, "A"), (-hl, hl, -hw, -hw + 0.12, 0.1, 0.46, "A"),   # sides
        (-hl, hl, hw - 0.13, hw + 0.01, 0.46, 0.53, "B"), (-hl, hl, -hw - 0.01, -hw + 0.13, 0.46, 0.53, "B"),
        (-hl, -hl + 0.12, -hw + 0.12, hw - 0.12, 0.1, 0.5, "A"),          # the back
        (hl - 0.24, hl, -hw + 0.12, hw - 0.12, 0.1, 0.62, "A"),           # the bow, a bit higher
        (hl - 0.24, hl + 0.06, -hw + 0.05, hw - 0.05, 0.62, 0.7, "B"),
    ]
    for f in row_places(rows):
        parts.append((f - 0.24, f + 0.04, -hw + 0.12, hw - 0.12, 0.1, BENCH, "S"))        # a bench
        parts.append((f - 0.30, f - 0.22, -hw + 0.12, hw - 0.12, BENCH, 0.68, "S"))      # its back
        parts.append((f + 0.30, f + 0.36, -0.3, 0.3, 0.42, 0.5, "D"))                    # a hand bar
        parts.append((f + 0.30, f + 0.36, -0.36, -0.3, 0.1, 0.5, "D"))
        parts.append((f + 0.30, f + 0.36, 0.3, 0.36, 0.1, 0.5, "D"))
    return parts, length


def row_places(rows):
    return [-0.08] if rows == 1 else [0.42, -0.5]


def car_seats(rows):
    """The rideable seats ([x, y, z], +z = the car's front) and the guests' places ([left, forward])."""
    seats, places = [], []
    for f in row_places(rows):
        for l in (0.25, -0.25):
            seats.append([l, SEAT_Y, f])
            places.append([l, f])
    return seats, places


def car_model(identifier, rows, palette, extra=()):
    """extra: more boxes, written like car_parts' (a rocket's fins)."""
    cubes = []
    parts, length = car_parts(rows)
    parts += list(extra)
    for f0, f1, l0, l1, u0, u1, k in parts:
        cubes.append({"origin": [round(l0 * PX, 3), round(u0 * PX, 3), round(-f1 * PX, 3)],
                      "size": [round((l1 - l0) * PX, 3), round((u1 - u0) * PX, 3), round((f1 - f0) * PX, 3)],
                      "keys": (k + "t", k + "s", k + "b")})
    w, h = None, None
    out = []
    for c in cubes:
        top, side, bottom = c["keys"]
        f = lambda key: {"uv": palette.uv(key), "uv_size": [2, 2]}
        out.append({"origin": c["origin"], "size": c["size"],
                    "uv": {"north": f(side), "south": f(side), "east": f(side), "west": f(side), "up": f(top),
                           "down": f(bottom)}})
    w, h = palette.size()
    pivot = [0, HP * PX, 0]
    reach = length / 2 + 0.5
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": w, "texture_height": h,
                        "visible_bounds_width": round(2 * reach + 1, 2), "visible_bounds_height": round(2 * reach + 1, 2),
                        "visible_bounds_offset": [0, HP, 0]},
        "bones": [{"name": "root", "pivot": [0, 0, 0]},
                  {"name": "tilt", "parent": "root", "pivot": pivot},
                  {"name": "bank", "parent": "tilt", "pivot": pivot, "cubes": out}]}]}, len(out)


def car_colours(hull, trim="fbfbf4", seat="3f8fe0", dark="4a4f57"):
    out = {}
    for k, c in (("A", hexc(hull)), ("B", hexc(trim)), ("S", hexc(seat)), ("D", hexc(dark))):
        out.update({k + "t": shade(c, 14), k + "s": c, k + "b": shade(c, -40)})
    return out


def car_animation():
    """Tip the car with the track: bone x NEGATIVE lifts the nose (the Ocean dolphin's fins: -x leans a box's top
    toward +z, the model's back), +z dips the +x side (the car's left)."""
    return {"loop": True, "bones": {
        "tilt": {"rotation": ["-q.property('park:pitch')", 0, 0]},
        "bank": {"rotation": [0, 0, "q.property('park:roll')"]}}}
