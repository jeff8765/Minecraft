"""Blocky models of the sea creatures that swim in the sea (dive_gen.py), drawn by code from their colours in
catches.py. Every model is made of little boxes in model pixels (16 = one block); the head points to -z (the
way the game's models face) and y = 0 is the bottom of the creature.

    model = MODELS["reef_shark"](colours)   -> {"bones": [...], "anims": {...}}
    each bone: {"name", "parent", "pivot", "cubes": [{"origin", "size", "paint", optional "rotation" + "pivot"}]}
    paint(face, x, y, w, h) -> colour, as in blocks.py (face: top, bottom, front, back, side_a, side_b).
    On side_a the creature's front end is the right edge of the picture (x = w - 1); on side_b the left edge (x = 0).

Turned boxes (rotation, degrees, like the game's own dolphin model): +x tips a box's top toward the head (-z), so a
back fin leaning back has a NEGATIVE x; +z tips a fin on the +x side down (the -x side: -z).

`python tools/preview_ocean_dive.py out.png` draws them all, to look at a change without the game.
"""
import math
import random

from .common import hexc, shade

CLEAR = (0, 0, 0, 0)
INK = (24, 22, 34, 255)
WHITE = (240, 240, 236, 255)


# ---------------------------------------------------------------- painters
def front_of(face, x, w):
    """How many pixels from the front (head) end a side pixel is (None on the other faces)."""
    if face == "side_a":
        return w - 1 - x
    if face == "side_b":
        return x
    return None


def skin(top, belly, split=0.55, stripe=None, stripe_row=None, eye=None, gills=(), bars=None, spots=None):
    """A fish's skin: dark back, light belly. eye = (pixels from the front, row); gills = pixel columns from the
    front with a dark line; stripe = a colour along one row (stripe_row); bars = dark bands across the back."""
    def paint(face, x, y, w, h):
        if face == "top":
            c = shade(top, -12) if (x + y) % 5 == 0 else top
            return c
        if face == "bottom":
            return belly
        v = (y + 0.5) / h
        c = top if v < split else belly
        d = front_of(face, x, w)
        if d is None:
            return c
        if stripe and y == (stripe_row if stripe_row is not None else int(h * split) - 1):
            c = stripe
        if bars and v < split and d % 4 == 2 and 1 < d < w - 2:
            c = bars
        if spots and v < split and (d * 5 + y * 3) % 7 == 0:
            c = spots
        if d in gills and 0.25 < v < 0.85:
            c = shade(c, -45)
        if eye and d == eye[0] and y == eye[1]:
            c = INK
        if eye and d == eye[0] and y == eye[1] - 1 and h > 4:
            c = WHITE
        return c
    return paint


def fin(colour, tip=None, tip_rows=2):
    """A fin: one colour, a darker edge, and (reef shark) dark tips at the top rows."""
    dark = shade(colour, -30)

    def paint(face, x, y, w, h):
        if tip and y < tip_rows:
            return tip
        if face in ("side_a", "side_b", "front", "back") and (y == 0 or x in (0, w - 1)) and w > 2 and h > 2:
            return dark
        return colour
    return paint


def flat(c):
    return lambda face, x, y, w, h: c


# ---------------------------------------------------------------- building blocks
class Model:
    def __init__(self):
        self.bones, self.anims = [], {}
        self._by = {}

    def bone(self, name, parent=None, pivot=(0, 0, 0), rotation=None):
        b = {"name": name, "pivot": [float(v) for v in pivot], "cubes": []}
        if parent:
            b["parent"] = parent
        if rotation:
            b["rotation"] = [float(v) for v in rotation]   # (don't animate a bone that has one: animate a child)
        self.bones.append(b)
        self._by[name] = b
        return name

    def box(self, bone, origin, size, paint, rotation=None, pivot=None):
        c = {"origin": [float(v) for v in origin], "size": [float(v) for v in size], "paint": paint}
        if rotation:
            c["rotation"] = [float(v) for v in rotation]
            c["pivot"] = [float(v) for v in (pivot if pivot is not None else origin)]
        self._by[bone]["cubes"].append(c)

    def done(self, scale=1.0):
        """The finished model; scale shrinks or grows every box (the texture keeps at least 1 pixel per side)."""
        if scale != 1.0:
            for b in self.bones:
                b["pivot"] = [v * scale for v in b["pivot"]]
                for c in b["cubes"]:
                    for k in ("origin", "size", "pivot"):
                        if k in c:
                            c[k] = [round(v * scale, 3) for v in c[k]]
            for anim in self.anims.values():
                for bone in anim.values():
                    if "position" in bone:
                        bone["position"] = [f"({v}) * {scale}" if isinstance(v, str) else v * scale for v in bone["position"]]
        return {"bones": self.bones, "anims": self.anims}


def wiggle(speed, tail, body=0.0, extra=None):
    """A swim animation: the tail swings side to side (degrees), the body a little the other way."""
    bones = {"tail": {"rotation": [0, f"math.sin(q.life_time * {speed}) * {tail}", 0]}}
    if body:
        bones["body"] = {"rotation": [0, f"math.sin(q.life_time * {speed} - 50) * {body}", 0]}
    bones.update(extra or {})
    return {"swim": bones}


# ---------------------------------------------------------------- an ordinary fish (anchovy, tunas)
def fish(c, L, W, H, nose=3, tail="fork", finlets=False, speed=700, sway=24):
    """A torpedo fish: body box, a smaller nose box in front, back fin(s), side fins and a tail fin on a bone."""
    body, belly, fin_c = hexc(c["body"]), hexc(c["belly"]), hexc(c["fin"])
    stripe = hexc(c["stripe"]) if c.get("stripe") else None
    bars = hexc(c["bars"]) if c.get("bars") else None
    m = Model()
    m.bone("body", None, (0, H / 2, 0))
    z0 = -L / 2
    m.box("body", (-W / 2, 0, z0), (W, H, L), skin(body, belly, stripe=stripe, bars=bars, gills=(2,) if L > 10 else ()))
    # the nose: narrower and lower, with the eye on it
    nW, nH = max(1, W - 2), max(1, H - 2) if H > 3 else H - 0.5
    m.box("body", (-nW / 2, (H - nH) / 2 - 0.3, z0 - nose), (nW, nH, nose),
          skin(body, belly, eye=(1 if nose > 2 else 0, max(0, int(nH * 0.35)))))
    thin = 0 if W <= 3 else 1
    # back fin (and the tuna's second, yellow one)
    fh = max(1, round(H * 0.45))
    m.box("body", (-thin / 2, H, z0 + L * 0.25), (thin, fh, max(2, round(L * 0.22))), fin(fin_c),
          rotation=(-20, 0, 0), pivot=(0, H, z0 + L * 0.25))
    if finlets:
        m.box("body", (-thin / 2, H, z0 + L * 0.62), (thin, max(1, fh - 1), 2), fin(fin_c))
        m.box("body", (-thin / 2, -max(1, fh - 1), z0 + L * 0.62), (thin, max(1, fh - 1), 2), fin(fin_c))
    # side fins
    sl = max(1, round(L * 0.18))
    m.box("body", (W / 2, H * 0.35, z0 + 1), (max(1, round(W * 0.5)), 0, sl), fin(fin_c),
          rotation=(0, -25, 20), pivot=(W / 2, H * 0.35, z0 + 1))
    m.box("body", (-W / 2 - max(1, round(W * 0.5)), H * 0.35, z0 + 1), (max(1, round(W * 0.5)), 0, sl), fin(fin_c),
          rotation=(0, 25, -20), pivot=(-W / 2, H * 0.35, z0 + 1))
    # the tail
    m.bone("tail", "body", (0, H / 2, L / 2))
    sW, sH, sL = max(1, W * 0.45), max(1, H * 0.4), max(2, round(L * 0.22))
    m.box("tail", (-sW / 2, H / 2 - sH / 2, L / 2), (sW, sH, sL), skin(body, belly, split=0.6))
    end = L / 2 + sL
    lobe = max(2, round(H * 0.75)) if tail == "lunate" else max(2, round(H * 0.55))
    deep = 2 if L > 10 else 1.5
    m.box("tail", (-thin / 2, H / 2, end - 1), (thin, lobe, deep), fin(fin_c), rotation=(-35, 0, 0), pivot=(0, H / 2, end - 1))
    m.box("tail", (-thin / 2, H / 2 - lobe, end - 1), (thin, lobe, deep), fin(fin_c), rotation=(35, 0, 0), pivot=(0, H / 2, end - 1))
    m.anims = wiggle(speed, sway, sway / 8)
    return m.done()


# ---------------------------------------------------------------- sharks
def shark(c, L, W, H, speed=300, sway=16):
    """A shark: long body, pointed snout, tall back fin, wide side fins, a tall crescent tail (upper lobe bigger)."""
    body, belly, fin_c = hexc(c["body"]), hexc(c["belly"]), hexc(c["fin"])
    tip = hexc(c["tip"]) if c.get("tip") else None
    bars = hexc(c["bars"]) if c.get("bars") else None      # dark stripes down its sides (the tiger shark)
    m = Model()
    m.bone("body", None, (0, H / 2, 0))
    z0 = -L / 2
    m.box("body", (-W / 2, 0, z0), (W, H, L), skin(body, belly, split=0.58, gills=(1, 3, 5), bars=bars))
    # head and snout
    hW, hH, hL = W - 1, H - 1, round(L * 0.2)
    m.box("body", (-hW / 2, 0.3, z0 - hL), (hW, hH, hL), skin(body, belly, split=0.55, eye=(2, max(1, int(hH * 0.35)))))
    sW, sH, sL = max(2, W - 3), max(2, H - 3), max(2, round(L * 0.1))
    m.box("body", (-sW / 2, 1.0, z0 - hL - sL), (sW, sH, sL), skin(body, belly, split=0.5))
    # back fin: tall, leaning back
    fh, fl = round(H * 0.95), max(3, round(L * 0.16))
    m.box("body", (-0.5, H - 0.5, z0 + L * 0.28), (1, fh, fl), fin(fin_c, tip), rotation=(-28, 0, 0),
          pivot=(0, H - 0.5, z0 + L * 0.28))
    # a little second back fin and one underneath
    m.box("body", (-0.5, H - 0.5, z0 + L * 0.78), (1, max(1, round(H * 0.3)), 2), fin(fin_c, tip, 1))
    m.box("body", (-0.5, -max(1, round(H * 0.3)) + 0.5, z0 + L * 0.72), (1, max(1, round(H * 0.3)), 2), fin(fin_c))
    # side fins: wide, sloping down and back
    pw, pl = round(W * 0.9), max(3, round(L * 0.14))
    m.box("body", (W / 2 - 0.5, H * 0.25, z0 + L * 0.12), (pw, 1, pl), fin(fin_c, tip, 0), rotation=(0, -30, 25),
          pivot=(W / 2 - 0.5, H * 0.25, z0 + L * 0.12))
    m.box("body", (-W / 2 + 0.5 - pw, H * 0.25, z0 + L * 0.12), (pw, 1, pl), fin(fin_c, tip, 0), rotation=(0, 30, -25),
          pivot=(-W / 2 + 0.5, H * 0.25, z0 + L * 0.12))
    # the tail: a stalk, then the big upper lobe and a smaller lower one
    m.bone("tail", "body", (0, H / 2, L / 2))
    tW, tH, tL = max(2, W * 0.5), max(2, H * 0.5), round(L * 0.3)
    m.box("tail", (-tW / 2, H * 0.35, L / 2), (tW, tH, tL), skin(body, belly, split=0.6, bars=bars))
    end = L / 2 + tL
    up, down = round(H * 1.25), round(H * 0.7)
    m.box("tail", (-0.5, H * 0.55, end - 2), (1, up, 3), fin(fin_c, tip), rotation=(-50, 0, 0), pivot=(0, H * 0.55, end - 1))
    m.box("tail", (-0.5, H * 0.55 - down, end - 2), (1, down, 3), fin(fin_c), rotation=(40, 0, 0), pivot=(0, H * 0.55, end - 1))
    m.anims = wiggle(speed, sway, sway / 6)
    return m.done()


# ---------------------------------------------------------------- butterflyfish (a tall, flat reef fish)
def butterflyfish(c):
    yellow, face, band, fin_c = hexc(c["body"]), hexc(c["face"]), hexc(c["band"]), hexc(c["fin"])

    def side(face_name, x, y, w, h):
        d = front_of(face_name, x, w)
        if d is None:
            return yellow if face_name != "front" else face
        if d == 0:
            return face
        if d == 1:
            return INK if y == int(h * 0.4) else face
        if d == 2:
            return band
        if d == w - 2 and y == int(h * 0.3):
            return band                 # the fake eye-spot near the tail
        return yellow

    m = Model()
    m.bone("body", None, (0, 4, 0))
    m.box("body", (-1, 1, -3.5), (2, 7, 7), side)
    m.box("body", (-0.75, 8, -1.5), (1.5, 1, 4), fin(fin_c))           # back fin
    m.box("body", (-0.75, 0, -0.5), (1.5, 1, 3.5), fin(fin_c))         # belly fin
    m.box("body", (-0.75, 3, -5), (1.5, 2, 1.5), skin(face, face))   # the little pointed mouth
    m.bone("tail", "body", (0, 4.5, 3.5))
    m.box("tail", (0, 2.5, 3.5), (0, 4, 2.5), fin(fin_c))
    m.anims = wiggle(800, 22, 4)
    return m.done()


# ---------------------------------------------------------------- a school of little fish
def school(c, n=15, seed=7):
    """Lots of little silver fish in a ball, in three groups that drift around a bit."""
    body, belly, fin_c = hexc(c["body"]), hexc(c["belly"]), hexc(c["fin"])
    rnd = random.Random(seed)
    m = Model()
    m.bone("body", None, (0, 8, 0))
    m.bone("tail", "body", (0, 8, 0))    # (the animation needs a "tail": the whole school sways)
    groups = []
    for g in range(3):
        groups.append(m.bone(f"group{g}", "tail", (0, 8, 0)))
    spots = []
    while len(spots) < n:
        x, y, z = rnd.uniform(-9, 9), rnd.uniform(-5, 5), rnd.uniform(-9, 9)
        if (x / 9) ** 2 + (y / 5) ** 2 + (z / 9) ** 2 > 1:
            continue
        if any((x - a) ** 2 + (y - b) ** 2 * 2 + (z - cc) ** 2 < 9 for a, b, cc in spots):
            continue
        spots.append((x, y, z))
    for i, (x, y, z) in enumerate(spots):
        g = groups[i % 3]
        y += 8
        m.box(g, (x - 0.75, y, z - 2.5), (1.5, 2, 5), skin(body, belly, split=0.5, eye=(0, 0)))
        m.box(g, (x, y, z + 2.5), (0, 2, 1.5), fin(fin_c))
    sway = {}
    for k, g in enumerate(groups):
        sway[g] = {"position": [f"math.sin(q.life_time * {70 + 17 * k} + {k * 120}) * 1.2",
                                f"math.cos(q.life_time * {55 + 11 * k} + {k * 90}) * 0.8",
                                f"math.sin(q.life_time * {40 + 9 * k}) * 1.0"]}
    m.anims = wiggle(90, 6, 0, sway)
    return m.done()


# ---------------------------------------------------------------- painters for the newer creatures
GLOW_ALPHA = 1   # a pixel with this alpha GLOWS in the dark (the anglerfish's lure: material entity_emissive)


def speckled(colour, dark, every=7):
    """One colour with darker speckles (octopus and squid skin)."""
    def paint(face, x, y, w, h):
        return dark if (x * 3 + y * 5) % every == 0 else colour
    return paint


def eye_box(white, pupil=INK):
    """A small eye: white all round, a dark pupil in the middle of each side."""
    def paint(face, x, y, w, h):
        if face in ("side_a", "side_b", "front") and x == w // 2 and y == h // 2:
            return pupil
        return white
    return paint


def wave(speed, amp, phase=0, base=0):
    return f"{base} + math.sin(q.life_time * {speed} + {phase}) * {amp}"


# ---------------------------------------------------------------- octopus (crawls along the sea floor)
def octopus(c):
    body, dark, eye = hexc(c["body"]), hexc(c["dark"]), hexc(c["eye"])
    m = Model()
    m.bone("body", None, (0, 2, 0))
    # the big round head (mantle), leaning back, and the face in front with two eyes on top
    m.box("body", (-3.5, 2, -1), (7, 6, 7), speckled(body, dark), rotation=(-15, 0, 0), pivot=(0, 2, -1))
    m.box("body", (-3, 0.5, -4), (6, 3.5, 3.5), speckled(body, dark, 9))
    for side in (-1, 1):
        m.box("body", (side * 2.2 - 1, 3.2, -4.2), (2, 2, 2), eye_box(eye))
    anims = {"body": {"position": [0, wave(140, 0.3), 0]}}
    # eight arms, each in two parts that curl and wave (the turned bone only holds; its children move)
    for i in range(8):
        yaw = 22.5 + 45 * i
        m.bone(f"arm{i}", "body", (0, 0.6, 0), rotation=(0, yaw, 0))
        m.bone(f"arm{i}a", f"arm{i}", (0, 0.6, -2))
        m.box(f"arm{i}a", (-0.8, 0, -6.5), (1.6, 1.2, 4.5), speckled(body, dark, 5))
        m.bone(f"arm{i}b", f"arm{i}a", (0, 0.6, -6.5))
        m.box(f"arm{i}b", (-0.5, 0.1, -11), (1, 1, 4.5), speckled(body, dark, 5))
        anims[f"arm{i}a"] = {"rotation": [wave(160, 6, i * 50, -6), 0, 0]}
        anims[f"arm{i}b"] = {"rotation": [wave(200, 18, i * 50 + 40, -16), 0, 0]}
    m.anims = {"swim": anims}
    return m.done(1.6)     # (twice the size it used to be: the son wanted big octopuses - about 2 blocks from arm tip to arm tip)


# ---------------------------------------------------------------- lobster (walks along the sea floor)
def lobster(c):
    red, dark, eye = hexc(c["body"]), hexc(c["dark"]), hexc(c["eye"])
    shell = lambda face, x, y, w, h: dark if face == "bottom" else shade(red, -18) if face == "top" and y % 3 == 0 else red
    m = Model()
    m.bone("body", None, (0, 2, 0))
    m.box("body", (-2, 0.8, -4), (4, 3.4, 6), shell)                     # the shell
    m.box("body", (-1.5, 1.2, -6.5), (3, 2.2, 2.5), shell)                # the head
    m.box("body", (-0.5, 2.2, -7.5), (1, 0.8, 1), shell)                  # the pointy nose
    for side in (-1, 1):
        m.box("body", (side * 1.1 - 0.4, 3.2, -6.4), (0.8, 0.8, 0.8), flat(eye))
        # walking legs: four each side, sloping down to the floor
        for i in range(4):
            z = -3.2 + i * 1.4
            if side > 0:
                m.box("body", (2, 1.2, z), (3, 0.5, 0.5), flat(dark), rotation=(0, 0, 35), pivot=(2, 1.4, z))
            else:
                m.box("body", (-5, 1.2, z), (3, 0.5, 0.5), flat(dark), rotation=(0, 0, -35), pivot=(-2, 1.4, z))
        # a feeler, waving
        n = "feeler_r" if side > 0 else "feeler_l"
        m.bone(n, "body", (side * 0.8, 2.8, -6.5))
        m.box(n, (side * 0.8 - 0.2, 2.6, -16.5), (0.4, 0.4, 10), flat(dark), rotation=(-18, side * -25, 0), pivot=(side * 0.8, 2.8, -6.5))
        # a big claw on an arm
        n = "claw_r" if side > 0 else "claw_l"
        m.bone(n, "body", (side * 2, 2, -4))
        x0 = 1.5 if side > 0 else -2.5
        m.box(n, (x0, 1.5, -8.5), (1, 1, 4.5), shell, rotation=(0, side * -20, 0), pivot=(side * 2, 2, -4))
        cx = 2.2 if side > 0 else -5.0
        m.box(n, (cx, 1.0, -13.5), (2.8, 2, 5), shell)
        m.box(n, (cx + (0.2 if side > 0 else 1.6), 1.6, -15), (1, 0.9, 1.5), flat(dark))
    # the tail: three parts and a fan
    m.bone("tail", "body", (0, 2.2, 2))
    m.box("tail", (-1.75, 1, 2), (3.5, 2.2, 2.5), shell)
    m.box("tail", (-1.5, 1.1, 4.5), (3, 2, 2.5), shell)
    m.box("tail", (-1.25, 1.2, 7), (2.5, 1.6, 2), shell)
    m.box("tail", (-2.5, 1.4, 9), (5, 0.6, 2.5), flat(dark))
    m.anims = {"swim": {
        "tail": {"rotation": [wave(150, 6, 0, 2), 0, 0]},
        "claw_r": {"rotation": [0, wave(120, 8, 0), 0]},
        "claw_l": {"rotation": [0, wave(120, 8, 90), 0]},
        "feeler_r": {"rotation": [wave(260, 6), wave(200, 10), 0]},
        "feeler_l": {"rotation": [wave(260, 6, 60), wave(200, 10, 90), 0]}}}
    return m.done(0.85)


# ---------------------------------------------------------------- anglerfish (deep, dark, with a glowing lure)
def anglerfish(c):
    body, dark, light, teeth = hexc(c["body"]), hexc(c["dark"]), hexc(c["light"]), hexc(c["teeth"])
    glow = (light[0], light[1], light[2], GLOW_ALPHA)

    def skin_(face, x, y, w, h):
        d = front_of(face, x, w)
        if d is not None and d == 1 and y == 1:
            return WHITE
        if d is not None and d == 1 and y == 2:
            return INK
        return dark if (x * 3 + y * 5) % 8 == 0 or face == "bottom" else body

    def jaw(face, x, y, w, h):   # the big lower jaw, with teeth sticking up along its front edge
        if face == "top" and y >= h - 1 and x % 2 == 0:
            return teeth
        if face == "front" and y == 0 and x % 2 == 0:
            return teeth
        if face in ("side_a", "side_b") and y == 0 and front_of(face, x, w) == 0:
            return teeth
        return dark

    m = Model()
    m.bone("body", None, (0, 3, 0))
    m.box("body", (-3, 0.5, -3.5), (6, 5.5, 7), skin_)
    m.box("body", (-3.3, 0, -5.5), (6.6, 2.2, 2.6), jaw)
    m.box("body", (-2.6, 2.8, -5), (5.2, 2.4, 1.5), skin_)
    m.box("body", (-0.5, 6, -1), (1, 1.5, 3), fin(dark))                       # back fin
    m.box("body", (3, 1, -1), (1.5, 0.5, 2.5), fin(dark), rotation=(0, -20, 25), pivot=(3, 1.2, -1))
    m.box("body", (-4.5, 1, -1), (1.5, 0.5, 2.5), fin(dark), rotation=(0, 20, -25), pivot=(-3, 1.2, -1))
    # the lure: a thin rod from its forehead, bending forward, with a glowing light at the end
    m.bone("lure", "body", (0, 6, -2.5))
    m.box("lure", (-0.25, 6, -2.75), (0.5, 4, 0.5), flat(dark), rotation=(35, 0, 0), pivot=(0, 6, -2.5))
    m.box("lure", (-0.25, 9.1, -6.6), (0.5, 0.5, 2.5), flat(dark))
    m.box("lure", (-0.9, 7.6, -7.6), (1.8, 1.8, 1.8), flat(glow))
    m.bone("tail", "body", (0, 3, 3.5))
    m.box("tail", (-1, 1.8, 3.5), (2, 2.4, 2), skin_)
    m.box("tail", (0, 1, 5.5), (0, 4, 2.5), fin(dark))
    m.anims = wiggle(500, 20, 3, {"lure": {"rotation": [wave(180, 6), wave(130, 5), 0]}})
    return m.done(0.85)


# ---------------------------------------------------------------- giant squid (deep; swims pointy end first)
def giant_squid(c):
    red, dark, eye = hexc(c["body"]), hexc(c["dark"]), hexc(c["eye"])
    Z = -6   # (moves the whole squid so its middle is where it stands)
    m = Model()
    m.bone("body", None, (0, 4, Z))
    m.box("body", (-4, 0, Z - 20), (8, 8, 18), speckled(red, dark))         # the long mantle
    m.box("body", (-2.5, 1.5, Z - 24), (5, 5, 4), speckled(red, dark))      # its pointy tip
    for side in (-1, 1):                                                     # the two fins at the tip
        x0 = 2.5 if side > 0 else -7.5
        m.box("body", (x0, 3.75, Z - 24), (5, 0.5, 7), fin(red), rotation=(0, side * 20, 0), pivot=(side * 2.5, 4, Z - 21))
    m.box("body", (-3.5, 0.5, Z - 2), (7, 7, 5), speckled(red, dark, 9))   # the head
    for side in (-1, 1):                                                     # dinner-plate eyes
        m.box("body", (side * 3.6 - 0.6, 2.5, Z - 1.5), (1.2, 3, 3), eye_box(eye))
    anims = {}
    # eight arms round the mouth, each in two waving parts
    for i in range(8):
        a = i * math.pi / 4
        ax, ay = math.cos(a) * 2.5, 4 + math.sin(a) * 2.5
        m.bone(f"arm{i}", "body", (ax, ay, Z + 3))
        m.box(f"arm{i}", (ax - 0.6, ay - 0.6, Z + 3), (1.2, 1.2, 9), speckled(red, dark, 5))
        m.bone(f"arm{i}b", f"arm{i}", (ax, ay, Z + 12))
        m.box(f"arm{i}b", (ax - 0.45, ay - 0.45, Z + 12), (0.9, 0.9, 8), speckled(red, dark, 5))
        anims[f"arm{i}"] = {"rotation": [wave(120, 7, i * 45), wave(100, 7, i * 45 + 90), 0]}
        anims[f"arm{i}b"] = {"rotation": [wave(150, 12, i * 45 + 30), wave(130, 12, i * 45 + 120), 0]}
    # and two extra-long feeding tentacles with clubs at the ends
    for k, side in enumerate((-1, 1)):
        prev, x = "body", side * 1.2
        for j in range(3):
            n = f"tentacle{k}{j}"
            z = Z + 3 + j * 11
            m.bone(n, prev, (x, 2.5, z))
            m.box(n, (x - 0.5, 2, z), (1, 1, 11), speckled(red, dark, 5))
            anims[n] = {"rotation": [wave(90, 6 + 4 * j, k * 70 + j * 40), wave(70, 8 + 4 * j, k * 110 + j * 50), 0]}
            prev = n
        m.box(prev, (x - 1, 1.5, Z + 36), (2, 2, 5), speckled(red, dark, 4))
    m.anims = {"swim": anims}
    return m.done()


# ---------------------------------------------------------------- whale shark (huge, gentle, spotted)
def whale_shark(c):
    body, belly, fin_c, spot = hexc(c["body"]), hexc(c["belly"]), hexc(c["fin"]), hexc(c["spots"])

    def spotted(split=0.6, mouth=False):
        def paint(face, x, y, w, h):
            if face == "bottom":
                return belly
            if face == "top":
                return spot if (x % 4 == 1 and y % 4 == 1) or (x % 4 == 3 and y % 4 == 3) else body
            if face == "front":
                if mouth and y == int(h * 0.7):
                    return shade(body, -55)
                return body if y < h * 0.7 else belly
            v = (y + 0.5) / h
            if v >= split:
                return belly
            d = front_of(face, x, w) if face in ("side_a", "side_b") else x
            if mouth and d == 2 and y == int(h * 0.3):
                return INK
            if (d % 4 == 1 and y % 4 == 1) or (d % 4 == 3 and y % 4 == 3):
                return spot
            if d % 8 == 6 and y < h * split - 1:
                return shade(body, 14)       # the pale stripes between the spots
            return body
        return paint

    m = Model()
    m.bone("body", None, (0, 8, 0))
    m.box("body", (-9, 0, -26), (18, 15, 30), spotted())                     # the front half
    m.box("body", (-7.5, 1.5, 4), (15, 12, 18), spotted())                   # the back half
    m.box("body", (-8.5, 1, -34), (17, 10, 8), spotted(0.55, mouth=True))    # the wide flat head
    m.box("body", (-0.75, 14, -8), (1.5, 11, 9), fin(fin_c), rotation=(-28, 0, 0), pivot=(0, 14, -8))
    m.box("body", (-0.5, 12.5, 14), (1, 4, 4), fin(fin_c))
    m.box("body", (9, 3, -20), (13, 1, 9), fin(fin_c), rotation=(0, -25, 20), pivot=(9, 3.5, -20))
    m.box("body", (-22, 3, -20), (13, 1, 9), fin(fin_c), rotation=(0, 25, -20), pivot=(-9, 3.5, -20))
    m.bone("tail", "body", (0, 7.5, 22))
    m.box("tail", (-3.5, 4.5, 22), (7, 7, 14), spotted(0.65))
    m.box("tail", (-0.75, 9, 32), (1.5, 18, 5), fin(fin_c), rotation=(-50, 0, 0), pivot=(0, 9, 34))
    m.box("tail", (-0.75, 0, 32), (1.5, 9, 5), fin(fin_c), rotation=(40, 0, 0), pivot=(0, 9, 34))
    m.anims = wiggle(110, 9, 1.5)
    return m.done()


# ---------------------------------------------------------------- bumblebee goby (tiny, yellow and black)
def bumblebee_goby(c):
    yellow, band, fin_c = hexc(c["body"]), hexc(c["band"]), hexc(c["fin"])

    def paint(face, x, y, w, h):
        d = front_of(face, x, w)
        if face == "top":
            return band if y in (2, 4) else yellow
        if d is None:
            return yellow
        if d == 1 and y == 0:
            return INK
        return band if d in (2, 4) else yellow

    m = Model()
    m.bone("body", None, (0, 1.2, 0))
    m.box("body", (-1, 0, -3), (2, 2.4, 6), paint)
    m.box("body", (-0.25, 2.4, -1.5), (0.5, 1, 1.5), fin(band))
    m.box("body", (-0.25, 2.4, 0.5), (0.5, 0.8, 1.5), fin(fin_c))
    m.bone("tail", "body", (0, 1.2, 3))
    m.box("tail", (0, 0.2, 3), (0, 2, 2), fin(fin_c))
    m.anims = wiggle(900, 25, 4)
    return m.done()


# ---------------------------------------------------------------- clownfish (small, orange, three white bands)
def clownfish(c):
    orange, band, edge = hexc(c["body"]), hexc(c["band"]), hexc(c["edge"])

    def paint(face, x, y, w, h):
        d = front_of(face, x, w)
        if face == "top":
            d = y                                    # (rows of the top run head to tail)
        if d is None:
            return orange
        if face in ("side_a", "side_b") and d == 0 and y == 1:
            return INK                               # the eye
        if d in (1, 4, 6):
            return band                              # three white bands (the fins have the black edges)
        return orange

    m = Model()
    m.bone("body", None, (0, 1.5, 0))
    m.box("body", (-1.1, 0, -3.5), (2.2, 3.2, 7), paint)
    m.box("body", (-0.25, 3.2, -1.5), (0.5, 1, 3), fin(orange, edge, 1))        # back fin, black edge
    m.box("body", (-0.25, -0.8, -0.5), (0.5, 0.8, 1.5), fin(orange))             # belly fin
    m.box("body", (1.1, 1.0, -2), (1, 0, 1.5), fin(orange, edge, 0), rotation=(0, -25, 20), pivot=(1.1, 1.0, -2))
    m.box("body", (-2.1, 1.0, -2), (1, 0, 1.5), fin(orange, edge, 0), rotation=(0, 25, -20), pivot=(-1.1, 1.0, -2))
    m.bone("tail", "body", (0, 1.6, 3.5))
    m.box("tail", (0, 0.2, 3.5), (0, 2.8, 2), fin(orange, edge, 1))
    m.anims = wiggle(850, 22, 4)
    return m.done()


# ---------------------------------------------------------------- cuttlefish (zebra stripes, a rippling fin)
def cuttlefish(c):
    body, dark, fin_c, eye = hexc(c["body"]), hexc(c["dark"]), hexc(c["fin"]), hexc(c["eye"])
    pale = shade(body, 35)

    def zebra(face, x, y, w, h):
        if face == "top":
            return dark if y % 3 == 1 else body
        if face == "bottom":
            return pale
        d = front_of(face, x, w)
        if d is None:
            return body
        if (y + 0.5) / h > 0.6:
            return pale
        return dark if d % 3 == 1 else body

    m = Model()
    m.bone("body", None, (0, 2, 0))
    m.box("body", (-3, 0.5, -4.5), (6, 3.5, 10), zebra)                          # the mantle
    m.box("body", (-2.3, 0.8, -7), (4.6, 2.8, 2.5), speckled(body, dark, 9))     # the head
    for side in (-1, 1):
        m.box("body", (side * 2.3 - 0.6, 2.2, -6.6), (1.2, 1.2, 1.4), eye_box(WHITE, eye))
    anims = {"body": {"position": [0, wave(120, 0.25), 0]}}
    # the fin all along each side, rippling like a skirt
    for side, name in ((1, "fin_r"), (-1, "fin_l")):
        m.bone(name, "body", (side * 3, 1.2, 0))
        m.box(name, (3 if side > 0 else -4.5, 1.2, -4.3), (1.5, 0, 9.6), fin(fin_c))
        anims[name] = {"rotation": [0, 0, wave(420, 18, 0 if side > 0 else 180)]}
    # eight short arms bunched in front, and two a little longer
    m.bone("arms", "body", (0, 1.8, -7))
    arm = flat(shade(body, -20))
    for i in range(8):
        ax, ay = -1.5 + (i % 4) * 1.0, 1.0 + (i // 4) * 1.0
        m.box("arms", (ax - 0.35, ay, -10), (0.7, 0.7, 3), arm)
    for side in (-1, 1):
        m.box("arms", (side * 0.6 - 0.25, 1.3, -11.5), (0.5, 0.5, 4.5), arm)
    anims["arms"] = {"rotation": [wave(150, 6), wave(110, 5, 60), 0]}
    m.anims = {"swim": anims}
    return m.done(0.9)


# ---------------------------------------------------------------- the creatures, by catch key
def anchovy(c):
    return fish(c, L=6, W=2, H=2.5, nose=2, speed=900, sway=28)


def yellowfin_tuna(c):
    return fish(c, L=18, W=5, H=7, nose=4, tail="lunate", finlets=True, speed=540, sway=22)


def bluefin_tuna(c):
    return fish(c, L=24, W=7, H=10, nose=5, tail="lunate", finlets=True, speed=420, sway=20)


def reef_shark(c):
    return shark(c, L=24, W=7, H=7, speed=300, sway=16)


def mako_shark(c):
    return shark(c, L=28, W=7, H=7, speed=360, sway=14)


def great_white(c):
    return shark(c, L=38, W=12, H=12, speed=220, sway=12)


def whitetip_reef_shark(c):
    return shark(c, L=22, W=6, H=6, speed=320, sway=16)


MODELS = {"anchovy": anchovy, "yellowfin_tuna": yellowfin_tuna, "bluefin_tuna": bluefin_tuna,
          "butterflyfish": butterflyfish, "reef_shark": reef_shark, "mako_shark": mako_shark,
          "great_white": great_white, "sardine_school": school, "octopus": octopus, "lobster": lobster,
          "anglerfish": anglerfish, "giant_squid": giant_squid, "whale_shark": whale_shark,
          "bumblebee_goby": bumblebee_goby, "whitetip_reef_shark": whitetip_reef_shark, "cuttlefish": cuttlefish,
          "clownfish": clownfish}


def length_blocks(model):
    """How long a model is, front to back, in blocks (for checks)."""
    zs = [v for b in model["bones"] for cu in b["cubes"] for v in (cu["origin"][2], cu["origin"][2] + cu["size"][2])]
    return (max(zs) - min(zs)) / 16 if zs else 0.0

