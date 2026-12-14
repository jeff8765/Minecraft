"""Pictures of the cockroach and the centipede without starting the game, to check their shapes and colours.
The models themselves are made in tools/ants/roaches_gen.py and tools/ants/centipedes_gen.py.

Usage: python tools/preview_ant_crawlers.py [out_dir]      (default: preview/ next to tools/)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import roaches_gen, centipedes_gen  # noqa: E402

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "preview"
    for f in roaches_gen.preview(out) + centipedes_gen.preview(out):
        print(f)
