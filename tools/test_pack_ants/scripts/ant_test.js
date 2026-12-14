// Test helper for tools/ant_bds.py (needs the Beta APIs experiment; test worlds only).
// /scriptevent antt:js <javascript>  runs the snippet and prints its value as an "@@= ..." line, then "@@END".
// Snippets can use: mc (the @minecraft/server module), gt (gametest), P (players by name), S (scratch space),
// out(text), ow (the overworld), spawn(name, x, y, z) and v3(entity.location) for short positions.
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
G.spawn = (name, x, y, z, mode = "Survival") => {
  const p = gt.spawnSimulatedPlayer({ dimension: G.ow, x, y, z }, name, mc.GameMode[mode]);
  G.P[name] = p;
  // Beetles are OFF in every test world (or one turns up near a test player now and then and tosses it about,
  // or draws the colony's ants into a fight). tools/test_ant_beetle.py switches them on where it wants them.
  try {
    p.runCommand("scriptevent ants:beetles off");
  } catch {}
  // Bees and flies are OFF in every test world as well (flies come to every nest's food pile and nibble the
  // food the other tests count). tools/test_ant_flyers.py switches them on where it wants them.
  try {
    p.runCommand("scriptevent ants:bees off");
    p.runCommand("scriptevent ants:flies off");
  } catch {}
  // Sleepiness is OFF in every test world too (or a test player in a long run gets too sleepy and loses health).
  // tools/test_ant_sleep.py switches it on.
  try {
    p.runCommand("scriptevent ants:sleep off");
  } catch {}
  // No Big Picnics by themselves either (one would be laid out on the flat test ground, villagers and all).
  // tools/test_ant_bigpicnic.py lays its own out; the wild test switches them back on.
  try {
    p.runCommand("scriptevent ants:bigpicnic off");
  } catch {}
  // Cockroaches and centipedes are OFF in every test world as well (a roach near a village bed or a tray, a centipede
  // under a roof: they would bite test players and draw the colony's ants away). tools/test_ant_crawlers.py switches them on.
  try {
    p.runCommand("scriptevent ants:roaches off");
    p.runCommand("scriptevent ants:centipedes off");
  } catch {}
  // No Rich Guy's Mansions by themselves either (a five-floor house would go up on the flat test ground near the test
  // hill: square 0,0's spot). tools/test_ant_mansion.py builds its own; the wild test switches them back on.
  try {
    p.runCommand("scriptevent ants:mansion off");
  } catch {}
  // ...and no Santa's Workshops (tools/test_ant_santa.py builds its own; the wild test switches them back on).
  try {
    p.runCommand("scriptevent ants:santa off");
  } catch {}
  return G.v3(p.location);
};

// One letter per block, for printing maps of a nest: . air, M mud, * lamp, c coarse dirt, g grass, a our blocks, # other
G.letter = (x, y, z) => {
  const t = G.ow.getBlock({ x, y, z })?.typeId ?? "?";
  if (t === "minecraft:air") return ".";
  if (t.startsWith("ants:")) return "a";
  if (t.includes("mud")) return "M";
  if (t.includes("froglight")) return "*";
  if (t.includes("coarse")) return "c";
  if (t.includes("grass")) return "g";
  return "#";
};
// side(x, z0, z1, yTop, yBottom): slice along z at one x.   plan(y, x0, x1, z0, z1): one floor from above.
G.side = (x, z0, z1, yTop, yBottom) => {
  const rows = [];
  for (let y = yTop; y >= yBottom; y--) {
    let r = "";
    for (let z = z0; z <= z1; z++) r += G.letter(x, y, z);
    rows.push(r);
  }
  return rows;
};
G.plan = (y, x0, x1, z0, z1) => {
  const rows = [];
  for (let z = z0; z <= z1; z++) {
    let r = "";
    for (let x = x0; x <= x1; x++) r += G.letter(x, y, z);
    rows.push(r);
  }
  return rows;
};
// What an ant (or queen) is: position, kind, families, health, scale, tamed.
G.antInfo = (e) => {
  const kinds = ["ghost", "bulldog", "green", "army", "weaver", "dinosaur", "trapjaw", "bullet", "carpenter", "honeypot"];
  const h = e.getComponent("minecraft:health");
  return {
    pos: G.v3(e.location), type: e.getProperty("ants:type"),
    fam: kinds.filter((k) => e.matches({ families: ["ant_" + k] })).join("+"),
    side: ["ant_wild", "ant_colony", "ant_queen"].filter((k) => e.matches({ families: [k] })).join("+"),
    hp: h?.currentValue, max: h?.effectiveMax, scale: G.r3(e.getComponent("minecraft:scale")?.value ?? -1),
    tame: e.getComponent("minecraft:tameable")?.isTamed ?? null, tags: e.getTags().join(","),
  };
};
G.ants = (type = "ants:ant") => G.ow.getEntities({ type }).map(G.antInfo);
G.inv = (p) => {
  const c = p.getComponent("minecraft:inventory").container;
  const o = [];
  for (let i = 0; i < c.size; i++) {
    const it = c.getItem(i);
    if (it) o.push(it.typeId + (it.amount > 1 ? "x" + it.amount : ""));
  }
  return o;
};

// ---- helpers for tools/test_ant_shop.py ----
// Every item a player carries: slot, id, keepOnDeath, lore lines.
G.invFull = (p) => {
  const c = p.getComponent("minecraft:inventory").container;
  const o = [];
  for (let i = 0; i < c.size; i++) {
    const it = c.getItem(i);
    if (it) o.push({ slot: i, id: it.typeId, keep: it.keepOnDeath, lore: it.getLore() });
  }
  return o;
};
G.hp = (e) => G.r3(e.getComponent("minecraft:health").currentValue);
// summon(type, x, y, z, event?) -> remembers it as S[name] (default "mob") and returns its id
G.summon = (type, x, y, z, event, name = "mob") => {
  const e = G.ow.spawnEntity(type, { x, y, z });
  if (event) e.triggerEvent(event);
  G.S[name] = e;
  return e.id;
};
// give(p, id, slot = 0): put one item in a hotbar slot and hold it
G.give = (p, id, slot = 0) => {
  p.setItem(new mc.ItemStack(id, 1), slot, true);
  return p.selectedSlotIndex;
};
// hit(p, e): the simulated player bites e; resolves with how much health e lost
G.hit = (p, e) =>
  new Promise((done) => {
    const before = G.hp(e);
    p.attackEntity(e);
    mc.system.runTimeout(() => done(e.isValid ? G.r3(before - G.hp(e)) : before), 3);
  });
// timeBreak(p, x, y, z): the player digs that block; resolves with the ticks it took (-1 = gave up after 30 s)
G.timeBreak = (p, x, y, z) =>
  new Promise((done) => {
    const was = G.ow.getBlock({ x, y, z }).typeId;
    const start = mc.system.currentTick;
    p.lookAtBlock({ x, y, z });
    p.breakBlock({ x, y, z });
    const id = mc.system.runInterval(() => {
      const now = mc.system.currentTick - start;
      if (G.ow.getBlock({ x, y, z }).typeId !== was || now > 600) {
        mc.system.clearRun(id);
        p.stopBreakingBlock();
        done(now > 600 ? -1 : now);
      }
    }, 1);
  });
// drops(x, y, z, r): ids of the dropped items lying around
G.drops = (x, y, z, r = 3) =>
  G.ow.getEntities({ type: "minecraft:item", location: { x, y, z }, maxDistance: r }).map((e) => e.getComponent("minecraft:item").itemStack.typeId);
// fallTime(p, x, y, z): put the player in the air there; resolves with the ticks until it lands (and the highest speed)
G.fallTime = (p, x, y, z) =>
  new Promise((done) => {
    p.teleport({ x, y, z });
    const start = mc.system.currentTick;
    const id = mc.system.runInterval(() => {
      const now = mc.system.currentTick - start;
      if ((now > 5 && p.isOnGround) || now > 600) {
        mc.system.clearRun(id);
        done(now);
      }
    }, 1);
  });
// peak(p, ticks): the highest y the player reaches in the next ticks (after a jump or puff)
G.peak = (p, ticks = 60) =>
  new Promise((done) => {
    let top = p.location.y;
    let n = 0;
    const id = mc.system.runInterval(() => {
      top = Math.max(top, p.location.y);
      if (++n >= ticks) {
        mc.system.clearRun(id);
        done(G.r3(top));
      }
    }, 1);
  });
// colonyAnt(x, y, z, kind, owner): a colony ant of that kind, tamed to the player (remembered as S[name])
G.colonyAnt = (x, y, z, kind, owner, name = "pet") => {
  const e = G.ow.spawnEntity("ants:ant", { x, y, z });
  e.triggerEvent("ants:colony_" + kind);
  e.addTag("ants_colony");
  mc.system.runTimeout(() => e.getComponent("minecraft:tameable")?.tame(owner), 2);
  G.S[name] = e;
  return e.id;
};
// fight(p, e): the player bites e again and again until it is gone; resolves with the number of bites
G.fight = (p, e, tries = 12) =>
  new Promise((done) => {
    let n = 0;
    const id = mc.system.runInterval(() => {
      if (!e.isValid || n >= tries) {
        mc.system.clearRun(id);
        done(n);
        return;
      }
      p.lookAtEntity(e);
      p.attackEntity(e);
      n++;
    }, 12);
  });
// slotOf(p, id): which inventory slot holds that item (-1 = none)
G.slotOf = (p, id) => {
  const c = p.getComponent("minecraft:inventory").container;
  for (let i = 0; i < c.size; i++) if (c.getItem(i)?.typeId === id) return i;
  return -1;
};
// what dies and who did it (to see what script can still read about a dead mob)
G.S.deaths = [];
mc.world.afterEvents.entityDie.subscribe((ev) => {
  let monster = "?";
  try {
    monster = ev.deadEntity.matches({ families: ["monster"] });
  } catch (e) {
    monster = "ERR " + e;
  }
  G.S.deaths.push({ type: ev.deadEntity.typeId, monster, by: ev.damageSource?.damagingEntity?.typeId ?? null, cause: ev.damageSource?.cause });
});

// ---- helpers for the ant jobs tests (tools/test_ant_jobs.py)
// Every ants:ev_* / ants:go_* / ants:set_job_* event an ant fires, newest last: [tick, ant id, event]
G.S.ev = [];
mc.world.afterEvents.dataDrivenEntityTrigger.subscribe((ev) => {
  const id = ev.eventId;
  if (id.startsWith("ants:ev_") || id.startsWith("ants:go_") || id.startsWith("ants:set_job_")) {
    G.S.ev.push([mc.system.currentTick, ev.entity.id, id.slice(5)]);
    if (G.S.ev.length > 400) G.S.ev.shift();
  }
}, { entityTypes: ["ants:ant"] });
// Block taps by (simulated) players, to see which events they fire: [which, block, item]
G.S.taps = [];
mc.world.beforeEvents.playerInteractWithBlock.subscribe((ev) => G.S.taps.push(["before", ev.block.typeId, ev.itemStack?.typeId ?? "", ev.isFirstEvent]));
mc.world.afterEvents.playerInteractWithBlock.subscribe((ev) => G.S.taps.push(["after", ev.block.typeId, ev.itemStack?.typeId ?? "", ev.isFirstEvent]));
G.E = (id) => mc.world.getEntity(id);
// mk(kind, x, y, z, side = "colony", owner): a new ant; returns its id. owner = a player to tame it to.
G.mk = (kind, x, y, z, side = "colony", owner) => {
  const e = G.ow.spawnEntity("ants:ant", { x, y, z }, { spawnEvent: `ants:${side}_${kind}` });
  if (owner) mc.system.runTimeout(() => e.getComponent("minecraft:tameable")?.tame(owner), 3);
  return e.id;
};
// st(id): what an ant is doing right now
G.st = (id) => {
  const e = G.E(id);
  if (!e?.isValid) return null;
  const h = e.getComponent("minecraft:health");
  return { pos: G.v3(e.location), job: e.getProperty("ants:job"), task: e.getProperty("ants:task"), carry: e.getProperty("ants:carry"),
    working: e.getProperty("ants:working"), hp: h?.currentValue, tame: e.getComponent("minecraft:tameable")?.isTamed ?? null };
};
// crew(): every colony ant in one line each: [id, job, task, carry, working, x, y, z]
G.crew = () => G.ow.getEntities({ type: "ants:ant", tags: ["ants_colony"] }).map((e) => [e.id, e.getProperty("ants:job"), e.getProperty("ants:task"),
  e.getProperty("ants:carry"), e.getProperty("ants:working") ? 1 : 0, ...G.v3(e.location).map((n) => Math.round(n * 10) / 10)]);
// cnt(type, x0, y0, z0, x1, y1, z1): how many blocks of that type are in the box
G.cnt = (type, x0, y0, z0, x1, y1, z1) => {
  let n = 0;
  for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) if (G.ow.getBlock({ x, y, z })?.typeId === type) n++;
  return n;
};
// where(type, x0, y0, z0, x1, y1, z1): the first block of that type in the box, as [x, y, z] (or null)
G.where = (type, x0, y0, z0, x1, y1, z1) => {
  for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) if (G.ow.getBlock({ x, y, z })?.typeId === type) return [x, y, z];
  return null;
};
// hold(name, item, amount): put that in the player's hand (no item = an empty hand).  use(name, x, y, z): tap a block.
G.hold = (name, item, amount = 1) => {
  const p = G.P[name];
  p.selectedSlotIndex = 0;
  p.getComponent("minecraft:inventory").container.setItem(0, item ? new mc.ItemStack(item, amount) : undefined);
  return 1;
};
G.use = (name, x, y, z) => G.P[name].useItemInSlotOnBlock(0, { x, y, z }, mc.Direction.Up);
G.hand = (name) => {
  const it = G.P[name].getComponent("minecraft:inventory").container.getItem(0);
  return it ? it.typeId + "x" + it.amount : "";
};
G.clearAnts = () => {
  const all = G.ow.getEntities({ type: "ants:ant" });
  for (const e of all) e.remove();
  return all.length;
};
G.evOf = (id) => G.S.ev.filter((r) => r[1] === id).map((r) => r[2]);
G.blk = (x, y, z) => G.ow.getBlock({ x, y, z })?.typeId ?? "?";
G.blkState = (x, y, z, name) => G.ow.getBlock({ x, y, z })?.permutation.getState(name);
G.d3 = (a, b) => Math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2);
// how many game ticks pass in `seconds` of real time (20 per second = no lag)
G.tps = (seconds) => new Promise((done) => {
  const t0 = mc.system.currentTick, w0 = Date.now();
  const id = mc.system.runInterval(() => {
    if (Date.now() - w0 >= seconds * 1000) {
      mc.system.clearRun(id);
      done(G.r3(((mc.system.currentTick - t0) * 1000) / (Date.now() - w0)));
    }
  }, 1);
});

// ---- helpers for the raid tests (tools/test_ant_raids.py)
// raiders(): everything tagged ants_raider: [id, short type, x, y, z, health, ants:type or 0, is family ant_raider, name]
G.raiders = () => G.ow.getEntities({ tags: ["ants_raider"] }).map((e) => {
  let kind = 0;
  try {
    kind = e.getProperty("ants:type") ?? 0;
  } catch {}
  return [e.id, e.typeId.split(":")[1], ...G.v3(e.location).map((n) => Math.round(n * 10) / 10), G.hp(e), kind, e.matches({ families: ["ant_raider"] }), e.nameTag];
});
// bite(victim id, biter id, amount): the biter hurts the victim (so "who did it" is right). Returns the victim's health after.
G.bite = (victim, by, amount) => {
  const v = G.E(victim);
  v.applyDamage(amount, { cause: mc.EntityDamageCause.entityAttack, damagingEntity: G.E(by) });
  return G.hp(v);
};
// tagged(tag): how many colony ants carry that tag.   fx(id, effect): the level of an effect on an entity (0 = none)
G.tagged = (tag) => G.ow.getEntities({ type: "ants:ant", tags: ["ants_colony", tag] }).length;
G.fx = (id, effect) => {
  const f = G.E(id)?.getEffect(effect);
  return f ? f.amplifier + 1 : 0;
};
// flatTo(x, z): how far every colony ant is from that spot (sideways), rounded: [[distance, y], ...]
G.flatTo = (x, z) => G.ow.getEntities({ type: "ants:ant", tags: ["ants_colony"] }).map((e) => [Math.round(Math.hypot(e.location.x - x, e.location.z - z) * 10) / 10, Math.round(e.location.y * 10) / 10]);
G.queen = () => G.ow.getEntities({ type: "ants:queen" })[0];

mc.system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id !== "antt:js") return;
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

// ---- helpers for the raid boss tests (tools/test_ant_bosses.py)
// boss(type, x, y, z, size): a new "antlion" or "anteater" (size 0 = no size event); returns its id
G.boss = (type, x, y, z, size = 0) =>
  G.ow.spawnEntity("ants:" + type, { x, y, z }, size ? { spawnEvent: "ants:size_" + size } : undefined).id;
// bst(id): where a boss is, its health, and which of these families it has
G.bst = (id) => {
  const e = G.E(id);
  if (!e?.isValid) return null;
  const h = e.getComponent("minecraft:health");
  return { pos: G.v3(e.location), hp: G.r3(h.currentValue), max: h.effectiveMax,
    fam: ["antlion", "anteater", "ant_raider", "monster", "mob"].filter((f) => e.matches({ families: [f] })) };
};
// every hit a boss gives or takes, newest last: [tick, who was hurt, damage, who did it, cause]
G.S.hits = [];
mc.world.afterEvents.entityHurt.subscribe((ev) => {
  const by = ev.damageSource?.damagingEntity?.typeId ?? "";
  const isBoss = (t) => t === "ants:antlion" || t === "ants:anteater";
  if (isBoss(ev.hurtEntity.typeId) || isBoss(by)) G.S.hits.push([mc.system.currentTick, ev.hurtEntity.typeId, G.r3(ev.damage), by, ev.damageSource?.cause]);
});
// every event a boss fires (ants:size_1, ants:swipe, ants:swipe_done...), newest last: [tick, boss id, event]
G.S.bev = [];
mc.world.afterEvents.dataDrivenEntityTrigger.subscribe((ev) => G.S.bev.push([mc.system.currentTick, ev.entity.id, ev.eventId]),
  { entityTypes: ["ants:antlion", "ants:anteater"] });
// drift(id, ticks): the farthest a mob gets from where it is now during the next ticks
G.drift = (id, ticks) =>
  new Promise((done) => {
    const e = G.E(id);
    const from = { ...e.location };
    let far = 0, n = 0;
    const run = mc.system.runInterval(() => {
      if (e.isValid) far = Math.max(far, G.d3(e.location, from));
      if (++n >= ticks) {
        mc.system.clearRun(run);
        done(G.r3(far));
      }
    }, 1);
  });
// swipe(bossId, victimId, ticks): fire ants:swipe on the anteater and watch a victim for some ticks:
// away = how much farther from the boss it got, up = how high it flew, hp0 / hp1 = health before / after (0 = gone)
G.swipe = (bossId, victimId, ticks = 40) =>
  new Promise((done) => {
    const boss = G.E(bossId), v = G.E(victimId);
    const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
    const d0 = flat(v.location, boss.location), y0 = v.location.y, hp0 = G.hp(v);
    let away = 0, up = 0, hp1 = hp0, n = 0;
    boss.triggerEvent("ants:swipe");
    const run = mc.system.runInterval(() => {
      if (v.isValid) {
        away = Math.max(away, flat(v.location, boss.location) - d0);
        up = Math.max(up, v.location.y - y0);
        hp1 = G.hp(v);
      } else hp1 = 0;
      if (++n >= ticks) {
        mc.system.clearRun(run);
        done({ start: G.r3(d0), away: G.r3(away), up: G.r3(up), hp0, hp1 });
      }
    }, 1);
  });
// gone(type): remove every mob of that type; returns how many there were
G.gone = (type) => {
  const all = G.ow.getEntities({ type });
  for (const e of all) e.remove();
  return all.length;
};

// ==== helpers for the picnic food tests (tools/test_ant_meals.py) - begin ====
// every item a player finishes eating or drinking, newest last: [player name, item id]
G.S.eaten = [];
mc.world.afterEvents.itemCompleteUse.subscribe((ev) => G.S.eaten.push([ev.source.name, ev.itemStack.typeId]));
// hunger(p): the player's food bar (0-20), or null when this game version cannot tell.  setHunger(p, n) sets it.
G.hungerOf = (p) => {
  const c = p.getComponent("minecraft:player.hunger");
  return c ? G.r3(c.currentValue) : null;
};
G.setHunger = (p, n) => {
  const c = p.getComponent("minecraft:player.hunger");
  if (!c) return false;
  c.setCurrentValue(n);
  return true;
};
// satOf(p) / setSat(p, n): the hidden "how long until I am hungry again" number (saturation)
G.satOf = (p) => {
  const c = p.getComponent("minecraft:player.saturation");
  return c ? G.r3(c.currentValue) : null;
};
G.setSat = (p, n) => {
  const c = p.getComponent("minecraft:player.saturation");
  if (!c) return false;
  c.setCurrentValue(n);
  return true;
};
// eat(name, item, amount, ticks): hold a stack of `item` and eat for some ticks; resolves with what happened:
// left = what is in the hand afterwards, before / after = the food bar, done = what the game says was eaten
G.eat = (name, item, amount = 2, ticks = 50) =>
  new Promise((done) => {
    const p = G.P[name];
    G.hold(name, item, amount);
    const before = G.hungerOf(p), n0 = G.S.eaten.length;
    const started = p.useItemInSlot(0);
    mc.system.runTimeout(() => {
      p.stopUsingItem();
      done({ started, left: G.hand(name), before, after: G.hungerOf(p), sat: G.satOf(p), done: G.S.eaten.slice(n0).map((r) => r[1]) });
    }, ticks);
  });
// stackSize(id): how many of that item fit in one stack.   have(p): everything the player carries as {id: how many}
G.stackSize = (id) => new mc.ItemStack(id, 1).maxAmount;
G.have = (p) => {
  const c = p.getComponent("minecraft:inventory").container;
  const o = {};
  for (let i = 0; i < c.size; i++) {
    const it = c.getItem(i);
    if (it) o[it.typeId] = (o[it.typeId] ?? 0) + it.amount;
  }
  return o;
};
// ==== helpers for the picnic food tests - end ====

// ==== helpers for the restaurant tests (tools/test_ant_restaurants.py, test_ant_restaurants_wild.py) - begin ====
// every time a player is hurt, newest last: [player name, damage, cause]   (a cook must never add to this list)
G.S.playerHurt = [];
mc.world.afterEvents.entityHurt.subscribe((ev) => {
  if (ev.hurtEntity.typeId === "minecraft:player") G.S.playerHurt.push([ev.hurtEntity.name, G.r3(ev.damage), ev.damageSource?.cause]);
});
// boxOf(x0, y0, z0, x1, y1, z1): every block of the box: { pal: [type ids], cells: "one letter per block" }
// (in the order x, then z, then y; letters a, b, c... stand for pal[0], pal[1], pal[2]...; ? = not loaded)
G.boxOf = (x0, y0, z0, x1, y1, z1) => {
  const pal = [];
  let cells = "";
  for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) {
    let t;
    try {
      t = G.ow.getBlock({ x, y, z })?.typeId;
    } catch {}
    if (!t) {
      cells += "?";
      continue;
    }
    let i = pal.indexOf(t);
    if (i < 0) i = pal.push(t) - 1;
    cells += String.fromCharCode(i < 26 ? 97 + i : 65 + i - 26);
  }
  return { pal, cells };
};
// seen(type, x, z, r, y0, y1): where blocks of that type are in the square round x, z: [[x, y, z], ...]
G.seen = (type, x, z, r, y0 = -64, y1 = 319) => {
  const vol = new mc.BlockVolume({ x: x - r, y: y0, z: z - r }, { x: x + r, y: y1, z: z + r });
  return [...G.ow.getBlocks(vol, { includeTypes: [type] }, true).getBlockLocationIterator()].map((p) => [p.x, p.y, p.z]);
};
// liquidIn(x0, y0, z0, x1, y1, z1): how many blocks of the box are water or lava
G.liquidIn = (x0, y0, z0, x1, y1, z1) => {
  let n = 0;
  for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) if (G.ow.getBlock({ x, y, z })?.isLiquid) n++;
  return n;
};
// stroll(name, x, y, z, ticks): walk in a straight line to that place; resolves with where the player is afterwards
// (was called walk too, until the drink tests' walk() below replaced it)
G.stroll = (name, x, y, z, ticks = 60) =>
  new Promise((done) => {
    const p = G.P[name];
    p.moveToLocation({ x, y, z });
    mc.system.runTimeout(() => done(G.v3(p.location)), ticks);
  });
// cooks(x, y, z, r): the cooks near a place: [[id, x, y, z, health], ...]
G.cooks = (x, y, z, r = 16) =>
  G.ow.getEntities({ type: "ants:cook", location: { x, y, z }, maxDistance: r }).map((e) => [e.id, ...G.v3(e.location), G.hp(e)]);
// ==== helpers for the restaurant tests - end ====
// ---- helpers for the village tests (tools/test_ant_village.py) ---- (start of block)
// villager(x, y, z, event, type): a new villager (event "minecraft:entity_born" = a baby); returns its id
G.villager = (x, y, z, event, type = "minecraft:villager_v2") =>
  G.ow.spawnEntity(type, { x, y, z }, event ? { spawnEvent: event } : undefined).id;
// vst(id): where a villager is, and whether it is a baby / asleep
G.vst = (id) => {
  const e = G.E(id);
  if (!e?.isValid) return null;
  return { pos: G.v3(e.location), baby: !!e.getComponent("minecraft:is_baby"), asleep: e.isSleeping, type: e.typeId };
};
// lying(x, y, z, r): dropped items around a spot: [[item id, amount, has the ants_crumb tag, x, y, z], ...]
G.lying = (x, y, z, r = 4) =>
  G.ow.getEntities({ type: "minecraft:item", location: { x, y, z }, maxDistance: r }).map((e) => {
    const it = e.getComponent("minecraft:item").itemStack;
    return [it.typeId, it.amount, e.hasTag("ants_crumb"), ...G.v3(e.location)];
  });
// clearItems(): take away every dropped item; returns how many there were
G.clearItems = () => G.gone("minecraft:item");
// carry(name, id): move that item from anywhere in the player's bag to slot 0 and hold it; returns how many (0 = has none)
G.carry = (name, id) => {
  const p = G.P[name];
  const c = p.getComponent("minecraft:inventory").container;
  const slot = G.slotOf(p, id);
  if (slot < 0) return 0;
  if (slot !== 0) c.swapItems(slot, 0, c);
  p.selectedSlotIndex = 0;
  return c.getItem(0).amount;
};
// emptyBag(name): the player carries nothing at all
G.emptyBag = (name) => {
  G.P[name].getComponent("minecraft:inventory").container.clearAll();
  return 1;
};
// ---- (end of the village block)
// ---- helpers for the drink tests (tools/test_ant_drinks.py) --------------------------- start
// walk(name, x, y, z): the player finds its own way there on foot. Returns whether a whole path exists and how long it is.
G.walk = (name, x, y, z, speed = 1) => {
  const r = G.P[name].navigateToLocation({ x, y, z }, speed);
  let steps = -1;
  try {
    steps = r.getPath().length;
  } catch {}
  return { full: r.isFullPath, steps };
};
// amp(name, effect): the level of an effect on a player, counted from 0 (-1 = the player does not have it)
G.amp = (name, effect) => G.P[name].getEffect(effect)?.amplifier ?? -1;
// sip(name, item, n): put n of a drink in the player's hand, with a full tummy and no effects, and start drinking
G.sip = (name, item, n = 2) => {
  const p = G.P[name];
  for (const e of p.getEffects()) p.removeEffect(e.typeId);
  p.getComponent("minecraft:player.hunger")?.setCurrentValue(20);
  G.hold(name, item, n);
  return p.useItemInSlot(0);
};
// ---- helpers for the drink tests ------------------------------------------------------- end
// ---- helpers for the prank tests (tools/test_ant_pranks.py) ---------------------------- start
// every time a villager is hurt, newest last: [villager id, damage, cause]   (pranks must never add to this list)
G.S.villagerHurt = [];
mc.world.afterEvents.entityHurt.subscribe((ev) => {
  if (ev.hurtEntity.typeId.startsWith("minecraft:villager")) G.S.villagerHurt.push([ev.hurtEntity.id, G.r3(ev.damage), ev.damageSource?.cause]);
});
// turn(id, yaw): make a mob face that way (0 = +z, 180 = -z, 90 = -x, -90 = +x); returns where it looks now
G.turn = (id, yaw) => {
  const e = G.E(id);
  e.setRotation({ x: 0, y: yaw });
  return G.v3(e.getViewDirection());
};
// moves(ids, ticks): watch mobs for some ticks: for each one [highest rise, farthest it got sideways from where it was]
G.moves = (ids, ticks = 30) =>
  new Promise((done) => {
    const es = ids.map((id) => G.E(id));
    const from = es.map((e) => ({ ...e.location }));
    const out = es.map(() => [0, 0]);
    let n = 0;
    const run = mc.system.runInterval(() => {
      es.forEach((e, i) => {
        if (!e?.isValid) return;
        out[i][0] = Math.max(out[i][0], e.location.y - from[i].y);
        out[i][1] = Math.max(out[i][1], Math.hypot(e.location.x - from[i].x, e.location.z - from[i].z));
      });
      if (++n >= ticks) {
        mc.system.clearRun(run);
        done(out.map(([a, b]) => [G.r3(a), G.r3(b)]));
      }
    }, 1);
  });
// useOn(name, id, item): hold the item in slot 0, look at the mob and use the item; returns useItemInSlot's answer
G.useOn = (name, id, item) => {
  const p = G.P[name];
  if (item) G.hold(name, item);
  p.lookAtEntity(G.E(id));
  return p.useItemInSlot(0);
};
// ---- helpers for the prank tests --------------------------------------------------------- end

// ---- helpers for the Big Picnic tests (tools/test_ant_bigpicnic.py) ----------------------- begin
// ridingOn(e): the type of the thing a mob rides (null = nothing)
G.ridingOn = (e) => {
  try {
    return e.getComponent("minecraft:riding")?.entityRidingOn?.typeId ?? null;
  } catch {
    return null;
  }
};
// villagersAt(x, y, z, r): the villagers near a place, each once: [[id, x, y, z, baby, what it rides, health], ...]
G.villagersAt = (x, y, z, r = 16) => {
  const seen = new Map();
  for (const type of ["minecraft:villager_v2", "minecraft:villager"]) {
    for (const e of G.ow.getEntities({ type, location: { x, y, z }, maxDistance: r })) seen.set(e.id, e);
  }
  return [...seen.values()].map((e) => [e.id, ...G.v3(e.location), !!e.getComponent("minecraft:is_baby"), G.ridingOn(e), G.hp(e)]);
};
// strays(ids, x, z, ticks): watch mobs for some ticks: the farthest each one got (sideways) from x, z, and from where it started
G.strays = (ids, x, z, ticks = 100) =>
  new Promise((done) => {
    const es = ids.map((id) => G.E(id));
    const from = es.map((e) => ({ ...e.location }));
    const out = es.map(() => [0, 0]);
    let n = 0;
    const run = mc.system.runInterval(() => {
      es.forEach((e, i) => {
        if (!e?.isValid) return;
        out[i][0] = Math.max(out[i][0], Math.hypot(e.location.x - x, e.location.z - z));
        out[i][1] = Math.max(out[i][1], Math.hypot(e.location.x - from[i].x, e.location.z - from[i].z));
      });
      if (++n >= ticks) {
        mc.system.clearRun(run);
        done(out.map(([a, b]) => [G.r3(a), G.r3(b)]));
      }
    }, 1);
  });
// hitBlock(name, x, y, z): the player starts to break a block (a "bite"); returns what breakBlock says
G.hitBlock = (name, x, y, z) => G.P[name].breakBlock({ x, y, z });
// ---- helpers for the Big Picnic tests ------------------------------------------------------ end

// ---- helpers for the beetle tests (tools/test_ant_beetle.py) ------------------------------ begin
// beetles(): every beetle: [id, x, y, z, health]
G.beetles = () => G.ow.getEntities({ type: "ants:beetle" }).map((e) => [e.id, ...G.v3(e.location), G.hp(e)]);
// every hit a beetle gives or takes, newest last: [tick, who was hurt (type), damage, who did it (type), id of the one hurt]
G.S.bhits = [];
mc.world.afterEvents.entityHurt.subscribe((ev) => {
  const by = ev.damageSource?.damagingEntity?.typeId ?? "";
  if (ev.hurtEntity.typeId === "ants:beetle" || by === "ants:beetle") {
    G.S.bhits.push([mc.system.currentTick, ev.hurtEntity.typeId, G.r3(ev.damage), by, ev.hurtEntity.id]);
    if (G.S.bhits.length > 300) G.S.bhits.shift();
  }
});
// tossed(victim, wait, ticks): wait (at most `wait` ticks) until a beetle hits the victim, then watch it for `ticks`:
// up = how high it flew, away = how much farther from the beetle it got, hp0 / hp1 = health before the hit / at the end,
// float = it had Slow Falling two ticks after the hit, hits = how often a beetle hit it while we watched. null = never hit.
G.tossed = (v, wait = 400, ticks = 50) =>
  new Promise((done) => {
    const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
    const hpBefore = G.hp(v);
    let n = 0, at = -1, y0 = 0, d0 = 0, from, up = 0, away = 0, float = false, hits = 0;
    const sub = mc.world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id !== v.id || ev.damageSource?.damagingEntity?.typeId !== "ants:beetle") return;
      hits++;
      if (at >= 0) return;
      at = n;
      from = { ...ev.damageSource.damagingEntity.location };
      y0 = v.location.y;
      d0 = flat(v.location, from);
    });
    const run = mc.system.runInterval(() => {
      n++;
      if (at >= 0 && v.isValid) {
        up = Math.max(up, v.location.y - y0);
        away = Math.max(away, flat(v.location, from) - d0);
        if (n === at + 3) float = !!v.getEffect("slow_falling");
      }
      if ((at < 0 && n >= wait) || (at >= 0 && n >= at + ticks) || !v.isValid) {
        mc.system.clearRun(run);
        mc.world.afterEvents.entityHurt.unsubscribe(sub);
        done(at < 0 ? null : { waited: at, up: G.r3(up), away: G.r3(away), hp0: hpBefore, hp1: v.isValid ? G.hp(v) : 0, float, hits, start: G.r3(d0) });
      }
    }, 1);
  });
// pace(e, ticks): how far something gets (sideways) in that many ticks, in blocks per second
G.pace = (e, ticks = 40) =>
  new Promise((done) => {
    const from = { ...e.location };
    mc.system.runTimeout(() => done(G.r3((Math.hypot(e.location.x - from.x, e.location.z - from.z) * 20) / ticks)), ticks);
  });
// duel(p, e, every, reach, limit): the player stands its ground and bites e every `every` ticks whenever it is within `reach`
// blocks, until one of them is beaten: { won, bites, hp (the player's), left (e's health), ticks }
G.duel = (p, e, every = 10, reach = 2, limit = 1200) =>
  new Promise((done) => {
    let n = 0, bites = 0;
    const run = mc.system.runInterval(() => {
      n++;
      const dead = !p.isValid || G.hp(p) <= 0;
      if (dead || !e.isValid || n >= limit) {
        mc.system.clearRun(run);
        done({ won: !e.isValid, bites, hp: p.isValid ? G.hp(p) : 0, left: e.isValid ? G.hp(e) : 0, ticks: n });
        return;
      }
      if (n % every === 0 && G.d3(p.location, e.location) <= reach) {
        p.lookAtEntity(e);
        p.attackEntity(e);
        bites++;
      }
    }, 1);
  });
// ---- helpers for the beetle tests --------------------------------------------------------- end

// ---- helpers for the sleep tests (tools/test_ant_sleep.py) -------------------------------- begin
// setHp(p, n): set a player's health; returns it.   lie(name, x, y, z): the player gets into the bed at that block.
G.setHp = (p, n) => {
  p.getComponent("minecraft:health").setCurrentValue(n);
  return G.hp(p);
};
G.lie = (name, x, y, z) => G.P[name].interactWithBlock({ x, y, z });
// asleep(name): [is the player lying in a bed, the time of day]
G.asleep = (name) => [G.P[name].isSleeping, mc.world.getTimeOfDay()];
// ---- helpers for the sleep tests ---------------------------------------------------------- end

// ---- helpers for the cockroach + centipede tests (tools/test_ant_crawlers.py) ------------- begin
// crawlers(kind): every "cockroach" or "centipede": [id, x, y, z, health]
G.crawlers = (kind) => G.ow.getEntities({ type: "ants:" + kind }).map((e) => [e.id, ...G.v3(e.location), G.hp(e)]);
// every hit a roach or centipede gives or takes, newest last: [tick, who was hurt (type), damage, who did it (type), id of the one hurt, cause]
G.S.chits = [];
mc.world.afterEvents.entityHurt.subscribe((ev) => {
  const by = ev.damageSource?.damagingEntity?.typeId ?? "";
  const ours = (t) => t === "ants:cockroach" || t === "ants:centipede";
  if (ours(ev.hurtEntity.typeId) || ours(by)) {
    G.S.chits.push([mc.system.currentTick, ev.hurtEntity.typeId, G.r3(ev.damage), by, ev.hurtEntity.id, ev.damageSource?.cause]);
    if (G.S.chits.length > 300) G.S.chits.shift();
  }
});
// chitsBy(type, victim type): the hits that mob type gave to that kind of victim
G.chitsBy = (by, victim) => G.S.chits.filter((h) => h[3] === by && (!victim || h[1] === victim));
// track(id, name, ticks, every): watch a mob: its distance (sideways) from that player, every few ticks
G.track = (id, name, ticks = 100, every = 5) =>
  new Promise((done) => {
    const e = G.E(id), p = G.P[name], out = [];
    let n = 0;
    const run = mc.system.runInterval(() => {
      if (n % every === 0) out.push(e?.isValid ? Math.round(Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z) * 10) / 10 : -1);
      if (++n > ticks) {
        mc.system.clearRun(run);
        done(out);
      }
    }, 1);
  });
// held(id): what a mob holds in its main hand: an item id, null (nothing) or "ERR ..." / "?" when the game cannot tell
G.held = (id) => {
  try {
    const q = G.E(id).getComponent("minecraft:equippable");
    if (!q) return "?";
    return q.getEquipment(mc.EquipmentSlot.Mainhand)?.typeId ?? null;
  } catch (e) {
    return "ERR " + e;
  }
};
G.prop = (id, name) => G.E(id)?.getProperty(name);
// lay(item, x, y, z, n): put a dropped item there, lying still; returns the item entity's id
G.lay = (item, x, y, z, n = 1) => {
  const e = G.ow.spawnItem(new mc.ItemStack(item, n), { x, y, z });
  e.clearVelocity();
  return e.id;
};
// fxOf(name): the effects a player has: [[effect, level counted from 0, ticks left], ...]
G.fxOf = (name) => G.P[name].getEffects().map((e) => [e.typeId, e.amplifier, e.duration]);
// yTop(id, ticks): the highest a mob gets in the next ticks
G.yTop = (id, ticks = 100) =>
  new Promise((done) => {
    const e = G.E(id);
    let top = e.location.y, n = 0;
    const run = mc.system.runInterval(() => {
      if (e.isValid) top = Math.max(top, e.location.y);
      if (++n >= ticks) {
        mc.system.clearRun(run);
        done(G.r3(top));
      }
    }, 1);
  });
// fam(id, names): which of these families a mob is in: [true, false, ...]
G.fam = (id, names) => names.map((f) => G.E(id).matches({ families: [f] }));
// hurt(id, n, by): that player hurts a mob (so "who did it" is right); returns the mob's health afterwards (0 = beaten)
G.hurt = (id, n, by) => {
  const e = G.E(id);
  e.applyDamage(n, { cause: mc.EntityDamageCause.entityAttack, damagingEntity: by ? G.P[by] : undefined });
  return e.isValid ? G.hp(e) : 0;
};
// roach(x, y, z, thief): a new cockroach that is a food thief (true) or an honest one (false); returns its id
// (the event comes a few ticks after the roach, so the roach's own coin toss at birth cannot undo it)
G.roach = (x, y, z, thief) => {
  const e = G.ow.spawnEntity("ants:cockroach", { x, y, z });
  mc.system.runTimeout(() => e.isValid && e.triggerEvent(thief ? "ants:thief" : "ants:honest"), 4);
  G.S.mob = e;
  return e.id;
};
// pocket(id): what a roach has in its pocket: "item idxN", null (empty) or "none" (an honest roach has no pocket)
G.pocket = (id) => {
  const c = G.E(id)?.getComponent("minecraft:inventory")?.container;
  if (!c) return "none";
  const i = c.getItem(0);
  return i ? i.typeId + "x" + i.amount : null;
};
// ---- helpers for the cockroach + centipede tests ------------------------------------------- end
// ---- helpers for the bee and fly tests (tools/test_ant_flyers.py) -------------------------- begin
// flyers(type): every bee or fly: [id, x, y, z, health, mood (the bee's variant: 0 calm, 1 angry, 2 resting)]
G.flyers = (type) => G.ow.getEntities({ type }).map((e) => [e.id, ...G.v3(e.location), G.hp(e), e.getComponent("minecraft:variant")?.value ?? 0]);
G.mood = (id) => G.E(id)?.getComponent("minecraft:variant")?.value ?? -1;
// every hit a bee or a fly gives or takes, newest last: [tick, who was hurt (type), damage, who did it (type), id of the one hurt, id of who did it]
G.S.fhits = [];
mc.world.afterEvents.entityHurt.subscribe((ev) => {
  const by = ev.damageSource?.damagingEntity;
  const t = by?.typeId ?? "";
  const mine = (id) => id === "ants:bee" || id === "ants:fly";
  if (mine(ev.hurtEntity.typeId) || mine(t)) {
    G.S.fhits.push([mc.system.currentTick, ev.hurtEntity.typeId, G.r3(ev.damage), t, ev.hurtEntity.id, by?.id ?? ""]);
    if (G.S.fhits.length > 300) G.S.fhits.shift();
  }
  // a bee's sting: the Poison the stung player has two ticks later: [ticks left, amplifier] or null
  if (t === "ants:bee" && ev.hurtEntity.typeId === "minecraft:player") {
    const p = ev.hurtEntity;
    mc.system.runTimeout(() => {
      const e = p.isValid ? p.getEffect("poison") : undefined;
      G.S.poisoned.push(e ? [e.duration, e.amplifier] : null);
    }, 2);
  }
});
G.S.poisoned = [];
// air(type, ticks, floor): watch every mob of that type for some ticks. For each one:
// [lowest, highest, average height above `floor`, part of the time it was on the ground (0-1), how far it got sideways]
G.air = (type, ticks = 100, floor = -60) =>
  new Promise((done) => {
    const es = G.ow.getEntities({ type });
    const from = es.map((e) => ({ ...e.location }));
    const st = es.map(() => ({ lo: 1e9, hi: -1e9, sum: 0, n: 0, ground: 0, far: 0 }));
    let n = 0;
    const run = mc.system.runInterval(() => {
      es.forEach((e, i) => {
        if (!e.isValid) return;
        const h = e.location.y - floor, s = st[i];
        s.lo = Math.min(s.lo, h);
        s.hi = Math.max(s.hi, h);
        s.sum += h;
        s.n++;
        if (e.isOnGround) s.ground++;
        s.far = Math.max(s.far, Math.hypot(e.location.x - from[i].x, e.location.z - from[i].z));
      });
      if (++n >= ticks) {
        mc.system.clearRun(run);
        done(st.filter((s) => s.n).map((s) => [G.r3(s.lo), G.r3(s.hi), G.r3(s.sum / s.n), G.r3(s.ground / s.n), G.r3(s.far)]));
      }
    }, 1);
  });
// moods(id, ticks): the bee's mood every tick it changed: [[tick offset, mood], ...]
G.moods = (id, ticks = 200) =>
  new Promise((done) => {
    const e = G.E(id);
    const out = [];
    let n = 0, last = -2;
    const run = mc.system.runInterval(() => {
      const m = e?.isValid ? (e.getComponent("minecraft:variant")?.value ?? 0) : -1;
      if (m !== last) out.push([n, (last = m)]);
      if (++n >= ticks || m === -1) {
        mc.system.clearRun(run);
        done(out);
      }
    }, 1);
  });
// moodsOf(ids, ticks): the same for several bees at once: one list of [tick offset, mood] for each
G.moodsOf = (ids, ticks = 200) =>
  new Promise((done) => {
    const es = ids.map((id) => G.E(id));
    const out = ids.map(() => []);
    const last = ids.map(() => -2);
    let n = 0;
    const run = mc.system.runInterval(() => {
      es.forEach((e, i) => {
        const m = e?.isValid ? (e.getComponent("minecraft:variant")?.value ?? 0) : -1;
        if (m !== last[i]) out[i].push([n, (last[i] = m)]);
      });
      if (++n >= ticks) {
        mc.system.clearRun(run);
        done(out);
      }
    }, 1);
  });
// nearTo(type, x, y, z, r): how many mobs of that type are within r blocks of a place
G.nearTo = (type, x, y, z, r) => G.ow.getEntities({ type, location: { x, y, z }, maxDistance: r }).length;
// fxOne(name, effect): [ticks left, amplifier] of an effect on a player, or null  (fxOf is the crawlers' list)
G.fxOne = (name, effect) => {
  const e = G.P[name].getEffect(effect);
  return e ? [e.duration, e.amplifier] : null;
};
// crowd(name, id, floor, ticks): the player keeps stepping right up to a calm bee (a block from it, on the ground)
// for some ticks -> the bee's moods on the way: [[tick offset, mood], ...]
G.crowd = (name, id, floor, ticks = 200) =>
  new Promise((done) => {
    const p = G.P[name], e = G.E(id);
    const out = [];
    let n = 0, last = -2;
    const run = mc.system.runInterval(() => {
      const m = e?.isValid ? (e.getComponent("minecraft:variant")?.value ?? 0) : -1;
      if (m !== last) out.push([n, (last = m)]);
      if (m === 0 && n % 4 === 0) p.teleport({ x: e.location.x + 1, y: floor, z: e.location.z });
      if (++n >= ticks || m === -1) {
        mc.system.clearRun(run);
        done(out);
      }
    }, 1);
  });
// ---- helpers for the bee and fly tests ----------------------------------------------------- end

// ---- helpers for the Rich Guy's Mansion tests (tools/test_ant_mansion.py) ------------------- begin
// rgLayer(x0, y, z0, w, d): one level of a house, as boxOf gives it: { pal, cells }
G.rgLayer = (x0, y, z0, w, d) => G.boxOf(x0, y, z0, x0 + w - 1, y, z0 + d - 1);
// rgTop(x, y, z): how high the top of that block is on its west, east, north and south side (which way does a stair climb?)
G.rgTop = (x, y, z) =>
  [[0.2, 0.5], [0.8, 0.5], [0.5, 0.2], [0.5, 0.8]].map(([dx, dz]) => {
    const hit = G.ow.getBlockFromRay({ x: x + dx, y: y + 2.5, z: z + dz }, { x: 0, y: -1, z: 0 }, { maxDistance: 4 });
    return hit ? G.r3(hit.block.y + hit.faceLocation.y) : null;
  });
// rgGo(name, x, y, z): walk straight there (no path finding).   rgFar(name, x, y, z): [how far away on the flat, how much too high] now
G.rgGo = (name, x, y, z, speed = 1) => (G.P[name].moveToLocation({ x, y, z }, { speed }), 1);
G.rgFar = (name, x, y, z) => {
  const l = G.P[name].location;
  return [G.r3(Math.hypot(l.x - x, l.z - z)), G.r3(l.y - y)];
};
// rgChest(x, y, z): what a chest holds: { item: how many } (null = no chest there)
G.rgChest = (x, y, z) => {
  const c = G.ow.getBlock({ x, y, z })?.getComponent("minecraft:inventory")?.container;
  if (!c) return null;
  const o = {};
  for (let i = 0; i < c.size; i++) {
    const it = c.getItem(i);
    if (it) o[it.typeId] = (o[it.typeId] ?? 0) + it.amount;
  }
  return o;
};
// rgMobs(type): every mob of that kind: [[id, x, y, z, health, variant], ...]
G.rgMobs = (type) =>
  G.ow.getEntities({ type }).map((e) => [e.id, ...G.v3(e.location), G.hp(e), e.getComponent("minecraft:variant")?.value ?? 0]);
// rgItems(x, y, z, r): the items lying round a place: { item: how many }
G.rgItems = (x, y, z, r = 6) => {
  const o = {};
  for (const e of G.ow.getEntities({ type: "minecraft:item", location: { x, y, z }, maxDistance: r })) {
    const it = e.getComponent("minecraft:item")?.itemStack;
    if (it) o[it.typeId] = (o[it.typeId] ?? 0) + it.amount;
  }
  return o;
};
// rgDig(name, x, y, z): the player digs that block out (Survival); resolves with what dropped there: { item: how many }
G.rgDig = (name, x, y, z) =>
  new Promise((done) => {
    const p = G.P[name];
    p.lookAtBlock({ x, y, z });
    p.breakBlock({ x, y, z });
    let n = 0;
    const run = mc.system.runInterval(() => {
      const gone = G.ow.getBlock({ x, y, z })?.isAir;
      if (gone || ++n > 300) {
        mc.system.clearRun(run);
        p.stopBreakingBlock();
        mc.system.runTimeout(() => done({ gone: !!gone, ticks: n, drops: G.rgItems(x + 0.5, y + 0.5, z + 0.5, 3) }), 5);
      }
    }, 1);
  });
// ---- helpers for the Rich Guy's Mansion tests ----------------------------------------------- end
// ---- helpers for the Santa's Workshop tests (tools/test_ant_santa.py) ------------------------ begin
// swLoot(name, x, y, z): the player takes the first thing out of that chest: [item, how many] (null = the chest is empty)
G.swLoot = (name, x, y, z) => {
  const c = G.ow.getBlock({ x, y, z })?.getComponent("minecraft:inventory")?.container;
  for (let i = 0; c && i < c.size; i++) {
    const it = c.getItem(i);
    if (!it) continue;
    c.setItem(i, undefined);
    G.P[name].getComponent("minecraft:inventory").container.addItem(it);
    return [it.typeId, it.amount];
  }
  return null;
};
// swUse(name, item, n): put the thing in the player's hand and use it (in the air); returns useItemInSlot's answer
// (the player's OWN stack is used when they have one: it is moved to the first slot, so "used up" can be seen)
G.swUse = (name, item, n = 1) => {
  const p = G.P[name];
  const inv = p.getComponent("minecraft:inventory").container;
  let own = -1;
  for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === item) { own = i; break; }
  if (own < 0) G.hold(name, item, n);
  else {
    p.selectedSlotIndex = 0;
    if (own !== 0) inv.swapItems(0, own, inv);
  }
  return p.useItemInSlot(0);
};
// swFlight(name, ticks): watch a player: [how high it rose, how far it got sideways from where it was]
G.swFlight = (name, ticks = 100) =>
  new Promise((done) => {
    const p = G.P[name], from = { ...p.location };
    let up = 0, far = 0, n = 0;
    const run = mc.system.runInterval(() => {
      up = Math.max(up, p.location.y - from.y);
      far = Math.max(far, Math.hypot(p.location.x - from.x, p.location.z - from.z));
      if (++n >= ticks) {
        mc.system.clearRun(run);
        done([G.r3(up), G.r3(far)]);
      }
    }, 1);
  });
// swPut(name, item, x, y, z): the player puts a block (the item in its hand) on top of the block at x, y, z
G.swPut = (name, item, x, y, z) => {
  G.hold(name, item, 1);
  return G.P[name].useItemInSlotOnBlock(0, { x, y, z }, mc.Direction.Up);
};
// swSneak(name, on): the player sneaks (or stands up again)
G.swSneak = (name, on) => ((G.P[name].isSneaking = !!on), G.P[name].isSneaking);
// swSnow(): how many snowballs are in the air right now
G.swSnow = () => G.ow.getEntities({ type: "minecraft:snowball" }).length;
// ---- helpers for the Santa's Workshop tests --------------------------------------------------- end
// ==== helpers for the nest defenses tests (tools/test_ant_defenses.py) - begin ====
// dblk(x, y, z): a block and its door states: [id, mode, crack, top, turn] (the states are null for any other block)
G.dblk = (x, y, z) => {
  const b = G.ow.getBlock({ x, y, z });
  const s = b.permutation.getAllStates();
  return [b.typeId, s["ants:mode"] ?? null, s["ants:crack"] ?? null, s["ants:top"] ?? null, s["ants:turn"] ?? null];
};
// keep(name, x0, y0, z0, x1, y1, z1): remember every block in a box.
// changed(name): what is different now: [[x, y, z, before, after], ...]
G.S.kept = {};
G.keep = (name, x0, y0, z0, x1, y1, z1) => {
  const m = [];
  for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) m.push(G.ow.getBlock({ x, y, z })?.typeId ?? "?");
  G.S.kept[name] = { box: [x0, y0, z0, x1, y1, z1], m };
  return m.length;
};
G.changed = (name, most = 150) => {
  const { box, m } = G.S.kept[name];
  const out = [];
  let i = 0;
  for (let x = box[0]; x <= box[3]; x++) for (let y = box[1]; y <= box[4]; y++) for (let z = box[2]; z <= box[5]; z++) {
    const now = G.ow.getBlock({ x, y, z })?.typeId ?? "?";
    if (now !== m[i] && out.length < most) out.push([x, y, z, m[i].replace("minecraft:", ""), now.replace("minecraft:", "")]);
    i++;
  }
  return out;
};
// walkTo(name, x, y, z): the player walks there (and stops at whatever is in the way).   pos(id): where a mob is, or null
G.walkTo = (name, x, y, z) => {
  G.P[name].moveToLocation({ x, y, z });
  return 1;
};
G.pos = (id) => {
  const e = G.E(id);
  return e?.isValid ? G.v3(e.location) : null;
};
// tgt(id): the type of what a mob is after (null = nothing, "?" = this game cannot tell)
G.tgt = (id) => {
  try {
    return G.E(id).target?.typeId ?? null;
  } catch {
    return "?";
  }
};
// again(name): after /reload the list of test players is empty: find this one again
G.again = (name) => {
  G.P[name] = mc.world.getAllPlayers().find((p) => p.name === name);
  return !!G.P[name];
};
// trail(id, ticks): watch a mob for some ticks -> [[tick, x, y, z, health], ...], one row every 2 ticks while it is there
G.trail = (id, ticks = 100) =>
  new Promise((done) => {
    const out = [];
    let n = 0;
    const run = mc.system.runInterval(() => {
      const e = G.E(id);
      if (e?.isValid) out.push([n, ...G.v3(e.location), G.hp(e)]);
      n += 2;
      if (n >= ticks || !e?.isValid) {
        mc.system.clearRun(run);
        done(out);
      }
    }, 2);
  });
// ==== helpers for the nest defenses tests - end ====
