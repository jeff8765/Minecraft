"""Pictures of the restaurant cook without starting the game, to check its shape and colours.
The model itself is made in tools/ants/restaurants_gen.py.

Usage: python tools/preview_ant_cook.py [out_dir]      (default: preview/ next to tools/)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import restaurants_gen  # noqa: E402

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "preview"
    for f in restaurants_gen.preview(out):
        print(f)
