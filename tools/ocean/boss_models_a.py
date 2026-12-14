"""Boss models, part A: "Big Pinch" (a giant crab) and "Old Gnasher" (a giant old shark), with their animations.

Same rules as dive_models.py (read its docstring first): sizes in model pixels (16 = one block), the boss faces -z,
y = 0 is its bottom (feet / belly), it is centred on x = 0 and z = 0, its RIGHT side is at -x, and a bone with a
rest `rotation` is never animated (a child bone is). Both are modelled natively big: the painters draw details
(scars, barnacles, teeth, shading) at that size, so nothing here is a small model blown up.

    MODELS["boss_crab"]()  -> {"bones": [...], "anims": {name: ready animation body}}
    GLOW["boss_crab"]      -> False (no glowing pixels: use the plain entity material)

Every box keeps 2 * (width + depth) <= 128, so blocks.texture(cubes) with its default width (128) lays them all out.
Every animation of one model plays alone (the controller blends between them), so each one is a whole pose.
One-shots ("hold_on_last_frame") start at the end pose of the windup before them, so the switch is smooth.
Rotations follow the geometry's own signs: +x tips a box's top toward the head (-z) - a box lying along -z drops
its front end, one lying along +z lifts its back end; +y swings a box lying along +x toward -z; +z tips a box on the
+x side down (on the -x side: up).

`python tools/preview_ocean_boss_a.py <folder>` draws both, in their poses.
"""
import math

from .common import mix, shade
from .dive_models import Model
from .dive_models_floor import hashed, wbox

INK = (24, 22, 34, 255)
WHITE = (246, 246, 240, 255)


# ================================================================ small helpers
def sw(speed, amp, phase=0, base=0, t="q.life_time"):
    """A Molang sine wave (Molang's math.sin takes degrees)."""
    return f"{base} + math.sin({t} * {speed} + {phase}) * {amp}"


def keys(frames):
    """{time: value} -> Bedrock keyframes {"0.0": value, ...}."""
    return {str(float(t)): v for t, v in sorted(frames.items())}


def seg_dist(px, pz, a, b):
    """Distance from point (px, pz) to the segment a-b."""
    (ax, az), (bx, bz) = a, b
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz or 1.0
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


def turn_y(v, deg):
    """A vector turned about y the way a cube/bone rotation (0, deg, 0) turns it."""
    a = math.radians(deg)
    x, y, z = v
    return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))


# ================================================================ BIG PINCH (giant crab)
C_SHELL = (194, 58, 34, 255)
C_SHELL_D = (134, 32, 22, 255)
C_SHELL_DD = (96, 22, 18, 255)
C_SHELL_L = (232, 106, 60, 255)
C_CREAM = (244, 228, 190, 255)
C_CREAM_D = (210, 184, 144, 255)
C_SPIKE = (252, 240, 212, 255)
C_BARN = (212, 206, 190, 255)
C_BARN_D = (104, 98, 90, 255)
C_TIP = (48, 26, 26, 255)
C_SCAR = (246, 196, 168, 255)
C_BROW = (62, 24, 20, 255)

SHELL_ZC = 6          # the middle of the shell (z): a little behind the entity's middle, the claws reach forward
HB = 10               # the shell's underside (y)
SHELL_TOP = 22        # the rim's top; the dome goes on up to 30
SLAM_HIT = 6          # how far the arms swing down in the slam (the claws just hit the floor)
TIRED_CLAW = -12      # the claws lying limp on the floor when it is tired

# scratches across the shell top (x, z segments) - old fight marks
CRAB_SCARS = [((-17, -1), (-7, 13)), ((-14, -3), (-4, 11)), ((7, -7), (17, 3))]


def crab_shell(face, X, Y, Z, i, j):
    if face == "bottom":
        # the cream underside, with the lines between its plates
        return C_CREAM_D if (abs(X) % 6 < 0.8 or abs(Z - SHELL_ZC) % 7 < 0.8) else C_CREAM
    if face == "top":
        for a, b in CRAB_SCARS:
            d = seg_dist(X, Z, a, b)
            if d < 0.7:
                return C_SCAR
            if d < 1.4:
                return C_SHELL_DD
        r = math.hypot(X / 26.0, (Z - SHELL_ZC) / 19.0)
        c = mix(C_SHELL_L, C_SHELL, min(1.0, r * 1.25))
        # the carapace grooves: an H in the middle
        if (abs(abs(X) - 8) < 0.6 and -2 < Z < 15) or (abs(Z - 8) < 0.6 and abs(X) < 8):
            c = shade(c, -34)
        h = hashed(i, j, int(X * 3), int(Z * 3), int(Y))
        if h < 5:
            return C_SHELL_D
        if h < 8:
            return C_SHELL_L                       # little knobs
        if r > 0.92:
            return shade(c, -26)                   # darker toward the rim
        return c
    # the sides: dark low down, the cream lip of the underside at the very bottom
    v = (Y - HB) / (SHELL_TOP - HB)
    if Y < HB + 0.9:
        return C_CREAM_D
    if Y > 22.5:                                   # (the dome layers)
        c = mix(C_SHELL, C_SHELL_L, 0.35)
    else:
        c = mix(C_SHELL_D, C_SHELL, min(1.0, v * 1.6))
    if hashed(i, j, int(X), int(Z), len(face)) < 6:
        c = C_SHELL_L
    if face == "front" and abs(X) < 9 and Y < HB + 6:
        c = shade(c, -30)                          # shadow round the mouth
    return c


def crab_spike(face, x, y, w, h):
    if face == "top" or y == 0:
        return C_SPIKE
    if face == "bottom" or y >= h - 1:
        return C_SHELL_L
    return C_SPIKE if y < h * 0.6 else mix(C_SPIKE, C_SHELL_L, 0.5)


def crab_barnacle(face, x, y, w, h):
    if face in ("top", "bottom"):
        r = math.hypot(x - (w - 1) / 2, y - (h - 1) / 2)
        if r < 0.9:
            return C_BARN_D                        # the hole in the middle
        if r < 1.6:
            return shade(C_BARN, 22)
        return shade(C_BARN, -18) if (x + y) % 3 == 0 else C_BARN
    if y >= h - 1:
        return shade(C_BARN, -40)
    return shade(C_BARN, -22) if x % 2 else C_BARN    # ridges up the sides


def crab_eye(face, x, y, w, h):
    if face == "front":
        cx = (w - 1) / 2
        if abs(x - cx) <= 1.5 and 2 <= y <= 5:
            if x == int(cx - 0.5) and y == 2:
                return WHITE                       # a glint
            return INK                             # a big black pupil, up under the brow
        if x in (0, w - 1) or y == h - 1:
            return (222, 220, 210, 255)
        return WHITE
    if face == "bottom":
        return C_SHELL_D
    if face in ("side_a", "side_b") and y >= h - 1:
        return (214, 214, 206, 255)
    return (238, 236, 226, 255)


def crab_brow(face, x, y, w, h):
    return shade(C_BROW, 26) if face == "top" or (face == "front" and y == 0) else C_BROW


def crab_stalk(face, x, y, w, h):
    return C_SHELL_D if y % 4 == 3 else C_SHELL


def crab_mouth(face, x, y, w, h):
    return (70, 18, 22, 255) if face == "front" else C_SHELL_D


def crab_flap(face, x, y, w, h):
    if face == "front":
        if y >= h - 2:
            return C_CREAM if (x % 2 == 0 and y == h - 1) else C_CREAM_D     # hairy, toothy bottom edge
        if y == 0:
            return shade(C_SHELL, -20)
        return C_SHELL_L if y % 3 == 1 else mix(C_SHELL, C_CREAM, 0.35)
    return C_SHELL


def claw_shell(big):
    """The palm: shell colour, lighter on top with knobs, cream underneath, getting darker toward the front."""
    def paint(face, x, y, w, h):
        if face == "bottom":
            return C_CREAM_D if (x + y) % 5 == 0 else C_CREAM
        if face == "top":
            if hashed(x, y, w, 7) < (12 if big else 8):
                return C_SPIKE if hashed(x, y, 3) < 40 else C_SHELL_L     # knobs and little pale prickles
            v = y / max(1, h - 1)                    # 0 = front end
            return mix(C_SHELL_L, C_SHELL, abs(v - 0.55) * 1.6)
        if face == "front":
            return C_SHELL_D
        if face in ("side_a", "side_b"):
            if y >= h - 2:
                return C_CREAM                       # cream underside showing
            if y >= h - 4:
                return C_CREAM_D
            if hashed(x, y, w, 9) < 7:
                return C_SHELL_L
            return mix(C_SHELL, C_SHELL_D, y / h * 0.8)
        return C_SHELL_D
    return paint


def claw_finger(upper):
    """A pincer finger: shell colour going dark at the tip, a row of cream teeth along its biting edge."""
    def paint(face, x, y, w, h):
        if face in ("side_a", "side_b"):
            d = x if face == "side_b" else w - 1 - x      # pixels from the tip (front)
            bite = (y >= h - 2) if upper else (y <= 1)
            if bite and d % 3 != 2 and d > 1:
                return C_CREAM                            # teeth
            if d < 4:
                return C_TIP
            if d < 6:
                return mix(C_TIP, C_SHELL_D, 0.5)
            return C_SHELL if (y < h / 2) == upper else C_SHELL_D
        if face == "front":
            return C_TIP
        d = h - 1 - y                                     # (top/bottom rows run from the back end to the front)
        bite_face = "bottom" if upper else "top"
        if face == bite_face:
            return C_CREAM if (d % 3 != 2 and d > 2) else C_TIP if d <= 2 else C_CREAM_D
        if d < 4:
            return C_TIP
        if d < 6:
            return mix(C_TIP, C_SHELL_D, 0.5)
        return C_SHELL_L if (x + y) % 4 == 0 else C_SHELL
    return paint


def crab_arm(face, x, y, w, h):
    if face == "bottom":
        return C_CREAM_D
    if face == "top":
        return C_SHELL_L if (x * 3 + y) % 5 == 0 else C_SHELL
    return C_SHELL_D if y >= h - 2 else C_SHELL


def leg_upper(face, x, y, w, h):
    if face == "bottom":
        return C_CREAM_D
    if face == "top":
        if y % 5 == 2 and x == w // 2:
            return C_SPIKE                                # little pale spines along the top
        return C_SHELL_L if x == 0 else C_SHELL
    # along +-x: x runs the length on front/back faces; ends darker (the joints)
    if face in ("front", "back") and (x < 2 or x >= w - 2):
        return C_SHELL_DD
    return C_SHELL_D if y >= h - 1 else C_SHELL


def leg_lower(face, x, y, w, h):
    if face in ("top", "bottom"):
        return C_SHELL_D
    if y >= h - 6:
        return C_TIP if y >= h - 4 else mix(C_TIP, C_SHELL_D, 0.5)    # the dark pointed tip
    if y < 2:
        return C_SHELL_DD                                              # the knee joint
    if y in (2, 3):
        return C_CREAM_D                                               # a pale band below the knee
    return C_SHELL_L if (x == 0 and y % 4 == 0) else C_SHELL


def leg_knee(face, x, y, w, h):
    if face == "top":
        return C_SHELL_L if (x + y) % 3 == 0 else C_SHELL
    return C_SHELL_D if y >= h - 2 else C_SHELL


def crab_leg(m, parent, name, s, hip, yaw, up_len=17.0, up_ang=35.0, low_ang=28.0, t_up=4.5, t_low=4.0):
    """A jointed leg on the +x (s=1) or -x (s=-1) side: thigh out and up to a knobbly knee, shin down to the floor.
    `name` only holds the fan turn; returns the moving bone (name + "_m")."""
    hx, hy, hz = hip
    m.bone(name, parent, hip, rotation=(0, yaw, 0) if yaw else None)
    mv = m.bone(name + "_m", name, hip)
    x0 = hx if s > 0 else hx - up_len
    m.box(mv, (x0, hy - t_up / 2, hz - t_up / 2), (up_len, t_up, t_up), leg_upper,
          rotation=(0, 0, -s * up_ang), pivot=(hx, hy, hz))
    a = math.radians(up_ang)
    kx, ky = hx + s * up_len * math.cos(a), hy + up_len * math.sin(a)
    b = math.radians(low_ang)
    L = (ky - 0.9) / math.cos(b)                  # (so the foot's lowest corner just touches the floor)
    m.box(mv, (kx - t_low / 2, ky - L, hz - t_low / 2), (t_low, L, t_low), leg_lower,
          rotation=(0, 0, -s * low_ang), pivot=(kx, ky, hz))
    m.box(mv, (kx - 3, ky - 3, hz - 3), (6, 6, 6), leg_knee)
    return mv


def boss_crab():
    m = Model()
    m.bone("root", None, (0, 0, 0))
    # the body turns about the back edge of the shell on the floor (so it rears up over its back legs)
    m.bone("body", "root", (0, 0, SHELL_ZC + 20))
    zc = SHELL_ZC
    # ---- the shell: three crossed layers make a rounded outline, wide at the front; a dome on top
    wbox(m, "body", (-25.5, HB, zc - 9), (51, 12, 13), crab_shell)
    wbox(m, "body", (-21, HB, zc - 11), (42, 12, 22), crab_shell)
    wbox(m, "body", (-14, HB, zc - 18), (28, 12, 36), crab_shell)
    wbox(m, "body", (-17, SHELL_TOP, zc - 11), (34, 5, 24), crab_shell)
    wbox(m, "body", (-10, SHELL_TOP + 5, zc - 6), (20, 3, 14), crab_shell)
    wbox(m, "body", (-18, HB - 3, zc - 14), (36, 3, 28), crab_shell)        # the cream belly plate underneath
    # pale spikes along the front rim and sticking out at the widest corners
    for x in (-19, -11, 11, 19):
        m.box("body", (x - 1.5, SHELL_TOP, zc - 11.5 if abs(x) > 15 else zc - 18.5 + 2), (3, 4, 3), crab_spike)
    for s in (-1, 1):
        m.box("body", (s * 25.5 - (0 if s > 0 else 4), HB + 6, zc - 8), (4, 3, 3), crab_spike)
        m.box("body", (s * 21 - (0 if s > 0 else 3), HB + 6, zc + 5), (3, 3, 3), crab_spike)
    # barnacles crusted on the shell
    for (x, z, sz, hgt) in ((-12, zc + 7, 5, 3), (-7, zc + 10, 3, 2), (13, zc + 9, 4, 3), (5, zc - 2, 3, 2),
                            (-4, zc + 2, 4, 4)):
        top = SHELL_TOP + (8 if abs(x) <= 10 and abs(z - zc) <= 7 else 5 if abs(x) <= 17 and abs(z - zc) <= 11 else 0)
        m.box("body", (x - sz / 2, top, z - sz / 2), (sz, hgt, sz), crab_barnacle)
    # ---- the mouth under the eyes: a dark slot with two chattering plates in front
    fz = zc - 18                                   # the shell's front face (z)
    m.box("body", (-7, HB + 1, fz - 1), (14, 8, 1), crab_mouth)
    m.bone("mouth_r", "body", (-7, HB + 1, fz - 1))
    m.box("mouth_r", (-7, HB + 1, fz - 3), (7, 8, 2), crab_flap)
    m.bone("mouth_l", "body", (7, HB + 1, fz - 1))
    m.box("mouth_l", (0, HB + 1, fz - 3), (7, 8, 2), crab_flap)
    # ---- the eyes on stalks, with big angry eyebrows
    for s, n in ((-1, "eye_r"), (1, "eye_l")):
        ex, ez = s * 6.5, fz + 4
        m.bone(n, "body", (ex, SHELL_TOP, ez))
        m.box(n, (ex - 1.5, SHELL_TOP, ez - 1.5), (3, 9, 3), crab_stalk)
        m.box(n, (ex - 4, SHELL_TOP + 8.5, ez - 4), (8, 8, 7), crab_eye)
        # the brow: its inner end (toward the middle) lower down - a cross look
        m.box(n, (ex - 5, SHELL_TOP + 15.5, ez - 5), (10, 2.5, 3), crab_brow,
              rotation=(0, 0, -s * 24), pivot=(ex, SHELL_TOP + 16.5, ez - 3.5))
    # ---- the claws: the right one (-x) is the big crusher
    for s, n, k in ((-1, "claw_r", 1.0), (1, "claw_l", 0.72)):
        sh = (s * 14, 14, fz + 6)                                   # the shoulder, under the front rim
        m.bone(n, "body", sh)
        La, out = 9 * k + 2, 55                                     # the upper arm: out and a little forward
        m.box(n, (sh[0] - 3.5 * k, sh[1] - 3.5 * k, sh[2] - La), (7 * k, 7 * k, La), crab_arm,
              rotation=(0, -s * out, 0), pivot=sh)
        d = turn_y((0, 0, -La), -s * out)
        el = (sh[0] + d[0], sh[1], sh[2] + d[2])                    # the elbow
        fore = m.bone(n + "_fore", n, el)
        Lf, inw = 8 * k + 1, 40                                     # the forearm: forward and back in
        m.box(fore, (el[0] - 3 * k, el[1] - 3 * k, el[2] - Lf), (6 * k, 6 * k, Lf), crab_arm,
              rotation=(0, s * inw, 0), pivot=el)
        d = turn_y((0, 0, -Lf), s * inw)
        wr = (el[0] + d[0], el[1] - 1, el[2] + d[2])                # the wrist
        hold = m.bone(n + "_hand", fore, wr, rotation=(0, s * 30, 0))   # (holds the hand turned in; never animated)
        pw, ph, pl = 13 * k, 13 * k, 15 * k                         # the palm: big and round
        wx, wy, wz = wr
        m.box(hold, (wx - pw / 2, wy - ph / 2, wz - pl + 3), (pw, ph, pl), claw_shell(k > 0.9))
        pf = wz - pl + 3                                            # the palm's front
        fw, fh, fl = 7 * k, 5.5 * k, 11 * k
        m.box(hold, (wx - fw / 2, wy - ph / 2, pf - fl), (fw, fh, fl), claw_finger(False))   # the fixed lower finger
        if k > 0.9:                                                 # prickles on the big one's palm
            for dx, dz in ((-3, 4), (2, 8)):
                m.box(hold, (wx + dx - 1, wy + ph / 2, pf + dz), (2, 3, 2), crab_spike)
        f = "pinch_r" if s < 0 else "pinch_l"
        gap = wy - ph / 2 + fh + 0.5
        m.bone(f, hold, (wx, gap + fh, pf + 1))                     # hinged at its top back corner
        m.box(f, (wx - fw / 2, gap, pf - fl - 1), (fw, fh, fl + 1), claw_finger(True))
    # ---- legs: four a side, fanned out
    legs = []
    for s in (-1, 1):
        for i in range(4):
            z = zc - 8 + i * 6.5
            yaw = s * (26, 9, -9, -28)[i]
            legs.append((s, i, crab_leg(m, "body", f"leg{'r' if s < 0 else 'l'}{i}", s, (s * 18, 13, z), yaw)))
    m.anims = crab_anims(legs)
    return m.done()


def crab_anims(legs):
    claws = (("claw_r", "pinch_r", -1), ("claw_l", "pinch_l", 1))
    A = {}

    def leg_set(fn):
        return {mv: fn(s, i) for s, i, mv in legs}

    # ---- idle: breathing, claws swaying, a snap now and then, eyes looking about
    idle = {"body": {"position": [0, sw(90, 0.5), 0]},
            "mouth_r": {"rotation": [0, sw(160, 6, 0, 6), 0]}, "mouth_l": {"rotation": [0, sw(160, 6, 180, -6), 0]},
            "eye_r": {"rotation": [sw(50, 4), sw(37, 10), 0]}, "eye_l": {"rotation": [sw(50, 4, 70), sw(41, 10, 120), 0]}}
    for claw, pinch, s in claws:
        ph = 0 if s < 0 else 140
        idle[claw] = {"rotation": [sw(70, 4, ph, -3), f"{s} * ({sw(55, 6, ph)})", 0]}
        # mostly shut; when the slow wave peaks the finger flicks open and SNAPS shut
        idle[pinch] = {"rotation": [f"-math.max(0, math.sin(q.life_time * {95 if s < 0 else 77} + {ph}) - 0.82) * 190", 0, 0]}
    idle.update(leg_set(lambda s, i: {"rotation": [0, f"{s} * ({sw(40, 2, i * 60)})", 0]}))
    A["idle"] = {"loop": True, "bones": idle}

    # ---- walk: legs scuttle (alternate sets of four), body bobs and rolls
    sp = 420
    walk = {"body": {"position": [0, sw(sp * 2, 0.9, 0, 0.6), 0], "rotation": [0, 0, sw(sp, 2.5)]},
            "eye_r": {"rotation": [sw(sp * 2, 5, 40), 0, sw(sp, 6)]}, "eye_l": {"rotation": [sw(sp * 2, 5, 40), 0, sw(sp, 6, 30)]},
            "mouth_r": {"rotation": [0, sw(300, 5, 0, 5), 0]}, "mouth_l": {"rotation": [0, sw(300, 5, 180, -5), 0]}}
    for claw, pinch, s in claws:
        walk[claw] = {"rotation": [sw(sp, 5, 0 if s < 0 else 180, -4), f"{s} * ({sw(sp, 4, 90)})", 0]}
        walk[pinch] = {"rotation": [sw(sp, 6, 0 if s < 0 else 180, -6), 0, 0]}

    def walk_leg(s, i):
        ph = (0 if (i % 2 == 0) == (s < 0) else 180)
        return {"rotation": [0, f"{s} * ({sw(sp, 14, ph)})",
                             f"{-s} * math.max(0, math.sin(q.life_time * {sp} + {ph + 90})) * 12"]}
    walk.update(leg_set(walk_leg))
    A["walk"] = {"loop": True, "bones": walk}

    # ---- pinch_windup (0.8 s): both claws open WIDE and pull back
    def pull(s):
        return [-18, -s * 34, 0]
    wind = {"body": {"position": keys({0: [0, 0, 0], 0.5: [0, 1, 3], 0.8: [0, 1, 3.5]}),
                     "rotation": keys({0: [0, 0, 0], 0.5: [-6, 0, 0], 0.8: [-7, 0, 0]})},
            "mouth_r": {"rotation": [0, sw(900, 8, 0, 10), 0]}, "mouth_l": {"rotation": [0, sw(900, 8, 0, -10), 0]}}
    for claw, pinch, s in claws:
        wind[claw] = {"rotation": keys({0: [0, 0, 0], 0.5: pull(s), 0.8: [-20, -s * 38, 0]})}
        wind[claw + "_fore"] = {"rotation": keys({0: [0, 0, 0], 0.5: [0, -s * 22, 0], 0.8: [0, -s * 24, 0]})}
        wind[pinch] = {"rotation": keys({0: [0, 0, 0], 0.35: [-48, 0, 0], 0.8: [-50, 0, 0]})}
    A["pinch_windup"] = {"loop": "hold_on_last_frame", "animation_length": 0.8, "bones": wind}

    # ---- pinch (0.4 s): claws shoot forward and snap shut
    pin = {"body": {"position": keys({0: [0, 1, 3.5], 0.12: [0, 0, -7], 0.4: [0, 0, -5]}),
                    "rotation": keys({0: [-7, 0, 0], 0.12: [3, 0, 0], 0.4: [0, 0, 0]})},
           "mouth_r": {"rotation": [0, 14, 0]}, "mouth_l": {"rotation": [0, -14, 0]}}
    for claw, pinch, s in claws:
        pin[claw] = {"rotation": keys({0: [-20, -s * 38, 0], 0.12: [4, s * 14, 0], 0.4: [2, s * 12, 0]})}
        pin[claw + "_fore"] = {"rotation": keys({0: [0, -s * 24, 0], 0.12: [0, s * 6, 0], 0.4: [0, s * 4, 0]})}
        pin[pinch] = {"rotation": keys({0: [-50, 0, 0], 0.12: [-46, 0, 0], 0.2: [2, 0, 0], 0.4: [0, 0, 0]})}
    A["pinch"] = {"loop": "hold_on_last_frame", "animation_length": 0.4, "bones": pin}

    # ---- slam_windup (1.5 s): rears up on its back legs, both claws high, trembling
    tr = lambda amp, speed=2600, ph=0: f"math.sin(q.anim_time * {speed} + {ph}) * {amp}"
    up = {"body": {"rotation": keys({0: [0, 0, 0], 0.55: [-30, 0, 0], 1.5: [f"-31 + {tr(2.2)}", 0, tr(1.5, 2100, 90)]}),
                   "position": keys({0: [0, 0, 0], 0.55: [0, 3, 0], 1.5: [0, 3, 0]})},
          "mouth_r": {"rotation": [0, sw(1100, 10, 0, 12), 0]}, "mouth_l": {"rotation": [0, sw(1100, 10, 0, -12), 0]},
          "eye_r": {"rotation": keys({0: [0, 0, 0], 0.55: [-12, 8, -10], 1.5: [f"-12 + {tr(5, 2300)}", 8, -10]})},
          "eye_l": {"rotation": keys({0: [0, 0, 0], 0.55: [-12, -8, 10], 1.5: [f"-12 + {tr(5, 2300, 60)}", -8, 10]})}}
    for claw, pinch, s in claws:
        up[claw] = {"rotation": keys({0: [0, 0, 0], 0.55: [-62, -s * 18, 0], 1.5: [f"-64 + {tr(4, 2500, 30 * s)}", -s * 18, 0]})}
        up[claw + "_fore"] = {"rotation": keys({0: [0, 0, 0], 0.55: [-20, -s * 10, 0], 1.5: [-22, -s * 10, 0]})}
        up[pinch] = {"rotation": keys({0: [0, 0, 0], 0.55: [-40, 0, 0], 1.5: [f"-38 + {tr(8, 1800)}", 0, 0]})}
    # the front legs dangle off the ground, the back ones brace
    up.update(leg_set(lambda s, i: {"rotation": keys({0: [0, 0, 0], 0.55: [0, s * (8 if i < 2 else -6), -s * (14 if i < 2 else 0)],
                                                      1.5: [0, s * (8 if i < 2 else -6), -s * (14 if i < 2 else 0)]})}))
    A["slam_windup"] = {"loop": "hold_on_last_frame", "animation_length": 1.5, "bones": up}

    # ---- slam (0.5 s): crashes down, both claws smash the ground in front
    sl = {"body": {"rotation": keys({0: [-31, 0, 0], 0.14: [6, 0, 0], 0.24: [1, 0, 0], 0.5: [3, 0, 0]}),
                   "position": keys({0: [0, 3, 0], 0.14: [0, -1, -2], 0.24: [0, 0.5, -2], 0.5: [0, 0, -2]})},
          "mouth_r": {"rotation": [0, 18, 0]}, "mouth_l": {"rotation": [0, -18, 0]},
          "eye_r": {"rotation": keys({0: [-12, 8, -10], 0.14: [24, 0, -6], 0.3: [-4, 0, 4], 0.5: [6, 0, 0]})},
          "eye_l": {"rotation": keys({0: [-12, -8, 10], 0.14: [24, 0, 6], 0.3: [-4, 0, -4], 0.5: [6, 0, 0]})}}
    for claw, pinch, s in claws:
        sl[claw] = {"rotation": keys({0: [-64, -s * 18, 0], 0.14: [SLAM_HIT, -s * 6, 0], 0.24: [SLAM_HIT - 9, -s * 6, 0],
                                      0.5: [SLAM_HIT - 3, -s * 6, 0]})}
        sl[claw + "_fore"] = {"rotation": keys({0: [-22, -s * 10, 0], 0.14: [6, 0, 0], 0.5: [4, 0, 0]})}
        sl[pinch] = {"rotation": keys({0: [-38, 0, 0], 0.1: [0, 0, 0], 0.5: [0, 0, 0]})}
    sl.update(leg_set(lambda s, i: {"rotation": keys({0: [0, s * (8 if i < 2 else -6), -s * (14 if i < 2 else 0)],
                                                      0.14: [0, 0, -s * (10 - 2.5 * i)], 0.5: [0, 0, -s * (6 - 1.5 * i)]})}))
    A["slam"] = {"loop": "hold_on_last_frame", "animation_length": 0.5, "bones": sl}

    # ---- tired: slumped flat, claws limp on the floor, eye stalks drooping and wobbling
    ti = {"body": {"position": [0, sw(60, 0.4, 0, -6.5), 0], "rotation": [sw(60, 0.6, 90, 3), 0, 0]},
          "eye_r": {"rotation": [sw(150, 8, 0, 52), 0, sw(110, 10, 0, -14)]},
          "eye_l": {"rotation": [sw(150, 8, 100, 48), 0, sw(120, 10, 60, 14)]},
          "mouth_r": {"rotation": [0, sw(70, 6, 0, 8), 0]}, "mouth_l": {"rotation": [0, sw(70, 6, 0, -8), 0]}}
    for claw, pinch, s in claws:
        ti[claw] = {"rotation": [sw(45, 2, 0, TIRED_CLAW), -s * 22, 0]}
        ti[claw + "_fore"] = {"rotation": [0, -s * 8, 0]}
        ti[pinch] = {"rotation": [sw(80, 4, 0, -12), 0, 0]}
    ti.update(leg_set(lambda s, i: {"rotation": [0, s * (8, 3, -3, -8)[i], f"{-s} * ({sw(70, 2, i * 50, 17)})"]}))
    A["tired"] = {"loop": True, "bones": ti}

    # ---- spit: leans back, mouth plates chatter fast (it spits bubbles)
    spt = {"body": {"rotation": [sw(300, 1.2, 0, -11), 0, 0], "position": [0, 1.5, 1.5]},
           "mouth_r": {"rotation": [0, sw(1500, 22, 0, 24), 0]}, "mouth_l": {"rotation": [0, sw(1500, 22, 0, -24), 0]},
           "eye_r": {"rotation": [sw(300, 4, 0, -8), 0, -6]}, "eye_l": {"rotation": [sw(300, 4, 40, -8), 0, 6]}}
    for claw, pinch, s in claws:
        spt[claw] = {"rotation": [sw(200, 4, 0, -14), -s * 30, 0]}
        spt[pinch] = {"rotation": [sw(400, 12, 0 if s < 0 else 90, -14), 0, 0]}
    spt.update(leg_set(lambda s, i: {"rotation": [0, f"{s} * ({sw(300, 2, i * 70)})", 0]}))
    A["spit"] = {"loop": True, "bones": spt}

    # ---- spin: sits down low, legs and claws tucked in, the whole crab spins like a top (2 turns a second)
    spn = {"root": {"rotation": [0, "q.life_time * 720", 0]},
           "body": {"position": [0, sw(1440, 0.5, 0, -6.5), 0]},
           "eye_r": {"rotation": [-10, 0, -28]}, "eye_l": {"rotation": [-10, 0, 28]},
           "mouth_r": {"rotation": [0, 0, 0]}, "mouth_l": {"rotation": [0, 0, 0]}}
    for claw, pinch, s in claws:
        spn[claw] = {"rotation": [-6, s * 30, 0]}
        spn[claw + "_fore"] = {"rotation": [0, s * 36, 0]}
        spn[pinch] = {"rotation": [0, 0, 0]}
    spn.update(leg_set(lambda s, i: {"rotation": [0, s * (-14, -6, 6, 14)[i], -s * 30]}))
    A["spin"] = {"loop": True, "bones": spn}
    return A


# ================================================================ OLD GNASHER (giant old shark)
S_BACK = (72, 84, 98, 255)
S_BACK_D = (50, 59, 71, 255)
S_BACK_L = (98, 112, 126, 255)
S_BELLY = (226, 228, 220, 255)
S_BELLY_D = (188, 192, 186, 255)
S_SCAR = (206, 186, 184, 255)
S_SCAR_D = (40, 46, 56, 255)
S_MOUTH = (96, 26, 36, 255)
S_GUM = (170, 70, 82, 255)
S_TONGUE = (196, 98, 104, 255)
S_TOOTH = (250, 248, 236, 255)
S_TOOTH_D = (206, 200, 182, 255)
S_METAL = (150, 156, 164, 255)
S_RUST = (150, 86, 44, 255)
S_WOOD = (122, 86, 52, 255)
S_ROPE = (204, 184, 126, 255)

# scars: (z, y) segments on the snout and head sides, (x, z) segments on the top of the head
SHARK_SIDE_SCARS = [((-70, 17), (-60, 12)), ((-67, 19), (-57, 14)), ((-48, 23), (-40, 15)), ((-20, 21), (-4, 17))]
SHARK_TOP_SCARS = [((-9, -71), (5, -62)), ((-6, -66), (8, -58)), ((-12, -52), (2, -44)), ((4, 2), (12, 16))]


def belly_line(Z):
    """Where the dark back meets the pale belly on the sides (wavy, rising toward the tail)."""
    return 9.5 + 2.2 * math.sin(Z / 6.5) + max(0.0, Z) * 0.04


def shark_skin(face, X, Y, Z, i, j):
    h = hashed(i, j, int(X * 2), int(Y * 2), int(Z * 2))
    if face == "bottom":
        return S_BELLY_D if h < 10 else S_BELLY
    if face == "top":
        for a, b in SHARK_TOP_SCARS:
            d = seg_dist(X, Z, a, b)
            if d < 0.7:
                return S_SCAR
            if d < 1.3:
                return S_SCAR_D
        if hashed(int(X / 3), int(Z / 3), 5) < 18:
            return S_BACK_D if h < 50 else S_BACK                 # darker blotches
        return S_BACK_L if h < 6 else S_BACK
    # the sides (and front / back faces)
    for a, b in SHARK_SIDE_SCARS:
        d = seg_dist(Z, Y, a, b)
        if d < 0.7:
            return S_SCAR
        if d < 1.3:
            return S_SCAR_D
    line = belly_line(Z)
    if face in ("side_a", "side_b"):
        # five gill slits behind the head
        for gz in (-33, -29.5, -26, -22.5, -19):
            if abs(Z - (gz + (Y - 13) * 0.25)) < 0.6 and 8 < Y < 20:
                return S_BACK_D if Y > line else (150, 154, 150, 255)
        # the eye: black with a white glint, under the brow
        if abs(Z + 51.5) < 2.6 and abs(Y - 17.8) < 2.1:
            if abs(Z + 52) < 1.2 and Y > 17:
                return WHITE if (Z < -52.3 and Y > 19) else INK      # the pupil up under the brow, a glint
            return (236, 232, 214, 255)
    if face == "front" and Z < -37 and Z > -40 and abs(X) < 11 and Y < 13:
        return S_MOUTH                                            # (the throat, seen when the jaws open)
    if Y < line - 0.8:
        return S_BELLY_D if h < 6 else S_BELLY
    if Y < line + 0.6:
        return mix(S_BACK, S_BELLY, 0.45)                         # a soft edge
    if Y > 22 and h < 8:
        return S_BACK_L
    return S_BACK_D if h < 7 else S_BACK


def shark_upper_jaw(face, X, Y, Z, i, j):
    """The head: skin outside, the dark mouth roof with gums underneath."""
    if face == "bottom":
        if abs(X) > 10.5 or Z < -63:
            return S_GUM
        return S_MOUTH if (int(Z) % 4) else shade(S_MOUTH, -18)
    return shark_skin(face, X, Y, Z, i, j)


def shark_jaw(face, X, Y, Z, i, j):
    if face == "top":
        if abs(X) > 9.5 or Z < -63.5:
            return S_GUM                                          # gums along the edge (the teeth stand on them)
        return S_TONGUE if abs(X) < 5 and Z > -60 else S_MOUTH
    if face == "bottom":
        return S_BELLY_D if (i + j) % 6 == 0 else S_BELLY
    if Y > 8:
        return S_BACK_D                                           # the lip
    h = hashed(i, j, int(Z))
    for a, b in (((-64, 4), (-56, 7)),):                          # an old scar on the chin
        if seg_dist(Z, Y, a, b) < 0.7:
            return S_SCAR
    return S_BELLY_D if h < 8 else S_BELLY


def shark_brow(face, x, y, w, h):
    if face == "top":
        return S_BACK_D if (x + y) % 4 else S_BACK
    return shade(S_BACK_D, -14) if y >= h - 1 else S_BACK_D


def tooth(face, x, y, w, h):
    if face in ("side_a", "side_b", "front", "back"):
        return S_TOOTH_D if y == h - 1 and x in (0, w - 1) else S_TOOTH if y < h - 1 else S_TOOTH_D
    return S_TOOTH


def tooth_up(face, x, y, w, h):
    if face in ("side_a", "side_b", "front", "back"):
        return S_TOOTH_D if y == 0 and x in (0, w - 1) else S_TOOTH if y > 0 else S_TOOTH_D
    return S_TOOTH


def shark_fin(edge_tip=True):
    """A fin: back colour, a darker trailing edge, a paler front edge and worn spots."""
    def paint(face, x, y, w, h):
        if face == "bottom":
            return S_BELLY_D
        if face in ("side_a", "side_b"):
            d = x if face == "side_b" else w - 1 - x               # pixels from the front edge
            if d == 0:
                return S_BACK_L
            if d >= w - 2:
                return S_BACK_D                                   # the trailing edge
            if hashed(x, y, w, h) < 6:
                return S_BACK_L
            return S_BACK
        if face == "top":
            return S_BACK_D if edge_tip else S_BACK
        return S_BACK_D
    return paint


def harpoon_shaft(face, x, y, w, h):
    # lies along -x: x on the front/back/top/bottom faces runs along its length; the broken end is at the outer end
    along = x if face in ("front", "top", "bottom") else w - 1 - x if face == "back" else None
    if along is not None and along <= 2:
        return (214, 182, 130, 255) if (along + y) % 2 == 0 else S_WOOD     # splintered, pale broken end
    if along is not None and along % 6 == 3:
        return S_ROPE                                                          # rope bindings
    if face in ("side_a", "side_b"):
        return (214, 182, 130, 255)
    return shade(S_WOOD, -16) if y % 2 else S_WOOD


def rusty(face, x, y, w, h):
    return S_RUST if hashed(x, y, w, h, len(face)) < 35 else S_METAL


def line_paint(face, x, y, w, h):
    return (226, 226, 214, 255)


def boss_shark():
    m = Model()
    m.bone("root", None, (0, 12, 0))
    m.bone("body", "root", (0, 12, -6))
    # ---- the body: front and back halves, a raised back, belly at y = 0
    wbox(m, "body", (-16, 1, -36), (32, 24, 30), shark_skin)
    wbox(m, "body", (-15, 1, -6), (30, 24, 28), shark_skin)
    wbox(m, "body", (-12, 25, -40), (24, 3, 36), shark_skin)
    wbox(m, "body", (-9, 25, -4), (18, 2, 22), shark_skin)
    wbox(m, "body", (-12, 0, -32), (24, 1, 34), shark_skin)                # the round belly
    # the back fin: tall, leaning back, with a notch bitten out of its trailing edge
    rot, piv = (-30, 0, 0), (0, 27, -10)
    wfin = shark_fin()
    for (y0, y1, z0, z1) in ((26, 32, -13, 12), (32, 35, -11, 4), (35, 39, -9, 7), (39, 42, -7, 3), (42, 44, -5, -1)):
        m.box("body", (-2, y0, z0), (4, y1 - y0, z1 - z0), wfin, rotation=rot, pivot=piv)
    # side fins, big, sloping down and back (on their own bones so they can flap)
    for s, n in ((-1, "fin_r"), (1, "fin_l")):
        piv = (s * 15, 9, -24)
        m.bone(n, "body", piv)
        x0 = 15 if s > 0 else -15 - 24
        m.box(n, (x0, 7.5, -26), (24, 3, 14), shark_fin(False), rotation=(0, -s * 28, s * 22), pivot=piv)
    # the broken harpoon in its right side, and the rusty ring where it went in
    m.box("body", (-17.5, 13, 3), (3, 4, 4), rusty)
    m.box("body", (-35, 14, 4), (19, 2, 2), harpoon_shaft, rotation=(0, 38, 22), pivot=(-16, 15, 5))
    # ---- the head: skull, snout, rounded nose tip, a cross brow over the eyes
    m.bone("head", "body", (0, 14, -36))
    wbox(m, "head", (-14, 9, -58), (28, 15, 22), shark_upper_jaw)
    wbox(m, "head", (-11, 10, -70), (22, 11, 12), shark_upper_jaw)
    wbox(m, "head", (-7.5, 11, -74), (15, 8, 4), shark_upper_jaw)
    m.box("head", (-14.5, 21.5, -57), (29, 3, 12), shark_brow, rotation=(14, 0, 0), pivot=(0, 23, -45))
    # upper teeth: a row hanging outside the lower jaw along both sides (a toothy grin even with the mouth shut),
    # and big ones across the front
    for z in (-41, -45, -49, -53, -57):
        for x in (-14, 11.5):
            m.box("head", (x, 4.5, z - 1), (2.5, 4.5, 2), tooth)
    for x in (-9.0, -5.5, 2.5, 6.0):
        m.box("head", (x, 4.5, -69), (3, 5.5, 3), tooth)
    m.box("head", (-1.5, 5, -70.5), (3, 5, 3), tooth)
    # two old hooks stuck in its left lip, with a bit of broken line
    for k, (z, y) in enumerate(((-60, 12.5), (-52, 10.5))):
        m.box("head", (11 if z < -58 else 14, y, z), (5, 1.5, 1.5), rusty)
        m.box("head", (15.5 if z < -58 else 18.5, y - 3, z), (1.5, 4.5, 1.5), rusty)
        m.box("head", (15.5 if z < -58 else 18.5, y - 0.5, z + 1.5), (1, 1, 10 - k * 3), line_paint)
    # ---- the lower jaw (opens: +x drops its front end)
    m.bone("jaw", "head", (0, 9, -38))
    wbox(m, "jaw", (-11.5, 2, -66), (23, 7, 28), shark_jaw)
    for z in (-44, -49, -54, -59):
        for x in (-10.5, 8.5):
            m.box("jaw", (x, 9, z - 1), (2, 3, 2), tooth_up)
    for x in (-7.5, -3.5, 1.5, 5.5):
        m.box("jaw", (x, 9, -65), (2, 3.5, 2), tooth_up)
    # ---- the tail: three bending parts, the last carrying the tall crescent tail fin
    m.bone("tail1", "body", (0, 13, 22))
    wbox(m, "tail1", (-11, 4, 22), (22, 18, 19), shark_skin)
    m.box("tail1", (-1, 21, 32), (2, 6, 6), shark_fin(), rotation=(-25, 0, 0), pivot=(0, 21, 32))     # little back fin
    m.box("tail1", (-1, 0, 29), (2, 5, 6), shark_fin(), rotation=(25, 0, 0), pivot=(0, 5, 29))        # and one underneath
    for s in (-1, 1):                                                                                   # small belly fins
        m.box("tail1", (s * 9 - 2, 3, 24), (4, 2, 8), shark_fin(False), rotation=(0, 0, s * 20), pivot=(s * 9, 4, 24))
    m.bone("tail2", "tail1", (0, 13, 41))
    wbox(m, "tail2", (-7, 7, 41), (14, 11, 14), shark_skin)
    m.bone("tail3", "tail2", (0, 13, 54))
    wbox(m, "tail3", (-4, 9, 54), (8, 8, 7), shark_skin)
    tf = shark_fin()
    m.box("tail3", (-1.5, 13, 56), (3, 28, 8), tf, rotation=(-52, 0, 0), pivot=(0, 13, 60))
    m.box("tail3", (-1.5, -2, 56), (3, 15, 7), tf, rotation=(46, 0, 0), pivot=(0, 13, 60))
    m.anims = shark_anims()
    return m.done()


def shark_anims():
    A = {}

    def tail(speed, a1, a2, a3, base=0.0):
        return {"tail1": {"rotation": [0, sw(speed, a1, 0, base), 0]},
                "tail2": {"rotation": [0, sw(speed, a2, -50, base * 0.8), 0]},
                "tail3": {"rotation": [0, sw(speed, a3, -100, base * 0.6), 0]}}

    # ---- swim: slow strong tail sweep, the body following
    sp = 150
    swim = tail(sp, 8, 12, 16)
    swim.update({"body": {"rotation": [0, sw(sp, 2.5, 120), 0], "position": [0, sw(sp / 2, 1, 0), 0]},
                 "head": {"rotation": [0, sw(sp, 2, 200), 0]},
                 "jaw": {"rotation": [sw(60, 2, 0, 5), 0, 0]},
                 "fin_r": {"rotation": [0, 0, sw(sp / 2, 4)]}, "fin_l": {"rotation": [0, 0, sw(sp / 2, -4)]}})
    A["swim"] = {"loop": True, "bones": swim}

    # ---- windup (1.2 s): jaws open wide, back arches, the whole body shudders
    sh = lambda amp, speed=2800, ph=0: f"math.sin(q.anim_time * {speed} + {ph}) * {amp}"
    wu = {"root": {"rotation": keys({0: [0, 0, 0], 0.4: [0, 0, 0], 1.2: [0, sh(2), sh(3, 2300, 60)]}),
                   "position": keys({0: [0, 0, 0], 0.4: [0, 4, 2], 1.2: [sh(0.8, 3100), 4, 2]})},
          "head": {"rotation": keys({0: [0, 0, 0], 0.4: [-12, 0, 0], 1.2: [f"-13 + {sh(1.5, 2600)}", 0, 0]})},
          "jaw": {"rotation": keys({0: [5, 0, 0], 0.4: [42, 0, 0], 1.2: [f"44 + {sh(3, 2000)}", 0, 0]})},
          "tail1": {"rotation": keys({0: [0, 0, 0], 0.4: [10, 0, 0], 1.2: [10, sh(3, 2400), 0]})},
          "tail2": {"rotation": keys({0: [0, 0, 0], 0.4: [12, 0, 0], 1.2: [12, sh(5, 2400, 80), 0]})},
          "tail3": {"rotation": keys({0: [0, 0, 0], 0.4: [10, 0, 0], 1.2: [10, sh(8, 2400, 160), 0]})},
          "fin_r": {"rotation": keys({0: [0, 0, 0], 0.4: [0, -20, 10], 1.2: [0, -20, 10]})},
          "fin_l": {"rotation": keys({0: [0, 0, 0], 0.4: [0, 20, -10], 1.2: [0, 20, -10]})}}
    A["windup"] = {"loop": "hold_on_last_frame", "animation_length": 1.2, "bones": wu}

    # ---- charge: jaws wide open, fast tail beat
    sp = 620
    ch = tail(sp, 9, 14, 18)
    ch.update({"root": {"position": [0, 6, 0]},
               "body": {"rotation": [0, sw(sp, 3, 120), 0]},
               "head": {"rotation": [sw(sp, 1.5, 0, 4), sw(sp, 2, 200), 0]},
               "jaw": {"rotation": [sw(500, 4, 0, 42), 0, 0]},
               "fin_r": {"rotation": [0, -22, 12]}, "fin_l": {"rotation": [0, 22, -12]}})
    A["charge"] = {"loop": True, "bones": ch}

    # ---- tired: rolled over to one side, jaws slack, a slow weak tail
    ti = tail(55, 4, 5, 7)
    ti.update({"root": {"rotation": [0, 0, sw(40, 3, 0, 25)], "position": [0, sw(40, 0.8, 90, 7), 0]},
               "head": {"rotation": [sw(35, 2, 0, 5), 0, 0]},
               "jaw": {"rotation": [sw(45, 4, 0, 22), 0, 0]},
               "fin_r": {"rotation": [0, 0, sw(40, 6, 0, 18)]}, "fin_l": {"rotation": [0, 0, sw(40, 6, 0, -18)]}})
    A["tired"] = {"loop": True, "bones": ti}

    # ---- swipe (0.6 s): the tail whips hard to one side and back
    sweep = {0: 0, 0.12: -14, 0.3: 42, 0.45: -8, 0.6: 0}
    sv = {"tail1": {"rotation": keys({t: [0, v, 0] for t, v in sweep.items()})},
          "tail2": {"rotation": keys({t: [0, v, 0] for t, v in {0: 0, 0.15: -18, 0.34: 40, 0.5: -12, 0.6: 0}.items()})},
          "tail3": {"rotation": keys({t: [0, v, 0] for t, v in {0: 0, 0.18: -22, 0.38: 38, 0.54: -14, 0.6: 0}.items()})},
          "body": {"rotation": keys({0: [0, 0, 0], 0.12: [0, 6, 0], 0.3: [0, -12, 0], 0.45: [0, 3, 0], 0.6: [0, 0, 0]})},
          "head": {"rotation": keys({0: [0, 0, 0], 0.3: [0, -6, 0], 0.6: [0, 0, 0]})},
          "jaw": {"rotation": keys({0: [5, 0, 0], 0.3: [16, 0, 0], 0.6: [6, 0, 0]})}}
    A["swipe"] = {"loop": "hold_on_last_frame", "animation_length": 0.6, "bones": sv}

    # ---- whirl: banked over 30 degrees, tail fast and curled to the inside of the turn (tight circles)
    sp = 560
    wh = tail(sp, 7, 11, 14, base=14)
    wh.update({"root": {"rotation": [0, 0, 30], "position": [0, 8, 0]},
               "body": {"rotation": [0, sw(sp, 2, 120, 4), 0]},
               "head": {"rotation": [0, sw(sp, 1.5, 200, -8), 0]},
               "jaw": {"rotation": [sw(300, 4, 0, 14), 0, 0]},
               "fin_r": {"rotation": [0, 0, -10]}, "fin_l": {"rotation": [0, 0, 16]}})
    A["whirl"] = {"loop": True, "bones": wh}
    return A


MODELS = {"boss_crab": boss_crab, "boss_shark": boss_shark}
GLOW = {"boss_crab": False, "boss_shark": False}
