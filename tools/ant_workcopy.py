"""Private working copies of the Ant Colony add-on, so several builders can work at once without
tripping over each other's half-finished files.

    python tools/ant_workcopy.py make <name>      -> _work/<name>/ (to work in) and _work/<name>_base/ (untouched snapshot)
    python tools/ant_workcopy.py diff <name>      -> which files the builder added or changed
    python tools/ant_workcopy.py merge <name>     -> fold the builder's work back into the main project

A working copy has AntAddon/ and the ant tools; it runs its own generator and tests
(python tools/make_ants.py, tools/test_*.py). The test servers stay in the main project folder.

merge: new files are copied over. A file the builder changed is copied if the main project has not
touched it since the snapshot; if both changed it, the two sets of changes are combined with
`git merge-file` (no git repository needed) and any clash is reported for a person to sort out.
Generated files (everything make_ants.py writes) are skipped: run make_ants.py afterwards instead.
"""
import filecmp
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\jeffr\Downloads\Minecraft")
TOOL_FILES = ["make_ants.py", "ant_bds.py", "bds.py", "leveldat.py", "brarchive.py", "test_ants.py"]
TOOL_DIRS = ["ants", "test_pack_ants", "vanilla_ref/player"]
SKIP = shutil.ignore_patterns("__pycache__", "design")
# Hand-written parts of the add-on. Everything else under AntAddon/ is made by make_ants.py.
HAND_WRITTEN = ("AntAddon/behavior_pack/scripts/", "AntAddon/README.md", "tools/")
GENERATED_SCRIPTS = ("species.js", "camera_table.js", "shop_table.js", "fruit_table.js", "meals_table.js", "drinks_table.js", "restaurants_table.js", "pranks_table.js", "sleep_table.js", "bigpicnic_table.js", "flyers_table.js", "mansion_table.js", "defenses_table.js", "santa_table.js")


def copy_project(dest):
    shutil.copytree(ROOT / "AntAddon", dest / "AntAddon", ignore=SKIP)
    for d in TOOL_DIRS:
        shutil.copytree(ROOT / "tools" / d, dest / "tools" / d, ignore=SKIP)
    for f in TOOL_FILES:
        shutil.copy2(ROOT / "tools" / f, dest / "tools" / f)
    for f in (ROOT / "tools").glob("test_ant_*.py"):
        shutil.copy2(f, dest / "tools" / f.name)


def make(name):
    dest = ROOT / "_work" / name
    if dest.exists():
        sys.exit(f"{dest} already exists")
    copy_project(dest)
    copy_project(ROOT / "_work" / f"{name}_base")
    print("made", dest)


def files(base):
    return {p.relative_to(base).as_posix() for p in base.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and not p.relative_to(base).as_posix().startswith("AntAddon/design/")}


def text(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def same(a, b):
    """Same contents? (Windows and Unix line endings count as the same.)"""
    return a.exists() and b.exists() and (filecmp.cmp(a, b, shallow=False) or text(a) == text(b))


def hand_written(f):
    return f.startswith(HAND_WRITTEN) and Path(f).name not in GENERATED_SCRIPTS


def changes(name):
    """-> (new, changed): files the builder added / changed compared with its snapshot."""
    work, base = ROOT / "_work" / name, ROOT / "_work" / f"{name}_base"
    w, b = files(work), files(base)
    new = sorted(f for f in w - b)
    changed = sorted(f for f in w & b if not same(work / f, base / f))
    return new, changed


def diff(name):
    new, changed = changes(name)
    for f in new:
        print("NEW     ", f, "" if hand_written(f) else "(generated)")
    for f in changed:
        print("CHANGED ", f, "" if hand_written(f) else "(generated)")


def merge(name):
    work, base = ROOT / "_work" / name, ROOT / "_work" / f"{name}_base"
    new, changed = changes(name)
    clashes = []
    for f in new + changed:
        if not hand_written(f):
            continue
        src, mine, old = work / f, ROOT / f, base / f
        if not mine.exists() or (old.exists() and same(mine, old)):
            mine.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, mine)
            print("copied  ", f)
        elif same(mine, src):
            print("same    ", f)
        elif not old.exists():
            clashes.append(f)
            print("CLASH   ", f, "(new in both places)")
        else:
            # combine with Unix line endings on all three, so only real changes count
            tmp = ROOT / "_work" / "_merge_tmp"
            tmp.mkdir(exist_ok=True)
            parts = []
            for label, path in (("main", mine), ("before", old), (name, src)):
                (tmp / label).write_bytes(text(path))
                parts.append(str(tmp / label))
            out = subprocess.run(["git", "merge-file", "-p", "-L", "main", "-L", "before", "-L", name, *parts],
                                 capture_output=True)
            mine.write_bytes(out.stdout)
            if out.returncode:
                clashes.append(f)
                print("CLASH   ", f, f"({out.returncode} places marked <<<<<<< in the file)")
            else:
                print("combined", f)
    print(f"\n{len(clashes)} file(s) need a person:" if clashes else "\nmerged cleanly.", *clashes)
    print("now run: python tools/make_ants.py")


if __name__ == "__main__":
    {"make": make, "diff": diff, "merge": merge}[sys.argv[1]](sys.argv[2])
