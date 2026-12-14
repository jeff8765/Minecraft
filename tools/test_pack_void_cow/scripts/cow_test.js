// Test helper for tools/test_void_cow.py (needs the Beta APIs experiment).
// Puts simulated players in The End so the test can milk, feed and lead Void Cows, drink
// Void Milk, and let the server do natural mob spawning (it only spawns mobs near players).
// Answers /scriptevent with "@@" console lines.
import { world, system, ItemStack, GameMode, Direction } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";

const out = (s) => console.warn("@@" + s);
const end = () => world.getDimension("the_end");
const COW = "endx:void_cow";
const players = {};
const f1 = (n) => n.toFixed(1);

function below(e) {
  try {
    const l = e.location;
    return end().getBlock({ x: Math.floor(l.x), y: Math.floor(l.y - 0.5), z: Math.floor(l.z) })?.typeId ?? "?";
  } catch {
    return "?";
  }
}

// Log every Void Cow spawn (before end_animals.js may remove it).
world.afterEvents.entitySpawn.subscribe((ev) => {
  const e = ev.entity;
  try {
    if (e.typeId !== COW) return;
    const l = e.location;
    out(`SPAWNED ${e.typeId} ${f1(l.x)} ${f1(l.y)} ${f1(l.z)} cause=${ev.cause} on=${below(e)}`);
  } catch {
    out("SPAWNED (already removed)");
  }
});

const near = (p, type, r) => end().getEntities({ type, location: p.location, maxDistance: r });
const isBaby = (e) => (e.getComponent("minecraft:is_baby") ? 1 : 0);

function inventory(p) {
  const inv = p.getComponent("minecraft:inventory").container;
  const s = [];
  for (let i = 0; i < inv.size; i++) {
    const it = inv.getItem(i);
    if (it) s.push(`${i}=${it.typeId}x${it.amount}`);
  }
  return s.join(" ") || "empty";
}

function topBlock(x, z) {
  try {
    return end().getTopmostBlock({ x, z });
  } catch {
    return undefined;
  }
}

function cmd(id, parts) {
  const p = players[parts[0]];
  if (id === "endxc:player") {
    // player name x y z -> a new survival-mode simulated player that can't be hurt or get hungry
    const [x, y, z] = parts.slice(1, 4).map(Number);
    const sp = spawnSimulatedPlayer({ dimension: end(), x, y, z }, parts[0], GameMode.Survival);
    players[parts[0]] = sp;
    out(`PLAYER ${parts[0]} ${f1(sp.location.x)} ${f1(sp.location.y)} ${f1(sp.location.z)}`);
  } else if (id === "endxc:tp") {
    const [x, y, z] = parts.slice(1, 4).map(Number);
    p.teleport({ x, y, z }, { keepVelocity: false });
    out("TP");
  } else if (id === "endxc:where") {
    out(`WHERE ${f1(p.location.x)} ${f1(p.location.y)} ${f1(p.location.z)} on=${below(p)}`);
  } else if (id === "endxc:hold") {
    // hold name item [count] -> put it in hotbar slot 0 and select it
    p.setItem(new ItemStack(parts[1], parts[2] ? Number(parts[2]) : 1), 0, true);
    out("HOLDING");
  } else if (id === "endxc:clear") {
    p.getComponent("minecraft:inventory").container.clearAll();
    out("CLEARED");
  } else if (id === "endxc:inv") {
    out(`INV ${inventory(p)}`);
  } else if (id === "endxc:interact") {
    // interact name type adult|baby item [count] -> hold the item, use it on the nearest such cow
    const wantBaby = parts[2] === "baby" ? 1 : 0;
    const e = near(p, parts[1], 8).find((x) => isBaby(x) === wantBaby);
    if (!e) { out("INTERACT none"); return; }
    p.setItem(new ItemStack(parts[3], parts[4] ? Number(parts[4]) : 1), 0, true);
    p.lookAtEntity(e);
    const ok = p.interactWithEntity(e);
    system.runTimeout(() => {
      out(`INTERACT ok=${ok} inv: ${inventory(p)}`);
      out("END");
    }, 5);
    return "async";
  } else if (id === "endxc:effect") {
    // effect name effectId seconds
    p.addEffect(parts[1], Number(parts[2]) * 20, { showParticles: false });
    out("EFFECT");
  } else if (id === "endxc:effects") {
    out("EFFECTS " + (p.getEffects().map((e) => `${e.typeId}:${Math.round(e.duration / 20)}s`).join(" ") || "none"));
  } else if (id === "endxc:drink") {
    // drink name -> start using whatever is in slot 0; 3 seconds later say what happened
    const used = p.useItemInSlot(0);
    system.runTimeout(() => {
      try { p.stopUsingItem(); } catch {}
      out(`DRANK used=${used} inv: ${inventory(p)} effects: ` +
        (p.getEffects().map((e) => `${e.typeId}:${Math.round(e.duration / 20)}s`).join(" ") || "none"));
      out("END");
    }, 60);
    return "async";
  } else if (id === "endxc:feed") {
    // feed name type item -> hand the player the food and feed each adult nearby
    const res = [];
    for (const e of near(p, parts[1], 6)) {
      if (isBaby(e)) continue;
      p.setItem(new ItemStack(parts[2], 16), 0, true);
      p.lookAtEntity(e);
      res.push(p.interactWithEntity(e));
    }
    out(`FED ${res.join(",")}`);
  } else if (id === "endxc:lead") {
    const e = near(p, parts[1], 16).find((x) => !isBaby(x));
    if (!e) { out("LEASHED none"); return; }
    p.setItem(new ItemStack("minecraft:lead", 1), 0, true);
    p.lookAtEntity(e);
    const ok = p.interactWithEntity(e);
    system.runTimeout(() => {
      const lc = e.getComponent("minecraft:leashable");
      out(`LEASHED interact=${ok} isLeashed=${lc?.isLeashed} holder=${lc?.leashHolder?.name ?? lc?.leashHolder?.typeId}`);
      out("END");
    }, 5);
    return "async";
  } else if (id === "endxc:egg") {
    // egg name item x y z -> the player uses a spawn egg on top of the block at x y z
    const [x, y, z] = parts.slice(2, 5).map(Number);
    out(`EGG used=${p.useItemOnBlock(new ItemStack(parts[1], 1), { x, y, z }, Direction.Up)}`);
  } else if (id === "endxc:list") {
    // list name type r -> cows around a player: distance, baby, health, leashable, standing on
    const list = near(p, parts[1], Number(parts[2]));
    const desc = list.map((e) => {
      const d = Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z);
      const hp = e.getComponent("minecraft:health")?.currentValue;
      return `d=${f1(d)}:baby=${isBaby(e)}:hp=${hp}:leash=${e.getComponent("minecraft:leashable") ? 1 : 0}:on=${below(e)}`;
    });
    out(`LIST ${list.length} ${desc.join(" ")}`);
  } else if (id === "endxc:all") {
    // all type -> every one in The End (x,z : standing on : plains herd or not)
    const list = end().getEntities({ type: parts[0] });
    out(`ALL ${parts[0]} ${list.length} ` + list.map((e) =>
      `${Math.round(e.location.x)},${Math.round(e.location.z)}:${below(e)}:${e.hasTag("endx_plains_herd") ? "plains_herd" : "other"}`).join(" "));
  } else if (id === "endxc:items") {
    // items x y z r -> dropped item stacks near a spot
    const [x, y, z, r] = parts.map(Number);
    const counts = {};
    for (const it of end().getEntities({ type: "minecraft:item", location: { x, y, z }, maxDistance: r })) {
      const s = it.getComponent("minecraft:item")?.itemStack;
      if (s) counts[s.typeId] = (counts[s.typeId] ?? 0) + s.amount;
    }
    out("ITEMS " + JSON.stringify(counts));
  } else if (id === "endxc:burnkill") {
    // burnkill type -> set every matching mob on fire, then kill it
    const list = end().getEntities({ type: parts[0] });
    for (const e of list) e.setOnFire(10, true);
    system.runTimeout(() => {
      for (const e of list) e.kill();
      out(`BURNED ${list.length}`);
      out("END");
    }, 2);
    return "async";
  } else if (id === "endxc:findtop") {
    // findtop block x1 z1 x2 z2 -> the spot whose surroundings (17 x 17) have the most columns
    // topped by that block (plants on top don't count against it), and its y
    const [x1, z1, x2, z2] = parts.slice(1, 5).map(Number);
    const PLANTS = new Set(["endx:end_grass_tuft", "endx:tall_end_grass", "endx:starbloom"]);
    const hit = {};
    let total = 0;
    for (let x = x1; x <= x2; x += 2) {
      for (let z = z1; z <= z2; z += 2) {
        let top = topBlock(x, z);
        for (let i = 0; i < 3 && top && PLANTS.has(top.typeId); i++) top = top.below();
        if (top?.typeId === parts[0]) { hit[`${x},${z}`] = top.location.y; total++; }
      }
    }
    let best, bestN = -1;
    for (const key of Object.keys(hit)) {
      const [x, z] = key.split(",").map(Number);
      let n = 0;
      for (let dx = -8; dx <= 8; dx += 2) for (let dz = -8; dz <= 8; dz += 2) if (hit[`${x + dx},${z + dz}`] === hit[key]) n++;
      if (n > bestN) { bestN = n; best = key; }
    }
    out(best ? `TOP ${best.replace(",", " ")} ${hit[best]} flat=${bestN}/81 total=${total}` : "TOP none");
  } else if (id === "endxc:ground") {
    const [x, z] = parts.map(Number);
    for (let y = 200; y > 0; y--) {
      const b = end().getBlock({ x, y, z });
      if (b && !b.isAir) { out(`GROUND ${y} ${b.typeId}`); return; }
    }
    out("GROUND none");
  }
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (!ev.id.startsWith("endxc:")) return;
  try {
    if (cmd(ev.id, ev.message.trim().split(/\s+/)) !== "async") out("END");
  } catch (e) {
    out(`ERR ${e}`);
  }
});
