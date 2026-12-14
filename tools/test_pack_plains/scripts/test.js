// Test helper for tools/test_plains.py. Answers /scriptevent commands with console lines
// starting with "@@" so the Python side can find them. Long jobs are split over many ticks
// (system.runJob) so the server never freezes.
import { world, system, BlockVolume } from "@minecraft/server";

const out = (s) => console.warn("@@" + s);
const PLANTS = ["endx:end_grass_tuft", "endx:tall_end_grass", "endx:starbloom"];
const CHARS = {
  "minecraft:end_stone": ".", "endx:end_grass": "\"", "endx:end_grass_tuft": "i", "endx:tall_end_grass": "I",
  "endx:starbloom": "+", "endx:end_moss": ",", "endx:voidwood_log": "L", "endx:voidwood_leaves": "*",
  "endx:void_vine": "v", "endx:void_stone": "#", "endx:void_crystal": "^", "minecraft:chorus_plant": "c",
  "minecraft:chorus_flower": "C", "minecraft:purpur_block": "p", "minecraft:end_bricks": "b",
  "endx:endurn_bricks": "e", "endx:endurn_block": "E", "minecraft:obsidian": "O",
};

// The top block of a column (or undefined when the column is all air).
function topBlock(dim, x, z) {
  if (dim.getTopmostBlock) return dim.getTopmostBlock({ x, z });
  for (let y = 140; y >= 1; y--) {
    const b = dim.getBlock({ x, y, z });
    if (b && !b.isAir) return b;
  }
  return undefined;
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
        const vol = new BlockVolume({ x, y: 0, z }, { x: x + 15, y: 200, z: z + 15 });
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

function* surface(dim, msg) {
  // surface: x1 z1 x2 z2 -> per chunk, what the top block of every column is:
  // "S x z land grass plants_on_grass other_type=count ..."
  const [x1, z1, x2, z2] = msg.trim().split(/\s+/).map(Number);
  for (let cx = x1; cx <= x2; cx += 16) {
    for (let cz = z1; cz <= z2; cz += 16) {
      const tally = {};
      let land = 0;
      for (let x = cx; x < cx + 16; x++) {
        for (let z = cz; z < cz + 16; z++) {
          let b = topBlock(dim, x, z);
          if (!b) continue;
          land++;
          if (PLANTS.includes(b.typeId)) b = b.below();   // a plant counts as the ground it stands on
          tally[b.typeId] = (tally[b.typeId] ?? 0) + 1;
        }
        yield;
      }
      out(`S ${cx} ${cz} ${land} ` + Object.entries(tally).map(([k, v]) => `${k}=${v}`).join(" "));
    }
  }
  out("END");
}

function* checks(dim, msg) {
  // checks: x1 z1 x2 z2 -> looks at every End Grass block and plant in the box:
  // "GRASS total inside600 covered cover_type=count ..." and "PLANTS total orphans below_type=count ... | x,y,z ..."
  const [x1, z1, x2, z2] = msg.trim().split(/\s+/).map(Number);
  let grass = 0, inside = 0, covered = 0, plants = 0, orphans = 0;
  const cover = {}, below = {}, bad = [];
  for (let x = x1; x <= x2; x += 16) {
    for (let z = z1; z <= z2; z += 16) {
      const vol = new BlockVolume({ x, y: 0, z }, { x: Math.min(x + 15, x2), y: 200, z: Math.min(z + 15, z2) });
      for (const loc of dim.getBlocks(vol, { includeTypes: ["endx:end_grass"] }, true).getBlockLocationIterator()) {
        grass++;
        if (Math.abs(loc.x) <= 600 && Math.abs(loc.z) <= 600) inside++;
        const up = dim.getBlock({ x: loc.x, y: loc.y + 1, z: loc.z });
        if (up && !up.isAir && !PLANTS.includes(up.typeId)) {
          covered++;
          cover[up.typeId] = (cover[up.typeId] ?? 0) + 1;
        }
      }
      yield;
      for (const loc of dim.getBlocks(vol, { includeTypes: PLANTS }, true).getBlockLocationIterator()) {
        plants++;
        const type = dim.getBlock({ x: loc.x, y: loc.y - 1, z: loc.z })?.typeId ?? "unloaded";
        below[type] = (below[type] ?? 0) + 1;
        if (type !== "endx:end_grass" && type !== "minecraft:end_stone") {
          orphans++;
          if (bad.length < 10) bad.push(`${loc.x},${loc.y},${loc.z}`);
        }
      }
      yield;
    }
  }
  const list = (o) => Object.entries(o).map(([k, v]) => `${k}=${v}`).join(" ");
  out(`GRASS ${grass} ${inside} ${covered} ${list(cover)}`);
  out(`PLANTS ${plants} ${orphans} ${list(below)} | ${bad.join(" ")}`);
  out("END");
}

function* map(dim, msg) {
  // map: x1 z1 x2 z2 -> top-down picture, one character per block
  const [x1, z1, x2, z2] = msg.trim().split(/\s+/).map(Number);
  for (let z = z1; z <= z2; z++) {
    let row = "";
    for (let x = x1; x <= x2; x++) {
      const b = topBlock(dim, x, z);
      row += b ? (CHARS[b.typeId] ?? "?") : " ";
    }
    out("|" + row + "|");
    yield;
  }
  out("END");
}

function items(dim, msg) {
  // items: x y z radius -> "ITEMS type*amount ..." for dropped items near a spot (then removes them)
  const [x, y, z, r] = msg.trim().split(/\s+/).map(Number);
  const found = [];
  for (const e of dim.getEntities({ type: "minecraft:item", location: { x, y, z }, maxDistance: r })) {
    const stack = e.getComponent("minecraft:item")?.itemStack;
    if (stack) found.push(`${stack.typeId}*${stack.amount}`);
    e.remove();
  }
  out(`ITEMS ${found.join(" ")}`);
  out("END");
}

const JOBS = { "endxplains:chunks": chunks, "endxplains:surface": surface, "endxplains:checks": checks, "endxplains:map": map };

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
  try {
    if (JOBS[ev.id]) system.runJob(guarded(JOBS[ev.id](dim, ev.message)));
    else if (ev.id === "endxplains:items") items(dim, ev.message);
  } catch (e) {
    out(`ERR ${e}`);
    out("END");
  }
});
