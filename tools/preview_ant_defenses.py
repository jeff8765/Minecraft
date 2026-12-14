"""Pictures of the nest doors (shut, cracked, open, broken), the three walls and the shop pictures, without
starting the game. The shapes and colours are in tools/ants/defenses_gen.py and defenses.py.

Usage: python tools/preview_ant_defenses.py [out_dir]      (default: preview/ next to tools/)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import defenses_gen  # noqa: E402

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "preview"
    for f in defenses_gen.preview(out):
        print(f)
