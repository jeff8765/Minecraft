// Test helper for tools/test_mountains.py. Answers /scriptevent commands with console lines
// starting with "@@" so the Python side can find them. Long jobs are split over many ticks
// (system.runJob) so the server never freezes.
import { world, system, BlockVolume, ItemStack } from "@minecraft/server";

const out = (s) => console.warn("@@" + s);
const TOP_Y = 200; // nothing we care about is higher than this
const CHARS = {
  "minecraft:end_stone": ".", "endx:void_crystal": "^", "endx:end_moss": ",", "endx:voidwood_log": "L",
  "endx:voidwood_leaves": "*", "endx:void_vine": "v", "endx:void_stone": "#", "minecraft:chorus_plant": "c",
  "minecraft:chorus_flower": "C", "minecraft:purpur_block": "p", "minecraft:end_bricks": "b",
  "endx:endurn_bricks": "e", "endx:endurn_block": "E", "endx:endurn_ore": "o", "endx:enderite_ore": "X",
  "endx:celestial_gem_ore": "@", "endx:end_grass": "\"", "minecraft:water": "~", "minecraft:obsidian": "O",
};

const blockAt = (dim, x, y, z) => {
  try {
    return dim.getBlock({ x, y, z });
  } catch {
    return undefined;
  }
};

// The highest block of a column that isn't air (undefined when the column is empty).
function slowTopBlock(dim, x, z) {
  for (let y = TOP_Y; y >= 1; y--) {
    const b = blockAt(dim, x, y, z);
    if (b && !b.isAir) return b;
  }
  return undefined;
}

// The game can tell us the highest block quickly, but it skips blocks you can walk through
// (vines, crystals used to be like that), so we climb up from its answer to be sure.
function topBlock(dim, x, z) {
  let b;
  try {
    b = dim.getTopmostBlock({ x, z });
  } catch {
    return slowTopBlock(dim, x, z);
  }
  if (!b) return undefined;
  for (let up = 1; up <= 3; up++) {
    const above = blockAt(dim, x, b.y + up, z);
    if (above && !above.isAir) {
      b = above;
      up = 0;
    }
  }
  return b;
}

function* topcheck(dim, msg) {
  // topcheck: x1 z1 x2 z2 -> "TOPCHECK columns different | x,z quick=.. slow=.. ..." (is the quick way right?)
  const [x1, z1, x2, z2] = msg.trim().split(/\s+/).map(Number);
  let n = 0, bad = 0;
  const where = [];
  for (let z = z1; z <= z2; z++) {
    for (let x = x1; x <= x2; x++) {
      const q = topBlock(dim, x, z), s = slowTopBlock(dim, x, z);
      n++;
      if (q?.y !== s?.y) {
        bad++;
        if (where.length < 12) where.push(`${x},${z} quick=${q?.y}:${q?.typeId} slow=${s?.y}:${s?.typeId}`);
      }
    }
    yield;
  }
  out(`TOPCHECK ${n} ${bad} | ${where.join(" ")}`);
  out("END");
}

function* tops(dim, msg) {
  // tops: x1 z1 x2 z2 [depth,depth,...] -> lines per row of blocks (z):
  //   "H z y,y,y..."  the height of the top block of every column (-1 = nothing there)
  //   "R z n,n,n..."  how many blocks are stacked without a gap under that top block (0 if nothing)
  //   "K z ....."     one character per column saying what the top block is
  //   "D z m,m,m..."  (only with depths) which of those depths under the top block are End stone:
  //                   1 for the first depth + 2 for the second + 4 for the third...
  const parts = msg.trim().split(/\s+/);
  const [x1, z1, x2, z2] = parts.slice(0, 4).map(Number);
  const depths = parts[4] ? parts[4].split(",").map(Number) : [];
  for (let z = z1; z <= z2; z++) {
    const hs = [], rs = [], ds = [];
    let ks = "";
    for (let x = x1; x <= x2; x++) {
      const b = topBlock(dim, x, z);
      if (!b) {
        hs.push(-1);
        rs.push(0);
        ds.push(0);
        ks += " ";
        continue;
      }
      let run = 1;
      while (run < 120 && b.y - run >= 0 && !(blockAt(dim, x, b.y - run, z)?.isAir ?? true)) run++;
      let mask = 0;
      depths.forEach((d, i) => {
        if (blockAt(dim, x, b.y - d, z)?.typeId === "minecraft:end_stone") mask += 1 << i;
      });
      hs.push(b.y);
      rs.push(run);
      ds.push(mask);
      ks += CHARS[b.typeId] ?? "?";
    }
    out(`H ${z} ${hs.join(",")}`);
    out(`R ${z} ${rs.join(",")}`);
    out(`K ${z} ${ks}|`);
    if (depths.length) out(`D ${z} ${ds.join(",")}`);
    yield;
  }
  out("END");
}

// A number that changes if any block of the list moves, so two worlds can be compared.
const mix = (h, x, y, z) => (h + ((x * 73856093) ^ (y * 19349663) ^ (z * 83492791))) | 0;

function* chunks(dim, msg) {
  // chunks: x1 z1 x2 z2 type,type,...  -> one line per chunk: "C x z count:hash count:hash ..."
  const parts = msg.trim().split(/\s+/);
  const [x1, z1, x2, z2] = parts.slice(0, 4).map(Number);
  const types = parts[4].split(",");
  for (let x = x1; x <= x2; x += 16) {
    for (let z = z1; z <= z2; z += 16) {
      const cells = [];
      for (const type of types) {
        const vol = new BlockVolume({ x, y: 0, z }, { x: x + 15, y: TOP_Y, z: z + 15 });
        let n = 0, h = 0;
        for (const loc of dim.getBlocks(vol, { includeTypes: [type] }, true).getBlockLocationIterator()) {
          n++;
          h = mix(h, loc.x, loc.y, loc.z);
        }
        cells.push(`${n}:${h}`);
        yield;
      }
      out(`C ${x} ${z} ${cells.join(" ")}`);
    }
  }
  out("END");
}

function* find(dim, msg) {
  // find: x1 z1 x2 z2 type [max] -> "FOUND type count x,y,z x,y,z ..." (at most `max` places listed, default 400)
  const parts = msg.trim().split(/\s+/);
  const [x1, z1, x2, z2] = parts.slice(0, 4).map(Number);
  const type = parts[4];
  const max = Number(parts[5] ?? 400);
  let n = 0;
  const found = [];
  for (let x = x1; x <= x2; x += 16) {
    for (let z = z1; z <= z2; z += 16) {
      const vol = new BlockVolume({ x, y: 0, z }, { x: Math.min(x + 15, x2), y: TOP_Y, z: Math.min(z + 15, z2) });
      for (const loc of dim.getBlocks(vol, { includeTypes: [type] }, true).getBlockLocationIterator()) {
        n++;
        if (found.length < max) found.push(`${loc.x},${loc.y},${loc.z}`);
      }
      yield;
    }
  }
  out(`FOUND ${type} ${n} ${found.join(" ")}`);
}

function* buried(dim, msg) {
  // buried: x1 z1 x2 z2 type,type,... -> for every block of those types, is there End stone
  // somewhere above it in the same column? "BURIED checked buried x,y,z ..." (first 12 places)
  const parts = msg.trim().split(/\s+/);
  const [x1, z1, x2, z2] = parts.slice(0, 4).map(Number);
  const types = parts[4].split(",");
  let checked = 0, bad = 0;
  const where = [];
  for (let x = x1; x <= x2; x += 16) {
    for (let z = z1; z <= z2; z += 16) {
      const vol = new BlockVolume({ x, y: 0, z }, { x: Math.min(x + 15, x2), y: TOP_Y, z: Math.min(z + 15, z2) });
      const seen = new Map(); // column -> highest block of ours
      for (const loc of dim.getBlocks(vol, { includeTypes: types }, true).getBlockLocationIterator()) {
        checked++;
        const key = `${loc.x},${loc.z}`;
        if ((seen.get(key) ?? -1) < loc.y) seen.set(key, loc.y);
      }
      yield;
      for (const [key, y] of seen) {
        const [cx, cz] = key.split(",").map(Number);
        for (let up = y + 1; up <= TOP_Y; up++) {
          if (blockAt(dim, cx, up, cz)?.typeId === "minecraft:end_stone") {
            bad++;
            if (where.length < 12) where.push(`${cx},${y},${cz}`);
            break;
          }
        }
      }
      yield;
    }
  }
  out(`BURIED ${checked} ${bad} ${where.join(" ")}`);
  out("END");
}

function* under(dim, msg) {
  // under: x1 z1 x2 z2 type -> what every block of that type is standing on:
  // "UNDER total below_type=count ..." then END
  const parts = msg.trim().split(/\s+/);
  const [x1, z1, x2, z2] = parts.slice(0, 4).map(Number);
  const tally = {};
  let total = 0;
  for (let x = x1; x <= x2; x += 16) {
    for (let z = z1; z <= z2; z += 16) {
      const vol = new BlockVolume({ x, y: 0, z }, { x: Math.min(x + 15, x2), y: TOP_Y, z: Math.min(z + 15, z2) });
      for (const loc of dim.getBlocks(vol, { includeTypes: [parts[4]] }, true).getBlockLocationIterator()) {
        total++;
        const t = blockAt(dim, loc.x, loc.y - 1, loc.z)?.typeId ?? "unloaded";
        tally[t] = (tally[t] ?? 0) + 1;
      }
      yield;
    }
  }
  out(`UNDER ${total} ` + Object.entries(tally).map(([k, v]) => `${k}=${v}`).join(" "));
  out("END");
}

function* slice(dim, msg) {
  // slice: x z r y1 y2 axis -> side view through x,z (axis 0 = along x, 1 = along z)
  const [cx, cz, r, y1, y2, axis] = msg.trim().split(/\s+/).map(Number);
  for (let y = y2; y >= y1; y--) {
    let row = "";
    for (let i = -r; i <= r; i++) {
      const b = axis === 1 ? blockAt(dim, cx, y, cz + i) : blockAt(dim, cx + i, y, cz);
      row += !b || b.isAir ? " " : (CHARS[b.typeId] ?? "?");
    }
    out(String(y).padStart(3) + "|" + row + "|");
    if (y % 8 === 0) yield;
  }
  out("END");
}

function loaded(dim, msg) {
  // loaded: x1 z1 x2 z2 -> "LOADED ready total": how many of the box's chunks are generated and ready
  const [x1, z1, x2, z2] = msg.trim().split(/\s+/).map(Number);
  let ready = 0, total = 0;
  for (let x = x1; x <= x2; x += 16) {
    for (let z = z1; z <= z2; z += 16) {
      total++;
      if (blockAt(dim, x + 8, 64, z + 8) !== undefined) ready++;
    }
  }
  out(`LOADED ${ready} ${total}`);
  out("END");
}

function items(msg) {
  // items: id id id ... -> "ITEMS good bad | bad_id bad_id": can the game make each of these items?
  const ids = msg.trim().split(/\s+/);
  const bad = [];
  for (const id of ids) {
    try {
      new ItemStack(id, 1);
    } catch {
      bad.push(id);
    }
  }
  out(`ITEMS ${ids.length - bad.length} ${bad.length} | ${bad.join(" ")}`);
  out("END");
}

function mobs(dim, msg) {
  // mobs: type -> "MOBS type count"
  const type = msg.trim();
  out(`MOBS ${type} ${dim.getEntities({ type }).length}`);
  out("END");
}

const JOBS = {
  "endxmtn:tops": tops, "endxmtn:chunks": chunks, "endxmtn:find": find,
  "endxmtn:buried": buried, "endxmtn:under": under, "endxmtn:slice": slice, "endxmtn:topcheck": topcheck,
};

function* guarded(job) {
  try {
    yield* job;
  } catch (e) {
    out(`ERR ${e}`);
    out("END");
  }
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  const dim = world.getDimension("the_end");
  if (JOBS[ev.id]) system.runJob(guarded(JOBS[ev.id](dim, ev.message)));
  else if (ev.id === "endxmtn:loaded") loaded(dim, ev.message);
  else if (ev.id === "endxmtn:items") items(ev.message);
  else if (ev.id === "endxmtn:mobs") mobs(dim, ev.message);
});
