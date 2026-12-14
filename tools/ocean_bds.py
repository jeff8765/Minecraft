"""Test server for the Fishing Shack (ocean) add-on: a throw-away world with Beta APIs on, so tests can
use GameTest simulated players (a dedicated server has no real player).

    with OceanServer() as s:
        s.js("spawn('Tester', 0.5, -60, 0.5)")       # run a script snippet, get its value back
        s.dump()                                      # everything the add-on's scripts know (JSON)
        s.sea()                                       # a pool of sea water on the flat world to fish in

Reuses an existing server folder (new copies of bedrock_server.exe make Windows Firewall ask again).
Before starting one, count running bedrock_server.exe processes: more than two at once slows the ticks.
"""
import json
import re
import shutil
import time
from pathlib import Path

import bds
import leveldat

ROOT = Path(__file__).resolve().parent.parent
# The Bedrock test servers live in the real project folder.
SERVERS = Path(r"C:\Users\jeffr\Downloads\Minecraft")
ADDON = ROOT / "OceanAddon"
TEST_PACK = ROOT / "tools" / "test_pack_ocean"
FLAT_OCEAN = (b'{"biome_id":0,"block_layers":[{"block_name":"minecraft:bedrock","count":1},{"block_name":"minecraft:dirt",'
              b'"count":2},{"block_name":"minecraft:grass_block","count":1}],"encoding_version":6,"preset_id":null,'
              b'"structure_options":null,"world_version":"version.post_1_18"}\n')
GROUND = -61           # top grass block of the flat test world; you stand at GROUND + 1
FLOOR = GROUND + 1


class OceanServer(bds.Server):
    def __init__(self, server="server_water", world="OceanTest", port=19450, flat=True, seed="20261203", deepsea=False):
        """server: name of an existing server folder in the project (server_water, server_animals, ...).
        deepsea: let the add-on dig the sea deeper around players (scripts/deepsea.js). Off in tests unless asked
        for: the flat test world is all "ocean", and a test sea that sinks under a test's feet breaks it."""
        super().__init__(SERVERS / server, world=world, port=port, seed=seed)
        self.flat = flat
        self.deepsea = deepsea
        self.level_dat = None

    def setup(self):
        packs = [("behavior_pack", "behavior_packs", "FishingShack_BP"), ("resource_pack", "resource_packs", "FishingShack_RP")]
        for pack, kind, name in packs:
            dest = self.dir / kind / name
            shutil.rmtree(dest, ignore_errors=True)
            shutil.copytree(ADDON / pack, dest)
        test_dest = self.dir / "behavior_packs" / "FishingShack_TEST"
        shutil.rmtree(test_dest, ignore_errors=True)
        shutil.copytree(TEST_PACK, test_dest)
        world = self.dir / "worlds" / self.world
        shutil.rmtree(world, ignore_errors=True)
        world.mkdir(parents=True)

        def ref(path):
            m = json.loads(path.read_text())
            return {"pack_id": m["header"]["uuid"], "version": m["header"]["version"]}
        (world / "world_behavior_packs.json").write_text(json.dumps(
            [ref(ADDON / "behavior_pack" / "manifest.json"), ref(TEST_PACK / "manifest.json")]))
        (world / "world_resource_packs.json").write_text(json.dumps([ref(ADDON / "resource_pack" / "manifest.json")]))
        if self.level_dat:
            (world / "level.dat").write_bytes(self.level_dat)
        props = (self.dir / "server.properties").read_text()
        settings = {
            "level-name": self.world, "level-seed": self.seed, "server-port": str(self.port),
            "server-portv6": str(self.port + 1), "enable-lan-visibility": "false", "allow-cheats": "true",
            "content-log-console-output-enabled": "true", "content-log-file-enabled": "true", "online-mode": "true",
        }
        for k, v in settings.items():
            props = re.sub(rf"^{k}=.*$", f"{k}={v}", props, flags=re.M)
        (self.dir / "server.properties").write_text(props)

    def __enter__(self):
        # first start: let the server write a level.dat, then switch on Beta APIs (and flat ground) in it
        super().__enter__()
        super().__exit__(None, None, None)
        path = self.dir / "worlds" / self.world / "level.dat"
        leveldat.enable_beta_apis(path)
        if self.flat:
            # flat ground, and all of it the Ocean biome, so the test sea counts as the sea (biome 0 = ocean)
            leveldat.set_values(path, {"Generator": 2, "FlatWorldLayers": FLAT_OCEAN})
        self.level_dat = path.read_bytes()
        self.log.clear()
        out = super().__enter__()
        self.cmd("gamerule domobspawning false")      # no zombies, drowned or squid wandering into the tests
        self.deep_sea(self.deepsea)
        return out

    def deep_sea(self, on):
        """Switch the deep-sea digging on or off, and with it the wild sea gardens that grow by themselves as the
        sea is explored (both are saved in the world; tests that want a garden build it with a command)."""
        self.script("ocean:wildgarden", "auto on" if on else "auto off", timeout=15)
        return self.script("ocean:deepsea", "on" if on else "off", timeout=15)

    def js(self, code, timeout=30):
        """Run a script snippet in the test pack; returns its value (parsed JSON) or raises.
        Keep snippets short (about 300 characters at most: longer console lines are dropped)."""
        code = "(" + " ".join(line.strip() for line in code.strip().splitlines()) + ")"  # a leading [ confuses the console
        lines = self.script("oceant:js", code, timeout=timeout)
        for line in lines:
            if line.startswith("= "):
                return json.loads(line[2:])
            if line.startswith("ERR"):
                raise RuntimeError(f"{line}\n  in: {code[:300]}")
        tail = "\n    ".join(self.log[-12:])
        raise RuntimeError(f"no answer to: {code[:300]} (got {lines})\n  last server lines:\n    {tail}")

    def wait(self, seconds):
        time.sleep(seconds)

    def dump(self, player="Tester"):
        """Everything the add-on's own scripts know (shack, money, upgrades, catches...), as a dict.
        (The test pack can't read the add-on's saved values itself: they are private to each pack.)"""
        for line in self.script("ocean:debug", f"dump {player}", timeout=20):
            if line.startswith("= "):
                return json.loads(line[2:])
        raise RuntimeError("no dump")

    def area(self, x0, z0, x1, z1, name):
        """Keep a box loaded and ticking (simulated players do not keep chunks ticking)."""
        ok, text = self.cmd(f"tickingarea add {x0} 0 {z0} {x1} 0 {z1} {name}")
        self.wait(3)
        return ok

    def sea(self, x0=40, z0=40, size=48, depth=10, top=-50, shore=12):
        """A square of deep sea water on the flat world with a sandy shore along its west side (x0 .. x0 + shore - 1).
        The water's surface is at y = top; the sea floor is depth blocks below. Returns the shore's middle (x, y, z),
        where a player stands at the water's edge looking east (+x) over the sea."""
        self.area(x0, z0, x0 + size - 1, z0 + size - 1, "sea")
        self.cmd(f"fill {x0} -60 {z0} {x0 + size - 1} {top - depth - 1} {z0 + size - 1} stone")
        self.cmd(f"fill {x0} {top - depth} {z0} {x0 + size - 1} {top - depth} {z0 + size - 1} sand")
        # the shore: a strip of sand up to one above the water
        self.cmd(f"fill {x0} {top - depth + 1} {z0} {x0 + shore - 1} {top + 1} {z0 + size - 1} sand")
        # the sea: water to the surface, in slices (one fill may change 32768 blocks at most)
        for y in range(top - depth + 1, top + 1):
            self.cmd(f"fill {x0 + shore} {y} {z0} {x0 + size - 1} {y} {z0 + size - 1} water")
        return x0 + shore - 1, top + 2, z0 + size // 2

    def ocean_errors(self):
        """Content-log errors/warnings that mention our packs."""
        bad = []
        for line in self.log:
            if "@@" in line or not ("ERROR" in line or "WARN" in line):
                continue
            low = line.lower()
            if "allow list" in low or "allowlist" in low:
                continue
            if "ocean" in low or "fishingshack" in low or "[scripting]" in low or "[json]" in low or "[blocks]" in low \
                    or "[items]" in low or "[recipes]" in low or "[entity]" in low or "[molang]" in low:
                bad.append(line)
        return bad
