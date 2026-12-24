"""Syntax-check every Water Park script with node, and check that every name a script imports from another of our
scripts is really exported there (the game only says so when the world loads).

Usage: python tools/check_park_scripts.py [addon folder, e.g. BounceAddon]
"""
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / (sys.argv[1] if len(sys.argv) > 1 else "ParkAddon") / "behavior_pack" / "scripts"


def exports(text):
    names = set(re.findall(r"export\s+(?:async\s+)?(?:function\*?|const|let|class)\s+([A-Za-z_$][\w$]*)", text))
    for group in re.findall(r"export\s*\{([^}]*)\}", text):
        names |= {part.split(" as ")[-1].strip() for part in group.split(",") if part.strip()}
    return names


def main():
    bad = 0
    files = sorted(SCRIPTS.rglob("*.js"))
    texts = {f: f.read_text(encoding="utf-8") for f in files}
    for f, text in texts.items():
        r = subprocess.run(["node", "--check", "--input-type=module"], input=text, capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            bad += 1
            print(f"SYNTAX {f.name}:\n{r.stderr.strip()[:600]}")
        for names, src in re.findall(r"import\s*\{([^}]*)\}\s*from\s*\"(\.[^\"]+)\"", text):
            target = (f.parent / src).resolve()
            if target not in texts:
                bad += 1
                print(f"MISSING {f.name}: imports {src}, which does not exist")
                continue
            have = exports(texts[target])
            for name in (n.split(" as ")[0].strip() for n in names.split(",") if n.strip()):
                if name not in have:
                    bad += 1
                    print(f"IMPORT {f.name}: {src} does not export {name}")
    print(f"{len(files)} scripts checked, {bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
