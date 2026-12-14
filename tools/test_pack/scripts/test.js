// Test helper for tools/test_villages.py. Answers /scriptevent commands with console lines
// starting with "@@" so the Python side can find them.
import { world, system, BlockVolume } from "@minecraft/server";

const out = (s) => console.warn("@@" + s);
const CHARS = {
  "minecraft:end_stone": ".", "endx:end_moss": ",", "minecraft:end_bricks": "b",
  "endx:endurn_bricks": "e", "endx:endurn_block": "E", "endx:villager_heart": "V", "endx:golem_heart": "G",
  "minecraft:purpur_block": "p", "minecraft:purpur_pillar": "|", "minecraft:purpur_slab": "s",
  "minecraft:end_stone_brick_slab": "_", "minecraft:purpur_stairs": "/", "minecraft:end_rod": "!", "endx:voidwood_planks": "w",
  "endx:voidwood_log": "L", "endx:voidwood_leaves": "*", "minecraft:chorus_plant": "c",
  "minecraft:chorus_flower": "C", "minecraft:purple_stained_glass": "g", "minecraft:magenta_stained_glass": "g",
  "minecraft:light_blue_stained_glass": "g", "minecraft:soul_lantern": "o", "minecraft:crafting_table": "T",
  "minecraft:bookshelf": "B", "minecraft:purple_carpet": "~", "minecraft:cyan_carpet": "~",
  "endx:endurn_ore": "O", "endx:void_vine": "v",
  "endx:enderite_ore": "X", "endx:celestial_gem_ore": "@",
  "endx:void_stone": "#", "endx:void_crystal": "^",
};

function cmd(id, msg) {
  const dim = world.getDimension("the_end");
  const a = msg.trim().split(/\s+/).map(Number);
  if (id === "endxtest:map") {
    // top-down map: x z radius [mode] [z1 z2]  mode 0 = top block, mode 1 = height digits;
    // z1 z2 = only these rows (ask for a big map a few rows at a time, or the watchdog stops us)
    const [cx, cz, r, mode] = a;
    const zFrom = a.length > 5 ? a[4] : cz - r;
    const zTo = a.length > 5 ? a[5] : cz + r;
    out(`MAP ${cx} ${cz} ${r}`);
    for (let z = zFrom; z <= zTo; z++) {
      let row = "";
      for (let x = cx - r; x <= cx + r; x++) {
        let ch = " ";
        for (let y = 160; y >= 1; y--) {
          const b = dim.getBlock({ x, y, z });
          if (b && !b.isAir) {
            ch = mode === 1 ? String(y % 10) : (CHARS[b.typeId] ?? "?");
            break;
          }
        }
        row += ch;
      }
      out("|" + row + "|");
    }
    out("END");
  } else if (id === "endxtest:slice") {
    // side view at x,z: x z r y1 y2 [axis] (axis 0 = along x, 1 = along z)
    const [cx, cz, r, y1, y2, axis] = a;
    out(`SLICE ${cx} ${cz}`);
    for (let y = y2; y >= y1; y--) {
      let row = "";
      for (let i = -r; i <= r; i++) {
        const b = dim.getBlock(axis === 1 ? { x: cx, y, z: cz + i } : { x: cx + i, y, z: cz });
        row += !b || b.isAir ? " " : (CHARS[b.typeId] ?? "?");
      }
      out(String(y).padStart(3) + "|" + row + "|");
    }
    out("END");
  } else if (id === "endxtest:find") {
    // find blocks of a type in a box: x1 z1 x2 z2 typeId(as msg 5th word)
    const parts = msg.trim().split(/\s+/);
    const [x1, z1, x2, z2] = parts.slice(0, 4).map(Number);
    const type = parts[4];
    let n = 0;
    const found = [];
    for (let x = x1; x <= x2; x += 16) {
      for (let z = z1; z <= z2; z += 16) {
        const vol = new BlockVolume({ x, y: 0, z }, { x: Math.min(x + 15, x2), y: 200, z: Math.min(z + 15, z2) });
        try {
          const list = dim.getBlocks(vol, { includeTypes: [type] }, true);
          for (const loc of list.getBlockLocationIterator()) {
            n++;
            if (found.length < 400) found.push(`${loc.x},${loc.y},${loc.z}`);
          }
        } catch (e) {
          out(`ERR ${x} ${z} ${e}`);
        }
      }
    }
    out(`FOUND ${type} ${n} ${found.join(" ")}`);
  } else if (id === "endxtest:tall") {
    // columns whose top block is `type`, with how many of that block are stacked from the top:
    // x1 z1 x2 z2 type minRun -> "TALL x,y,z,run ..." then END (for spires/pillars)
    const parts = msg.trim().split(/\s+/);
    const [x1, z1, x2, z2] = parts.slice(0, 4).map(Number);
    const type = parts[4];
    const minRun = Number(parts[5] ?? 5);
    const hits = [];
    for (let x = x1; x <= x2; x++) {
      for (let z = z1; z <= z2; z++) {
        let y = 110;
        while (y > 0 && (dim.getBlock({ x, y, z })?.isAir ?? true)) y--;
        if (dim.getBlock({ x, y, z })?.typeId !== type) continue;
        let run = 0;
        while (dim.getBlock({ x, y: y - run, z })?.typeId === type) run++;
        if (run >= minRun) hits.push(`${x},${y},${z},${run}`);
      }
    }
    out(`TALL ${hits.length} ${hits.slice(0, 200).join(" ")}`);
    out("END");
  } else if (id === "endxtest:mobs") {
    const type = msg.trim();
    const list = dim.getEntities({ type });
    out(`MOBS ${type} ${list.length} ` + list.map((e) => `${Math.floor(e.location.x)},${Math.floor(e.location.y)},${Math.floor(e.location.z)}`).join(" "));
  } else if (id === "endxtest:beds") {
    // beds in a box: x1 z1 x2 z2 -> "BEDS heads paired_heads air_above_ok bad..." (a head's foot must be behind it)
    const [x1, z1, x2, z2] = a;
    const step = { 0: [0, 1], 1: [-1, 0], 2: [0, -1], 3: [1, 0] }; // direction -> where the head is
    let heads = 0, paired = 0, airOk = 0;
    const bad = [];
    const vol = new BlockVolume({ x: x1, y: 0, z: z1 }, { x: x2, y: 200, z: z2 });
    for (const loc of dim.getBlocks(vol, { includeTypes: ["minecraft:bed"] }, true).getBlockLocationIterator()) {
      const b = dim.getBlock(loc);
      if (!b || !b.permutation.getState("head_piece_bit")) continue;
      heads++;
      const [dx, dz] = step[b.permutation.getState("direction")];
      const foot = dim.getBlock({ x: loc.x - dx, y: loc.y, z: loc.z - dz });
      const ok = foot?.typeId === "minecraft:bed" && !foot.permutation.getState("head_piece_bit")
        && foot.permutation.getState("direction") === b.permutation.getState("direction");
      if (ok) paired++; else bad.push(`${loc.x},${loc.y},${loc.z}`);
      if (b.above(1)?.isAir && b.above(2)?.isAir) airOk++;
    }
    out(`BEDS ${heads} ${paired} ${airOk} ${bad.join(" ")}`);
  }
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  try {
    cmd(ev.id, ev.message);
  } catch (e) {
    out(`ERR ${e}`);
  }
});
