"""Quick check of the add-on's scripts without starting the game:
every `import { name } from "./file.js"` must name something that file really exports.
(The game only says "could not load main" when one is wrong.)  Also runs `node --check` on each file.

Usage: python tools/check_ant_scripts.py [scripts folder]
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "AntAddon/behavior_pack/scripts"
exports, problems = {}, []
for f in folder.glob("*.js"):
    text = f.read_text(encoding="utf-8")
    names = set(re.findall(r"^export\s+(?:async\s+)?(?:function\*?|const|let|var|class)\s+([A-Za-z_$][\w$]*)", text, flags=re.M))
    for group in re.findall(r"^export\s+const\s+((?:[A-Za-z_$][\w$]*\s*=[^,;]*,\s*)+[A-Za-z_$][\w$]*)\s*=", text, flags=re.M):
        names |= set(re.findall(r"([A-Za-z_$][\w$]*)\s*=", group))
    for group in re.findall(r"^export\s*\{([^}]*)\}", text, flags=re.M):
        names |= {n.split(" as ")[-1].strip() for n in group.split(",") if n.strip()}
    exports[f.name] = names
for f in folder.glob("*.js"):
    text = f.read_text(encoding="utf-8")
    for group, source in re.findall(r"import\s*\{([^}]*)\}\s*from\s*\"\./([^\"]+)\"", text):
        if source not in exports:
            problems.append(f"{f.name}: imports from {source}, which does not exist")
            continue
        for name in (n.split(" as ")[0].strip() for n in group.split(",") if n.strip()):
            if name not in exports[source]:
                problems.append(f"{f.name}: imports {name} from {source}, but {source} does not export it")
    for source in re.findall(r"^import\s*\"\./([^\"]+)\"", text, flags=re.M):
        if source not in exports:
            problems.append(f"{f.name}: imports {source}, which does not exist")
    if shutil.which("node"):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / (f.stem + ".mjs")
            copy.write_text(text, encoding="utf-8")
            out = subprocess.run(["node", "--check", str(copy)], capture_output=True, text=True)
            if out.returncode:
                problems.append(f"{f.name}: {out.stderr.strip().splitlines()[-1] if out.stderr.strip() else 'syntax error'}")
for p in problems:
    print("PROBLEM", p)
print("scripts ok" if not problems else f"{len(problems)} problem(s)")
sys.exit(1 if problems else 0)
