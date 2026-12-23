"""Pictures of the Water Park's guests (every look, front and back, and the poses) -> ParkAddon/design/.

Usage: python tools/preview_park_people.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import people  # noqa: E402

if __name__ == "__main__":
    folder = Path(__file__).resolve().parent.parent / "ParkAddon" / "design"
    folder.mkdir(parents=True, exist_ok=True)
    for path in people.preview(folder):
        print("wrote", path)
