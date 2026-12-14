"""Tests the End Skeleton ambush in the local Bedrock server.

Builds a stone floor with a Voidwood leaf "canopy" 8 blocks above it high in the
sky, places a test target (an armor stand tagged endx_bait) on the floor, then
summons an End Skeleton nearby and tracks its position:
  expected: it climbs up to hang under the leaves, slides over the target, drops.

Usage: python tools/test_skeletons.py
"""
import json
import queue
import re
import subprocess
import threading
import time

from test_in_server import SERVER, setup


def main():
    setup()
    proc = subprocess.Popen([str(SERVER / "bedrock_server.exe")], cwd=SERVER, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace")
    lines, log = queue.Queue(), []

    def reader():
        for line in proc.stdout:
            line = line.rstrip()
            log.append(line)
            lines.put(line)

    threading.Thread(target=reader, daemon=True).start()

    def send(cmd):
        if proc.poll() is None:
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

    def where():
        """Position of the End Skeleton via /querytarget, or None."""
        start = len(log)
        send("querytarget @e[type=endx:end_skeleton]")
        time.sleep(0.6)
        for line in log[start:]:
            m = re.search(r"(\[\{.*\}\])", line)
            if m:
                try:
                    data = json.loads(m.group(1))
                    p = data[0]["position"]
                    return round(p["x"], 1), round(p["y"], 1), round(p["z"], 1)
                except (ValueError, KeyError, IndexError):
                    pass
        return None

    try:
        if not wait_for("Server started", 180):
            print("Server did not start!")
            return
        send("tickingarea add 0 190 0 31 220 31 skeltest")
        time.sleep(8)
        send("fill 0 200 0 20 200 20 minecraft:stone")
        send("fill 0 208 0 20 208 20 endx:voidwood_leaves")
        send("summon armor_stand 4 201 4")
        time.sleep(1)
        send("tag @e[type=armor_stand] add endx_bait")
        send("summon endx:end_skeleton 13 201 13")
        time.sleep(0.3)
        send("tag @e[type=endx:end_skeleton] add endx_debug")
        time.sleep(10)  # the script logs the skeleton's position every half second
        print("\n=== END SKELETON TRACK ===")
        print("start (13, 201, 13) -> expect climb to y~206, slide toward (4.5, 4.5), drop to y~201")
        for line in log:
            if "[EndSkeleton]" in line:
                print(line.split("[EndSkeleton]")[1].strip())
    finally:
        send("stop")
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()
        print("\n=== SERVER LOG (script/content messages) ===")
        for line in log:
            low = line.lower()
            if any(k in low for k in ("error", "endskeleton", "script", "endx", "warn")) and "allow" not in low:
                print(line[:300])


if __name__ == "__main__":
    main()
