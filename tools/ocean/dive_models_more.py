"""Swimming models for the creatures added on 2026-12-18 ("more fish through all the different tiers, especially
more in the higher tiers"). Same contract as the other model files (read dive_models.py's docstring first):

    model = MODELS["megalodon"](colours)   -> {"bones": [...], "anims": {...}}
    INFO["megalodon"]                      -> how it lives: box, speed, crawler, glow, small, shark, group, most

Most of them are built from the builders in dive_models.py (sharks, octopus, squid...), dive_models_fish.py (the
three-part fish, eels, rays...) and dive_models_floor.py (crabs, shells, jellyfish...) with new colours, a new size
and something of their own added (the sawfish's saw, the dumbo octopus's ears...). A few are new: the boxfish and
the blobfish.

Glow models (INFO glow=True, material entity_emissive): every pixel is fully opaque or GLOW_ALPHA - never
see-through (a see-through pixel would show as a black, glowing one). So a builder that cuts shapes out of its
fins with see-through pixels (finfish sails and round tails, the sea serpent's crest, the leafy seahorse) can't be
made to glow; make_ocean.py checks this for every creature (dive_gen.bad_pixels).
"""
from .common import hexc, shade
from . import dive_models as dm
from . import dive_models_fish as df
from . import dive_models_floor as fl
from .dive_models import CLEAR, GLOW_ALPHA, INK, WHITE, Model, fin, flat, front_of, wave, wiggle
from .dive_models_floor import hashed, rescale, sparkle


# ---------------------------------------------------------------- changing a finished model
def add_bone(model, name, parent, pivot):
    model["bones"].append({"name": name, "parent": parent, "pivot": [float(v) for v in pivot], "cubes": []})
    return name


def add_box(model, bone, origin, size, paint, rotation=None, pivot=None):
    """One more box on a bone of a finished model (what Model.done() returns)."""
    cu = {"origin": [float(v) for v in origin], "size": [float(v) for v in size], "paint": paint}
    if rotation:
        cu["rotation"] = [float(v) for v in rotation]
        cu["pivot"] = [float(v) for v in (pivot if pivot is not None else origin)]
    next(b for b in model["bones"] if b["name"] == bone)["cubes"].append(cu)


def _repaint(model, change):
    """Every box painted as before, then each pixel handed to change(colour, face, x, y, w, h) -> colour."""
    for b in model["bones"]:
        for cu in b["cubes"]:
            old = cu["paint"]

            def paint(face, x, y, w, h, old=old):
                return change(old(face, x, y, w, h) if callable(old) else old, face, x, y, w, h)
            cu["paint"] = paint
    return model


def glow_colours(model, *colours):
    """Every pixel painted one of these colours glows (a glow model: see the top of this file)."""
    want = {tuple(c[:3]) for c in colours}
    return _repaint(model, lambda col, face, x, y, w, h:
                    (col[0], col[1], col[2], GLOW_ALPHA) if col[3] == 255 and tuple(col[:3]) in want else col)


def glow_dots(model, colour, every=7):
    """Little glowing lights scattered over the creature (a glow model)."""
    light = (colour[0], colour[1], colour[2], GLOW_ALPHA)
    return _repaint(model, lambda col, face, x, y, w, h:
                    light if col[3] == 255 and face != "bottom" and hashed(x, y, w, h, len(face)) % every == 0 else col)


def shark_front(L):
    """Where dm.shark's snout ends (z of its front face)."""
    return -L / 2 - round(L * 0.2) - max(2, round(L * 0.1))


# ---------------------------------------------------------------- 1 Common
def sea_bass(c):
    m, _ = df.finfish(c, L=13, H=4.8, W=3, dorsal=0.55, mouth=True)
    return df.finish(df.swim(m, 700, 22))


def krill(c):
    return rescale(fl.shrimp_model(c), 0.75)


# ---------------------------------------------------------------- 2 Uncommon
def parrotfish(c):
    """A chunky reef fish with a blunt head and a pale beak for crunching coral."""
    m, s = df.finfish(c, L=14, H=6.2, W=3.4, head=0.3, blunt=True, dorsal=0.3, tail="round")
    beak = hexc(c["beak"])
    m.box("body", (-0.9, 1.5, s["z0"] - 0.7), (1.8, 1.8, 0.9),
          lambda face, x, y, w, h: shade(beak, -60) if face == "front" and y == h // 2 else beak)
    return df.finish(df.swim(m, 600, 20))


def garden_eel(c):
    return df.eel_model(c, n=6, seg=3, W=1.4, H=1.6, head=2.5, speed=200, amp=10)


# ---------------------------------------------------------------- 3 Rare
def flying_fish(c):
    return df.flyingfish_model(c, glow=False)


def boxfish(c):
    """A little fish shaped like a box: a spotted cube with puckered lips, tiny fins and a paddle of a tail."""
    body, spots, fin_c = hexc(c["body"]), hexc(c["spots"]), hexc(c["fin"])

    def cube(face, x, y, w, h):
        d = front_of(face, x, w)
        if d == 1 and y == 1:
            return WHITE
        if d == 1 and y == 2:
            return INK
        if face == "bottom":
            return shade(body, 30)
        if 0 < x < w - 1 and 0 < y < h - 1 and (x * 2 + y * 3) % 5 == 0:
            return spots
        return body

    m = Model()
    m.bone("body", None, (0, 3, 0))
    m.box("body", (-2.5, 0.5, -3), (5, 5, 6.5), cube)
    m.box("body", (-0.8, 1.6, -3.8), (1.6, 1.4, 0.8), flat(shade(body, -30)))            # puckered lips
    m.box("body", (-0.2, 5.5, 1), (0.4, 1.2, 1.8), fin(fin_c))
    m.box("body", (-0.2, -0.5, 1), (0.4, 1.0, 1.6), fin(fin_c))
    m.box("body", (2.5, 2.4, -1), (1.6, 0, 1.6), fin(fin_c), rotation=(0, -25, 20), pivot=(2.5, 2.4, -1))
    m.box("body", (-4.1, 2.4, -1), (1.6, 0, 1.6), fin(fin_c), rotation=(0, 25, -20), pivot=(-2.5, 2.4, -1))
    m.bone("tail", "body", (0, 3, 3.5))
    m.box("tail", (-0.5, 2.3, 3.5), (1, 1.4, 1.5), flat(body))
    m.box("tail", (0, 1.4, 5), (0, 3.2, 2.4), fin(fin_c))
    m.anims = wiggle(700, 26, 3)
    return df.finish(m)


def mantis_shrimp(c):
    return rescale(fl.shrimp_model(c), 1.5)


# ---------------------------------------------------------------- 4 Epic
def tiger_shark(c):
    return dm.shark(c, L=34, W=10, H=10, speed=240, sway=13)


def blue_ringed_octopus(c):
    """A little yellow octopus; its blue rings glow."""
    return glow_colours(rescale(dm.octopus(c), 0.45), hexc(c["dark"]))


def sawfish(c):
    """A flat grey shark-like ray with a long saw for a nose, teeth all along both edges."""
    L = 28
    m = dm.shark(c, L=L, W=8, H=6, speed=240, sway=12)
    saw = hexc(c["saw"])
    front = shark_front(L)

    def teeth(face, x, y, w, h):          # (flat: the picture is on top and underneath; rows run nose to head)
        if face in ("top", "bottom"):
            if x in (0, 1, w - 2, w - 1):
                return WHITE if y % 2 == 0 else CLEAR
            return saw
        return CLEAR
    add_box(m, "body", (-1.5, 1.9, front - 12), (3, 1, 12.5), flat(saw))
    add_box(m, "body", (-3.5, 2.4, front - 12), (7, 0, 12), teeth)
    return m


def firefly_squid(c):
    """A tiny squid covered in little blue lights."""
    return glow_dots(rescale(dm.giant_squid(c), 0.22), hexc(c["stars"]), 5)


# ---------------------------------------------------------------- 5 Legendary
def oarfish(c):
    """A very long silver ribbon of a fish with a red crest (built like the sea serpent, but thin and flat)."""
    return df.serpent_model(c, n=8, seg=7, W=2.4, H=5.5, head=7, taper=0.45, speed=100, amp=8)


def megamouth_shark(c):
    return rescale(dm.whale_shark(c), 0.55)


def blobfish(c):
    """A saggy pink blob with a big droopy nose, two little eyes and a wide, sad mouth. It wobbles like jelly."""
    body, dark, nose = hexc(c["body"]), hexc(c["dark"]), hexc(c["nose"])

    def blob(face, x, y, w, h):
        if face == "bottom":
            return shade(body, 18)
        if face == "top":
            return shade(body, -10) if (x + y) % 4 == 0 else body
        return shade(body, 14) if (y + 0.5) / h > 0.7 else body

    def face_p(face, x, y, w, h):
        if face == "front":
            if y == 1 and x in (1, w - 2):
                return INK                                   # two little eyes, far apart
            if (y == h - 2 and 1 < x < w - 2) or (y == h - 1 and x in (1, w - 2)):
                return dark                                  # the frown
        return blob(face, x, y, w, h)

    m = Model()
    m.bone("body", None, (0, 3, 0))
    m.box("body", (-4, 0, -2), (8, 5.5, 8), blob)
    m.box("body", (-3.5, 0.6, -4.5), (7, 5, 2.5), face_p)
    m.box("body", (-1.5, 2.0, -6.3), (3, 2.6, 2), flat(nose))                               # the droopy nose
    m.box("body", (-1.2, 1.4, -6.0), (2.4, 0.8, 1.6), flat(shade(nose, -15)))
    m.box("body", (-3, 5.5, -1), (6, 0.8, 6), blob)
    m.box("body", (4, 1.4, 0), (1.6, 0.6, 2.6), fin(dark), rotation=(0, -20, 20), pivot=(4, 1.7, 0))
    m.box("body", (-5.6, 1.4, 0), (1.6, 0.6, 2.6), fin(dark), rotation=(0, 20, -20), pivot=(-4, 1.7, 0))
    m.bone("tail", "body", (0, 2.5, 6))
    m.box("tail", (-2, 0.8, 6), (4, 3.4, 3), blob)
    m.box("tail", (-0.4, 1.0, 9), (0.8, 3, 2.5), fin(dark))
    pulse = "math.sin(q.life_time * 140)"
    m.anims = {"swim": {"tail": {"rotation": [0, wave(120, 8), 0]},
                        "body": {"scale": [f"1 + {pulse} * 0.04", f"1 - {pulse} * 0.05", 1]}}}
    return df.finish(m)


def dumbo_octopus(c):
    """A small round octopus with two big ear fins that flap like an elephant's ears."""
    m = dm.octopus(c)                    # (the octopus is built 1.6 times its drawing: its head is 11 wide here)
    ear = hexc(c["ears"])
    for side, name in ((1, "ear_r"), (-1, "ear_l")):
        add_bone(m, name, "body", (side * 5.4, 9.5, 4))
        add_box(m, name, (5.4 if side > 0 else -12.4, 7, 2.5), (7, 6, 1.2), fin(ear))
        m["anims"]["swim"][name] = {"rotation": [0, 0, f"{side} * ({wave(220, 28)})"]}
    return rescale(m, 0.5)


def immortal_jellyfish(c):
    return rescale(fl.jellyfish_model(c), 0.55)


# ---------------------------------------------------------------- 6 Mythical
def hippocampus(c):
    """The sea god's horse: a seahorse as tall as a pony, with a mane of foam."""
    return rescale(df.seahorse_model(c, leaves=True), 2.0)


def wishing_flounder(c):
    return sparkle(df.flounder(c), 9)


def ammonite(c):
    return rescale(fl.nautilus(c), 1.25)


# ---------------------------------------------------------------- 7 Cosmic
def galaxy_shark(c):
    """A whale shark the colour of the night sky; its spots glow like stars."""
    return glow_colours(rescale(dm.whale_shark(c), 0.7), hexc(c["spots"]))


def aurora_eel(c):
    """A dark eel whose belly, fin and speckles glow green and pink like the northern lights."""
    m = df.eel_model(c, n=6, seg=5, W=2.6, H=3.2, head=4, speed=220, amp=14)
    return glow_colours(m, hexc(c["belly"]), hexc(c["fin"]), hexc(c["spots"]))


def black_hole_angler(c):
    return rescale(dm.anglerfish(c), 1.4)


# ---------------------------------------------------------------- 8 Secret
def vampire_squid(c):
    return rescale(fl.baby_kraken(c), 0.7)


def goblin_shark(c):
    """A pink deep-sea shark: a long flat blade of a nose, and jaws full of needle teeth that shoot forward."""
    L = 26
    m = dm.shark(c, L=L, W=6, H=6, speed=200, sway=14)
    body, belly = hexc(c["body"]), hexc(c["belly"])
    front = shark_front(L)
    add_box(m, "body", (-1.5, 3.2, front - 7), (3, 1, 8), flat(shade(body, 10)))
    add_box(m, "body", (-1, 3.3, front - 9.5), (2, 0.8, 3), flat(shade(body, 10)))

    def jaw_p(face, x, y, w, h):
        if face == "top" and (x + y) % 2 == 0:
            return WHITE
        if face in ("front", "side_a", "side_b") and y == 0 and x % 2 == 0:
            return WHITE
        return shade(belly, -25)
    add_bone(m, "jaw", "body", (0, 1.5, front + 1))
    add_box(m, "jaw", (-1.5, 0.5, front - 1.5), (3, 1.6, 3.5), jaw_p)
    m["anims"]["swim"]["jaw"] = {"position": [0, 0, "math.max(0, math.sin(q.life_time * 90)) * -2.5"]}
    return m


# ---------------------------------------------------------------- 9 Celestial
def sunburst_jellyfish(c):
    return rescale(fl.jellyfish_model(c, "glow"), 1.2)


def moonlight_nautilus(c):
    """A pale nautilus whose stripes glow like moonlight."""
    return glow_colours(fl.nautilus(c), hexc(c["stripe"]))


# ---------------------------------------------------------------- 10 Godly
def megalodon(c):
    """The biggest shark that ever lived: a great white half as big again, with a mouth full of big teeth."""
    L = 38
    m = dm.shark(c, L=L, W=12, H=12, speed=160, sway=10)
    belly = hexc(c["belly"])

    def teeth(face, x, y, w, h):
        if face in ("front", "side_a", "side_b"):
            return WHITE if (x + y) % 2 == 0 else hexc("7a1a22")
        return shade(belly, -40)
    add_box(m, "body", (-4.5, 0.2, shark_front(L) + 0.5), (9, 1.2, 8), teeth)
    return rescale(m, 1.6)


def sea_queens_pearl(c):
    """A royal purple giant clam, wide open, with a glowing pearl as big as a football."""
    m = glow_colours(fl.pearl_clam(c), hexc(c["pearl"]))
    return rescale(sparkle(m, 13), 2.4)        # (a giant clam: more than a block wide)


def poseidons_marlin(c):
    """A sea-blue marlin whose spear is a golden trident: three prongs and a crossbar."""
    L, H, W, bill = 28, 8, 6, 11
    m, s = df.finfish(c, L=L, H=H, W=W, head=0.27, bill=bill, bill_w=1.0, eye_size=2.0, sail=7, sail_shape="marlin")
    gold = hexc(c["trident"])
    gp = lambda face, x, y, w, h: (255, 252, 220, 255) if (x * 3 + y * 5 + len(face)) % 7 == 0 else gold
    hh = H * 0.82                                     # (finfish's own sums: where the bill sits on the snout)
    by = (H - hh) * 0.45 + hh * 0.12 + max(1, hh * 0.56) * 0.45
    front = s["front"]
    m.box("body", (-0.6, by - 0.1, front - bill - 0.5), (1.2, 0.9, bill + 1), gp)
    for side in (-1, 1):
        m.box("body", (side * 2.2 - 0.4, by, front - bill + 1.5), (0.8, 0.7, 6.5), gp)
    m.box("body", (-2.6, by, front - bill + 7.5), (5.2, 0.7, 1), gp)
    return df.finish(df.swim(m, 500, 16))


# ---------------------------------------------------------------- the creatures, by catch key
MODELS = {
    "sea_bass": sea_bass, "mussel": fl.clam, "krill": krill,
    "parrotfish": parrotfish, "triggerfish": df.blue_tang, "garden_eel": garden_eel,
    "flying_fish": flying_fish, "boxfish": boxfish, "blue_spotted_ray": df.stingray, "mantis_shrimp": mantis_shrimp,
    "tiger_shark": tiger_shark, "blue_lobster": dm.lobster, "blue_ringed_octopus": blue_ringed_octopus,
    "sawfish": sawfish, "firefly_squid": firefly_squid,
    "oarfish": oarfish, "megamouth_shark": megamouth_shark, "blobfish": blobfish, "dumbo_octopus": dumbo_octopus,
    "immortal_jellyfish": immortal_jellyfish,
    "hippocampus": hippocampus, "wishing_flounder": wishing_flounder, "ammonite": ammonite,
    "galaxy_shark": galaxy_shark, "aurora_eel": aurora_eel, "black_hole_angler": black_hole_angler,
    "vampire_squid": vampire_squid, "yeti_crab": lambda c: fl.crab(c, 0.9), "goblin_shark": goblin_shark,
    "sunburst_jellyfish": sunburst_jellyfish, "eclipse_ray": df.manta, "moonlight_nautilus": moonlight_nautilus,
    "megalodon": megalodon, "sea_queens_pearl": sea_queens_pearl, "poseidons_marlin": poseidons_marlin,
}

# How each behaves (for dive_gen.SWIMMERS; "lives" and "weight" come from its row in catches.py).
INFO = {
    "sea_bass":            dict(box=(0.65, 0.45), speed=0.09, group=(1, 3), most=4),
    "mussel":              dict(box=(0.5, 0.3), speed=0.01, crawler=True, group=(2, 4), most=5),
    "krill":               dict(box=(0.3, 0.25), speed=0.07, group=(3, 5), most=6, small=True),
    "parrotfish":          dict(box=(0.7, 0.6), speed=0.07, group=(1, 3), most=4),
    "triggerfish":         dict(box=(0.55, 0.5), speed=0.07, group=(1, 2), most=3),
    "garden_eel":          dict(box=(0.6, 0.25), speed=0.04, group=(2, 4), most=5),
    "flying_fish":         dict(box=(0.8, 0.35), speed=0.15, group=(2, 4), most=4),
    "boxfish":             dict(box=(0.4, 0.4), speed=0.05, group=(1, 2), most=3),
    "blue_spotted_ray":    dict(box=(1.3, 0.35), speed=0.06, group=(1, 1), most=2),
    "mantis_shrimp":       dict(box=(0.5, 0.35), speed=0.05, crawler=True, group=(1, 1), most=2),
    "tiger_shark":         dict(box=(1.6, 1.1), speed=0.10, group=(1, 1), most=1, shark=True),
    "blue_lobster":        dict(box=(0.6, 0.35), speed=0.05, crawler=True, group=(1, 1), most=1),
    "blue_ringed_octopus": dict(box=(0.7, 0.45), speed=0.04, crawler=True, glow=True, group=(1, 1), most=1),
    "sawfish":             dict(box=(1.6, 0.6), speed=0.07, group=(1, 1), most=1),
    "firefly_squid":       dict(box=(0.4, 0.3), speed=0.08, glow=True, group=(1, 1), most=1),
    "oarfish":             dict(box=(2.2, 0.5), speed=0.06, group=(1, 1), most=1),
    "megamouth_shark":     dict(box=(1.6, 1.0), speed=0.05, group=(1, 1), most=1, shark=True),
    "blobfish":            dict(box=(0.6, 0.45), speed=0.02, crawler=True, group=(1, 1), most=1),
    "dumbo_octopus":       dict(box=(0.9, 0.6), speed=0.04, group=(1, 1), most=1),
    "immortal_jellyfish":  dict(box=(0.4, 0.5), speed=0.03, group=(1, 1), most=1),
    "hippocampus":         dict(box=(0.9, 1.8), speed=0.05, group=(1, 1), most=1),
    "wishing_flounder":    dict(box=(0.8, 0.25), speed=0.05, group=(1, 1), most=1),
    "ammonite":            dict(box=(0.75, 0.85), speed=0.04, group=(1, 1), most=1),
    "galaxy_shark":        dict(box=(1.9, 1.2), speed=0.06, glow=True, group=(1, 1), most=1, shark=True),
    "aurora_eel":          dict(box=(1.2, 0.35), speed=0.07, glow=True, group=(1, 1), most=1),
    "black_hole_angler":   dict(box=(0.85, 0.7), speed=0.05, glow=True, group=(1, 1), most=1),
    "vampire_squid":       dict(box=(0.6, 0.8), speed=0.05, glow=True, group=(1, 1), most=1),
    "yeti_crab":           dict(box=(0.9, 0.5), speed=0.04, crawler=True, group=(1, 1), most=1),
    "goblin_shark":        dict(box=(1.2, 0.7), speed=0.06, group=(1, 1), most=1, shark=True),
    "sunburst_jellyfish":  dict(box=(0.7, 1.0), speed=0.03, glow=True, group=(1, 1), most=1),
    "eclipse_ray":         dict(box=(2.6, 0.5), speed=0.08, glow=True, group=(1, 1), most=1),
    "moonlight_nautilus":  dict(box=(0.6, 0.7), speed=0.04, glow=True, group=(1, 1), most=1),
    "megalodon":           dict(box=(3.0, 2.0), speed=0.09, group=(1, 1), most=1, shark=True),
    "sea_queens_pearl":    dict(box=(1.3, 0.9), speed=0.01, crawler=True, glow=True, group=(1, 1), most=1),
    "poseidons_marlin":    dict(box=(1.6, 0.9), speed=0.15, group=(1, 1), most=1),
}
