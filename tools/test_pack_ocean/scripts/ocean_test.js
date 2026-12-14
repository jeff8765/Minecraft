// Test helper for tools/ocean_bds.py (needs the Beta APIs experiment; test worlds only).
// /scriptevent oceant:js <javascript>  runs the snippet and prints its value as an "@@= ..." line, then "@@END".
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
// count(p, id): how many of an item a player carries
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
// give(p, id, n = 1, slot = 0): put items in a hotbar slot and hold it
G.give = (p, id, n = 1, slot = 0) => {
  p.getComponent("minecraft:inventory").container.setItem(slot, new mc.ItemStack(id, n));
  p.selectedSlotIndex = slot;
  return p.selectedSlotIndex;
};
// tap(p, x, y, z): the simulated player uses its held item on the top of a block (fires playerInteractWithBlock)
G.tap = (p, x, y, z, face = "Up") => p.useItemInSlotOnBlock(p.selectedSlotIndex, { x, y, z }, mc.Direction[face]);
// One letter per block for printing maps: . air, ~ water, P planks, L log, F fence, S slab, o ours, # other
G.letter = (x, y, z) => {
  const t = G.ow.getBlock({ x, y, z })?.typeId ?? "?";
  if (t === "minecraft:air") return ".";
  if (t.includes("water")) return "~";
  if (t.startsWith("ocean:")) return "o";
  if (t.includes("slab")) return "S";
  if (t.includes("planks")) return "P";
  if (t.includes("log") || t.includes("wood")) return "L";
  if (t.includes("fence")) return "F";
  if (t.includes("sand")) return "s";
  if (t.includes("lantern")) return "*";
  if (t.includes("glass")) return "g";
  return "#";
};
// plan(y, x0, x1, z0, z1): one floor seen from above (rows = z, columns = x)
G.plan = (y, x0, x1, z0, z1) => {
  const rows = [];
  for (let z = z0; z <= z1; z++) {
    let r = "";
    for (let x = x0; x <= x1; x++) r += G.letter(x, y, z);
    rows.push(r);
  }
  return rows;
};
// side(z, x0, x1, yTop, yBottom): a slice along x at one z
G.side = (z, x0, x1, yTop, yBottom) => {
  const rows = [];
  for (let y = yTop; y >= yBottom; y--) {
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
// surface(x0, z0, x1, z1, step): a map looking down from the sky, one string per z row:
// '~' water, '#' land, '?' not loaded. Each cell also notes the surface height in S.heights[row][col].
G.surface = (x0, z0, x1, z1, step = 1) => {
  const rows = [];
  S.heights = [];
  const down = { x: 0, y: -1, z: 0 };
  for (let z = z0; z <= z1; z += step) {
    let row = "";
    const hs = [];
    for (let x = x0; x <= x1; x += step) {
      let b;
      try {
        b = G.ow.getBlockFromRay({ x: x + 0.5, y: 319, z: z + 0.5 }, down, { includeLiquidBlocks: true, maxDistance: 400 })?.block;
      } catch {}
      row += !b ? "?" : /water|seagrass|kelp/.test(b.typeId) ? "~" : "#";
      hs.push(b ? b.location.y : null);
    }
    rows.push(row);
    S.heights.push(hs);
  }
  return rows;
};
// slotOf(p, id): the first bag slot holding an item, moved into hotbar slot `to` and held (-1 if none)
// The sea floor under (x, z): the first block below y that isn't water -> [x, y, z, its type, the type of the block above it]
G.seaFloor = (x, y, z) => {
  const b = G.ow.getBlockFromRay({ x: x + 0.5, y, z: z + 0.5 }, { x: 0, y: -1, z: 0 }, { includeLiquidBlocks: false, maxDistance: 60 })?.block;
  return b ? [b.location.x, b.location.y, b.location.z, b.typeId, G.block(b.location.x, b.location.y + 1, b.location.z)] : null;
};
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

// autoFish(p, seconds, look): the simulated player fishes like a person: cast, watch the bobber, and reel in
// when it is pulled under (a bite), then cast again. Resolves with what happened: [[tick, what, detail], ...].
// The player must hold a fishing rod in its selected slot; look = a point on the water to aim at.
G.autoFish = (p, seconds, look) =>
  new Promise((done) => {
    const log = [];
    const end = mc.system.currentTick + seconds * 20;
    let ys = [];
    let wait = 0;
    const cast = () => {
      if (look) p.lookAtLocation(look);
      p.useItemInSlot(p.selectedSlotIndex);
      ys = [];
      log.push([mc.system.currentTick, "cast"]);
    };
    cast();
    const id = mc.system.runInterval(() => {
      if (mc.system.currentTick > end) {
        mc.system.clearRun(id);
        done(log);
        return;
      }
      if (wait > 0) {
        if (--wait === 0) cast();
        return;
      }
      const hook = G.ow.getEntities({ type: "minecraft:fishing_hook", location: p.location, maxDistance: 40 })[0];
      if (!hook) {
        wait = 10;
        return;
      }
      const y = hook.location.y;
      ys.push(y);
      if (ys.length < 30) return;
      const recent = ys.slice(-30, -3);
      const base = recent.reduce((a, b) => a + b, 0) / recent.length;
      if (y < base - 0.12) {
        p.useItemInSlot(p.selectedSlotIndex);
        log.push([mc.system.currentTick, "reel", G.r3(base - y)]);
        wait = 20;
      }
    }, 1);
  });
// every item that turns up in the world (for fishing tests): [tick, item id, x, y, z]
G.S.drops = [];
mc.world.afterEvents.entitySpawn.subscribe((ev) => {
  try {
    if (ev.entity.typeId !== "minecraft:item") return;
    const it = ev.entity.getComponent("minecraft:item")?.itemStack;
    G.S.drops.push([mc.system.currentTick, it?.typeId, ...G.v3(ev.entity.location)]);
  } catch {}
});

mc.system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id !== "oceant:js") return;
  const done = (v) => {
    let text;
    try {
      text = JSON.stringify(v === undefined ? null : v);
    } catch (e) {
      text = JSON.stringify(String(v));
    }
    out("= " + text.replace(/[\u0080-￿]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0")));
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

// ---- boat helpers (tools/test_ocean_boat.py)
// ride(boat, p) puts a player (or mob) in a boat; riders(boat) -> their names
G.ride = (boat, p) => boat.getComponent("minecraft:rideable").addRider(p);
G.riders = (boat) => boat.getComponent("minecraft:rideable").getRiders().map((r) => r.name || r.typeId);
G.boats = () => G.ow.getEntities({ families: ["ocean_boat"] });
// boatAt(type) -> the first boat of that kind (ocean:raft...)
G.boatOf = (type) => G.ow.getEntities({ type })[0];
// drive(p, yaw, ticks): the riding simulated player looks that way (yaw 0 = +z, -90 = +x) and holds "forward";
// resolves with the vehicle's [tick, x, y, z] every `every` ticks.
G.drive = (p, yaw, ticks, every = 10) =>
  new Promise((done) => {
    const v = p.getComponent("minecraft:riding")?.entityRidingOn;
    if (!v) return done("not riding");
    const rows = [];
    p.setRotation({ x: 0, y: yaw });
    p.moveRelative(0, 1, 1);
    const t0 = mc.system.currentTick;
    const id = mc.system.runInterval(() => {
      const t = mc.system.currentTick - t0;
      if (t % every === 0) rows.push([t, ...G.v3(v.location)]);
      if (t >= ticks) {
        mc.system.clearRun(id);
        p.stopMoving();
        done(rows);
      }
    }, 1);
  });
// watch(e, ticks): an entity's [tick, x, y, z] every 10 ticks
G.watch = (e, ticks, every = 10) =>
  new Promise((done) => {
    const rows = [];
    const t0 = mc.system.currentTick;
    const id = mc.system.runInterval(() => {
      const t = mc.system.currentTick - t0;
      if (t % every === 0) rows.push([t, ...G.v3(e.location)]);
      if (t >= ticks) {
        mc.system.clearRun(id);
        done(rows);
      }
    }, 1);
  });

// ---- workers helpers (tools/test_ocean_workers.py)
// wk() -> every worker mob: [id, name tag, x, y, z, yaw, ocean:mode, ocean:look, health]
G.wk = () =>
  G.ow.getEntities({ type: "ocean:worker" }).map((e) => [
    e.id, e.nameTag, ...G.v3(e.location), Math.round(e.getRotation().y), e.getProperty("ocean:mode"),
    e.getProperty("ocean:look"), e.getComponent("minecraft:health").currentValue,
  ]);
// cont(x, y, z) -> what is in a block's inventory (a barrel): [[item, amount], ...]
G.cont = (x, y, z) => {
  const c = G.ow.getBlock({ x, y, z }).getComponent("minecraft:inventory").container;
  const o = [];
  for (let i = 0; i < c.size; i++) {
    const it = c.getItem(i);
    if (it) o.push([it.typeId, it.amount]);
  }
  return o;
};
// fillCont(x, y, z, id): every slot full (64 of id); clearCont empties it
G.fillCont = (x, y, z, id) => {
  const c = G.ow.getBlock({ x, y, z }).getComponent("minecraft:inventory").container;
  for (let i = 0; i < c.size; i++) c.setItem(i, new mc.ItemStack(id, 64));
  return c.size;
};
G.clearCont = (x, y, z) => (G.ow.getBlock({ x, y, z }).getComponent("minecraft:inventory").container.clearAll(), 1);
// hurt(id): hit a worker every way a test can; -> its health before and after
G.hurt = (id, p) => {
  const e = G.E(id);
  const h0 = e.getComponent("minecraft:health").currentValue;
  const r = [];
  for (const cause of ["entityAttack", "fall", "fire", "drowning", "lava", "magic", "none"]) {
    try {
      r.push(e.applyDamage(50, { cause }));
    } catch (err) {
      r.push("x");
    }
  }
  if (p) {
    try {
      p.attackEntity(e);
    } catch {}
  }
  return [h0, e.getComponent("minecraft:health").currentValue, e.isValid, r];
};
// refind(): after /reload the players are still there but P is empty
G.refind = () => {
  for (const p of mc.world.getAllPlayers()) G.P[p.name] = p;
  return Object.keys(G.P);
};

// ---- diving helpers (tools/test_ocean_dive.py)
// effects(e) -> [[effect, ticks left, amplifier], ...]
G.effects = (e) => e.getEffects().map((f) => [f.typeId.replace("minecraft:", ""), f.duration, f.amplifier]);
G.hp = (e) => e.getComponent("minecraft:health").currentValue;
// spawnAt(type, x, y, z) -> id
G.spawnAt = (type, x, y, z) => G.ow.spawnEntity(type, { x, y, z }).id;
// pin(id, x, y, z, ticks): hold a mob at one spot (teleported back every tick) so a test can aim at it
G.pin = (id, x, y, z, ticks) => {
  const e = G.E(id);
  if (!e) return 0;
  let n = 0;
  const run = mc.system.runInterval(() => {
    if (!e.isValid || ++n > ticks) return mc.system.clearRun(run);
    try {
      e.teleport({ x, y, z });
    } catch {}
  }, 1);
  return 1;
};
// shoot(p, x, y, z, ticks): look at a point, use the held item, and follow every harpoon bolt for `ticks` ticks:
// resolves with { bolts: {id: [[tick, x, y, z], ...]}, used: the item afterwards }
G.shoot = (p, x, y, z, ticks = 40) =>
  new Promise((done) => {
    p.lookAtLocation({ x, y, z });
    const t0 = mc.system.currentTick;
    const seen = {};
    let used;
    mc.system.runTimeout(() => (used = p.useItemInSlot(p.selectedSlotIndex)), 1);
    const run = mc.system.runInterval(() => {
      const t = mc.system.currentTick - t0;
      for (const b of G.ow.getEntities({ type: "ocean:harpoon_bolt" })) (seen[b.id] ??= []).push([t, ...G.v3(b.location)]);
      if (t >= ticks) {
        mc.system.clearRun(run);
        const it = p.getComponent("minecraft:inventory").container.getItem(p.selectedSlotIndex);
        done({ bolts: seen, used: it ? it.typeId + "x" + it.amount : null, ok: used, cd: p.getItemCooldown("ocean_harpoon") });
      }
    }, 1);
  });
// wear(p, slot, id): put a piece of armour on (id undefined = take it off)
G.wear = (p, slot, id) => (p.getComponent("minecraft:equippable").setEquipment(mc.EquipmentSlot[slot], id ? new mc.ItemStack(id, 1) : undefined), 1);
// near(families, x, y, z, r) -> [[type, id, x, y, z, inWater, health], ...]
G.near = (fam, x, y, z, r = 64) =>
  G.ow.getEntities({ families: [fam], location: { x, y, z }, maxDistance: r }).map((e) => [e.typeId, e.id, ...G.v3(e.location), e.isInWater, G.hp(e)]);

// ---- wild sea garden helpers (tools/test_ocean_wildgarden.py)
// wgBox(x0, y0, z0, x1, y1, z1) -> {block type: how many} in a box
G.wgBox = (x0, y0, z0, x1, y1, z1) => {
  const o = {};
  for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++)
    for (let y = Math.min(y0, y1); y <= Math.max(y0, y1); y++)
      for (let z = Math.min(z0, z1); z <= Math.max(z0, z1); z++) {
        const t = G.block(x, y, z);
        o[t] = (o[t] ?? 0) + 1;
      }
  return o;
};
// wgCol(x, z, yTop, yBottom) -> [[type, waterlogged], ...] from the top down
G.wgCol = (x, z, yTop, yBottom) => {
  const o = [];
  for (let y = yTop; y >= yBottom; y--) {
    const b = G.ow.getBlock({ x, y, z });
    o.push([b?.typeId ?? "?", !!b?.isWaterlogged]);
  }
  return o;
};
// wgState(x, y, z) -> a block's states (to check ocean:wild / ocean:stage)
G.wgState = (x, y, z) => G.ow.getBlock({ x, y, z })?.permutation.getAllStates() ?? null;

// ---- deep sea helpers (tools/test_ocean_deepsea.py)
// floorY(x, z): y of the first solid block under the sea's top (looks through water, seagrass, kelp), or null
G.floorY = (x, z) => {
  try {
    return G.ow.getBlockFromRay({ x: x + 0.5, y: 64.5, z: z + 0.5 }, { x: 0, y: -1, z: 0 }, { includeLiquidBlocks: false, includePassableBlocks: false, maxDistance: 130 })?.block?.y ?? null;
  } catch {
    return null;
  }
};
// floorRow(x0, x1, z, step): floorY along a row
G.floorRow = (x0, x1, z, step = 1) => {
  const out = [];
  for (let x = x0; x <= x1; x += step) out.push(G.floorY(x, z));
  return out;
};
// column(x, z, y0, y1): the blocks of a column, bottom up: [[short id, waterlogged], ...]
G.column = (x, z, y0, y1) => {
  const out = [];
  for (let y = y0; y <= y1; y++) {
    const b = G.ow.getBlock({ x, y, z });
    out.push([b ? b.typeId.replace("minecraft:", "") : "?", !!b?.isWaterlogged]);
  }
  return out;
};
// ticks(): the game's tick counter (to measure how fast the game is running)
G.ticks = () => mc.system.currentTick;
