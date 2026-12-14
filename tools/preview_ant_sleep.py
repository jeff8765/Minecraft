"""Pictures of the leaf bed (plain, comfy, super comfy), the firefly jar, the shop pictures and a map of the
Resting Room, without starting the game. The shapes and colours are in tools/ants/sleep_gen.py and sleep.py.

Usage: python tools/preview_ant_sleep.py [out_dir]      (default: preview/ next to tools/)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import sleep_gen  # noqa: E402

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "preview"
    for f in sleep_gen.preview(out):
        print(f)
