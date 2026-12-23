"""Water Park test: a world that was played with the version now installed in the game goes on with the new one.
(Run it BEFORE tools/deploy_park.ps1: the old packs are copied out of the game's development folders. They are kept in
_work/park_installed, and `--again` uses that copy.)

    python tools/server_slot.py tools/test_park_update.py [server-folder] [port] [--again]
"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import park_bds  # noqa: E402
from park_bds import ParkServer  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SERVER, PORT = args[0] if args else "server_animals", int(args[1]) if len(args) > 1 else 19470
OLD = ROOT / "_work" / "park_installed"
GY = park_bds.GROUND
PLACES = [("checkin1", 0, 4, 0), ("baby_pool", -9, 4, 0), ("cafeteria1", 12, 4, 0), ("snack_bar", 24, 4, 0), ("popcorn", 33, 4, 0), ("lemonade", -18, 4, 0),
          ("swimming_pool", -10, -4, 2), ("guard_dog", 5, -4, 2)]
results = []


def check(name, ok, info=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{info}]" if info != "" and (not ok or len(str(info)) < 200) else ""), flush=True)


def main():
    if "--again" not in sys.argv:
        game = Path(os.environ["APPDATA"]) / "Minecraft Bedrock/Users/Shared/games/com.mojang"
        shutil.rmtree(OLD, ignore_errors=True)
        shutil.copytree(game / "development_behavior_packs/WaterPark_BP", OLD / "behavior_pack")
        shutil.copytree(game / "development_resource_packs/WaterPark_RP", OLD / "resource_pack")
    with ParkServer(SERVER, port=PORT, addon=OLD) as s:
        s.area(-50, -50, 50, 50, "park")
        s.js(f"spawn('Tester', 0.5, {GY + 1}, 0.5)")
        s.wait(6)
        st = lambda: s.dump()["state"]
        for key, x, z, f in PLACES:
            got = s.dbg(f"place {key} {x} {GY} {z} {f}")
            check(f"old version: the {key} is placed", isinstance(got, int), got)
        s.until(lambda: all(t["built"] for t in st()["things"]), 90)
        s.cmd("scriptevent park:money 5000")
        s.dbg("fast 4")
        s.until(lambda: sum(t["n"] for t in st()["things"]) > 25, 90)
        s.dbg("fast 1")
        s.dbg("open off")
        s.until(lambda: s.dump()["guests"]["n"] == 0, 120)
        before = st()
        print("  things:", [(t["key"], t["n"], t["cash"]) for t in before["things"]], "dollars", before["money"], flush=True)

        # ---- the new packs, the same world (as the game does it after deploy_park.ps1)
        old_start = park_bds.bds.Server.__enter__

        def start(self):
            for pack, kind, name in (("behavior_pack", "behavior_packs", "WaterPark_BP"), ("resource_pack", "resource_packs", "WaterPark_RP")):
                shutil.rmtree(self.dir / kind / name)
                shutil.copytree(park_bds.ADDON / pack, self.dir / kind / name)
                m = json.loads((park_bds.ADDON / pack / "manifest.json").read_text())["header"]
                f = self.dir / "worlds" / self.world / f"world_{kind}.json"
                refs = json.loads(f.read_text())
                for r in refs:
                    if r["pack_id"] == m["uuid"]:
                        r["version"] = m["version"]
                f.write_text(json.dumps(refs))
            return old_start(self)
        park_bds.bds.Server.__enter__ = start
        try:
            s.restart()
        finally:
            park_bds.bds.Server.__enter__ = old_start
        s.wait(4)
        s.js(f"spawn('Tester', 0.5, {GY + 1}, 0.5)")
        s.wait(8)
        after = st()
        check("new version: the same dollars", after["money"] == before["money"], (before["money"], after["money"]))
        same = lambda a: [(t["id"], t["key"], t["x"], t["y"], t["z"], t["f"], t["n"], t["cash"]) for t in a["things"]]
        check("new version: every thing is still there, with its guests and dollars counted", same(after) == same(before), (same(before), same(after)))
        check("new version: there is a winter park to buy, and none yet", s.dump()["winter"]["lodge"] is None and s.dump()["winter"]["bucks"] == 0, s.dump()["winter"])
        built = s.until(lambda: all(t["built"] for t in st()["things"]), 90)
        check("new version: what had to be built again is ready", built, [t["key"] for t in st()["things"] if not t["built"]])
        s.dbg("open on")
        s.dbg("fast 4")
        n0 = {t["id"]: t["n"] for t in before["things"]}
        used = lambda: [t["key"] for t in st()["things"] if t["n"] > n0[t["id"]]]
        want = {"checkin1", "baby_pool", "cafeteria1", "snack_bar", "popcorn", "swimming_pool", "lemonade"}
        s.until(lambda: want <= set(used()), 200, every=4)
        check("new version: guests come and use everything, the old food stands too", want <= set(used()), used())
        s.dbg("fast 1")
        m0, stand = st()["money"], next(t for t in before["things"] if t["key"] == "snack_bar")
        no = s.dbg(f"packup {stand['id']}")
        gone = s.until(lambda: not any(t["key"] == "snack_bar" for t in st()["things"]), 30)
        check("new version: an old stand can still be packed up", no is None and gone, no)
        for key in ("hotel1", "lodge1", "lightspeed", "deep_sea"):
            no = s.dbg(f"buy {key}")
            print(f"  buy {key}: {no}", flush=True)
        errors = s.park_errors()
        check("no content-log errors", not errors, errors[:6])
    bad = [name for name, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    for name in bad:
        print("  FAILED:", name)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
