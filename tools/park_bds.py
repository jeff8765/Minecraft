"""Test server for the Water Park add-on (ParkAddon): a throw-away flat world with Beta APIs on, so tests can use
GameTest simulated players (a dedicated server has no real player).

    with ParkServer() as s:
        s.js("spawn('Tester', 0.5, -60, 0.5)")       # run a script snippet, get its value back
        s.dump()                                      # everything the add-on's scripts know (JSON)
        s.dbg("buy sprinkler")                        # /scriptevent park:debug ... -> its answer

Reuses an existing server folder (new copies of bedrock_server.exe make Windows Firewall ask again).
Before starting one, count running bedrock_server.exe processes: more than two at once slows the ticks.
The flat world's top grass block is at y GROUND; you stand at FLOOR.
"""
import json
import msvcrt
import re
import shutil
import time
from pathlib import Path

import bds
import leveldat

ROOT = Path(__file__).resolve().parent.parent
SERVERS = Path(r"C:\Users\jeffr\Downloads\Minecraft")
ADDON = ROOT / "ParkAddon"
TEST_PACK = ROOT / "tools" / "test_pack_park"
FLAT = (b'{"biome_id":1,"block_layers":[{"block_name":"minecraft:bedrock","count":1},{"block_name":"minecraft:dirt",'
        b'"count":2},{"block_name":"minecraft:grass_block","count":1}],"encoding_version":6,"preset_id":null,'
        b'"structure_options":null,"world_version":"version.post_1_18"}\n')
GROUND = -61           # top grass block of the flat test world; you stand at GROUND + 1
FLOOR = GROUND + 1
# ParkServer(deep=True): a flat world with thicker ground, for things that dig down more than 2 blocks
DEEP_FLAT = (b'{"biome_id":1,"block_layers":[{"block_name":"minecraft:bedrock","count":1},{"block_name":"minecraft:stone",'
             b'"count":8},{"block_name":"minecraft:dirt","count":2},{"block_name":"minecraft:grass_block","count":1}],'
             b'"encoding_version":6,"preset_id":null,"structure_options":null,"world_version":"version.post_1_18"}\n')
DEEP_GROUND = -53


class ParkServer(bds.Server):
    def __init__(self, server="server_water", world="ParkTest", port=19450, flat=True, seed="20261220", addon=None, deep=False,
                 robbers=False):
        """server: name of an existing server folder in the project (server_water, server_animals, ...).
        addon: a private copy of the add-on to test (made by make_park.py --addon); ParkAddon if left out.
        robbers: False = no robbers and no sneaks come by themselves (they would take half the dollars in the
        middle of a test of something else); the world remembers it over a restart."""
        super().__init__(SERVERS / server, world=world, port=port, seed=seed)
        self.addon = Path(addon).resolve() if addon else ADDON
        self.flat = flat
        self.deep = deep
        self.robbers = robbers
        self.level_dat = None

    def setup(self):
        packs = [("behavior_pack", "behavior_packs", "WaterPark_BP"), ("resource_pack", "resource_packs", "WaterPark_RP")]
        for pack, kind, name in packs:
            dest = self.dir / kind / name
            shutil.rmtree(dest, ignore_errors=True)
            shutil.copytree(self.addon / pack, dest)
        test_dest = self.dir / "behavior_packs" / "WaterPark_TEST"
        shutil.rmtree(test_dest, ignore_errors=True)
        shutil.copytree(TEST_PACK, test_dest)
        world = self.dir / "worlds" / self.world
        shutil.rmtree(world, ignore_errors=True)
        world.mkdir(parents=True)

        def ref(path):
            m = json.loads(path.read_text())
            return {"pack_id": m["header"]["uuid"], "version": m["header"]["version"]}
        (world / "world_behavior_packs.json").write_text(json.dumps(
            [ref(self.addon / "behavior_pack" / "manifest.json"), ref(TEST_PACK / "manifest.json")]))
        (world / "world_resource_packs.json").write_text(json.dumps([ref(self.addon / "resource_pack" / "manifest.json")]))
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

    def lock(self):
        """Two tests must not use the same server folder at once: wait until the other one is done."""
        folder = SERVERS / "_work" / "server_slots"
        folder.mkdir(parents=True, exist_ok=True)
        self.locked = open(folder / f"{self.dir.name}.lock", "a+")
        told = False
        while True:
            try:
                self.locked.seek(0)
                msvcrt.locking(self.locked.fileno(), msvcrt.LK_NBLCK, 1)
                return
            except OSError:
                if not told:
                    print(f"(another test is using {self.dir.name}: waiting)", flush=True)
                    told = True
                time.sleep(2)

    def __exit__(self, *args):
        try:
            return super().__exit__(*args)
        finally:
            self.locked.close()

    def __enter__(self):
        self.lock()
        # first start: let the server write a level.dat, then switch on Beta APIs (and flat ground) in it
        super().__enter__()
        super().__exit__(None, None, None)
        path = self.dir / "worlds" / self.world / "level.dat"
        leveldat.enable_beta_apis(path)
        if self.flat:
            leveldat.set_values(path, {"Generator": 2, "FlatWorldLayers": DEEP_FLAT if self.deep else FLAT})
        self.level_dat = path.read_bytes()
        self.log.clear()
        out = super().__enter__()
        self.cmd("gamerule domobspawning false")      # no slimes or zombies wandering into the tests
        self.cmd("gamerule doweathercycle false")
        self.cmd("time set 6000")
        self.cmd("gamerule dodaylightcycle false")
        if not self.robbers:
            for _ in range(10):
                if self.dbg("raid off", player="", timeout=6) == "off":
                    break
                time.sleep(1)
            else:
                bds.Server.__exit__(self, None, None, None)     # (do not leave the server running)
                raise RuntimeError("could not switch the robbers off: is this copy of the add-on older than security.js?")
        return out

    def restart(self):
        """Stop the server and start it again on the same world (what the add-on saved must still be there)."""
        bds.Server.__exit__(self, None, None, None)
        keep = self.setup
        self.setup = lambda: None
        try:
            self.log.clear()
            bds.Server.__enter__(self)
        finally:
            self.setup = keep

    def js(self, code, timeout=30):
        """Run a script snippet in the test pack; returns its value (parsed JSON) or raises.
        Keep snippets short (about 300 characters at most: longer console lines are dropped)."""
        code = "(" + " ".join(line.strip() for line in code.strip().splitlines()) + ")"
        lines = self.script("parkt:js", code, timeout=timeout)
        for line in lines:
            if line.startswith("= "):
                return json.loads(line[2:])
            if line.startswith("ERR"):
                raise RuntimeError(f"{line}\n  in: {code[:300]}")
        tail = "\n    ".join(self.log[-12:])
        raise RuntimeError(f"no answer to: {code[:300]} (got {lines})\n  last server lines:\n    {tail}")

    def wait(self, seconds):
        time.sleep(seconds)

    def dbg(self, words, player="Tester", timeout=20):
        """/scriptevent park:debug <words> <player> -> the add-on's answer (parsed JSON), or None if it gave none."""
        for line in self.script("park:debug", f"{words} {player}".strip(), timeout=timeout):
            if line.startswith("= "):
                return json.loads(line[2:])
        return None

    def dump(self, player="Tester"):
        """Everything the add-on's own scripts know (money, things, guests...), as a dict."""
        got = self.dbg("dump", player)
        if got is None:
            tail = "\n    ".join(line[:300] for line in self.log[-12:])
            raise RuntimeError(f"no dump\n  last server lines:\n    {tail}")
        return got

    def area(self, x0, z0, x1, z1, name):
        """Keep a box loaded and ticking (simulated players do not keep chunks ticking)."""
        ok, text = self.cmd(f"tickingarea add {x0} 0 {z0} {x1} 0 {z1} {name}")
        self.wait(3)
        return ok

    def until(self, test, seconds, every=1.0):
        """Wait until test() is truthy (-> its value) or the time is up (-> the last value)."""
        end = time.time() + seconds
        got = None
        while time.time() < end:
            got = test()
            if got:
                return got
            time.sleep(every)
        return got

    def park_errors(self):
        """Content-log errors/warnings that mention our packs."""
        bad = []
        for line in self.log:
            if "@@" in line or not ("ERROR" in line or "WARN" in line):
                continue
            low = line.lower()
            if "allow list" in low or "allowlist" in low:
                continue
            if "park" in low or "[scripting]" in low or "[json]" in low or "[blocks]" in low or "[items]" in low \
                    or "[recipes]" in low or "[entity]" in low or "[molang]" in low or "[geometry]" in low \
                    or "[animation]" in low or "[texture]" in low or "[particle]" in low:
                bad.append(line)
        return bad
