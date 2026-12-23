"""Water Park tests: the winter park's rules (scripts/winter.js, winter_land.js and the zone in guests, kits, desk, build):
the Lodge and its snow, Winter Bucks, snowflakes, winter guests, and that the water park next to it does not notice.
Plain boxes stand in for the rides (tools/park/things/winter_stub.py).

    python tools/server_slot.py tools/test_park_winter.py [server-folder] [port] [parts]      parts: 1 to 8, all if left out

    1  where the Lodge may go; what it costs; the snow is laid, the Lodge built, the welcome present given (once)
    2  winter things only on the snow, water things only off it
    3  winter guests come in winter clothes, pay in W$ and go home; the water park's go on as before; nobody changes parks
    4  the shop: W$ and snowflakes, never dollars; a better Lodge; the free hill when nothing is left
    5  robbers never touch the W$
    6  packing up: not while winter things stand; then the snow melts, not a block is left, and the W$ stay
    7  a restart in the middle of the snow, and in the middle of melting: the builders go on
    8  on wild ground: a hill, trees, a pond and a pit become one flat snowy square
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import park_bds  # noqa: E402
from park_bds import ParkServer  # noqa: E402
from park import people, winter_gen as W  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
args = sys.argv[1:]
SERVER = args[0] if args else "server_water"
PORT = int(args[1]) if len(args) > 1 else 19450
PARTS = args[2:] or list("12345678")
ADDON = ROOT / "_work" / "park_winter"
GY = park_bds.GROUND
N = W.WINTER
H = N["HALF"]
CX, CZ = 112, 0
results = []


def check(name, ok, info=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{info}]" if info != "" and (not ok or len(str(info)) < 160) else ""), flush=True)
    return ok


def main():
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,security,winter_lodge_stub,winter_stub", "--addon", str(ADDON)], capture_output=True, text=True)
    if out.returncode:
        print(out.stdout, out.stderr)
        return 1
    with ParkServer(SERVER, port=PORT, addon=ADDON) as s:
        s.area(-20, -20, 40, 40, "park")
        s.area(CX - H - 9, CZ - H - 9, CX + H + 9, CZ + H + 9, "snow")
        s.js(f"spawn('Tester', 0.5, {GY + 1}, 0.5)")
        s.wait(5)
        s.until(lambda: s.js("count(P.Tester, 'park:kit_checkin1')"), 45)

        def st():
            return s.dump()["state"]

        def win():
            return s.dump()["winter"]

        def place(key, x, z, f=0, wait=True):
            got = s.dbg(f"place {key} {x} {GY} {z} {f}")
            if wait and isinstance(got, int):
                s.until(lambda: any(t["id"] == got and t["built"] for t in st()["things"]), 60)
            return got

        def snow():
            y = (win()["square"] or {"y": GY})["y"]                         # (between hills the builders may choose a higher floor)
            return s.js(f"countBlocks('minecraft:snow', {CX - H - 8}, {y}, {CZ - H - 8}, {CX + H + 8}, {y}, {CZ + H + 8})", timeout=60)

        def lodge_built(seconds=90):
            return s.until(lambda: next((t for t in st()["things"] if t["key"].startswith("lodge") and t["built"]), None), seconds)

        if "8" in PARTS and len(PARTS) == 1:
            s.cmd(f"fill {CX + 10} {GY + 1} {CZ + 5} {CX + 24} {GY + 5} {CZ + 20} minecraft:dirt")
            s.cmd(f"fill {CX + 13} {GY + 6} {CZ + 8} {CX + 20} {GY + 8} {CZ + 16} minecraft:grass_block")
            s.cmd(f"fill {CX + 16} {GY + 9} {CZ + 10} {CX + 16} {GY + 14} {CZ + 10} minecraft:oak_log")
            s.cmd(f"fill {CX + 14} {GY + 13} {CZ + 8} {CX + 18} {GY + 16} {CZ + 12} minecraft:oak_leaves")
            s.cmd(f"fill {CX - 30} {GY} {CZ - 30} {CX - 18} {GY} {CZ - 20} minecraft:water")
            s.cmd(f"fill {CX - 30} {GY - 2} {CZ + 20} {CX - 25} {GY} {CZ + 26} minecraft:air")
            s.cmd(f"fill {CX + H - 3} {GY + 1} {CZ - 20} {CX + H + 9} {GY + 6} {CZ - 5} minecraft:dirt")
        place("checkin1", 0, 4)
        place("baby_pool", -9, 4)
        s.js("(clearInv(P.Tester), 1)")

        # ---- 1
        no = s.dbg(f"can lodge1 {CX - 80} {GY} {CZ} 0")
        check("1 not on top of the water park", not no["ok"] and "in the way" in no["why"], no)
        no = s.dbg("buy lodge1")
        check("1 the kit needs four stars", no and "4 stars" in no, no)
        no = s.dbg(f"can tube_hill {CX} {GY} {CZ} 0")
        check("1 no winter ride without the Lodge", not no["ok"] and "Lodge first" in no["why"], no)
        s.js(f"(P.Tester.teleport({{x:{CX - 5},y:{GY + 1},z:{CZ - 6}}}), 1)")
        money = st()["money"]
        got = place("lodge1", CX, CZ, wait=False)
        lodge = lodge_built()
        check("1 the Lodge is built", isinstance(got, int) and lodge, (got, s.dump()["winterland"]))
        w = win()
        q = w["square"]
        check("1 its square reaches as far as planned each way from the entrance", q and (q["x0"], q["x1"], q["z0"], q["z1"]) == (CX - H, CX + H, CZ - H, CZ + H), q)
        n = snow()
        check("1 the square is all snow, and nothing outside it", n == (2 * H + 1) ** 2 - 15 * 13, n)
        check("1 W$100 to start with, and a free Tumble Tube Hill", w["bucks"] == 100 and s.js("count(P.Tester, 'park:kit_tube_hill')") == 1, (w["bucks"], s.js("inv(P.Tester)")))
        check("1 no dollars were touched, no stars came", st()["money"] == money and s.dump()["park"]["stars"] == 1, st()["money"])
        no = s.dbg(f"can lodge1 {CX} {GY} {CZ + 90} 0")
        check("1 only one winter park", not no["ok"] and "already has" in no["why"], no)

        # ---- 2
        no = s.dbg(f"can sprinkler {CX - 20} {GY} {CZ - 12} 0")
        check("2 no Sprinkler in the snow", not no["ok"] and "snow" in no["why"], no)
        no = s.dbg(f"can tube_hill 12 {GY} 4 0")
        check("2 no Tube Hill in the water park", not no["ok"] and "on the snow" in no["why"], no)
        yes = s.dbg(f"can tube_hill {CX - 20} {GY} {CZ - 12} 0")
        check("2 the Tube Hill fits on the snow", yes["ok"], yes)

        # ---- 3
        if "3" in PARTS:
            s.wait(6)
            check("3 nobody comes to an empty valley", s.dump()["guests"]["winter"] == 0 and "Tube Hill" in s.dbg("wintertip")[0], s.dbg("wintertip"))
            place("tube_hill", CX - 20, CZ - 12)
            check("3 the first snowflake", win()["flakes"] == 1, win())
            s.dbg("fast 6")
            came = s.until(lambda: s.dump()["guests"]["winter"] >= 3, 60)
            check("3 winter guests come", came, s.dump()["guests"])
            looks = s.js(f"ow.getEntities({{type:'park:guest',location:{{x:{CX},y:{GY},z:{CZ}}},maxDistance:60}}).map(e=>e.getProperty('park:look'))")
            check("3 ...in winter clothes", looks and all(k in people.WINTER_KIDS + people.WINTER_GROWN_UPS for k in looks), looks)
            warm = s.until(lambda: s.js(f"ow.getEntities({{type:'park:guest',location:{{x:0,y:{GY},z:0}},maxDistance:50}}).map(e=>e.getProperty('park:look'))"), 60)
            check("3 the water park's guests are still in swimming things", warm and all(k in people.KIDS + people.GROWN_UPS for k in warm), warm)
            paid = s.until(lambda: next((t for t in st()["things"] if t["key"] == "tube_hill" and t["n"] >= 2), None), 90)
            check("3 they ride and pay", paid and paid["cash"] == 2 * paid["n"], paid)
            w, a = win(), st()
            site = next(t for t in a["things"] if t["key"] == "lodge1")
            others = sum(t["cash"] for t in a["things"] if t["key"] in ("checkin1", "baby_pool"))
            check("3 every W$ is in the winter purse", w["bucks"] - 100 >= site["cash"] >= 9 and w["bucks"] - 100 == w["earned"] - 100, (w["bucks"], w["earned"], site["cash"]))
            check("3 every dollar in the other one", a["money"] - money == others and others > 0, (money, a["money"], others))
            s.dbg("fast 1"), s.dbg("wintershut")
            gone = s.until(lambda: s.dump()["guests"]["winter"] == 0, 120)
            check("3 with the valley closed they all find the way out", gone, s.dump()["guests"])
            check("3 ...and the water park is still open", s.dump()["guests"]["n"] > 0)
            s.dbg("wintershut off")

        # ---- 4
        if "4" in PARTS:
            s.dbg("wintershut")
            s.until(lambda: s.dump()["guests"]["winter"] == 0, 120)
            for t in [t for t in st()["things"] if t["key"] == "tube_hill"]:
                s.dbg(f"packup {t['id']}")
            s.wait(4)
            s.js("(clearInv(P.Tester), 1)")
            s.cmd(f"scriptevent park:bucks {30 - win()['bucks']}")
            s.dbg("open off")
            s.until(lambda: s.dump()["guests"]["n"] == 0, 120)
            check("4 with no ride and W$30 the first hill is free", s.dbg("wintertip")[1] is True and win()["bucks"] == 30, (s.dbg("wintertip"), win()["bucks"]))
            m0 = st()["money"]
            no = s.dbg("buy tube_hill")
            check("4 too few Winter Bucks", no and "Not enough Winter Bucks" in no and "W$60" in no, no)
            s.cmd("scriptevent park:bucks 70")
            check("4 the Tumble Tube Hill for W$60", s.dbg("buy tube_hill") is None and win()["bucks"] == 40 and s.js("count(P.Tester, 'park:kit_tube_hill')") == 1, win()["bucks"])
            no = s.dbg("buy snowman_yard")
            check("4 the Snowman Yard needs a snowflake", no and "1 snowflake" in no and "snowflakes" not in no, no)
            check("4 no free hill while a kit is in the bag", s.dbg("wintertip")[1] is False)
            no = s.dbg("upgrade " + str(lodge["id"]))
            check("4 a better Lodge costs Winter Bucks", no and "Not enough Winter Bucks" in no, no)
            s.cmd("scriptevent park:bucks 400")
            no = s.dbg("upgrade " + str(lodge["id"]))
            up = s.until(lambda: next((t for t in st()["things"] if t["key"] == "lodge2" and t["built"]), None), 60)
            check("4 the Ski Lodge for W$400", no is None and up and win()["bucks"] == 40, (no, win()["bucks"]))
            n = snow()
            check("4 ...round the same entrance, with snow all round it", win()["square"]["cx"] == CX and win()["square"]["cz"] == CZ and n == (2 * H + 1) ** 2 - 19 * 15, (win()["square"], n))
            check("4 not one dollar was spent", st()["money"] == m0, (m0, st()["money"]))
            s.dbg("open on"), s.dbg("wintershut off")

        # ---- 5
        if "5" in PARTS:
            s.js("(P.Tester.teleport({x:0.5,y:%d,z:-30.5}), 1)" % (GY + 1))
            s.cmd("scriptevent park:money 1000")
            b0, m0 = win()["bucks"], st()["money"]
            s.until(lambda: s.dbg("raid robber") == 1, 60, every=2)
            took = s.until(lambda: st()["money"] < m0 * 0.7, 90, every=0.5)
            check("5 a robber takes dollars and leaves the Winter Bucks", took and win()["bucks"] >= b0, (m0, st()["money"], b0, win()["bucks"]))
            s.dbg("raid off")

        # ---- 6
        if "6" in PARTS or "7" in PARTS:
            s.js(f"(P.Tester.teleport({{x:{CX - 5},y:{GY + 1},z:{CZ - 6}}}), 1)")
            s.wait(2)
            s.dbg("wintershut")
            site = next(t for t in st()["things"] if t["key"].startswith("lodge"))
            if "6" in PARTS:
                if not any(t["key"] == "singing_pine" for t in st()["things"]):
                    place("singing_pine", CX + 20, CZ - 12)
                no = s.dbg(f"packup {site['id']}")
                check("6 the Lodge stays while winter things stand", no and "other winter things first" in no, no)
                for t in [t for t in st()["things"] if t["key"] in ("singing_pine", "tube_hill")]:
                    s.dbg(f"packup {t['id']}")
                s.until(lambda: not any(t["key"] in ("singing_pine", "tube_hill") for t in st()["things"]), 30)
                b0 = win()["bucks"]
                no = s.dbg(f"packup {site['id']}")
                gone = s.until(lambda: not any(t["key"].startswith("lodge") for t in st()["things"]) and not s.dump()["winterland"]["melt"], 60)
                check("6 the Lodge is packed up and the snow melts", no is None and gone, (no, s.dump()["winterland"]))
                s.wait(2)
                check("6 no snow is left", snow() == 0, snow())
                n = s.js(f"countBlocks('minecraft:grass_block', {CX - H}, {GY}, {CZ - H}, {CX + H}, {GY}, {CZ + H})", timeout=60)
                check("6 it is all grass again", n == (2 * H + 1) ** 2, n)
                check("6 the Winter Bucks are kept", win()["bucks"] == b0 and win()["lodge"] is None, (b0, win()["bucks"]))
                b0 = win()["bucks"]
                place("lodge1", CX, CZ, wait=False)
                again = lodge_built()
                check("6 built again: no second present", again and win()["bucks"] == b0, win()["bucks"])

        # ---- 7
        if "7" in PARTS:
            site = next(t for t in st()["things"] if t["key"].startswith("lodge"))
            s.dbg(f"packup {site['id']}")
            s.until(lambda: s.dump()["winterland"]["melt"], 60, every=0.1)
            s.restart()
            s.wait(4)
            s.js(f"spawn('Tester', {CX - 5}.5, {GY + 1}, {CZ - 6}.5)")
            done = s.until(lambda: not s.dump()["winterland"]["melt"], 60)
            s.wait(2)
            check("7 closed while the snow melted: it goes on melting", done and snow() == 0, (s.dump()["winterland"], snow()))
            s.dbg(f"place lodge1 {CX} {GY} {CZ} 0")
            s.until(lambda: s.dump()["winterland"]["land"], 60, every=0.1)
            s.restart()
            s.wait(4)
            s.js(f"spawn('Tester', {CX - 5}.5, {GY + 1}, {CZ - 6}.5)")
            ok = lodge_built(90)
            check("7 closed while the snow fell: the builders finish the Lodge", ok and snow() == (2 * H + 1) ** 2 - 15 * 13, (s.dump()["winterland"], snow()))
        # ---- 8 (on its own: python tools/test_park_winter.py server_water 19450 8)
        if "8" in PARTS and len(PARTS) == 1:
            y = win()["square"]["y"]
            n = s.js(f"countBlocks('minecraft:snow', {CX - H}, {y}, {CZ - H}, {CX + H}, {y}, {CZ + H})", timeout=60)
            check("8 hill, trees, pond and pit are one flat snowy square", n == (2 * H + 1) ** 2 - 15 * 13, (n, y))
            for id_ in ("minecraft:dirt", "minecraft:grass_block", "minecraft:oak_log", "minecraft:oak_leaves", "minecraft:water", "minecraft:flowing_water"):
                n = s.js(f"countBlocks('{id_}', {CX - H}, {y + 1}, {CZ - H}, {CX + H}, {y + 18}, {CZ + H})", timeout=60)
                check(f"8 ...and no {id_[10:]} left above it", n == 0, n)
        errors = s.park_errors()
        check("no content-log errors", not errors, errors[:6])
    bad = [name for name, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    for name in bad:
        print("  FAILED:", name)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
