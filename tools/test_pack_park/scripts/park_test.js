// Test helper for tools/park_bds.py (needs the Beta APIs experiment; test worlds only).
// /scriptevent parkt:js <javascript>  runs the snippet and prints its value as an "@@= ..." line, then "@@END".
// Snippets can use: mc (the @minecraft/server module), gt (gametest), P (players by name), S (scratch space),
// out(text), ow (the overworld), spawn(name, x, y, z) and v3(entity.location) for short positions.
// The console drops long lines: keep a snippet under about 300 characters (put longer helpers in this file).
import * as mc from "@minecraft/server";
import * as gt from "@minecraft/server-gametest";

const out = (s) => console.warn("@@" + s);
const G = globalThis;
G.mc = mc;
G.gt = gt;
G.out = out;
G.P = {};
G.S = {};
Object.defineProperty(G, "ow", { get: () => mc.world.getDimension("overworld") });
G.r3 = (n) => Math.round(n * 1000) / 1000;
G.v3 = (v) => [G.r3(v.x), G.r3(v.y), G.r3(v.z)];
G.E = (id) => G.ow.getEntities().find((e) => e.id === id);
G.spawn = (name, x, y, z, mode = "Survival") => {
  const p = gt.spawnSimulatedPlayer({ dimension: G.ow, x, y, z }, name, mc.GameMode[mode]);
  G.P[name] = p;
  return G.v3(p.location);
};
G.block = (x, y, z) => G.ow.getBlock({ x, y, z })?.typeId ?? "?";
G.inv = (p) => {
  const c = p.getComponent("minecraft:inventory").container;
  const o = [];
  for (let i = 0; i < c.size; i++) {
    const it = c.getItem(i);
    if (it) o.push(it.typeId + (it.amount > 1 ? "x" + it.amount : ""));
  }
  return o;
};
G.count = (p, id) => {
  const c = p.getComponent("minecraft:inventory").container;
  let n = 0;
  for (let i = 0; i < c.size; i++) {
    const it = c.getItem(i);
    if (it?.typeId === id) n += it.amount;
  }
  return n;
};
G.clearInv = (p) => {
  p.getComponent("minecraft:inventory").container.clearAll();
  return 1;
};
// hold(p, id, to = 0): move the first stack of an item into a hotbar slot and hold it (-1 if the player has none)
G.hold = (p, id, to = 0) => {
  const c = p.getComponent("minecraft:inventory").container;
  for (let i = 0; i < c.size; i++) {
    if (c.getItem(i)?.typeId !== id) continue;
    if (i !== to) c.swapItems(i, to, c);
    p.selectedSlotIndex = to;
    return to;
  }
  return -1;
};
// give(p, id, n = 1, slot = 0): put items in a hotbar slot and hold it
G.give = (p, id, n = 1, slot = 0) => {
  p.getComponent("minecraft:inventory").container.setItem(slot, new mc.ItemStack(id, n));
  p.selectedSlotIndex = slot;
  return p.selectedSlotIndex;
};
// tap(p, x, y, z): the simulated player uses its held item on the top of a block (fires playerInteractWithBlock)
G.tap = (p, x, y, z, face = "Up") => p.useItemInSlotOnBlock(p.selectedSlotIndex, { x, y, z }, mc.Direction[face]);
// poke(p, x, y, z): the simulated player taps a block with whatever it holds, an empty hand too
G.poke = (p, x, y, z) => p.interactWithBlock({ x, y, z });
// look(p, yaw, pitch = 0): yaw 0 = +z (south), 90 = -x (west), 180 = -z (north), -90 = +x (east)
G.look = (p, yaw, pitch = 0) => {
  p.setRotation({ x: pitch, y: yaw });
  return 1;
};
// One letter per block for printing maps
G.letter = (x, y, z) => {
  const t = G.ow.getBlock({ x, y, z })?.typeId ?? "?";
  if (t === "minecraft:air") return ".";
  if (t.includes("water")) return "~";
  if (t.startsWith("park:")) return "o";
  if (t.includes("slab")) return "S";
  if (t.includes("planks")) return "P";
  if (t.includes("log") || t.includes("wood")) return "L";
  if (t.includes("fence")) return "F";
  if (t.includes("wool")) return "w";
  if (t.includes("quartz")) return "Q";
  if (t.includes("concrete")) return "C";
  if (t.includes("sand")) return "s";
  if (t.includes("grass_block")) return "g";
  if (t.includes("dirt")) return "d";
  if (t.includes("lantern")) return "*";
  if (t.includes("glass")) return "G";
  return "#";
};
// plan(y, x0, x1, z0, z1): one layer seen from above (rows = z, columns = x)
G.plan = (y, x0, x1, z0, z1) => {
  const rows = [];
  for (let z = z0; z <= z1; z++) {
    let r = "";
    for (let x = x0; x <= x1; x++) r += G.letter(x, y, z);
    rows.push(r);
  }
  return rows;
};
// all entities of a type: [id, x, y, z]
G.ents = (type) => G.ow.getEntities({ type }).map((e) => [e.id, ...G.v3(e.location)]);
// countBlocks(id, x0, y0, z0, x1, y1, z1): how many of a block are in a box
G.countBlocks = (id, x0, y0, z0, x1, y1, z1) => {
  let n = 0;
  for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++)
    for (let y = Math.min(y0, y1); y <= Math.max(y0, y1); y++)
      for (let z = Math.min(z0, z1); z <= Math.max(z0, z1); z++) if (G.block(x, y, z) === id) n++;
  return n;
};
// notAir(x0, y0, z0, x1, y1, z1): how many blocks in a box are not air
G.notAir = (x0, y0, z0, x1, y1, z1) => {
  let n = 0;
  for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++)
    for (let y = Math.min(y0, y1); y <= Math.max(y0, y1); y++)
      for (let z = Math.min(z0, z1); z <= Math.max(z0, z1); z++) if (G.block(x, y, z) !== "minecraft:air") n++;
  return n;
};
// watch(type, seconds): every 5 ticks note where the mobs of a type are -> { id: [[x, y, z], ...] }
G.watch = (type, seconds) =>
  new Promise((done) => {
    const rows = {};
    const end = mc.system.currentTick + seconds * 20;
    const id = mc.system.runInterval(() => {
      for (const e of G.ow.getEntities({ type })) (rows[e.id] ??= []).push(G.v3(e.location));
      if (mc.system.currentTick >= end) {
        mc.system.clearRun(id);
        done(rows);
      }
    }, 5);
  });
// biggestStep(type, seconds): the farthest any mob of a type moved in one tick (smooth walking stays small)
G.biggestStep = (type, seconds) =>
  new Promise((done) => {
    const last = new Map();
    let big = 0;
    let n = 0;
    const end = mc.system.currentTick + seconds * 20;
    const id = mc.system.runInterval(() => {
      for (const e of G.ow.getEntities({ type })) {
        const p = e.location;
        const q = last.get(e.id);
        if (q) {
          big = Math.max(big, Math.hypot(p.x - q.x, p.y - q.y, p.z - q.z));
          n++;
        }
        last.set(e.id, p);
      }
      if (mc.system.currentTick >= end) {
        mc.system.clearRun(id);
        done([G.r3(big), n]);
      }
    }, 1);
  });

// ---- bouncing (tools/test_bounce.py)
const each = (ticks, fn) =>
  new Promise((done) => {
    let n = 0;
    const id = mc.system.runInterval(() => {
      const got = fn(n);
      if (++n < ticks && got === undefined) return;
      mc.system.clearRun(id);
      done(got);
    }, 1);
  });
G.each = each;
// tops(p, seconds, floor, mash): the highest point of every jump, in blocks over the floor (mash: jump whenever that is possible)
G.tops = async (p, seconds, floor, mash) => {
  const tops = [];
  let was = p.location.y, up = false;
  await each(seconds * 20, () => {
    const y = p.location.y;
    if (mash && p.isOnGround) p.jump();
    if (y > was + 0.005) up = true;
    else if (y < was - 0.005 && up) {
      up = false;
      tops.push(G.r3(was - floor));
    }
    was = y;
  });
  return tops;
};
// fallSpeed(p, seconds): the fastest fall in that time, blocks a tick
G.fallSpeed = async (p, seconds) => {
  let most = 0, was = p.location.y;
  await each(seconds * 20, () => {
    most = Math.max(most, was - p.location.y);
    was = p.location.y;
  });
  return G.r3(most);
};
// flipIn(p, n): wait until the player is thrown up, then n flips (a simulated player has no jump button to press)
G.flipIn = async (p, n) => {
  let last = 0;
  await each(200, () => (p.getVelocity().y > 0.6 ? true : undefined));
  await each(n * 11 + 4, (t) => {
    if (t % 11 === 2 && last < n) {
      last++;
      G.ow.runCommand(`scriptevent bounce:debug flip ${p.name}`);
    }
  });
  return last;
};
// wear(p, id): put an item on the feet (nothing: take it off)
G.wear = (p, id) => p.getComponent("minecraft:equippable").setEquipment(mc.EquipmentSlot.Feet, id && new mc.ItemStack(id, 1));
// aim(p, type): stand four blocks in front of a mob of that type and look at it
G.aim = (p, type) => {
  const e = G.ow.getEntities({ type, location: p.location, closest: 1 })[0];
  if (!e) return 0;
  const l = e.location;
  p.teleport({ x: l.x, y: l.y, z: l.z - 3 }, { facingLocation: { x: l.x, y: l.y + 1.1, z: l.z } });
  return 1;
};

mc.system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id !== "parkt:js") return;
  const done = (v) => {
    let text;
    try {
      text = JSON.stringify(v === undefined ? null : v);
    } catch (e) {
      text = JSON.stringify(String(v));
    }
    out("= " + text.replace(/[\u0080-\uffff]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0")));
    out("END");
  };
  const fail = (e) => {
    out("ERR " + e + " " + (e?.stack ?? "").split("\n").slice(0, 3).join(" | "));
    out("END");
  };
  try {
    Promise.resolve((0, eval)(ev.message)).then(done, fail);
  } catch (e) {
    fail(e);
  }
});
