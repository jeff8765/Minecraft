"""Draw the Water Park (pictures for looking at, not used by the game):

    waterpark_models.png   the Ferris wheel (lights off / on), gondolas, dolphins (level, leaping up, diving), a hoop,
                           the slide's chute, the bucket (upright and tipped), guests riding, the desk and a nozzle
    waterpark_park.png     the whole park as built with every upgrade: blocks, the wheel and its gondolas, the dolphins
                           on their loop, the hoops, the chute and the bucket, from three sides
    waterpark_plan.png     the park from above (what is where, the dolphins' loop, the gondolas' sweep) and the
                           heights along the slide and the loop

Pictures are drawn the way you see the world in the game (not mirrored). Bulbs that glow in the game are drawn
in their colour (the game draws them full bright).

Run: python tools/preview_ocean_waterpark.py [folder]      (default: OceanAddon/design)
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from PIL import Image, ImageDraw  # noqa: E402

from ocean import blocks, shack  # noqa: E402,F401
from ocean import waterpark_plan as P, waterpark_models as M, waterpark_gen as G  # noqa: E402
from ocean import restaurant_models as rm, aquarium_models as am, workers_gen as wg  # noqa: E402
from ocean.restaurant_models import Scene, _label, _sheet, _transform  # noqa: E402

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parent.parent / "OceanAddon" / "design"


def lit(img):
    """The texture with glowing (alpha 0) pixels made solid, so the picture shows the bulbs."""
    img = img.copy()
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 0 and (r or g or b):
                px[x, y] = (r, g, b, 255)
    return img


def skin_of(bones, width=None):
    _, img = M.geometry("geometry.preview", bones, (1, 1, 0), width=width)
    return lit(img)


def draw_model(sc, bones, skin, pose=None, hide=(), offset=(0, 0, 0), turn=0.0, scale=1.0):
    """Like Scene.model, with a scale (1/16: the model in blocks) and an offset in the scene's units."""
    by = {b["name"]: b for b in bones}

    def hidden(b):
        while b:
            if b["name"] in hide:
                return True
            b = by.get(b["parent"])
        return False
    R = wg._rot(0, turn, 0)
    for b in bones:
        if hidden(b):
            continue
        for c in b["cubes"]:
            def place(p, name=b["name"]):
                q = _transform(by, name, p, pose)
                q = [sum(R[i][k] * q[k] for k in range(3)) for i in range(3)]
                return [q[i] * scale + offset[i] for i in range(3)]
            sc.cube(c, skin, place)


def wheel_pose(angle):
    return {"wheel": {"rotation": (0, 0, angle)}}


def gondola_places(angle):
    """The gondolas' floor centres (plan x, height) at a wheel angle (as the script: gondola k at the plan angle
    -90 + 45k - angle... the wheel's bone turns by +angle, its pins with it)."""
    W = P.WHEEL
    cx, _ = W["centre"]
    out = []
    for k in range(W["gondolas"]):
        a = math.radians(90 - 45 * k - angle)        # (a bone turned by +angle moves (0, R) to the plan angle 90 - angle)
        out.append((cx + W["radius"] * math.cos(a), W["axle"] + W["radius"] * math.sin(a) - W["hang"]))
    return out


# ================================================================ the models one by one
def draw_models():
    pics = []
    wb = M.wheel_bones()
    wskin = skin_of(wb, 256)
    a, b = M.wheel_bulbs()
    for angle, lights, yaw in ((0, False, -25), (11, True, -25), (0, True, 70)):
        sc = Scene(yaw=yaw, pitch=12, zoom=1.15, size=(360, 360), centre=(0.5, 0.42))
        draw_model(sc, wb, wskin, wheel_pose(angle), hide=() if lights else set(a + b))
        # the gondolas, hanging under the pins
        for i, (gx, gy) in enumerate(gondola_places(angle)):
            gb = M.gondola_bones(M.GONDOLA_COLOURS[i])
            draw_model(sc, gb, skin_of(gb, 128), hide=() if lights else {"lights"},
                       offset=((gx - P.WHEEL["centre"][0]) * 16, (gy - P.WHEEL["axle"]) * 16, 0), turn=180)
        pics.append(_label(sc.draw(), f"Ferris wheel, turned {angle}, lights {'on' if lights else 'off'}"))
    for i, yaw in ((0, -35), (4, 150), (6, 40)):
        gb = M.gondola_bones(M.GONDOLA_COLOURS[i])
        sc = Scene(yaw=yaw, pitch=14, zoom=5.0, size=(360, 360), centre=(0.5, 0.82))
        draw_model(sc, gb, skin_of(gb, 128))
        # two riders on the bench (kid visitors in their riding pose)
        bones, _, skins = rm.customer_model()
        for (sx, sy, sz), look in zip(M.GONDOLA_SEATS, (8, 10)):
            pose = am.rm._pose_at([M.guest_anims()[k] for k in ("grow", "ride")], 0.3,
                                  {"v.size": rm.KID_SIZE, f"{rm.SIT_DROP} * v.size": rm.SIT_DROP * rm.KID_SIZE})
            draw_model(sc, bones, skins[look], pose, am._visitor_hide(rm.LOOKS[look]),
                       offset=(sx * 16, M.GONDOLA_KID * 16, -sz * 16))
        pics.append(_label(sc.draw(), f"gondola {i} with two kids (sprinklers over the seats)"))
    for i, skin in enumerate(M.DOLPHIN_SKINS):
        db = M.dolphin_bones(skin)
        for pitch, yaw in ((0, -60), (-30, -90), (25, -120)):
            sc = Scene(yaw=yaw, pitch=10, zoom=7.0, size=(300, 240), centre=(0.5, 0.6))
            pose = {"pitch": {"rotation": (pitch, 0, 0)}}
            if i == 2:
                pose["size"] = {"scale": (M.BABY_SIZE,) * 3}
            draw_model(sc, db, skin_of(db, 128), pose)
            pics.append(_label(sc.draw(), f"{M.DOLPHIN_NAMES[i]}, pitch {pitch} ({'nose up' if pitch < 0 else 'nose down' if pitch > 0 else 'level'})"))
    hb = M.hoop_bones()
    sc = Scene(yaw=-60, pitch=10, zoom=3.0, size=(300, 360), centre=(0.5, 0.8))
    draw_model(sc, hb, skin_of(hb))
    pics.append(_label(sc.draw(), "a hoop (its post goes into the water)"))
    cb = M.chute_bones()
    sc = Scene(yaw=-70, pitch=15, zoom=1.6, size=(360, 360), centre=(0.2, 0.25))
    draw_model(sc, cb, skin_of(cb))
    pics.append(_label(sc.draw(), "the Water Slide's chute (top left: the tower end)"))
    bb = M.bucket_bones()
    for tip in (0.0, 0.35, 1.0):
        sc = Scene(yaw=-30, pitch=18, zoom=4.5, size=(300, 300), centre=(0.5, 0.3))
        draw_model(sc, bb, skin_of(bb), {"bucket": {"rotation": (tip * M.TIP, 0, 0)}})
        pics.append(_label(sc.draw(), f"Big Splash Bucket, tipped {tip}"))
    for name, boxes in (("Water Park Desk", M.desk_boxes()), ("Splash Nozzle", M.nozzle_boxes())):
        img, _, _ = blocks.texture(boxes)
        sc = Scene(yaw=-35, pitch=25, zoom=12.0, size=(300, 300), centre=(0.5, 0.75))
        sc.boxes(boxes, img)
        pics.append(_label(sc.draw(), name))
    size = pics[0].size
    pics = [p if p.size == size else p.resize(size) for p in pics]
    out = OUT / "waterpark_models.png"
    _sheet(pics, 4).save(out)
    return out


# ================================================================ the whole park
COLOURS = {"birch_planks": "d8c89a", "stripped_birch": "c8b07a", "smooth_quartz": "f2efe6", "white_concrete": "f4f4ee",
           "light_blue_concrete": "6fc8ff", "blue_concrete": "2f5fb0", "cyan_concrete": "1fa0a8", "water": "3f8fe0",
           "fence": "8a6a48", "lantern": "ffd060", "spruce_log": "6a4a2a", "light_blue_wool": "8fd8ff",
           "white_wool": "ffffff", "waterpark_desk": "3fd0d4", "wall_sign": "b08a58", "birch_stairs": "d8c89a",
           "flower_pot": "b4532a", "ladder": "a07a48", "sea_lantern": "e8fff8", "yellow_concrete": "ffd23f",
           "lime_concrete": "8ee05a", "park_nozzle": "c9cfd4", "red_concrete": "e8463c", "spruce_planks": "8a6a48",
           "red_wool": "e8463c", "white_wool_": "ffffff"}


def colour_of(bid):
    for k, v in COLOURS.items():
        if k in bid:
            return v
    return "ff00ff"


def park_cubes(names, with_shack=True):
    """Blocks of these parts (plan), the last one placed winning, as unit cubes in the scene (z flipped)."""
    from ocean.shack_gen import _spec
    cells = {}
    for name in names:
        for spec, x0, y0, z0, x1, y1, z1 in shack.PARTS[name]:
            bid = _spec(spec)["id"]
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        cells[(x, y, z)] = bid
    cells = {p: b for p, b in cells.items() if b != "minecraft:air"}
    solid = set(cells)
    cubes = []
    for (x, y, z), bid in cells.items():
        if bid == "minecraft:water" and (x, y + 1, z) in solid:
            continue
        if all(n in solid for n in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1))):
            continue
        c = rm.hexc(colour_of(bid)) if hasattr(rm, "hexc") else None
        from ocean.common import hexc, shade
        col = hexc(colour_of(bid))
        h = 0.9 if bid == "minecraft:water" else (0.12 if "carpet" in bid else 1)
        small = 0.3 if ("fence" in bid or "lantern" in bid) else 0.0
        cubes.append({"origin": (x + small, y, -(z + 1) + small), "size": (1 - 2 * small, h, 1 - 2 * small),
                      "paint": (lambda col: lambda f, xx, yy, w, hh: col if f == "top" else shade(col, -25))(col)})
    return cubes


def draw_park():
    names = ["restaurant", "wp_walk", "wp_base", "wp_lights", "wp_splash", "wp_slide", "wp_bucket"]
    cubes = park_cubes(names)
    img, _, _ = blocks.texture(cubes, width=256)
    pics = []
    W = P.WHEEL
    for yaw, pitch, zoom, centre in ((205, 32, 13.0, (0.5, 0.55)), (140, 28, 12.0, (0.5, 0.55)), (300, 30, 12.0, (0.5, 0.55))):
        sc = Scene(yaw=yaw, pitch=pitch, zoom=zoom, size=(720, 560), centre=centre)
        off = (-22.0, 0.0, 44.0)                       # (the park's middle at the picture's middle)
        sc.boxes([dict(c) for c in cubes], img, offset=off)
        sh = lambda x, y, z: (x + off[0], y + off[1], -z + off[2])
        cx, cz = W["centre"]
        wb = M.wheel_bones()
        draw_model(sc, wb, skin_of(wb, 256), wheel_pose(11), offset=sh(cx, W["axle"], cz), scale=1 / 16)
        for i, (gx, gy) in enumerate(gondola_places(11)):
            gb = M.gondola_bones(M.GONDOLA_COLOURS[i])
            draw_model(sc, gb, skin_of(gb, 128), offset=sh(gx, gy, cz), turn=180, scale=1 / 16)
        track = P.dolphin_track(True)
        for i, skin in enumerate(M.DOLPHIN_SKINS):
            x, y, z, heading, pitch_up = track[(len(track) * i) // 3 + 8]
            db = M.dolphin_bones(skin)
            pose = {"pitch": {"rotation": (-pitch_up, 0, 0)}}
            if i == 2:
                pose["size"] = {"scale": (M.BABY_SIZE,) * 3}
            draw_model(sc, db, skin_of(db, 128), pose, offset=sh(x, y, z), turn=heading - 90, scale=1 / 16)
        for hx, hz in P.HOOPS:
            hb = M.hoop_bones()
            draw_model(sc, hb, skin_of(hb), offset=sh(hx, 0.0, hz), turn=0, scale=1 / 16)
        cb = M.chute_bones()
        draw_model(sc, cb, skin_of(cb), offset=sh(P.SLIDE_X, P.CHUTE["top"], P.CHUTE["start_z"]), scale=1 / 16)
        bb = M.bucket_bones()
        draw_model(sc, bb, skin_of(bb), offset=sh(*P.BUCKET), scale=1 / 16)
        pics.append(_label(sc.draw(), f"the Water Park with everything (yaw {yaw})"))
    out = OUT / "waterpark_park.png"
    _sheet(pics, 1).save(out)
    return out


# ================================================================ from above, and the profiles
def draw_plan():
    from ocean.shack_gen import _spec
    S = 14
    x0, x1, z0, z1 = -4, 36, 14, 62
    img = Image.new("RGBA", ((x1 - x0 + 1) * S + 460, (z1 - z0 + 1) * S + 30), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    top = {}
    for name, boxes in shack.PARTS.items():
        if name in getattr(shack, "SPARE", set()):
            continue
        for spec, a, y0, b, c, y1, e in boxes:
            bid = _spec(spec)["id"]
            if bid == "minecraft:air":
                continue
            for x in range(a, c + 1):
                for z in range(b, e + 1):
                    if (x, z) not in top or y1 >= top[(x, z)][0]:
                        top[(x, z)] = (y1, bid, name)
    # (as seen from above with the land at the top: x to the left, as in the game looking out to sea)
    X = lambda x: (x1 - x) * S + 10
    Z = lambda z: (z - z0) * S + 20
    for (x, z), (y, bid, name) in top.items():
        if not (x0 <= x <= x1 and z0 <= z <= z1):
            continue
        col = colour_of(bid) if name.startswith("wp_") or name == "restaurant" else "b0b0b0"
        d.rectangle([X(x) - S + 1, Z(z), X(x), Z(z) + S - 1], fill="#" + col)
    sx0, sx1, sz0, sz1 = P.WHEEL["sweep"]
    d.rectangle([X(sx1 + 1) + 1, Z(sz0), X(sx0), Z(sz1 + 1)], outline=(220, 40, 40), width=2)
    pts = [(X(x), Z(z)) for x, y, z, h, p in P.dolphin_track(True)]
    d.line(pts + pts[:1], fill=(40, 60, 160), width=2)
    for hx, hz in P.HOOPS:
        d.ellipse([X(hx) - 5, Z(hz) - 5, X(hx) + 5, Z(hz) + 5], outline=(255, 120, 0), width=3)
    rows, hit = P.chute_track()
    d.line([(X(x), Z(z)) for x, y, z in rows], fill=(200, 0, 200), width=3)
    for (x, z), tag in ((P.WHEEL["board"], "B"), (P.WHEEL["out"], "O"), (P.GATE, "G")):
        d.text((X(x + 1) + 3, Z(z) + 1), tag, fill=(0, 0, 0))
    for x, y, z, look in shack.SPOTS["fishing"]:
        d.ellipse([X(x + 1) + 3, Z(z) + 3, X(x) - 3, Z(z + 1) - 3], fill=(250, 200, 0))
    d.text((10, 3), "Water Park from above (land at the top; red box: where the gondolas swing; blue: the dolphins' loop; "
                    "magenta: the slide; yellow dots: workers' fishing spots; B board, O off, G gate)", fill=(0, 0, 0))
    # profiles on the right
    px0 = (x1 - x0 + 1) * S + 30
    W2, H2 = 400, 220
    for row, (title, xs, ys, mark) in enumerate((
            ("Water Slide: height along it (one dot a tick)", [P.CHUTE["start_z"] - r[2] for r in rows], [r[1] for r in rows], hit),
            ("Dolphin loop with hoops: belly height (one dot a tick)", list(range(len(P.dolphin_track(True)))),
             [r[1] for r in P.dolphin_track(True)], None))):
        top_y = 40 + row * (H2 + 60)
        d.rectangle([px0, top_y, px0 + W2, top_y + H2], outline=(160, 160, 160))
        d.text((px0, top_y - 16), title, fill=(0, 0, 0))
        lo, hi = min(ys + [-2]), max(ys + [P.HOOP["middle"] + P.HOOP["radius"]])
        mx = max(xs) or 1
        for i, (a, b) in enumerate(zip(xs, ys)):
            u, v = px0 + W2 * a / mx, top_y + H2 - H2 * (b - lo) / (hi - lo)
            d.ellipse([u - 2, v - 2, u + 2, v + 2], fill=(200, 40, 80) if mark is not None and i >= mark else (40, 90, 200))
        zero = top_y + H2 - H2 * (0 - lo) / (hi - lo)
        d.line([(px0, zero), (px0 + W2, zero)], fill=(60, 140, 255))
        d.text((px0 + W2 + 4, zero - 6), "water", fill=(60, 140, 255))
        if row == 1:
            for h in (P.HOOP["middle"] - P.HOOP["radius"], P.HOOP["middle"] + P.HOOP["radius"]):
                yy = top_y + H2 - H2 * (h - lo) / (hi - lo)
                d.line([(px0, yy), (px0 + W2, yy)], fill=(255, 150, 0))
            d.text((px0 + W2 + 4, top_y + H2 - H2 * (P.HOOP["middle"] - lo) / (hi - lo) - 6), "hoop", fill=(255, 120, 0))
    out = OUT / "waterpark_plan.png"
    img.save(out)
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for fn in (draw_plan, draw_models, draw_park):
        print(fn())
