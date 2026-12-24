"""Helpers for driving a Bedrock Dedicated Server copy from Python tests.

    with Server(server_dir, world="VillageTest", port=19150) as s:
        s.cmd("execute in the_end run testfor @e")   # -> (ok, reply text)

Copies the add-on into the server, makes a fresh world (seed 20261031),
and keeps every console line in s.log.
"""
import json
import queue
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "EndAddon"
TEST_PACK = ROOT / "tools" / "test_pack"


class Server:
    def __init__(self, server_dir, world="VillageTest", port=19150, seed="20261031", test_pack=True):
        self.dir, self.world, self.port, self.seed = Path(server_dir), world, port, seed
        self.test_pack = test_pack  # tools/test_pack: script helper that prints maps (tests only)
        self.log, self.lines, self.proc = [], queue.Queue(), None

    def setup(self):
        for pack, kind in [("behavior_pack", "behavior_packs"), ("resource_pack", "resource_packs")]:
            dest = self.dir / kind / f"EndAdventures_{pack[:1].upper()}P"
            shutil.rmtree(dest, ignore_errors=True)
            shutil.copytree(ADDON / pack, dest)
        world = self.dir / "worlds" / self.world
        shutil.rmtree(world, ignore_errors=True)
        world.mkdir(parents=True)
        test_dest = self.dir / "behavior_packs" / "EndAdventures_TEST"
        shutil.rmtree(test_dest, ignore_errors=True)
        for pack, fname in [("behavior_pack", "world_behavior_packs.json"), ("resource_pack", "world_resource_packs.json")]:
            mans = [json.loads((ADDON / pack / "manifest.json").read_text())]
            if self.test_pack and pack == "behavior_pack":
                shutil.copytree(TEST_PACK, test_dest)
                mans.append(json.loads((TEST_PACK / "manifest.json").read_text()))
            (world / fname).write_text(json.dumps([{"pack_id": m["header"]["uuid"], "version": m["header"]["version"]} for m in mans]))
        props = (self.dir / "server.properties").read_text()
        settings = {
            "level-name": self.world, "level-seed": self.seed, "server-port": str(self.port),
            "server-portv6": str(self.port + 1), "enable-lan-visibility": "false",
            "content-log-console-output-enabled": "true", "content-log-file-enabled": "true", "online-mode": "true",
        }
        for k, v in settings.items():
            props = re.sub(rf"^{k}=.*$", f"{k}={v}", props, flags=re.M)
        (self.dir / "server.properties").write_text(props)

    def __enter__(self):
        self.setup()
        self.proc = subprocess.Popen([str(self.dir / "bedrock_server.exe")], cwd=self.dir, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                     encoding="utf-8", errors="replace")

        def reader():
            for line in self.proc.stdout:
                line = line.rstrip()
                self.log.append(line)
                self.lines.put(line)
        threading.Thread(target=reader, daemon=True).start()
        end = time.time() + 600                 # (a busy computer can take minutes)
        while time.time() < end:
            try:
                if "Server started" in self.lines.get(timeout=1):
                    return self
            except queue.Empty:
                if self.proc.poll() is not None:
                    break
        if self.proc.poll() is None:
            self.proc.kill()                    # (or it would keep the folder and the port from the next test)
        raise RuntimeError("server did not start")

    def __exit__(self, *exc):
        self.send("stop")
        try:
            self.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.proc.kill()

    def send(self, cmd):
        if self.proc and self.proc.poll() is None:
            self.proc.stdin.write(cmd + "\n")
            self.proc.stdin.flush()

    def drain(self):
        while not self.lines.empty():
            self.lines.get()

    def cmd(self, command, timeout=10):
        """Run a console command; returns (ok, first reply line)."""
        self.drain()
        self.send(command)
        end = time.time() + timeout
        while time.time() < end:
            try:
                line = self.lines.get(timeout=1)
            except queue.Empty:
                continue
            if line.startswith("Failed to execute") or "[Json]" in line or "[Scripting]" in line:
                continue
            m = re.match(r"\[[^\]]*\b(INFO|ERROR|WARN)\] (.*)", line)
            if m:
                return m.group(1) == "INFO", m.group(2)
            return True, line
        return False, "(timeout)"

    def script(self, event, message, timeout=60):
        """Ask the test pack something (see tools/test_pack/scripts/test.js); returns its "@@" lines."""
        self.drain()
        self.send(f"scriptevent {event} {message}")
        got, end = [], time.time() + timeout
        while time.time() < end:
            try:
                line = self.lines.get(timeout=1)
            except queue.Empty:
                continue
            if "@@" not in line:
                continue
            text = line.split("@@", 1)[1]
            got.append(text)
            if text == "END" or text.startswith(("FOUND", "MOBS", "ERR")):
                break
        return got

    def count(self, x1, y1, z1, x2, y2, z2, block, marker="minecraft:glass", dim="the_end"):
        """How many `block` are in the box (swaps them for `marker`, so count each block once)."""
        ok, text = self.cmd(f"execute in {dim} run fill {x1} {y1} {z1} {x2} {y2} {z2} {marker} replace {block}")
        m = re.search(r"(\d+) blocks? filled", text)
        return int(m.group(1)) if m else 0

    def pack_errors(self):
        return [l for l in self.log if ("[Json]" in l or "[Scripting]" in l or "endx" in l.lower())
                and ("ERROR" in l or "WARN" in l) and "@@" not in l]
