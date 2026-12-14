"""Pictures of Rich Guy's Mansion without the game: every floor from above, a cut through the house,
the Rich Guy, the butler and the security guard, the vault's item pictures and the four prize walls.

Usage: python tools/preview_ant_mansion.py <folder>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import mansion_gen  # noqa: E402

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("preview_mansion")
for f in mansion_gen.preview(out):
    print(f)
