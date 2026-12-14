"""Builds the generated parts of the Ant Colony add-on from the tables in tools/ants/:
ant models + skins, item icons, the player and ant entity files, items, blocks, names and
the generated script tables. Hand-written files (the other scripts) are left alone.

Usage: python tools/make_ants.py [--preview out_dir]
  --preview also writes pictures of every ant (no game needed) to check shapes and colours.

Each feature has its own generator module in tools/ants/ (colony_gen, jobs_gen, shop_gen,
raids_gen, bosses_gen, fruit_gen, meals_gen, drinks_gen, restaurants_gen, shrimp_gen, bedbugs_gen, beetles_gen, rivals_gen, pranks_gen, sleep_gen, bigpicnic_gen, roaches_gen, centipedes_gen, flyers_gen, mansion_gen, defenses_gen, santa_gen). A feature module may define any of these, all optional:
    extra_bones(sp, bone, cube, dims)      more bones on every ant model (see model.build)
    extend_player(entity) / extend_ant(entity) / extend_queen(entity)      change the behavior files
    extend_client(kind, description)       change the client entity ("player", "ant", "queen")
    extend_animations(d) / extend_animation_controllers(d) / extend_render_controllers(d)
    ICONS = {name: draw_function}          more 16x16 item pictures (textures/ants/items/<name>.png)
    LANG = ["key=value", ...]              more names for texts/en_US.lang
    write(BP, RP, write_json, write_text)  anything else: items, blocks (tools/ants/blocks.py), entities, tables
"""
import importlib
import json
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import model, entities, icons, blocks  # noqa: E402
from ants.species import SPECIES  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "AntAddon"
BP, RP = ADDON / "behavior_pack", ADDON / "resource_pack"
FEATURE_NAMES = ["colony_gen", "jobs_gen", "shop_gen", "raids_gen", "bosses_gen", "fruit_gen", "meals_gen", "drinks_gen", "restaurants_gen", "shrimp_gen", "bedbugs_gen", "beetles_gen", "rivals_gen", "pranks_gen", "sleep_gen", "bigpicnic_gen", "roaches_gen", "centipedes_gen", "flyers_gen", "mansion_gen", "defenses_gen", "santa_gen"]


def load_features():
    out = []
    for name in FEATURE_NAMES:
        if (Path(__file__).resolve().parent / "ants" / f"{name}.py").exists():
            out.append(importlib.import_module(f"ants.{name}"))
    return out


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    preview = Path(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else None
    features = load_features()
    extras = [f.extra_bones for f in features if hasattr(f, "extra_bones")]
    sheets = []
    for sp in SPECIES:
        bones = model.build(sp, extras)
        height = model.layout(bones)
        skin = model.paint_skin(sp, bones, height)
        write_json(RP / f"models/entity/ant_{sp['key']}.geo.json", model.geometry(sp, bones, height))
        (RP / "textures/ants").mkdir(parents=True, exist_ok=True)
        skin.save(RP / f"textures/ants/ant_{sp['key']}.png")
        feet = model.feet_heights(bones)
        assert all(-0.6 < y < 0.6 for y in feet.values()), (sp["key"], feet)
        if preview:
            row = [model.render(bones, skin, v, size=300, zoom=8.0) for v in ("three_quarter", "side", "front", "top")]
            sheets.append((sp, row, skin))

    extra_icons = {}
    for f in features:
        extra_icons.update(getattr(f, "ICONS", {}))
    icons.write_all(RP, extra_icons)
    for f in features:
        if hasattr(f, "write"):
            f.write(BP, RP, write_json, write_text)
    entities.write_all(BP, RP, write_json, write_text, features)
    blocks.finish(RP, write_json)

    if preview:
        preview.mkdir(parents=True, exist_ok=True)
        for part in range(0, len(sheets), 5):
            chunk = sheets[part:part + 5]
            sheet = Image.new("RGBA", (300 * 4 + 200, 300 * len(chunk)), (255, 255, 255, 255))
            for r, (sp, row, skin) in enumerate(chunk):
                for c, im in enumerate(row):
                    sheet.paste(im, (c * 300, r * 300))
                big = skin.resize((skin.width * 3, skin.height * 3), Image.NEAREST)
                sheet.paste(big, (1200 + 4, r * 300 + 4))
            sheet.save(preview / f"ants_{part // 5 + 1}.png")
        print("previews in", preview)
    print("built", len(SPECIES), "ants;", "features:", ", ".join(f.__name__.split(".")[-1] for f in features) or "none")


if __name__ == "__main__":
    main()
