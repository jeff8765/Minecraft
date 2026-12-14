"""Pictures of the two raid bosses (antlion, anteater) without starting the game, to check
their shapes and colours. The models themselves are made in tools/ants/bosses_gen.py.

Usage: python tools/preview_ant_bosses.py [out_dir]      (default: preview/ next to tools/)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import bosses_gen  # noqa: E402

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "preview"
    for f in bosses_gen.preview(out):
        print(f)
