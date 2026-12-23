"""Water Park tests: the big rides (tools/park/things/big.py, ParkAddon/behavior_pack/scripts/brains/big.js): the
Splash Pad, the Big Splash Bucket, the Dolphin Lagoon and the Ferris Wheel. Numbers come from the tables.

A flat world with deeper ground than the core's tests (the lagoon digs 5 blocks down: the usual flat test world's
grass is only 3 above the bottom of the world), one simulated player. Runs on a private copy of the add-on:
    python tools/make_park.py --things starter,big --addon _work/park_big
    python tools/test_park_big.py [server-folder] [port]

    1  each thing is placed (four different turns) and built as planned; its mobs are there exactly once; the
       wheel's gondolas and the lagoon's dolphins are where the turn says
    2  the Ferris Wheel: tap the bottom gondola, ride up, the sprinklers spray, sneak off: on the platform unhurt;
       the wheel stops with a gondola at the bottom; a player who comes back into the game up there is put down
    3  the Dolphin Lagoon: the dolphins swim round inside the water, leap and dive; ride one (water breathing); get
       off onto the rim unhurt
    4  the Big Splash Bucket rings, tips, pours and comes back up; the Splash Pad's jets take turns
    5  guests: on the pad, under the bucket (soaked), watching the dolphins, round the Ferris wheel and back; they pay
    6  a server restart: everything kept, no mob doubled, the gondolas back on their pins
    7  Pack It Up: every block and mob gone, the ground back, the kits in the bag; no content-log errors
"""
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import park_bds  # noqa: E402
from park_bds import ParkServer  # noqa: E402
from park import core_gen as C  # noqa: E402
from park.plan import WATER, check as plan_check  # noqa: E402
from park.things import big as B  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SERVER = args[0] if args else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19490
THING = {t["key"]: plan_check(t) for t in B.THINGS}
IDS = B.bm.IDS
# deeper flat ground: bedrock, 8 stone, 2 dirt, grass (top at -53)
park_bds.FLAT = (b'{"biome_id":1,"block_layers":[{"block_name":"minecraft:bedrock","count":1},{"block_name":"minecraft:stone",'
                 b'"count":8},{"block_name":"minecraft:dirt","count":2},{"block_name":"minecraft:grass_block","count":1}],'
                 b'"encoding_version":6,"preset_id":null,"structure_options":null,"world_version":"version.post_1_18"}\n')
GROUND = -53
FLOOR = GROUND + 1
# where each thing goes: its entrance square (x, z) and its turn
SITES = {"splash_pad": (-10, 4, 0), "splash_bucket": (12, 8, 1), "dolphin_lagoon": (0, 30, 2), "ferris_wheel": (20, -10, 3)}
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


# ---------------------------------------------------------------- a thing's own squares in the world (build.js)
def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


def pt(th, x, y, z):
    dx, dz = turn(x - 0.5, z - 0.5, th["f"])
    return (th["x"] + 0.5 + dx, th["y"] + y, th["z"] + 0.5 + dz)


def rect(th):
    w, d = THING[th["key"]]["size"]
    (ax, az), (bx, bz) = turn(0, 0, th["f"]), turn(w - 1, d - 1, th["f"])
    return th["x"] + min(ax, bx), th["z"] + min(az, bz), th["x"] + max(ax, bx), th["z"] + max(az, bz)


def gondola_at(k, angle):
    W = B.WHEEL
    a = math.radians(90 - 45 * k - angle)
    return (W["axle"][0] + W["radius"] * math.cos(a), W["axle"][1] + W["radius"] * math.sin(a) - W["hang"], W["axle"][2])


def flat(a, b):
    return math.hypot(a[0] - b[0], a[2] - b[2])


def main():
    # (a fresh private copy, so the test runs on the core as it is now)
    __import__("subprocess").run([sys.executable, str(Path(__file__).resolve().parent / "make_park.py"), "--things", "starter,big",
                                  "--addon", str(ROOT / "_work" / "park_big")], check=True, stdout=__import__("subprocess").DEVNULL)
    with ParkServer(SERVER, port=PORT, addon=ROOT / "_work" / "park_big") as s:
        s.area(-64, -64, 63, 63, "park")
        s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
        s.wait(5)

        def dump():
            return s.dump()

        def things():
            return {t["key"]: t for t in dump()["state"]["things"]}

        def big(th):
            return dump()["big"].get(str(th["id"]), {})

        def count(block, x0, y0, z0, x1, y1, z1):
            return s.js(f"countBlocks('{block}', {x0}, {y0}, {z0}, {x1}, {y1}, {z1})", timeout=40)

        def ents(key):
            return s.js(f"ents('{IDS[key]}')")

        def tester():
            return s.js("v3(P.Tester.location)")

        def riding():
            return s.js("P.Tester.getComponent('minecraft:riding')?.entityRidingOn?.typeId ?? ''")

        def hp():
            return s.js("P.Tester.getComponent('minecraft:health').currentValue")

        def go(p):
            s.js(f"(P.Tester.teleport({{x:{p[0]}, y:{p[1]}, z:{p[2]}}}), 1)")

        def get_off():
            s.js("(P.Tester.isSneaking = true, 1)")
            s.wait(0.5)
            how = "sneak"
            if riding():
                how = "eject"
                s.dbg("big off")
                s.wait(0.3)
            s.js("(P.Tester.isSneaking = false, 1)")
            return how

        # ------------------------------------------------------------------ 1. placed and built
        s.cmd("scriptevent park:money 20000 Tester")
        s.dbg(f"place checkin1 0 {GROUND} 4 0")
        s.until(lambda: things().get("checkin1", {}).get("built"), 30)
        ids = {}
        for key, (x, z, f) in SITES.items():
            ans = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
            ids[key] = ans
            check(f"1 the {THING[key]['name']} is placed (turned {f})", isinstance(ans, int), ans)
        got = s.until(lambda: all(things().get(k, {}).get("built") for k in SITES), 60)
        check("1 ...and built", got, {k: things().get(k, {}).get("built") for k in SITES})
        TH = things()
        for key in SITES:
            th = TH[key]
            sx, sy, sz = (math.floor(v) for v in pt(th, 0.5, 1, 0.5))
            check(f"1 {key}: its ride sign at the front corner", s.js(f"block({sx}, {sy}, {sz})") == C.SIGN_ID, (sx, sy, sz))

        pad, bucket, lagoon, wheel = (TH[k] for k in SITES)
        x0, z0, x1, z1 = rect(pad)
        n = count(C.SPRINKLER_ID, x0, FLOOR, z0, x1, FLOOR, z1)
        check("1 Splash Pad: its nozzles and tiles", n == B.count(THING["splash_pad"], C.SPRINKLER_ID) == len(B.PAD_NOZZLES)
              and count("minecraft:lime_concrete", x0, GROUND, z0, x1, GROUND, z1) == B.count(THING["splash_pad"], "minecraft:lime_concrete"), n)
        x0, z0, x1, z1 = rect(bucket)
        n = count(B.RED_C, x0, GROUND + 10, z0, x1, GROUND + 10, z1)
        posts = count(B.WHITE_C, x0, FLOOR, z0, x1, GROUND + 9, z1) + count(B.YELLOW_C, x0, FLOOR, z0, x1, GROUND + 9, z1)
        check("1 Big Splash Bucket: four posts and the beams over them", n == B.count(THING["splash_bucket"], B.RED_C) and posts == 4 * 9, (n, posts))
        x0, z0, x1, z1 = rect(lagoon)
        n = count(WATER, x0, GROUND - 4, z0, x1, GROUND - 1, z1)
        lad = count("minecraft:ladder", x0, GROUND - 4, z0, x1, GROUND, z1)
        rim = count(B.QUARTZ, x0, GROUND, z0, x1, GROUND, z1)
        check("1 Dolphin Lagoon: full of water, four ladders, the rim all round", n == B.count(THING["dolphin_lagoon"], WATER) and lad == 4 * 5
              and rim == B.count(THING["dolphin_lagoon"], B.QUARTZ), (n, B.count(THING["dolphin_lagoon"], WATER), lad, rim))
        check("1 ...nothing under the water but the floor", count(B.LBLUE_C, x0, GROUND - 5, z0, x1, GROUND - 5, z1) + count(B.BLUE_C, x0, GROUND - 5, z0, x1, GROUND - 5, z1)
              == 17 * 12)
        x0, z0, x1, z1 = rect(wheel)
        n = count(B.CYAN_C, x0, GROUND, z0, x1, GROUND, z1)
        check("1 Ferris Wheel: the striped platform, nothing in the gondolas' way", n == B.count(THING["ferris_wheel"], B.CYAN_C)
              and s.js(f"notAir({x0}, {GROUND + 4}, {z0}, {x1}, {GROUND + 20}, {z1})") == 0, n)

        want = {"wheel": 1, "gondola": 8, "dolphin": 2, "hoop": 2, "bucket": 1}
        got = s.until(lambda: (lambda c: c if c == want else None)({k: len(ents(k)) for k in want}), 15)
        check("1 their mobs, each once: the wheel and 8 gondolas, 2 dolphins and 2 hoops, the bucket", got, {k: len(ents(k)) for k in want})
        s.wait(4)
        check("1 ...and still once a few seconds later (setup makes no second copies)", {k: len(ents(k)) for k in want} == want)

        w = s.dbg(f"big where {wheel['id']}")
        ang = w["angle"]
        err = max(math.dist(w[f"g{k}"][:3], pt(wheel, *gondola_at(k, ang))) for k in range(8))
        bottom = pt(wheel, 9.5, B.WHEEL["axle"][1] - B.WHEEL["radius"] - B.WHEEL["hang"], 5.5)
        low = min(range(8), key=lambda k: w[f"g{k}"][1])
        check("1 the wheel (turned 3): every gondola on its pin, the lowest one right over the middle of the platform",
              err < 0.05 and math.dist(w[f"g{low}"][:3], bottom) < 0.05 and math.dist(w["wheel"][:3], pt(wheel, *B.WHEEL["axle"])) < 0.05, (err, w[f"g{low}"], bottom))
        w = s.dbg(f"big where {lagoon['id']}")
        err = max(math.dist(w[f"d{i}"][:3], pt(lagoon, *w["rows"][i])) for i in range(2))
        own = max(math.dist(w[f"d{i}"][3:], w["rows"][i]) for i in range(2))
        check("1 the lagoon (turned 2): each dolphin where its loop says", err < 0.05 and own < 0.05, (err, own, w))

        # ------------------------------------------------------------------ 2. the Ferris Wheel
        b = big(wheel)
        go(pt(wheel, *B.WHEEL["board"]))
        s.wait(0.5)
        s.js("give(P.Tester, 'minecraft:stick')")
        gw = pt(wheel, *gondola_at(b["bottom"], b["angle"]))
        near = min(ents("gondola"), key=lambda e: math.dist(e[1:], gw))
        s.js(f"(P.Tester.interactWithEntity(E('{near[0]}')), 1)")
        on = s.until(lambda: riding() == IDS["gondola"], 2, every=0.2)
        how = "tap"
        if not on:
            how = "debug"
            s.dbg(f"big ride {wheel['id']}")
            on = s.until(lambda: riding() == IDS["gondola"], 2, every=0.2)
        check(f"2 tap the gondola at the bottom: you sit in it ({how})", on, riding())
        y0 = tester()[1]
        s.wait(6)
        b = big(wheel)
        y1 = tester()[1]
        check("2 ...the wheel turns while you ride, and you go up", b["omega"] > 0 and y1 > y0 + 1.0, (b, y0, y1))
        sp0 = b["sprays"]
        s.wait(6)
        check("2 ...the sprinklers over the seats spray you", big(wheel)["sprays"] > sp0, (sp0, big(wheel)["sprays"]))
        high = tester()[1] - FLOOR
        hp0 = hp()
        how = get_off()
        s.wait(4)
        p = tester()
        out = pt(wheel, *B.WHEEL["out"])
        check(f"2 ...get off {high:.0f} blocks up ({how}): back on the platform, unhurt", not riding() and flat(p, out) < 1.2 and abs(p[1] - FLOOR) < 0.3
              and hp() >= hp0 >= 20 and high > 4, (p, out, hp0, hp()))
        stopped = s.until(lambda: (lambda b: b if b["omega"] == 0 else None)(big(wheel)), 30)
        check("2 ...nobody on: the wheel stops with a gondola at the bottom", stopped and abs(stopped["angle"] / 45 - round(stopped["angle"] / 45)) < 0.01, stopped)
        # somebody who left the game up on the wheel comes back in mid-air
        hi = pt(wheel, 9.5, 12, 5.5)
        s.js(f"spawn('Late', {hi[0]}, {hi[1]}, {hi[2]})")
        s.wait(3)
        p = s.js("v3(P.Late.location)")
        check("2 a player who comes back into the game up on the wheel is put on the platform, unhurt", flat(p, out) < 1.2 and abs(p[1] - FLOOR) < 0.3
              and s.js("P.Late.getComponent('minecraft:health').currentValue") >= 20, p)
        s.js("(P.Late.disconnect(), 1)")

        # ------------------------------------------------------------------ 3. the Dolphin Lagoon
        x0, z0, x1, z1 = rect(lagoon)
        wx0, wz0, wx1, wz1 = (min(pt(lagoon, 2, 0, 2)[0], pt(lagoon, 19, 0, 14)[0]), min(pt(lagoon, 2, 0, 2)[2], pt(lagoon, 19, 0, 14)[2]),
                              max(pt(lagoon, 2, 0, 2)[0], pt(lagoon, 19, 0, 14)[0]), max(pt(lagoon, 2, 0, 2)[2], pt(lagoon, 19, 0, 14)[2]))
        track = []
        l0 = big(lagoon)["leaps"]
        for _ in range(20):
            w = s.dbg(f"big where {lagoon['id']}")
            track += [w["d0"][:3], w["d1"][:3]]
            s.wait(0.4)
        xs, ys, zs = zip(*track)
        inside = all(wx0 <= q[0] <= wx1 and wz0 <= q[2] <= wz1 for q in track)
        check("3 the dolphins swim round inside the lagoon's water", inside and max(xs) - min(xs) > 4 and max(zs) - min(zs) > 4, (min(xs), max(xs), min(zs), max(zs), (wx0, wz0, wx1, wz1)))
        check("3 ...they leap out and dive under", max(ys) > GROUND + 0.4 and min(ys) < GROUND - 0.8 and big(lagoon)["leaps"] > l0, (min(ys) - GROUND, max(ys) - GROUND))
        go(pt(lagoon, *B.EXITS[2]))
        s.wait(0.5)
        for _ in range(4):
            s.dbg(f"big ride {lagoon['id']} 0")
            s.wait(1)
            if riding() == IDS["dolphin"]:
                break
        q0 = tester()
        s.wait(2.5)
        q1 = tester()
        eff = s.js("P.Tester.getEffects().map((e) => e.typeId)")
        check("3 ride a dolphin: you swim round with it and can breathe under water", riding() == IDS["dolphin"] and math.dist(q0, q1) > 2
              and any(e.endswith("water_breathing") for e in eff), (riding(), q0, q1, eff))
        hp0 = hp()
        how = get_off()
        s.wait(1.5)
        p = tester()
        exits = [pt(lagoon, *e) for e in B.EXITS]
        check(f"3 ...get off ({how}): on the rim behind a ladder, unhurt", not riding() and min(flat(p, e) for e in exits) < 1.0
              and abs(p[1] - FLOOR) < 0.4 and hp() >= hp0, (p, hp0, hp()))

        # ------------------------------------------------------------------ 4. the bucket and the pad
        j0 = big(pad)["jets"]
        go(pt(bucket, 3.5, 1, 3.5))
        tips0 = big(bucket)["tips"]
        s.dbg(f"big tip {bucket['id']}")
        phases = set()
        t0 = time.time()
        while time.time() - t0 < 20 and not ({"warn", "tip", "pour", "back"} <= phases and big(bucket)["phase"] == "wait"):
            phases.add(big(bucket)["phase"])
            s.wait(0.3)
        bk = big(bucket)
        check("4 the Big Splash Bucket rings, tips, pours and comes back up", {"warn", "tip", "pour", "back"} <= phases and bk["tips"] > tips0
              and bk["phase"] == "wait", (phases, bk))
        check("4 the Splash Pad's jets spray", big(pad)["jets"] > j0 + 10, (j0, big(pad)["jets"]))

        # ------------------------------------------------------------------ 5. guests
        go((0.5, FLOOR, -2.5))
        s.dbg("fast 6")
        seen_ride = None
        t0 = time.time()

        def used(th):
            return th.get("n", 0) > 0 and th.get("cash", 0) >= THING[th["key"]]["ticket"]

        done = set()
        while time.time() - t0 < 300:
            d = dump()
            now = {t["key"]: t for t in d["state"]["things"]}
            info = {k: d["big"].get(str(now[k]["id"]), {}) for k in SITES}
            for key in SITES:
                if key not in done and used(now[key]):
                    done.add(key)
                    print(f"   ({key} used after {time.time() - t0:.0f} s)", flush=True)
            if seen_ride is None:
                rows = s.dbg("where") or []
                riders = [r for r in rows if r[0] == "use" and r[4] == "ride"]
                if riders:
                    gw = s.dbg(f"big where {wheel['id']}")
                    seen_ride = min(math.dist(r[1:4], (g[0], g[1] + B.WHEEL["seat"][1], g[2])) for r in riders for k, g in gw.items() if k.startswith("g"))
            if done == set(SITES) and info["ferris_wheel"]["turns"] >= 1 and info["splash_bucket"]["soaked"] >= 1 and info["dolphin_lagoon"]["cheers"] >= 1:
                break
            s.wait(2)
        for key in SITES:
            check(f"5 guests use the {THING[key]['name']} and pay its ticket", key in done, things()[key])
        b = big(wheel)
        check("5 a guest rides the Ferris wheel all the way round and comes back to its entrance", b["turns"] >= 1, b)
        check("5 ...sitting in a gondola as it goes round", seen_ride is not None and seen_ride < 1.0, seen_ride)
        check("5 guests under the bucket get soaked", big(bucket)["soaked"] >= 1, big(bucket))
        check("5 guests watch the dolphins and cheer when one leaps", big(lagoon)["cheers"] >= 1, big(lagoon))
        s.dbg("fast 1")

        # ------------------------------------------------------------------ 6. a restart
        before = dump()
        counts = {k: len(ents(k)) for k in want}
        s.restart()
        s.cmd("gamerule domobspawning false")
        s.js(f"spawn('Tester', 0.5, {FLOOR}, -2.5)")
        s.wait(8)
        after = dump()
        check("6 after a restart the things are remembered", [t["key"] for t in after["state"]["things"]] == [t["key"] for t in before["state"]["things"]])
        s.wait(4)
        check("6 ...no mob doubled", {k: len(ents(k)) for k in want} == counts == want, ({k: len(ents(k)) for k in want}, counts))
        TH = things()
        wheel = TH["ferris_wheel"]
        w = s.dbg(f"big where {wheel['id']}")
        saved = wheel.get("wheel", 0)
        err = max(math.dist(w[f"g{k}"][:3], pt(wheel, *gondola_at(k, w["angle"]))) for k in range(8))
        # (it was saved where it stood, or while turning; with nobody on it goes on to the next stop)
        kept = abs(w["angle"] - saved) < 0.5 or (abs(w["angle"] / 45 - round(w["angle"] / 45)) < 0.01 and 0 <= (w["angle"] - saved) % 360 <= 45.5)
        check("6 ...the wheel where it was, every gondola back on its pin", kept and err < 0.05, (w["angle"], saved, err))

        # ------------------------------------------------------------------ 7. pack it up
        s.js("clearInv(P.Tester)")
        for key in SITES:
            th = TH[key]
            say = s.dbg(f"packup {th['id']}")
            gone = s.until(lambda: key not in things(), 30)
            check(f"7 the {THING[key]['name']} is packed up", say is None and gone, say)
        s.wait(2)
        for key in SITES:
            th = TH[key]
            t = THING[key]
            x0, z0, x1, z1 = rect(th)
            w, d = t["size"]
            left = s.js(f"notAir({x0}, {FLOOR}, {z0}, {x1}, {GROUND + t['high']}, {z1})", timeout=40)
            grass = count("minecraft:grass_block", x0, GROUND, z0, x1, GROUND, z1)
            dirt = count("minecraft:dirt", x0, GROUND - t["deep"], z0, x1, GROUND - 1, z1) if t["deep"] else 0
            check(f"7 {key}: every block gone, the ground back", left == 0 and grass == w * d and dirt == w * d * t["deep"], (left, grass, dirt))
            check(f"7 {key}: its kit is in the bag", s.js(f"count(P.Tester, 'park:kit_{key}')") == 1)
        check("7 every mob of theirs is gone", all(not ents(k) for k in want), {k: len(ents(k)) for k in want})
        errors = s.park_errors()
        check("7 no content-log errors", not errors, errors[:8])

    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
