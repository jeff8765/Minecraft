"""Test server for the Ant Colony add-on: a flat throw-away world with Beta APIs on, so tests can
use GameTest simulated players (a dedicated server has no real player).

    with AntServer() as s:
        s.js("spawn('Tester', 0.5, -60, 0.5)")       # run a script snippet, get its value back
        s.js("P.Tester.getProperty('ants:type')")

Reuses an existing server folder (new copies of bedrock_server.exe make Windows Firewall ask again).
"""
import json
import re
import shutil
import time
from pathlib import Path

import bds
import leveldat

ROOT = Path(__file__).resolve().parent.parent
# The Bedrock test servers live in the real project folder (this file may be running from a working copy).
SERVERS = Path(r"C:\Users\jeffr\Downloads\Minecraft")
ADDON = ROOT / "AntAddon"
TEST_PACK = ROOT / "tools" / "test_pack_ants"
GROUND = -61           # top grass block of the flat test world; you stand at GROUND + 1
FLOOR = GROUND + 1


class AntServer(bds.Server):
    def __init__(self, server="server_cow", world="AntTest", port=19350, flat=True):
        """server: name of an existing server folder in the project (server_cow, server_stone, ...)."""
        super().__init__(SERVERS / server, world=world, port=port)
        self.flat = flat
        self.level_dat = None

    def setup(self):
        packs = [("behavior_pack", "behavior_packs", "AntColony_BP"), ("resource_pack", "resource_packs", "AntColony_RP")]
        for pack, kind, name in packs:
            dest = self.dir / kind / name
            shutil.rmtree(dest, ignore_errors=True)
            shutil.copytree(ADDON / pack, dest)
        test_dest = self.dir / "behavior_packs" / "AntColony_TEST"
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
            leveldat.set_values(path, {"Generator": 2})
        self.level_dat = path.read_bytes()
        self.log.clear()
        return super().__enter__()

    def js(self, code, timeout=30):
        """Run a script snippet in the test pack; returns its value (parsed JSON) or raises."""
        code = "(" + " ".join(line.strip() for line in code.strip().splitlines()) + ")"  # a leading [ confuses the console
        lines = self.script("antt:js", code, timeout=timeout)
        for line in lines:
            if line.startswith("= "):
                return json.loads(line[2:])
            if line.startswith("ERR"):
                raise RuntimeError(f"{line}\n  in: {code[:300]}")
        raise RuntimeError(f"no answer to: {code[:300]} (got {lines})")

    def wait(self, seconds):
        time.sleep(seconds)

    def dump(self, player="Tester"):
        """Everything the add-on's own scripts know about a player (points, colony, jobs...), as a dict.
        (The test pack can't read the add-on's saved values itself: they are private to each pack.)"""
        for line in self.script("ants:debug", f"dump {player}", timeout=20):
            if line.startswith("= "):
                return json.loads(line[2:])
        raise RuntimeError("no dump")

    def hill(self, x0=80, z0=80, top=-48, size=40):
        """A thick block of dirt with grass on top to dig a nest into (the flat world is only 4 deep).
        Returns (x, y, z) of a good place to stand: near one edge, in the middle, facing +z into the hill."""
        self.cmd(f"tickingarea add {x0} 0 {z0} {x0 + size - 1} 0 {z0 + size - 1} hill")
        self.wait(3)
        self.cmd(f"fill {x0} -60 {z0} {x0 + size - 1} {top - 1} {z0 + size - 1} dirt")
        self.cmd(f"fill {x0} {top} {z0} {x0 + size - 1} {top} {z0 + size - 1} grass_block")
        return x0 + size // 2, top + 1, z0 + 4

    def colony(self, name="Tester", kind="weaver", hill=None):
        """A simulated player who is an ant with a freshly dug nest on the hill. Returns the dump.
        The player stands at the nest exit looking +z; the royal chamber is 11 blocks ahead, 7 down."""
        x, y, z = hill or self.hill()
        self.js(f"spawn('{name}', {x + 0.5}, {y}, {z + 0.5})")
        self.wait(2)
        self.js(f"P.{name}.setRotation({{x: 0, y: 0}})")
        self.cmd(f"scriptevent ants:become {kind} {name}")
        self.wait(2)
        self.cmd(f"scriptevent ants:colony found {name}")
        self.wait(3)
        return self.dump(name)

    def ant_errors(self):
        """Content-log errors/warnings that mention our packs."""
        bad = []
        for line in self.log:
            if "@@" in line or not ("ERROR" in line or "WARN" in line):
                continue
            low = line.lower()
            if "allow list" in low or "allowlist" in low:
                continue
            if "ants" in low or "antcolony" in low or "[scripting]" in low or "player.json" in low or "[json]" in low:
                bad.append(line)
        return bad
