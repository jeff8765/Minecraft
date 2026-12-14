"""Load a COPY of a real Fishing Shack world on a test server, to look at how a change lands in a world that
already has a shack, workers and boats (the real world is only read, never changed).

    from ocean_real_copy import RealCopy, newest_world
    with RealCopy(newest_world()) as s:
        site = s.dump(player="")["shack"]["site"]
        ...

The copy gets the add-on from OceanAddon/ as it is now, the test pack (simulated players, /scriptevent oceant:js)
and the Beta APIs experiment. Worlds live in
    %APPDATA%\\Minecraft Bedrock\\Users\\<id>\\games\\com.mojang\\minecraftWorlds\\<folder>

Usage as a script (prints the shack, the crew and where the Crew Boat would wait):
    python tools/ocean_real_copy.py [server-folder] [port]
"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bds  # noqa: E402
import leveldat  # noqa: E402
from ocean_bds import OceanServer, ADDON, TEST_PACK  # noqa: E402

BP_UUID = json.loads((ADDON / "behavior_pack" / "manifest.json").read_text())["header"]["uuid"]


def real_worlds():
    """Every real world that has the Fishing Shack behavior pack, newest first: [(folder, name, modified)]."""
    out = []
    base = Path(os.environ["APPDATA"]) / "Minecraft Bedrock" / "Users"
    for user in base.iterdir():
        worlds = user / "games" / "com.mojang" / "minecraftWorlds"
        if not worlds.is_dir():
            continue
        for d in worlds.iterdir():
            try:
                if BP_UUID not in (d / "world_behavior_packs.json").read_text():
                    continue
                name = (d / "levelname.txt").read_text(errors="replace").strip()
                out.append((d, name, (d / "level.dat").stat().st_mtime))
            except OSError:
                continue
    return sorted(out, key=lambda t: -t[2])


def newest_world():
    worlds = real_worlds()
    if not worlds:
        raise RuntimeError("no real world with the Fishing Shack add-on found")
    return worlds[0][0]


class RealCopy(OceanServer):
    def __init__(self, source, server="server_villages", port=19490, deepsea=False):
        super().__init__(server=server, world="OceanRealCopy", port=port, flat=False, deepsea=deepsea)
        self.source = Path(source)

    def setup(self):
        super().setup()                                   # the packs, an empty world folder, server.properties
        world = self.dir / "worlds" / self.world
        keep = {p.name: p.read_text() for p in world.glob("world_*_packs.json")}
        shutil.rmtree(world)
        shutil.copytree(self.source, world)
        for name, text in keep.items():                   # our packs + the test pack instead of the world's own list
            (world / name).write_text(text)
        leveldat.enable_beta_apis(world / "level.dat")

    def __enter__(self):
        out = bds.Server.__enter__(self)                  # (one start: the world and its level.dat are there already)
        self.deep_sea(self.deepsea)                       # (nobody is in the world yet: nothing has been dug)
        return out


if __name__ == "__main__":
    args = sys.argv[1:]
    src = newest_world()
    print("copy of:", src)
    with RealCopy(src, server=args[0] if args else "server_villages", port=int(args[1]) if len(args) > 1 else 19490) as s:
        s.cmd("scriptevent ocean:shack auto off")
        d = s.dump(player="")
        site = d["shack"]["site"]
        print("shack:", site)
        print("upgrades:", d["state"]["upgrades"], "money:", d["state"]["money"])
        print("crew:", [(r["name"], r.get("tool"), r.get("place"), r["mode"]) for r in d["workers"]["list"]])
        if site:
            sp = d["shack"]["spots"]["arrive"]
            s.cmd(f"tickingarea add circle {int(sp['x'])} 0 {int(sp['z'])} 4 shackcopy")
            s.wait(8)
            s.js(f"spawn('Tester', {sp['x']}, {sp['y']}, {sp['z']}, 'Creative')")
            s.wait(5)
            for line in s.script("ocean:debug", "workers plan Tester", timeout=20):
                print("crew boat plan:", line)
        print("errors:", s.ocean_errors()[:10])
