"""Pictures of the Big Picnic without starting the game: the plan from above (one square per block, one
picture per layer; purple dots = seats, the pink dot = where the child plays), the texture of every
plate with its food, and the basket's texture. The picnic itself is made in tools/ants/bigpicnic_gen.py.

Usage: python tools/preview_ant_bigpicnic.py [out_dir]      (default: preview/ next to tools/)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import bigpicnic_gen  # noqa: E402

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "preview"
    for f in bigpicnic_gen.preview(out):
        print(f)
