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
import ctypes
import json
import msvcrt
import re
import shutil
import time
from ctypes import wintypes as wt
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


def sync(src, dest):
    """Make dest the same as src, copying only the files that changed (a whole pack takes minutes on a busy disk)."""
    here = {p.relative_to(src): p.stat() for p in src.rglob("*") if p.is_file()}
    there = {p.relative_to(dest): p.stat() for p in dest.rglob("*") if p.is_file()} if dest.exists() else {}
    for p in there.keys() - here.keys():
        (dest / p).unlink()
    for p, st in here.items():
        old = there.get(p)
        if old and old.st_size == st.st_size and old.st_mtime_ns == st.st_mtime_ns:
            continue
        (dest / p).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / p, dest / p)


K = ctypes.WinDLL("kernel32", use_last_error=True)
K.OpenThread.restype = K.CreateToolhelp32Snapshot.restype = wt.HANDLE


class Entry(ctypes.Structure):
    _fields_ = [("size", wt.DWORD), ("usage", wt.DWORD), ("tid", wt.DWORD), ("pid", wt.DWORD), ("pri", wt.LONG), ("delta", wt.LONG), ("flags", wt.DWORD)]


def threads(pid):
    """{thread: seconds of processor time so far}"""
    snap, e, out = wt.HANDLE(K.CreateToolhelp32Snapshot(4, 0)), Entry(), {}
    e.size = ctypes.sizeof(e)
    more = K.Thread32First(snap, ctypes.byref(e))
    while more:
        if e.pid == pid:
            h = K.OpenThread(0x0800, False, e.tid)
            if h:
                t = [wt.FILETIME() for _ in range(4)]
                if K.GetThreadTimes(wt.HANDLE(h), *map(ctypes.byref, t)):
                    out[e.tid] = sum((x.dwHighDateTime << 32) + x.dwLowDateTime for x in t[2:]) / 1e7
                K.CloseHandle(wt.HANDLE(h))
        more = K.Thread32Next(snap, ctypes.byref(e))
    K.CloseHandle(snap)
    return out


class ParkServer(bds.Server):
    # (another add-on on the same engine says its own names here: tools/bounce_bds.py)
    HOME, FOLDERS, DEBUG, WORD = ADDON, "WaterPark", "park:debug", "park"

    def __init__(self, server="server_water", world="ParkTest", port=19450, flat=True, seed="20261220", addon=None, deep=False,
                 robbers=False):
        """server: name of an existing server folder in the project (server_water, server_animals, ...).
        addon: a private copy of the add-on to test (made by make_park.py --addon); ParkAddon if left out.
        robbers: False = no robbers and no sneaks come by themselves (they would take half the dollars in the
        middle of a test of something else); the world remembers it over a restart."""
        super().__init__(SERVERS / server, world=world, port=port, seed=seed)
        self.addon = Path(addon).resolve() if addon else self.HOME
        self.flat = flat
        self.deep = deep
        self.robbers = robbers
        self.level_dat = None

    def setup(self):
        packs = [("behavior_pack", "behavior_packs", f"{self.FOLDERS}_BP"), ("resource_pack", "resource_packs", f"{self.FOLDERS}_RP")]
        for pack, kind, name in packs:
            dest = self.dir / kind / name
            sync(self.addon / pack, dest)
        test_dest = self.dir / "behavior_packs" / "WaterPark_TEST"
        sync(TEST_PACK, test_dest)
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
            for _ in range(90):                               # (a busy computer can take many minutes to start the scripts)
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

    def js(self, code, timeout=120):                    # (a busy computer can stand still for half a minute)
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

    def worked(self):
        """The processor time of the server's threads so far (for work())."""
        return threads(self.proc.pid)

    @staticmethod
    def work(a, b, ticks):
        """ms of processor time the busiest thread (the game's main thread) needed for a tick, between two worked(). A tick may take 50 ms.
        Ticks a second also fall when OTHER programs fill the computer; this hardly does."""
        return max(b[k] - a.get(k, 0) for k in b) * 1000 / max(1, ticks)

    def tick_now(self):
        """The game's tick number, or None if the game cannot say (not ready yet)."""
        try:
            return self.js("mc.system.currentTick", timeout=60)
        except Exception:
            return None

    def wait(self, seconds):
        """Wait so many seconds of GAME time: when other programs fill the computer the game stands still now and then, and what a test
        waits for has not happened yet. (at most four times as long, or 60 s more)"""
        t0 = self.tick_now() if seconds >= .5 else None
        time.sleep(seconds)
        self._game_time(t0, seconds, .1)

    def _game_time(self, t0, seconds, every, test=None):
        end, got = time.time() + max(3 * seconds, 60), None
        while t0 is not None and time.time() < end:
            t = self.tick_now()
            if t is None or t - t0 >= seconds * 19:
                break
            time.sleep(every)
            got = test and test()
            if got:
                break
        return got

    def dbg(self, words, player="Tester", timeout=120):
        """/scriptevent park:debug <words> <player> -> the add-on's answer (parsed JSON), or None if it gave none."""
        for line in self.script(self.DEBUG, f"{words} {player}".strip(), timeout=timeout):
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
        t0 = self.tick_now() if seconds >= 3 else None
        end = time.time() + seconds
        got = None
        while time.time() < end:
            got = test()
            if got:
                return got
            time.sleep(every)
        return self._game_time(t0, seconds, every, test) or got          # (seconds of game time: see wait)

    def park_errors(self):
        """Content-log errors/warnings that mention our packs."""
        bad = []
        for line in self.log:
            if "@@" in line or not ("ERROR" in line or "WARN" in line):
                continue
            low = line.lower()
            if "allow list" in low or "allowlist" in low:
                continue
            if self.WORD in low or "[scripting]" in low or "[json]" in low or "[blocks]" in low or "[items]" in low \
                    or "[recipes]" in low or "[entity]" in low or "[molang]" in low or "[geometry]" in low \
                    or "[animation]" in low or "[texture]" in low or "[particle]" in low:
                bad.append(line)
        return bad
