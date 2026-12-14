"""Load the add-on's scripts in Node with a pretend Minecraft, to see the real error behind the
game's unhelpful "could not load main" (a name used before it exists, a mistake at the top of a file...).
It only runs the top of each file, not the game logic.

Usage: python tools/load_ant_scripts.py [scripts folder]
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "AntAddon/behavior_pack/scripts"
STUB = """const make = () => new Proxy(function () {}, {
  get: (t, k) => (k === Symbol.toPrimitive ? () => "stub" : k === "then" ? undefined : make()),
  apply: () => make(), construct: () => make(),
});
"""
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    wanted = {"server": set(), "server-ui": set()}
    for f in folder.glob("*.js"):
        text = f.read_text(encoding="utf-8")
        for group, mod in re.findall(r"import\s*\{([^}]*)\}\s*from\s*\"@minecraft/(server|server-ui)\"", text):
            wanted[mod] |= {n.split(" as ")[0].strip() for n in group.split(",") if n.strip()}
        text = re.sub(r"\"@minecraft/(server|server-ui)\"", lambda m: f"\"./_mc_{m.group(1).replace('-', '_')}.mjs\"", text)
        text = re.sub(r"from\s*\"\./([\w]+)\.js\"", r'from "./\1.mjs"', text)
        text = re.sub(r"^import\s*\"\./([\w]+)\.js\"", r'import "./\1.mjs"', text, flags=re.M)
        (tmp / (f.stem + ".mjs")).write_text(text, encoding="utf-8")
    for mod, names in wanted.items():
        body = STUB + "".join(f"export const {n} = make();\n" for n in sorted(names))
        (tmp / f"_mc_{mod.replace('-', '_')}.mjs").write_text(body, encoding="utf-8")
    out = subprocess.run(["node", str(tmp / "main.mjs")], capture_output=True, text=True, timeout=60)
    text = (out.stdout + out.stderr).strip()
    print(text.replace(str(tmp), "scripts") if text else "scripts load ok")
    sys.exit(out.returncode)
