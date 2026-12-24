"""A picture of the gift shops (tools/park/things/shops.py), drawn from their own plans and models by our own code (not the game).

    python tools/preview_park_shops.py [out.png]      -> ParkAddon/design/shops_preview.png
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_park_hotel as P  # noqa: E402
from PIL import Image  # noqa: E402
from park import people  # noqa: E402
from park import shops_models as M  # noqa: E402
from park.common import hexc  # noqa: E402
from park.things import shops as S  # noqa: E402

P.CONCRETE.update({"gray": "36393d", "light_gray": "7d7d73"}), P.WOOL.update({"gray": "3e4447", "light_gray": "8e8e86", "black": "141519"})
P.COL.update({"barrel": "86643a", "smooth_stone": "9f9f9f", "quartz_pillar": "ebe6e0", "flowering_azalea": "b884b8", "birch_fence": "c9b780", "spruce_planks": "73553a", "spruce_fence": "73553a", "snow": "f8fdfd"})
P.CUSTOM.update({M.SHELF: M.shelf_boxes(), M.MUGS: M.mug_boxes(), M.HAT_STAND: M.hat_boxes(), M.BALLOONS: M.balloon_boxes(), M.TILL: M.till_boxes(), M.BOARD: M.board_boxes()})
for k in M.TOYS:
    P.CUSTOM[M.toy_id(k)] = M.TOYS[k][1]
for k in M.KINDS:
    P.CUSTOM[M.crate_id(k)] = M.crate_boxes(k)


STEP = 2                                                    # pixels of a model drawn as one (drawing every one takes minutes)


def cube_quads(c, put, texel):
    o, s = c["origin"], c["size"]
    for face, _, _, nu, nv, corner, du, dv in P.wg.face_frames({**c, "uv": (0, 0)}):
        name = {"right": "side_a", "left": "side_b"}.get(face, face)
        for i in range(0, nu, STEP):
            for j in range(0, nv, STEP):
                k = texel(name, min(i + STEP // 2, nu - 1), min(j + STEP // 2, nv - 1), nu, nv)
                if len(k) > 3 and k[3] == 0:
                    continue
                i1, j1 = min(i + STEP, nu), min(j + STEP, nv)
                yield [put([o[m] + (corner[m] + a * du[m] + b * dv[m]) * s[m] for m in range(3)]) for a, b in ((i, j), (i1, j), (i1, j1), (i, j1))], k


fine_quads = P.cube_quads
P.cube_quads = cube_quads


def dressed(t, ride):
    E = S.exits()[ride]
    out = []
    for q, *box in t["_blocks"]:
        if isinstance(q, dict) and "n" in q:
            q = {**q, "id": {"a": f"minecraft:{E['a']}_concrete", "aw": f"minecraft:{E['a']}_wool", "b": f"minecraft:{E['b']}_wool", "toy": M.toy_id(E["toy"])}.get(q["n"], q["id"])}
            if q["n"] in ("a", "aw", "b"):
                q = q["id"]
        out.append((q, *box))
    return dict(t, _blocks=out), E


def giant(v, kind, m):
    x, y, z = m["at"]
    for c in M.TOYS[kind][1]:
        put = lambda p: P.model_point((x, y, z), 180, p, 3 / 16)
        turn = P.cube_turn(c)
        paint = c["paint"] if callable(c["paint"]) else (lambda f, i, j, w, h, k=c["paint"]: k)
        for q, k in P.cube_quads(c, lambda p: put(turn(p)), paint):
            v.quad(q, k)


def shot(key, ride=None, open_=False, scale=17, words=None, turn=25):
    t = next(t for t in S.THINGS if t["key"] == key)
    E = None
    if ride:
        t, E = dressed(t, ride)
    w, d = t["size"]
    top = max(b[5] for b in t["_blocks"]) - 1
    v = P.View(turn, 48 if open_ else 18, scale, (-1, 0, -2, w + 1, 3 if open_ else t["high"] + 1, d + 1))
    P.ground(v, t)
    clear = P.draw_house(v, t, keep=(lambda x, y, z: y <= 1 or y == 2 and 0 < x < w - 1 and 1 < z < d - 1) if open_ else (lambda *a: True), fine=True)
    if not open_:
        for m in t["mobs"]:
            if m["id"] == M.GIANT:
                giant(v, E["toy"] if E else M.ALL_TOYS[m["props"]["park:kind"]], m)
    else:
        for i, (x, z, yaw) in enumerate(t.get("SHOP", {}).get("looks", [])[:5]):
            P.draw_person(v, (6, 15, 3, 9, 12)[i], (x + .5, 1, z + .5), yaw, "look")
    P.finish(v, clear)
    return P.label(v.picture(), words or (E["name"] if E else t["name"]) + f"  {w} x {d}")


def toys():
    im = Image.new("RGB", (9 * 74, 2 * 74 + 4), (196, 224, 240))
    for i, k in enumerate(M.TOYS):
        v = P.View(25, 20, 66, (0, 0, 0, 1, 1, 1))
        P.draw_boxes(v, M.TOYS[k][1], (.5, 0, .5), 180)
        p = v.picture()
        p.thumbnail((72, 72))
        im.paste(p, (i % 9 * 74, i // 9 * 74))
    return im


def sheet(pics, width):
    rows, x, y, h = [], 0, 0, 0
    for p in pics:
        if x and x + p.width > width:
            x, y, h = 0, y + h + 6, 0
        rows.append((p, x, y))
        x, h = x + p.width + 6, max(h, p.height)
    im = Image.new("RGB", (width, y + h), (255, 255, 255))
    for p, a, b in rows:
        im.paste(p, (a, b))
    return im


SHOTS = {
    "cart": lambda: shot("gift_cart", scale=30), "shop": lambda: shot("gift_shop"), "emporium": lambda: shot("gift_shop2", scale=14), "snow": lambda: shot("snow_shop"),
    "shark": lambda: shot("exit_shop_r", "tall_coaster"), "dolphin": lambda: shot("exit_shop_l", "dolphin_lagoon"), "in_shop": lambda: shot("gift_shop", open_=True, scale=22, words="inside the Gift Shop"),
    "in_exit": lambda: shot("exit_shop_r", "octopus_ride", open_=True, scale=26, words="inside an exit shop"), "in_store": lambda: shot("supply_store", open_=True, scale=22, words="inside the Supply Store"),
    "store": lambda: shot("supply_store"), "toys": toys}


def main():
    only = [a for a in sys.argv[1:] if a in SHOTS]              # (shop, toys ... = only these, into _work/gift/)
    if only:
        for a in only:
            SHOTS[a]().save(P.DESIGN.parent.parent / "_work" / "gift" / f"{a}.png")
        return
    out = [a for a in sys.argv[1:] if a.endswith(".png")]
    sheet([f() for f in SHOTS.values()], 1500).save(out[0] if out else P.DESIGN / "shops_preview.png")


if __name__ == "__main__":
    main()

