"""Builds each ant's 3D model and paints its skin, straight from tools/ants/species.py.

Model space is Minecraft Bedrock's: 16 pixels = 1 block, y is up, the ant faces -z.
Bedrock turns bones its own way round; measured against the game's spider model:
    world = Rz(-rz) * Ry(ry) * Rx(-rx)     (ordinary right-handed rotation matrices)
so a leg that sticks out towards +x points DOWN with a positive z rotation.
"""
import math
import random
from PIL import Image, ImageDraw

HIP_Y = 6.0          # how high the body is carried
KNEE_UP = 35.0       # upper leg rises this many degrees
SHIN_DOWN = 62.0     # lower leg drops this many degrees below level
LEG_YAW = (32.0, 0.0, -34.0)  # front, middle, back legs: degrees swung forward


def hexc(s, a=255):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


def shade(c, amount):
    return tuple(max(0, min(255, int(ch + amount))) for ch in c[:3]) + (c[3],)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


# ---------------------------------------------------------------- bones
# Extra body parts added by feature generators: part name -> flat hex colour (see build(extras=...)).
EXTRA_PARTS = {}


def build(sp, extras=()):
    """-> list of bones: {name, parent, pivot, rotation, cubes:[{origin,size,part}]}
    extras: functions fn(sp, bone, cube, dims) that add more bones (job bands, carried things...).
    dims has the body measurements: tw/th/td, t_bottom/t_front/t_back, hw/hh/hd, h_bottom/h_front, HIP_Y.
    A new part name needs a colour in EXTRA_PARTS."""
    sh = sp["shape"]
    hw, hh, hd = sh["head"]
    tw, th, td = sh["thorax"]
    aw, ah, ad = sh["abdomen"]
    bones = []

    def bone(name, parent, pivot, rotation=(0, 0, 0), cubes=()):
        b = {"name": name, "parent": parent, "pivot": [float(v) for v in pivot],
             "rotation": [float(v) for v in rotation], "cubes": [dict(c) for c in cubes]}
        bones.append(b)
        return b

    def cube(origin, size, part):
        return {"origin": [float(v) for v in origin], "size": list(size), "part": part}

    t_bottom = HIP_Y - th / 2
    t_front, t_back = -td / 2, td / 2
    bone("ant", None, (0, 0, 0))
    bone("thorax", "ant", (0, HIP_Y, 0), cubes=[cube((-tw / 2, t_bottom, t_front), (tw, th, td), "thorax")])

    # head: sits in front of the thorax, a little higher
    h_bottom = HIP_Y - hh / 2 + 1
    h_back = t_front
    h_front = h_back - hd
    bone("ant_head", "thorax", (0, HIP_Y + 1, h_back), cubes=[cube((-hw / 2, h_bottom, h_front), (hw, hh, hd), "head")])
    e = sh["eye"]
    if e:
        ey = h_bottom + hh - e - 0.5
        ez = h_front + 1
        bone("eye_r", "ant_head", (hw / 2, ey, ez), cubes=[cube((hw / 2, ey, ez), (1, e, e), "eye")])
        bone("eye_l", "ant_head", (-hw / 2, ey, ez), cubes=[cube((-hw / 2 - 1, ey, ez), (1, e, e), "eye")])
    # jaws: reach forward from the front corners of the head
    m, ma = sh["mandible"], sh["mandible_angle"]
    mx = hw / 2 - 1
    my = h_bottom + 0.5
    bone("mandible_r", "ant_head", (mx, my + 0.5, h_front), (0, ma, 0),
         cubes=[cube((mx - 0.5, my, h_front - m), (1, 1, m), "mandible")])
    bone("mandible_l", "ant_head", (-mx, my + 0.5, h_front), (0, -ma, 0),
         cubes=[cube((-mx - 0.5, my, h_front - m), (1, 1, m), "mandible")])
    # things an ant carries go between its jaws
    bone("rightItem", "ant_head", (0, my, h_front - max(m, 2)))
    # antennae: an upright stalk leaning forward and out, then an elbow reaching forward
    an = sh["antenna"]
    ax, ay, az = hw / 2 - 1.5, h_bottom + hh, h_front + 1.5
    for side, sx in (("r", 1), ("l", -1)):
        bone(f"antenna_{side}", "ant_head", (sx * ax, ay, az), (40, 0, sx * 22),
             cubes=[cube((sx * ax - 0.5, ay, az - 0.5), (1, 3, 1), "antenna")])
        bone(f"antenna_{side}2", f"antenna_{side}", (sx * ax, ay + 3, az), (58, 0, 0),
             cubes=[cube((sx * ax - 0.5, ay + 3, az - 0.5), (1, an, 1), "antenna")])
    # a little gold crown (only the queen shows it)
    cy = h_bottom + hh
    cz = h_front + hd / 2
    bone("crown", "ant_head", (0, cy, cz), cubes=[
        cube((-1.5, cy, cz - 1.5), (3, 1, 3), "crown"),
        cube((-1.5, cy + 1, cz - 1.5), (1, 1, 1), "crown"), cube((0.5, cy + 1, cz - 1.5), (1, 1, 1), "crown"),
        cube((-1.5, cy + 1, cz + 0.5), (1, 1, 1), "crown"), cube((0.5, cy + 1, cz + 0.5), (1, 1, 1), "crown")])

    # waist, then the big back end
    bone("petiole", "thorax", (0, HIP_Y, t_back), cubes=[cube((-1, HIP_Y - 1, t_back), (2, 2, 2), "petiole")])
    a_front = t_back + 2
    a_bottom = max(0.5, HIP_Y - ah / 2)
    bone("abdomen", "thorax", (0, HIP_Y, a_front), cubes=[cube((-aw / 2, a_bottom, a_front), (aw, ah, ad), "abdomen")])
    st = sh["stinger"]
    if st:
        bone("stinger", "abdomen", (0, a_bottom + 1.5, a_front + ad),
             cubes=[cube((-0.5, a_bottom + 1, a_front + ad), (1, 1, st), "stinger")])

    # six legs: hip swings (yaw), upper leg rises, lower leg drops to the ground
    femur = sh["femur"]
    knee_y = HIP_Y - 0.5 + femur * math.sin(math.radians(KNEE_UP))
    shin = round(knee_y / math.sin(math.radians(SHIN_DOWN)))
    drop = math.degrees(math.asin(min(1.0, (knee_y - 0.4) / shin)))  # exact angle so the foot touches the ground
    zs = (t_front + 1, 0.0, t_back - 1)
    for i, (z, yaw) in enumerate(zip(zs, LEG_YAW)):
        for side, sx in (("r", 1), ("l", -1)):
            n = f"leg_{side}{i + 1}"
            hip = (sx * tw / 2, HIP_Y - 0.5, z)
            bone(n, "thorax", hip, (0, sx * yaw, 0))
            x0 = hip[0] if sx > 0 else hip[0] - femur
            bone(n + "_upper", n, hip, (0, 0, -sx * KNEE_UP),
                 cubes=[cube((x0, hip[1] - 0.5, z - 0.5), (femur, 1, 1), "legs")])
            knee = (hip[0] + sx * femur, hip[1], z)
            x1 = knee[0] if sx > 0 else knee[0] - shin
            bone(n + "_lower", n + "_upper", knee, (0, 0, sx * (KNEE_UP + drop)),
                 cubes=[cube((x1, knee[1] - 0.5, z - 0.5), (shin, 1, 1), "legs")])
    dims = {"tw": tw, "th": th, "td": td, "t_bottom": t_bottom, "t_front": t_front, "t_back": t_back,
            "hw": hw, "hh": hh, "hd": hd, "h_bottom": h_bottom, "h_front": h_front, "HIP_Y": HIP_Y,
            "aw": aw, "ah": ah, "ad": ad, "a_bottom": a_bottom, "a_front": a_front}
    for fn in extras:
        fn(sp, bone, cube, dims)
    return bones


# ---------------------------------------------------------------- texture layout (box UV)
def layout(bones, width=64):
    """Give every cube a "uv" corner; returns the texture height used (a power of two)."""
    cubes = [c for b in bones for c in b["cubes"]]
    order = sorted(cubes, key=lambda c: -(c["size"][1] + c["size"][2]))
    x = y = row = 0
    for c in order:
        w, h, d = (int(math.ceil(v)) for v in c["size"])
        bw, bh = 2 * (w + d), d + h
        if x + bw > width:
            x, y, row = 0, y + row, 0
        c["uv"] = [x, y]
        x += bw
        row = max(row, bh)
    used = y + row
    height = 32
    while height < used:
        height *= 2
    return height


def faces(c):
    """Texture rectangle of each face of a cube: name -> (x, y, w, h)."""
    u, v = c["uv"]
    w, h, d = (int(math.ceil(s)) for s in c["size"])
    return {
        "top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d),
        "side_a": (u, v + d, d, h), "front": (u + d, v + d, w, h),
        "side_b": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h),
    }


def paint_skin(sp, bones, height, width=64):
    rng = random.Random(sp["id"] * 977)
    col = {k: hexc(v) for k, v in sp["colors"].items()}
    col["petiole"] = shade(col["thorax"], -18)
    col["stinger"] = shade(col["mandible"], -30)
    col["crown"] = hexc("f6c83a")
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    px = img.load()
    honey = sp["key"] == "honeypot"
    for b in bones:
        for c in b["cubes"]:
            part = c["part"]
            base = col[part] if part in col else hexc(EXTRA_PARTS[part])
            flat = part not in col
            for face, (fx, fy, fw, fh) in faces(c).items():
                for y in range(fh):
                    for x in range(fw):
                        k = base
                        # fx_front: 0 at the edge nearest the ant's front
                        along = (fw - 1 - x) if face == "side_a" else x
                        if part == "abdomen":
                            # stripes run around the body, so they follow the ant's length
                            if face in ("side_a", "side_b"):
                                pos = along
                            elif face in ("top", "bottom"):
                                pos = fh - 1 - y
                            else:
                                pos = None
                            if pos is not None and pos % 3 == 2:
                                k = col["band"]
                            if honey:
                                # round and shiny: bright in the middle, dark plates on top only
                                if face in ("side_a", "side_b", "back", "front"):
                                    k = mix(base, hexc("ffe9a0"), 0.45 if 2 <= y <= 4 else 0.0)
                                    if y >= fh - 2:
                                        k = shade(base, -28)
                                if face == "top" and (fh - 1 - y) % 4 == 1:
                                    k = col["band"]
                                if face == "bottom":
                                    k = shade(base, -20)
                        elif part == "head":
                            if face in ("side_a", "side_b") and not sp["shape"]["eye"]:
                                if along in (1, 2) and y in (1, 2):
                                    k = col["eye"]
                            if face == "front":
                                if not sp["shape"]["eye"] and y in (1, 2) and x in (0, fw - 1):
                                    k = col["eye"]
                                if y == fh - 1:
                                    k = shade(base, -25)
                        elif part == "eye":
                            k = col["eye"]
                            if x == 0 and y == 0:
                                k = shade(k, 90)
                        elif part == "crown":
                            k = shade(base, 20 if (x + y) % 2 else -10)
                        elif part == "legs":
                            if face in ("top", "bottom", "front", "back") and x >= fw - 1:
                                k = shade(base, -30)   # little dark foot / joint
                        # soft edges so the boxes read as round
                        if part in ("head", "thorax", "abdomen") and (x in (0, fw - 1) or y in (0, fh - 1)):
                            k = shade(k, -14)
                        if face == "bottom":
                            k = shade(k, -16)
                        k = base if flat else shade(k, rng.randint(-6, 6))
                        px[fx + x, fy + y] = k
    return img


# ---------------------------------------------------------------- Bedrock geometry JSON
def geometry(sp, bones, height, width=64):
    out = []
    for b in bones:
        jb = {"name": b["name"], "pivot": b["pivot"]}
        if b["parent"]:
            jb["parent"] = b["parent"]
        if any(b["rotation"]):
            jb["rotation"] = b["rotation"]
        if b["cubes"]:
            jb["cubes"] = [{"origin": c["origin"], "size": c["size"], "uv": c["uv"]} for c in b["cubes"]]
        out.append(jb)
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": f"geometry.ants.{sp['key']}",
                "texture_width": width, "texture_height": height,
                "visible_bounds_width": 4, "visible_bounds_height": 2.5, "visible_bounds_offset": [0, 0.75, 0],
            },
            "bones": out,
        }],
    }


# ---------------------------------------------------------------- working out where things end up
def _rot(rx, ry, rz):
    ax, ay, az = math.radians(-rx), math.radians(ry), math.radians(-rz)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    X = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Y = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Z = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    mul = lambda A, B: [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mul(Z, mul(Y, X))


def world_points(bones, extra_rotation=None):
    """-> list of (bone, cube, [8 corner points]) with every bone turn applied.
    extra_rotation: {bone name: (rx, ry, rz)} added on top (to try out poses)."""
    by_name = {b["name"]: b for b in bones}

    def place(b, p):
        while b:
            r = [a + e for a, e in zip(b["rotation"], (extra_rotation or {}).get(b["name"], (0, 0, 0)))]
            R, piv = _rot(*r), b["pivot"]
            q = [p[i] - piv[i] for i in range(3)]
            p = [sum(R[i][k] * q[k] for k in range(3)) + piv[i] for i in range(3)]
            b = by_name.get(b["parent"])
        return p

    out = []
    for b in bones:
        for c in b["cubes"]:
            o, s = c["origin"], c["size"]
            pts = [place(b, [o[0] + dx * s[0], o[1] + dy * s[1], o[2] + dz * s[2]])
                   for dx in (0, 1) for dy in (0, 1) for dz in (0, 1)]
            out.append((b, c, pts))
    return out


def feet_heights(bones):
    """Lowest point of each lower leg (should be about 0 = standing on the ground)."""
    return {b["name"]: min(p[1] for p in pts) for b, c, pts in world_points(bones) if b["name"].endswith("_lower")}


# corner indexes (dx,dy,dz bits) of each face, and which texture face it shows
_FACES = [
    ("top", (2, 3, 7, 6)), ("bottom", (0, 1, 5, 4)),
    ("front", (0, 2, 6, 4)), ("back", (1, 3, 7, 5)),
    ("side_a", (4, 5, 7, 6)), ("side_b", (0, 1, 3, 2)),
]


def render(bones, skin, view="three_quarter", size=360, zoom=9.0, extra_rotation=None, hide=("crown",)):
    """A simple picture of the model (no game needed), for checking shapes and colours."""
    yaw, pitch = {"three_quarter": (35, 25), "side": (90, 0), "front": (0, 0), "top": (0, 89)}[view]
    R = _rot(0, 0, 0)
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp_ = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def cam(p):
        x = p[0] * cy + p[2] * sy
        z = -p[0] * sy + p[2] * cy
        y = p[1] * cp + z * sp_
        depth = -p[1] * sp_ + z * cp
        return (size / 2 + x * zoom, size * 0.7 - y * zoom, depth)

    polys = []
    spx = skin.convert("RGBA").load()
    for b, c, pts in world_points(bones, extra_rotation):
        if b["name"] in hide or c["part"] in hide:
            continue
        cp_ = [cam(p) for p in pts]
        rects = faces(c)
        for name, idx in _FACES:
            fx, fy, fw, fh = rects[name]
            cols = [spx[min(skin.width - 1, fx + x), min(skin.height - 1, fy + y)] for x in range(fw) for y in range(fh)]
            cols = [k for k in cols if k[3] > 0] or [(255, 0, 255, 255)]
            avg = tuple(sum(k[i] for k in cols) // len(cols) for i in range(3))
            light = {"top": 1.0, "bottom": 0.55, "front": 0.85, "back": 0.7, "side_a": 0.75, "side_b": 0.78}[name]
            q = [cp_[i] for i in idx]
            polys.append((sum(p[2] for p in q) / 4, [(p[0], p[1]) for p in q], tuple(int(v * light) for v in avg)))
    img = Image.new("RGBA", (size, size), (196, 214, 190, 255))
    d = ImageDraw.Draw(img)
    gy = size * 0.7
    if view != "top":
        d.line([(0, gy), (size, gy)], fill=(120, 140, 110, 255))
    for _, poly, colr in sorted(polys, key=lambda t: -t[0]):
        d.polygon(poly, fill=colr + (255,), outline=tuple(max(0, v - 40) for v in colr) + (255,))
    return img
