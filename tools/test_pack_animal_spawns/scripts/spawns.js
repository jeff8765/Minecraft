// Test helper for tools/test_animal_spawns.py (needs the Beta APIs experiment).
// Puts a simulated player in The End so the server does natural mob spawning,
// and uses it to feed / leash animals. Answers /scriptevent with "@@" console lines.
import { world, system, ItemStack, GameMode, Direction } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";

const out = (s) => console.warn("@@" + s);
const end = () => world.getDimension("the_end");
const ANIMALS = new Set(["endx:void_boar", "endx:chorus_hen", "endx:ender_chicken"]);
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

// Log every animal spawn (before end_animals.js may remove it).
world.afterEvents.entitySpawn.subscribe((ev) => {
  const e = ev.entity;
  try {
    if (!ANIMALS.has(e.typeId)) return;
    const l = e.location;
    out(`SPAWNED ${e.typeId} ${f1(l.x)} ${f1(l.y)} ${f1(l.z)} cause=${ev.cause} on=${below(e)}`);
  } catch {
    out("SPAWNED (already removed)");
  }
});

// End Skeleton life story (for tools/test_skeleton_spawns.py): every spawn, death and removal.
const SKELETON = "endx:end_skeleton";
const where = (e) => `${f1(e.location.x)} ${f1(e.location.y)} ${f1(e.location.z)}`;
world.afterEvents.entitySpawn.subscribe((ev) => {
  try {
    if (ev.entity.typeId === SKELETON) out(`SKEL spawn ${where(ev.entity)} cause=${ev.cause} on=${below(ev.entity)}`);
  } catch {}
});
world.afterEvents.entityDie.subscribe((ev) => {
  try {
    if (ev.deadEntity.typeId === "minecraft:player") out(`SKEL playerdied by=${ev.damageSource?.cause}`);
    if (ev.deadEntity.typeId === SKELETON) out(`SKEL die ${where(ev.deadEntity)} by=${ev.damageSource?.cause}`);
  } catch {}
});
world.beforeEvents.entityRemove.subscribe((ev) => {
  try {
    if (ev.removedEntity.typeId === SKELETON) out(`SKEL remove ${where(ev.removedEntity)}`);
  } catch {}
});

const near = (p, type, r) => end().getEntities({ type, location: p.location, maxDistance: r });

function cmd(id, parts) {
  if (id === "endxs:player") {
    // player name x y z
    const [name, x, y, z] = [parts[0], ...parts.slice(1, 4).map(Number)];
    const p = spawnSimulatedPlayer({ dimension: end(), x, y, z }, name, GameMode.Survival);
    p.addEffect("resistance", 20000 * 20, { amplifier: 255, showParticles: false });
    p.addEffect("saturation", 20000 * 20, { amplifier: 255, showParticles: false });
    players[name] = p;
    out(`PLAYER ${name} ${f1(p.location.x)} ${f1(p.location.y)} ${f1(p.location.z)}`);
  } else if (id === "endxs:feed") {
    // feed name type -> hand the player chorus fruit and feed each adult nearby
    const p = players[parts[0]];
    const res = [];
    for (const e of near(p, parts[1], 6)) {
      if (e.getComponent("minecraft:is_baby")) continue;
      p.setItem(new ItemStack("minecraft:chorus_fruit", 16), 0, true);
      p.lookAtEntity(e);
      res.push(p.interactWithEntity(e));
    }
    out(`FED ${res.join(",")}`);
  } else if (id === "endxs:hold") {
    players[parts[0]].setItem(new ItemStack(parts[1], parts[2] ? Number(parts[2]) : 1), 0, true);
    out("HOLDING");
  } else if (id === "endxs:lead") {
    const p = players[parts[0]];
    const e = near(p, parts[1], 16).find((x) => !x.getComponent("minecraft:is_baby"));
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
  } else if (id === "endxs:attack" || id === "endxs:hurt") {
    // attack name type -> the player hits the nearest adult; hurt name type -> it just gets hurt a little.
    // 5 ticks later: how far it moved (Ender Chickens blink away when hurt, unless they are on a lead).
    const p = players[parts[0]];
    const e = near(p, parts[1], 16).find((x) => !x.getComponent("minecraft:is_baby"));
    if (!e) { out("MOVED none"); return; }
    const from = { ...e.location };
    let hit = true;
    if (id === "endxs:attack") {
      p.setItem(new ItemStack("minecraft:stick", 1), 0, true);
      p.lookAtEntity(e);
      hit = p.attackEntity(e);
    } else {
      e.applyDamage(1);
    }
    system.runTimeout(() => {
      try {
        const d = Math.hypot(e.location.x - from.x, e.location.z - from.z);
        const hp = e.getComponent("minecraft:health")?.currentValue;
        out(`MOVED hit=${hit} d=${f1(d)} hp=${hp} leashed=${e.getComponent("minecraft:leashable")?.isLeashed} on=${below(e)}`);
      } catch {
        out("MOVED gone");
      }
      out("END");
    }, 5);
    return "async";
  } else if (id === "endxs:egg") {
    // egg name item x y z -> the player uses a spawn egg on top of the block at x y z
    const p = players[parts[0]];
    const [x, y, z] = parts.slice(2, 5).map(Number);
    out(`EGG used=${p.useItemOnBlock(new ItemStack(parts[1], 1), { x, y, z }, Direction.Up)}`);
  } else if (id === "endxs:list") {
    // list name type r -> animals around a player: distance, baby, standing on
    const p = players[parts[0]];
    const list = near(p, parts[1], Number(parts[2]));
    const desc = list.map((e) => {
      const d = Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z);
      return `d=${f1(d)}:baby=${e.getComponent("minecraft:is_baby") ? 1 : 0}:on=${below(e)}`;
    });
    out(`LIST ${list.length} ${desc.join(" ")}`);
  } else if (id === "endxs:all") {
    // all type -> every one in The End (x,z,on)
    const list = end().getEntities({ type: parts[0] });
    out(`ALL ${parts[0]} ${list.length} ` + list.map((e) => `${Math.round(e.location.x)},${Math.round(e.location.z)}:${below(e)}:${e.hasTag("endx_moss_herd") ? "moss_herd" : "other"}`).join(" "));
  } else if (id === "endxs:skels") {
    // skels [name] -> every End Skeleton: position, hanging?, distance from that player
    const p = players[parts[0]];
    const list = end().getEntities({ type: SKELETON });
    let who = "player=none";
    try {
      who = `player=${where(p).replace(/ /g, ",")}:hp=${f1(p.getComponent("minecraft:health").currentValue)}`;
    } catch {
      who = "player=gone";
    }
    out(`SKELS ${list.length} ${who} ` + list.map((e) => {
      const d = p ? f1(Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z)) : "?";
      return `${where(e).replace(/ /g, ",")}:hang=${e.getProperty("endx:hanging") ? 1 : 0}:d=${d}:on=${below(e)}`;
    }).join(" "));
  } else if (id === "endxs:where") {
    // where name -> where that simulated player is now
    const p = players[parts[0]];
    try {
      out(`WHERE ${f1(p.location.x)} ${f1(p.location.y)} ${f1(p.location.z)} ${p.dimension.id}`);
    } catch {
      out("WHERE gone");
    }
  } else if (id === "endxs:tp") {
    // tp name x y z -> move a simulated player
    const [x, y, z] = parts.slice(1, 4).map(Number);
    players[parts[0]].teleport({ x, y, z });
    out("TP");
  } else if (id === "endxs:surface") {
    // surface x1 z1 x2 z2 -> top block of every 2nd column, and how much moss is under a canopy
    const [x1, z1, x2, z2] = parts.map(Number);
    const tops = {};
    let mossUnder = 0;
    for (let x = x1; x <= x2; x += 2) {
      for (let z = z1; z <= z2; z += 2) {
        const top = end().getTopmostBlock({ x, z });
        if (!top) continue;
        tops[top.typeId] = (tops[top.typeId] ?? 0) + 1;
        if (top.typeId === "endx:end_moss" || top.typeId === "minecraft:end_stone") continue;
        for (let y = top.location.y - 1; y > top.location.y - 40 && y > 0; y--) {
          const id2 = end().getBlock({ x, y, z })?.typeId;
          if (id2 === "endx:end_moss") { mossUnder++; break; }
          if (id2 === "minecraft:end_stone") break;
        }
      }
    }
    out(`SURFACE ${JSON.stringify(tops)} moss_under_canopy=${mossUnder}`);
  } else if (id === "endxs:floor") {
    // floor x z -> the first moss / end stone under any canopy (where an animal would walk)
    const [x, z] = parts.map(Number);
    const top = end().getTopmostBlock({ x, z });
    for (let y = top ? top.location.y : 0; y > 0; y--) {
      const b = end().getBlock({ x, y, z });
      if (b && (b.typeId === "endx:end_moss" || b.typeId === "minecraft:end_stone" || b.typeId === "endx:void_stone")) {
        out(`FLOOR ${y} ${b.typeId}`);
        return;
      }
    }
    out("FLOOR none");
  } else if (id === "endxs:ground") {
    const [x, z] = parts.map(Number);
    for (let y = 200; y > 0; y--) {
      const b = end().getBlock({ x, y, z });
      if (b && !b.isAir) { out(`GROUND ${y} ${b.typeId}`); return; }
    }
    out("GROUND none");
  }
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (!ev.id.startsWith("endxs:")) return;
  try {
    if (cmd(ev.id, ev.message.trim().split(/\s+/)) !== "async") out("END");
  } catch (e) {
    out(`ERR ${e}`);
  }
});
