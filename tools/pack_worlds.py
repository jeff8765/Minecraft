"""Tell the worlds that use an add-on which version of it is installed now (their pack lists name a version).
    python tools/pack_worlds.py HamsterHabitat        only while Minecraft is closed; the old lists are kept next to the new ones (*.old)"""
import json
import os
import subprocess
import sys
from pathlib import Path

USERS = Path(os.environ["APPDATA"]) / "Minecraft Bedrock" / "Users"


def running():
    return "Minecraft.Windows.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq Minecraft.Windows.exe"], capture_output=True, text=True).stdout


def update(name, users=USERS):
    done = []
    for kind, short in (("behavior", "BP"), ("resource", "RP")):
        head = json.loads((users / f"Shared/games/com.mojang/development_{kind}_packs/{name}_{short}/manifest.json").read_text(encoding="utf-8"))["header"]
        for path in users.glob(f"*/games/com.mojang/minecraftWorlds/*/world_{kind}_packs.json"):
            old = path.read_bytes()
            packs = json.loads(old.decode("utf-8-sig") or "[]")
            mine = [p for p in packs if p["pack_id"] == head["uuid"] and p["version"] != head["version"]]
            if not mine:
                continue
            for p in mine:
                p["version"] = head["version"]
            path.with_name(path.name + ".old").write_bytes(old)
            path.write_text(json.dumps(packs, indent=1), encoding="utf-8")
            done.append(f"{path.parent.name}/{path.name} -> {'.'.join(map(str, head['version']))}")
    return done


if __name__ == "__main__":
    if running():
        sys.exit("Minecraft is open: close it first.")
    print("\n".join(update(sys.argv[1])) or "nothing to change")
