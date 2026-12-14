"""Pictures of Santa's Workshop without the game: both floors from above (with the yard), the front of the
house, cuts through it, Santa and an elf, the item pictures, the blocks' textures and the Santa Hat on an ant.

Usage: python tools/preview_ant_santa.py <folder>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import santa_gen  # noqa: E402

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("preview_santa")
for f in santa_gen.preview(out):
    print(f)
