"""Loads the add-on into a local Bedrock Dedicated Server, generates some End
terrain, and counts how many Voidwood blocks appeared. Also prints any
content-log errors about our packs.

Usage: python tools/test_in_server.py
"""
import json
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "server"
ADDON = ROOT / "EndAddon"
WORLD = "EndTest"

# Areas to generate in The End: (name, x1, z1), chunk-aligned, 9x9 chunks each
# (the server allows at most 100 chunks per ticking area).
AREAS = [
    ("main_island", -64, -64),   # should have NO trees (dragon island)
    ("east", 1104, -64),
    ("west", -1248, -64),
    ("north", -64, -1248),
    ("south", -64, 1104),
    ("ne", 896, -1040),
    ("sw", -1040, 896),
]
SIZE = 144


def setup():
    for pack, kind in [("behavior_pack", "behavior_packs"), ("resource_pack", "resource_packs")]:
        dest = SERVER / kind / f"EndAdventures_{pack[:1].upper()}P"
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(ADDON / pack, dest)
    world = SERVER / "worlds" / WORLD
    shutil.rmtree(world, ignore_errors=True)
    world.mkdir(parents=True)
    for pack, fname in [("behavior_pack", "world_behavior_packs.json"), ("resource_pack", "world_resource_packs.json")]:
        man = json.loads((ADDON / pack / "manifest.json").read_text())
        (world / fname).write_text(json.dumps([{"pack_id": man["header"]["uuid"], "version": man["header"]["version"]}]))
    props = (SERVER / "server.properties").read_text()
    settings = {
        "level-name": WORLD, "level-seed": "20261031", "server-port": "19140", "server-portv6": "19141",
        "enable-lan-visibility": "false", "content-log-console-output-enabled": "true",
        "content-log-file-enabled": "true", "online-mode": "true",
    }
    for k, v in settings.items():
        props = re.sub(rf"^{k}=.*$", f"{k}={v}", props, flags=re.M)
    (SERVER / "server.properties").write_text(props)


def main():
    setup()
    proc = subprocess.Popen([str(SERVER / "bedrock_server.exe")], cwd=SERVER, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    lines = queue.Queue()
    log = []

    def reader():
        for line in proc.stdout:
            line = line.rstrip()
            log.append(line)
            lines.put(line)

    threading.Thread(target=reader, daemon=True).start()

    def send(cmd):
        if proc.poll() is not None:
            return
        proc.stdin.write(cmd + "\n")
        proc.stdin.flush()

    def wait_for(text, timeout):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if text in lines.get(timeout=1):
                    return True
            except queue.Empty:
                pass
        return False

    try:
        if not wait_for("Server started", 180):
            print("Server did not start!")
            return
        for name, x, z in AREAS:
            send(f"execute in the_end run tickingarea add {x} 0 {z} {x + SIZE - 1} 255 {z + SIZE - 1} {name}")
        time.sleep(60)  # let the chunks generate
        while not lines.empty():
            lines.get()

        def count(cmd):
            """Run one fill command and return how many blocks it changed (-1 = error)."""
            send(cmd)
            end = time.time() + 10
            while time.time() < end:
                try:
                    line = lines.get(timeout=1)
                except queue.Empty:
                    continue
                if line.startswith("Failed to execute"):
                    continue  # trailing line after an error we already handled
                n = re.search(r"(\d+) blocks? filled", line)
                if n:
                    return int(n.group(1))
                if "error" in line.lower():
                    errors.append(line[:200])
                    return -1
            return -1

        # Counting works by swapping our blocks for a vanilla "marker" block.
        # end_stone is counted last as a check that terrain generated at all.
        errors, totals = [], {}
        for block, marker in [("endx:end_moss", "minecraft:moss_block"),
                              ("endx:voidwood_log", "minecraft:purpur_block"),
                              ("endx:voidwood_leaves", "minecraft:glass"),
                              ("endx:void_vine", "minecraft:air"),
                              ("minecraft:end_stone", "minecraft:end_bricks")]:
            for name, x, z in AREAS:
                total, best = 0, (0, ())
                for cx in range(x, x + SIZE, 16):
                    for cz in range(z, z + SIZE, 16):
                        n = count(f"execute in the_end run fill {cx} 0 {cz} {cx + 15} 127 {cz + 15} {marker} replace {block}")
                        total += max(n, 0)
                        best = max(best, (n, (cx + 8, cz + 8)))
                totals[(block, name)] = total
                if block == "endx:voidwood_log" and best[1]:
                    print(f"densest grove in {name}: around x={best[1][0]} z={best[1][1]} ({best[0]} logs)")
        print("\n=== BLOCK COUNTS ===")
        for (block, area), n in totals.items():
            print(f"{block:24s} {area:12s} {n}")
        real_errors = [e for e in errors if "0 blocks filled" not in e]
        if real_errors:
            print("\n=== fill errors (first 10) ===")
            for e in real_errors[:10]:
                print(e)
    finally:
        send("stop")
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()
        print("\n=== SERVER LOG (warnings/errors/our packs) ===")
        for line in log:
            low = line.lower()
            if any(k in low for k in ("error", "warn", "endx", "endadventures", "end adventures", "fail")):
                print(line[:300])


if __name__ == "__main__":
    main()
