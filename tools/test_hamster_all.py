"""Every Hamster Habitat test, two servers at a time.  python tools/test_hamster_all.py [part ...]   (logs: _work/hamster_logs)"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGS = ROOT / "_work" / "hamster_logs"
SERVERS = [("server_water", 19450), ("server_animals", 19470)]
PARTS = sys.argv[1:] or ["rides", "rides2", "rides3", "me", "me2", "hall", "safety", "huge", "phones", "odd", "spiral", "spiral2", "robbers", "bonk", "land", "care", "tubes", "big", "build"]      # (the longest first)


def lane(server, port, todo):
    out = []
    while todo:
        part = todo.pop(0)
        log = LOGS / f"{part}.log"
        r = subprocess.run([sys.executable, "tools/server_slot.py", "--out", str(log), "tools/test_hamster.py", server, str(port), "--part", part], cwd=ROOT)
        text = log.read_text(encoding="utf-8", errors="replace").splitlines()
        lines = [x for x in text if x.startswith(("FAIL", f"{part}:")) or "ms of 50" in x or "it earns" in x]
        print("\n".join(lines if any(x.startswith(f"{part}:") for x in lines) else [f"{part}: CRASHED", *text[-15:]]), flush=True)
        out.append(r.returncode)
    return out


if __name__ == "__main__":
    LOGS.mkdir(parents=True, exist_ok=True)
    todo = list(PARTS)
    with ThreadPoolExecutor(len(SERVERS)) as ex:
        codes = sum(ex.map(lambda sp: lane(*sp, todo), SERVERS), [])
    sys.exit(1 if any(codes) else 0)
