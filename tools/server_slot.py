"""Run a test when one of the two test-server places is free (a third server at once slows the ticks enough to fail
timing checks). The place is let go when the test ends, also if it crashes or is stopped.

    python tools/server_slot.py [--out log.txt] <script> [args...]      e.g. python tools/server_slot.py tools/test_park.py
    python tools/server_slot.py --hold <file> <text>                    keep a place taken until the text is in the file
"""
import msvcrt
import subprocess
import sys
import time
from pathlib import Path

LOCKS = Path(r"C:\Users\jeffr\Downloads\Minecraft\_work\server_slots")
SLOTS = 2


def take():
    LOCKS.mkdir(parents=True, exist_ok=True)
    t0, told = time.time(), False
    while True:
        for i in range(SLOTS):
            f = open(LOCKS / f"slot{i}", "a+")
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                if told:
                    print(f"(waited {time.time() - t0:.0f} s for a free server place)", flush=True)
                return f
            except OSError:
                f.close()
        if not told:
            print("(both test servers are in use: waiting)", flush=True)
            told = True
        time.sleep(2)


def main():
    args = sys.argv[1:]
    if args[:1] == ["--hold"]:
        lock = take()
        while args[2] not in Path(args[1]).read_text(encoding="utf-8", errors="replace"):
            time.sleep(3)
        lock.close()
        return 0
    out = None
    if args[:1] == ["--out"]:
        out = open(args[1], "w", encoding="utf-8")
        args = args[2:]
    if not args:
        print(__doc__)
        return 2
    lock = take()
    try:
        return subprocess.call([sys.executable, *args], stdout=out, stderr=subprocess.STDOUT if out else None)
    finally:
        lock.close()


if __name__ == "__main__":
    sys.exit(main())
