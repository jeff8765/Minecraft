// Test helper for tools/test_water.py. Answers /scriptevent commands with console lines
// starting with "@@" so the Python side can find them. Every answer finishes with "@@END".
import { world, system, BlockVolume } from "@minecraft/server";

const out = (s) => console.warn("@@" + s);
const WATER = ["minecraft:water", "minecraft:flowing_water"];
const SAND = "endx:glimmer_sand";
const CHARS = {
  "minecraft:water": "~", "minecraft:flowing_water": "%", "endx:glimmer_sand": ":",
  "minecraft:end_stone": ".", "endx:end_moss": ",", "endx:end_grass": ";", "endx:voidwood_log": "L",
  "endx:voidwood_leaves": "*", "endx:void_vine": "v", "endx:void_stone": "#", "endx:void_crystal": "^",
  "minecraft:chorus_plant": "c", "minecraft:chorus_flower": "C", "minecraft:obsidian": "O",
};

// Blocks without a picture letter get the next free capital letter; "legend" lists them.
const extra = {};
function letter(typeId) {
  if (CHARS[typeId]) return CHARS[typeId];
  if (!extra[typeId]) extra[typeId] = "ABDEFGHIJKMNPQRSTUWXYZ"[Object.keys(extra).length] ?? "?";
  return extra[typeId];
}

function get(dim, x, y, z) {
  try {
    return dim.getBlock({ x, y, z });
  } catch {
    return undefined;
  }
}

// Every block of the given types in a box, one 16x16 column at a time.
function* each(dim, x1, z1, x2, z2, types, y1 = 0, y2 = 255) {
  for (let x = x1; x <= x2; x += 16) {
    for (let z = z1; z <= z2; z += 16) {
      const vol = new BlockVolume({ x, y: y1, z }, { x: Math.min(x + 15, x2), y: y2, z: Math.min(z + 15, z2) });
      for (const loc of dim.getBlocks(vol, { includeTypes: types }, true).getBlockLocationIterator()) yield loc;
    }
  }
}

// Send a long list as several lines so no line gets too long.
function send(tag, items) {
  for (let i = 0; i < items.length; i += 150) out(`${tag} ${items.slice(i, i + 150).join(" ")}`);
}

function cmd(id, msg) {
  const dim = world.getDimension("the_end");
  const parts = msg.trim().split(/\s+/);
  const a = parts.map(Number);
  if (id === "endxwater:water") {
    // x1 z1 x2 z2 -> "W x,y,z,flowing,depth,sides" for every water block.
    // sides = what is east, west, south, north and below: 0 water, 1 Glimmer Sand,
    // 2 some other block (listed in "N type,x,y,z"), 3 air (water would escape), 4 not loaded
    const [x1, z1, x2, z2] = a;
    const items = [];
    const others = [];
    for (const loc of each(dim, x1, z1, x2, z2, WATER)) {
      const b = get(dim, loc.x, loc.y, loc.z);
      if (!b) continue;
      let sides = "";
      for (const [dx, dy, dz] of [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, -1, 0]]) {
        const n = get(dim, loc.x + dx, loc.y + dy, loc.z + dz);
        if (!n) sides += "4";
        else if (WATER.includes(n.typeId)) sides += "0";
        else if (n.typeId === SAND) sides += "1";
        else if (n.isAir) sides += "3";
        else {
          sides += "2";
          others.push(`${n.typeId},${loc.x + dx},${loc.y + dy},${loc.z + dz}`);
        }
      }
      if (!WATER.includes(b.typeId)) {
        // a block with water inside it (like a plant growing in the lake)
        out(`ODD ${b.typeId},${loc.x},${loc.y},${loc.z}`);
        continue;
      }
      const flowing = b.typeId === "minecraft:flowing_water" ? 1 : 0;
      items.push(`${loc.x},${loc.y},${loc.z},${flowing},${b.permutation.getState("liquid_depth")},${sides}`);
    }
    send("W", items);
    send("N", others);
  } else if (id === "endxwater:sand") {
    // x1 z1 x2 z2 -> "S x,y,z,flags" for every Glimmer Sand block.
    // flags: 1 air below, 2 air beside, 4 air above, 8 water beside or above, 16 something not loaded
    const [x1, z1, x2, z2] = a;
    const items = [];
    for (const loc of each(dim, x1, z1, x2, z2, [SAND])) {
      let flags = 0;
      const look = (dx, dy, dz, airBit) => {
        const n = get(dim, loc.x + dx, loc.y + dy, loc.z + dz);
        if (!n) flags |= 16;
        else if (n.isAir) flags |= airBit;
        else if (WATER.includes(n.typeId) && dy >= 0) flags |= 8;
      };
      look(0, -1, 0, 1);
      for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) look(dx, 0, dz, 2);
      look(0, 1, 0, 4);
      items.push(`${loc.x},${loc.y},${loc.z},${flags}`);
    }
    send("S", items);
  } else if (id === "endxwater:count") {
    // x1 z1 x2 z2 type type... -> "COUNT type n" for each type
    const [x1, z1, x2, z2] = a;
    for (const type of parts.slice(4)) {
      let n = 0;
      for (const _ of each(dim, x1, z1, x2, z2, [type])) n++;
      out(`COUNT ${type} ${n}`);
    }
  } else if (id === "endxwater:box") {
    // x1 y1 z1 x2 y2 z2 -> "BOX type=n type=n ..." everything that isn't air in the box
    const [x1, y1, z1, x2, y2, z2] = a;
    const seen = {};
    for (let x = x1; x <= x2; x++)
      for (let y = y1; y <= y2; y++)
        for (let z = z1; z <= z2; z++) {
          const b = get(dim, x, y, z);
          const t = b ? b.typeId : "not_loaded";
          if (t !== "minecraft:air") seen[t] = (seen[t] ?? 0) + 1;
        }
    out("BOX " + Object.entries(seen).map(([t, n]) => `${t}=${n}`).join(" "));
  } else if (id === "endxwater:map") {
    // top-down picture: x1 z1 x2 z2 ytop
    const [x1, z1, x2, z2, ytop] = a;
    for (let z = z1; z <= z2; z++) {
      let row = "";
      for (let x = x1; x <= x2; x++) {
        let ch = " ";
        for (let y = ytop; y >= 1; y--) {
          const b = get(dim, x, y, z);
          if (b && !b.isAir) {
            ch = letter(b.typeId);
            break;
          }
        }
        row += ch;
      }
      out("|" + row + "|");
    }
  } else if (id === "endxwater:slice") {
    // side view along x: x1 x2 z y1 y2
    const [x1, x2, z, y1, y2] = a;
    for (let y = y2; y >= y1; y--) {
      let row = "";
      for (let x = x1; x <= x2; x++) {
        const b = get(dim, x, y, z);
        row += !b || b.isAir ? " " : letter(b.typeId);
      }
      out(String(y).padStart(3) + "|" + row + "|");
    }
  } else if (id === "endxwater:layer") {
    // one flat layer seen from above: x1 z1 x2 z2 y
    const [x1, z1, x2, z2, y] = a;
    for (let z = z1; z <= z2; z++) {
      let row = "";
      for (let x = x1; x <= x2; x++) {
        const b = get(dim, x, y, z);
        row += !b || b.isAir ? " " : letter(b.typeId);
      }
      out("|" + row + "|");
    }
  } else if (id === "endxwater:legend") {
    out("LEGEND " + Object.entries(extra).map(([t, c]) => `${c}=${t}`).join(" "));
  } else if (id === "endxwater:loaded") {
    // x z x z ... -> "LOADED n_loaded n_asked"
    let ok = 0;
    for (let i = 0; i + 1 < a.length; i += 2) if (get(dim, a[i], 60, a[i + 1])) ok++;
    out(`LOADED ${ok} ${a.length / 2}`);
  } else if (id === "endxwater:place") {
    // feature x y z -> try to place one feature right there: "PLACE yes" or "PLACE no <why>"
    try {
      const ok = dim.placeFeature(parts[0], { x: a[1], y: a[2], z: a[3] }, true);
      out(`PLACE ${ok ? "yes" : "no"}`);
    } catch (e) {
      out(`PLACE no ${String(e).replace(/\s+/g, "_")}`);
    }
  } else if (id === "endxwater:over") {
    // x1 z1 x2 z2 top -> what is above the lake's own columns (the ones with water or Glimmer
    // Sand at y = top): "LOW type=n ..." in the 3 layers the lake cleared, "HIGH type=n ..." above that
    const [x1, z1, x2, z2, top] = a;
    const low = {}, high = {};
    for (let x = x1; x <= x2; x++)
      for (let z = z1; z <= z2; z++) {
        const t = get(dim, x, top, z)?.typeId;
        if (t !== SAND && !WATER.includes(t)) continue;
        for (let y = top + 1; y <= top + 40; y++) {
          const b = get(dim, x, y, z);
          if (!b || b.isAir) continue;
          const seen = y <= top + 3 ? low : high;
          seen[b.typeId] = (seen[b.typeId] ?? 0) + 1;
        }
      }
    const list = (seen) => Object.entries(seen).map(([t, n]) => `${t}=${n}`).join(" ");
    out("LOW " + list(low));
    out("HIGH " + list(high));
  } else if (id === "endxwater:scoop") {
    // x y z -> take one block of water out, like filling a bucket
    const b = get(dim, a[0], a[1], a[2]);
    if (b && WATER.includes(b.typeId)) {
      b.setType("minecraft:air");
      out("SCOOP ok");
    } else out("SCOOP nothing");
  } else return;
  out("END");
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  try {
    cmd(ev.id, ev.message);
  } catch (e) {
    out(`ERR ${e}`);
  }
});
