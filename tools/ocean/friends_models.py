"""Blocky models of the sea friends (friends_gen.py): seal, sea lion, dugong and seagull, drawn by code from their
colours. Same rules as dive_models.py (16 = one block, the head points to -z, y = 0 is the bottom; turned boxes
like the game's dolphin: +x tips a box's top toward the head, +z tips a box on the +x side down).

    model = MODELS["seal"](colours)   -> {"bones": [...], "anims": {...}}

Every model with a "head" bone also gets the game's own look-at-you animation (friends_gen.py).
`python tools/preview_ocean_dive.py out.png` draws them with the sea creatures.
"""
from .common import hexc, shade
from .dive_models import Model, front_of, flat, fin, INK, WHITE


def wave(speed, amp, phase=0, base=0):
    return f"{base} + math.sin(q.life_time * {speed} + {phase}) * {amp}"


def fur(top, belly, spots=None, split=0.62):
    """A sea mammal's skin: back colour, lighter belly, and (seal) darker spots on the back."""
    def paint(face, x, y, w, h):
        if face == "bottom":
            return belly
        if face == "top":
            return spots if spots and (x * 5 + y * 3) % 11 == 0 else top
        if (y + 0.5) / h >= split and face != "back":
            return belly
        if spots and (x * 5 + y * 7) % 13 == 0:
            return spots
        return top
    return paint


def face_paint(top, belly, eye_d=1, eye_y=1, big=True, nose=None):
    """A head: big friendly eyes on the sides (eye_d pixels from the front), a dark nose on the front."""
    def paint(face, x, y, w, h):
        d = front_of(face, x, w)
        if face == "front":
            if nose and y == int(h * 0.4) and abs(x - (w - 1) / 2) < 1:
                return nose
            return top
        if face == "bottom":
            return belly
        if d is not None:
            if d == eye_d and y == eye_y:
                return INK
            if big and d == eye_d + 1 and y == eye_y:
                return INK
            if big and d == eye_d and y == eye_y - 1:
                return WHITE
        return top
    return paint


# ---------------------------------------------------------------- seal (lies on its tummy, wiggles along)
def seal(c):
    body, belly, spots, dark = hexc(c["body"]), hexc(c["belly"]), hexc(c["spots"]), hexc(c["dark"])
    m = Model()
    m.bone("body", None, (0, 3.5, 0))
    m.box("body", (-4, 0, -6), (8, 7, 13), fur(body, belly, spots))
    m.box("body", (-3, 0.5, 7), (6, 5, 5), fur(body, belly, spots))
    m.box("body", (4, 0.5, -4), (3.5, 0.8, 4), fin(shade(body, -20)), rotation=(0, -30, 15), pivot=(4, 1, -3))
    m.box("body", (-7.5, 0.5, -4), (3.5, 0.8, 4), fin(shade(body, -20)), rotation=(0, 30, -15), pivot=(-4, 1, -3))
    m.bone("head", "body", (0, 5, -6))
    m.box("head", (-3, 2.5, -11), (6, 5.5, 5.5), face_paint(body, belly, 2, 3))
    m.box("head", (-2, 2.7, -13), (4, 3, 2), face_paint(belly, belly, 9, 9, False, dark))
    m.bone("tail", "body", (0, 2.5, 12))
    m.box("tail", (0.2, 1.5, 12), (3, 1, 5), fin(shade(body, -20)), rotation=(0, -20, 0), pivot=(0.5, 2, 12))
    m.box("tail", (-3.2, 1.5, 12), (3, 1, 5), fin(shade(body, -20)), rotation=(0, 20, 0), pivot=(-0.5, 2, 12))
    m.anims = {"move": {
        "body": {"position": [0, "math.abs(math.sin(q.life_time * 400)) * q.modified_move_speed * 1.5", 0]},
        "tail": {"rotation": [wave(250, 12), wave(130, 6), 0]}}}
    return m.done()


# ---------------------------------------------------------------- sea lion (sits up on big front flippers)
def sea_lion(c):
    body, belly, dark = hexc(c["body"]), hexc(c["belly"]), hexc(c["dark"])
    m = Model()
    m.bone("body", None, (0, 3, 0))
    m.box("body", (-3.5, 0, -2), (7, 6, 11), fur(body, belly))
    m.box("body", (-3, 1, -8), (6, 6.5, 7), fur(body, belly), rotation=(-30, 0, 0), pivot=(0, 1, -1.5))
    m.box("body", (3, 0, -7), (4, 0.8, 5), fin(shade(body, -25)), rotation=(0, -35, 10), pivot=(3, 0.5, -6))
    m.box("body", (-7, 0, -7), (4, 0.8, 5), fin(shade(body, -25)), rotation=(0, 35, -10), pivot=(-3, 0.5, -6))
    m.bone("head", "body", (0, 9.5, -5))
    m.box("head", (-2.5, 8.5, -9), (5, 4.5, 5), face_paint(body, belly, 2, 2))
    m.box("head", (-1.5, 8.8, -11), (3, 2.5, 2), face_paint(shade(body, 15), belly, 9, 9, False, dark))
    m.box("head", (2.5, 11.5, -7), (0.5, 0.8, 0.8), flat(dark))        # little ear flaps
    m.box("head", (-3, 11.5, -7), (0.5, 0.8, 0.8), flat(dark))
    m.bone("tail", "body", (0, 2, 9))
    m.box("tail", (0.2, 1, 9), (3, 1, 4.5), fin(shade(body, -25)), rotation=(0, -25, 0), pivot=(0.5, 1.5, 9))
    m.box("tail", (-3.2, 1, 9), (3, 1, 4.5), fin(shade(body, -25)), rotation=(0, 25, 0), pivot=(-0.5, 1.5, 9))
    m.anims = {"move": {
        "body": {"position": [0, "math.abs(math.sin(q.life_time * 360)) * q.modified_move_speed * 1.2", 0]},
        "tail": {"rotation": [wave(220, 10), wave(110, 6), 0]}}}
    return m.done()


# ---------------------------------------------------------------- dugong (a gentle sea cow)
def dugong(c):
    body, belly, dark = hexc(c["body"]), hexc(c["belly"]), hexc(c["dark"])
    m = Model()
    m.bone("body", None, (0, 4.5, 0))
    m.box("body", (-5, 0, -9), (10, 9, 18), fur(body, belly, split=0.7))
    m.box("body", (5, 2, -7), (4, 0.8, 3), fin(shade(body, -20)), rotation=(0, -30, 25), pivot=(5, 2.5, -6))
    m.box("body", (-9, 2, -7), (4, 0.8, 3), fin(shade(body, -20)), rotation=(0, 30, -25), pivot=(-5, 2.5, -6))
    m.bone("head", "body", (0, 4.5, -9))
    m.box("head", (-3.5, 1.5, -14), (7, 6.5, 5), face_paint(body, belly, 1, 4, False))
    # the big round snout that points down, to graze on seagrass
    m.box("head", (-3, 0, -16.5), (6, 4.5, 3), face_paint(shade(body, 12), belly, 9, 9, False, dark),
          rotation=(30, 0, 0), pivot=(0, 2.5, -14))
    m.bone("tail", "body", (0, 4.5, 9))
    m.box("tail", (-3, 2, 9), (6, 5, 8), fur(body, belly, split=0.7))
    m.box("tail", (-7, 3.8, 16), (14, 1, 5), fin(shade(body, -15)))     # a flat tail like a whale's
    m.anims = {"move": {"tail": {"rotation": [wave(150, 12), 0, 0]}, "body": {"rotation": [wave(150, 2, 180), 0, 0]}}}
    return m.done()


# ---------------------------------------------------------------- seagull
def seagull(c):
    white, grey, tip, beak, spot, legs = (hexc(c[k]) for k in ("body", "wing", "tip", "beak", "spot", "legs"))

    def wing(outer_right):
        def paint(face, x, y, w, h):
            far = (x >= w - 2) if outer_right else (x <= 1)
            if face in ("top", "bottom") and far:
                return tip
            return grey
        return paint

    def bill(face, x, y, w, h):
        return spot if face in ("side_a", "side_b", "front") and y == h - 1 and front_of(face, x, w) in (0, None) else beak

    m = Model()
    m.bone("body", None, (0, 4, 0))
    m.box("body", (-2, 3, -3.5), (4, 4, 8), fur(white, white))
    m.box("body", (-1.5, 4.5, 4.5), (3, 1, 3), flat(grey))
    m.box("body", (-1.5, 6.6, -1), (3, 0.6, 5), flat(grey))               # grey back between the wings
    for side in (-1, 1):
        m.box("body", (side * 0.9 - 0.25, 0.3, -0.5), (0.5, 3, 0.5), flat(legs))
        m.box("body", (side * 0.9 - 0.75, 0, -1.5), (1.5, 0.3, 1.5), flat(legs))
    m.bone("head", "body", (0, 7, -3.5))
    m.box("head", (-1.5, 6, -6.5), (3, 3, 3.5), face_paint(white, white, 1, 1, False))
    m.box("head", (-0.5, 6.6, -8.5), (1, 1, 2), bill)
    m.bone("wing_r", "body", (2, 6.5, -1.5))
    m.box("wing_r", (2, 6, -2.5), (8, 0.5, 5), wing(True))
    m.bone("wing_l", "body", (-2, 6.5, -1.5))
    m.box("wing_l", (-10, 6, -2.5), (8, 0.5, 5), wing(False))
    # flying: the wings flap; sitting (on the ground, a post or the water): folded back along its body
    sitting = "(q.is_on_ground || q.is_in_water)"
    flap = "math.sin(q.life_time * 1000) * 40"
    m.anims = {"move": {
        "wing_r": {"rotation": [0, f"{sitting} ? -80 : 0", f"{sitting} ? 10 : {flap}"]},
        "wing_l": {"rotation": [0, f"{sitting} ? 80 : 0", f"{sitting} ? -10 : -({flap})"]}}}
    return m.done()


MODELS = {"seal": seal, "sea_lion": sea_lion, "dugong": dugong, "seagull": seagull}
