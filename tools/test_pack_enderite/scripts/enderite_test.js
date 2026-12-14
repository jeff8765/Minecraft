// Test helper for tools/test_enderite.py (needs the Beta APIs experiment; test worlds only).
// Puts a simulated player in The End and makes it wear, hold and use the Enderite gear.
// Answers /scriptevent endxe:<something> with "@@" console lines, ending with "@@END".
import { world, system, ItemStack, GameMode } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";

const out = (s) => console.warn("@@" + s);
const end = () => world.getDimension("the_end");
const players = {};
const f2 = (n) => n.toFixed(3);
const pos = (e) => `${f2(e.location.x)} ${f2(e.location.y)} ${f2(e.location.z)}`;
const SLOTS = ["Head", "Chest", "Legs", "Feet", "Mainhand", "Offhand"];

function describe(item) {
  if (!item) return "empty";
  const dur = item.getComponent("minecraft:durability");
  return `${item.typeId}x${item.amount}` + (dur ? `:damage=${dur.damage}/${dur.maxDurability}` : "");
}

function inventory(p) {
  const inv = p.getComponent("minecraft:inventory").container;
  const got = [];
  for (let i = 0; i < inv.size; i++) {
    const it = inv.getItem(i);
    if (it) got.push(`${i}=${describe(it)}`);
  }
  return got;
}

function cmd(id, parts) {
  const p = players[parts[0]];
  if (id === "endxe:items") {
    // items id id ... -> can each item be made, and what does it say about itself?
    for (const typeId of parts) {
      try {
        const it = new ItemStack(typeId, 1);
        const dur = it.getComponent("minecraft:durability");
        const ench = it.getComponent("minecraft:enchantable");
        const cool = it.getComponent("minecraft:cooldown");
        out(`ITEM ${typeId} ok stack=${it.maxAmount} durability=${dur ? dur.maxDurability : "none"}` +
          ` enchantable=${ench ? "yes" : "no"}` +
          ` cooldown=${cool ? cool.cooldownCategory + ":" + cool.cooldownTicks : "none"} tags=${it.getTags().join(",")}`);
      } catch (e) {
        out(`ITEM ${typeId} MISSING ${e}`);
      }
    }
  } else if (id === "endxe:player") {
    // player name x y z -> a survival-mode simulated player
    const [x, y, z] = parts.slice(1, 4).map(Number);
    const np = spawnSimulatedPlayer({ dimension: end(), x, y, z }, parts[0], GameMode.Survival);
    np.addEffect("saturation", 20000 * 20, { amplifier: 255, showParticles: false });
    players[parts[0]] = np;
    out(`PLAYER ${parts[0]} ${pos(np)}`);
  } else if (id === "endxe:state") {
    // state name -> where it is, health, effects, what it wears and carries
    const eq = p.getComponent("minecraft:equippable");
    out(`POS ${pos(p)} ground=${p.isOnGround}`);
    out(`HEALTH ${f2(p.getComponent("minecraft:health").currentValue)}`);
    out(`EFFECTS ${p.getEffects().map((e) => `${e.typeId}:${e.duration}`).join(" ")}`);
    out(`WEARING ${SLOTS.map((s) => `${s}=${describe(eq.getEquipment(s))}`).join(" ")}`);
    out(`INVENTORY ${inventory(p).join(" ")}`);
  } else if (id === "endxe:equip") {
    // equip name slot [item] [damage] -> put an item in an armor slot or hand (no item = take it off)
    const eq = p.getComponent("minecraft:equippable");
    const item = parts[2] ? new ItemStack(parts[2], 1) : undefined;
    if (item && parts[3]) item.getComponent("minecraft:durability").damage = Number(parts[3]);
    eq.setEquipment(parts[1], item);
    out(`EQUIPPED ${parts[1]}=${describe(eq.getEquipment(parts[1]))}`);
  } else if (id === "endxe:clear") {
    const eq = p.getComponent("minecraft:equippable");
    for (const s of SLOTS) eq.setEquipment(s, undefined);
    p.getComponent("minecraft:inventory").container.clearAll();
    for (const e of p.getEffects()) if (e.typeId !== "saturation" && e.typeId !== "minecraft:saturation") p.removeEffect(e.typeId);
    out("CLEARED");
  } else if (id === "endxe:hold") {
    // hold name item [damage] -> into hotbar slot 0, and select it
    const item = new ItemStack(parts[1], 1);
    if (parts[2]) item.getComponent("minecraft:durability").damage = Number(parts[2]);
    p.setItem(item, 0, true);
    out(`HOLDING ${describe(p.getComponent("minecraft:equippable").getEquipment("Mainhand"))}`);
  } else if (id === "endxe:heal") {
    p.getComponent("minecraft:health").resetToMaxValue();
    out("HEALED");
  } else if (id === "endxe:hit") {
    // hit name amount -> heal fully, then take that much attack damage; says how much health was lost
    const hp = p.getComponent("minecraft:health");
    hp.resetToMaxValue();
    system.runTimeout(() => {
      const before = hp.currentValue;
      const applied = p.applyDamage(Number(parts[1]), { cause: "entityAttack" });
      system.runTimeout(() => {
        out(`HIT applied=${applied} before=${f2(before)} after=${f2(hp.currentValue)} lost=${f2(before - hp.currentValue)}`);
        hp.resetToMaxValue();
        out("END");
      }, 3);
    }, 12);
    return "async";
  } else if (id === "endxe:tp") {
    // tp name x y z
    const [x, y, z] = parts.slice(1, 4).map(Number);
    p.teleport({ x, y, z }, { keepVelocity: false });
    out("TP");
  } else if (id === "endxe:use") {
    // use name x y z -> look at that point, use the item in hotbar slot 0, say where we end up
    const [x, y, z] = parts.slice(1, 4).map(Number);
    const start = pos(p);
    p.lookAtLocation({ x, y, z });
    system.runTimeout(() => {
      let used = "?";
      try {
        used = p.useItemInSlot(0);
      } catch (e) {
        used = `error ${e}`;
      }
      system.runTimeout(() => {
        const view = p.getViewDirection();
        out(`USED ${used} from=${start} to=${pos(p)} view=${f2(view.x)},${f2(view.y)},${f2(view.z)} cooldown=${Math.max(p.getItemCooldown("endx_blink"), p.getItemCooldown("minecraft:endx_blink"))}`);
        out("END");
      }, 4);
    }, 3);
    return "async";
  } else if (id === "endxe:break") {
    // break name x y z -> mine that block with whatever is held
    const [x, y, z] = parts.slice(1, 4).map(Number);
    p.lookAtBlock({ x, y, z });
    const before = end().getBlock({ x, y, z })?.typeId;
    const started = p.breakBlock({ x, y, z });
    let ticks = 0;
    const run = system.runInterval(() => {
      ticks++;
      const now = end().getBlock({ x, y, z });
      if ((now && now.isAir) || ticks > 400) {
        system.clearRun(run);
        try {
          p.stopBreakingBlock();
        } catch {}
        system.runTimeout(() => {
          out(`BROKE started=${started} block=${before} gone=${!!now?.isAir} ticks=${ticks}`);
          out("END");
        }, 30); // give drops time to be picked up
      }
    }, 1);
    return "async";
  } else if (id === "endxe:attack") {
    // attack name type -> hit the nearest mob of that type once with whatever is held
    const target = end().getEntities({ type: parts[1], location: p.location, maxDistance: 6, closest: 1 })[0];
    if (!target) { out("ATTACK none"); return; }
    const hp = target.getComponent("minecraft:health");
    const before = hp.currentValue;
    p.lookAtEntity(target);
    system.runTimeout(() => {
      const ok = p.attackEntity(target);
      system.runTimeout(() => {
        let after = 0;
        try {
          after = hp.currentValue;
        } catch {} // it died
        out(`ATTACK ok=${ok} before=${f2(before)} after=${f2(after)} dealt=${f2(before - after)} held=${describe(p.getComponent("minecraft:equippable").getEquipment("Mainhand"))}`);
        out("END");
      }, 4);
    }, 3);
    return "async";
  } else if (id === "endxe:ray") {
    // ray name -> what the game says the player is looking at (for working out problems)
    const hit = p.getBlockFromViewDirection({ maxDistance: 10, includeLiquidBlocks: false, includePassableBlocks: false });
    const h = p.getHeadLocation();
    out(`RAY head=${f2(h.x)},${f2(h.y)},${f2(h.z)} hit=${hit ? `${hit.block.typeId}@${hit.block.location.x},${hit.block.location.y},${hit.block.location.z} face=${hit.face} at=${f2(hit.faceLocation.x)},${f2(hit.faceLocation.y)},${f2(hit.faceLocation.z)}` : "nothing"}`);
    const down = end().getBlockFromRay({ x: h.x, y: h.y, z: h.z }, { x: 0, y: -1, z: 0 }, { maxDistance: 6, includeLiquidBlocks: false, includePassableBlocks: false });
    out(`RAYDOWN ${down ? `${down.block.typeId}@${down.block.location.y} face=${down.face} at=${f2(down.faceLocation.x)},${f2(down.faceLocation.y)},${f2(down.faceLocation.z)}` : "nothing"}`);
  } else if (id === "endxe:drops") {
    // drops x y z r -> dropped items lying around that point
    const [x, y, z, r] = parts.map(Number);
    const list = end().getEntities({ type: "minecraft:item", location: { x, y, z }, maxDistance: r });
    out(`DROPS ${list.length} ` + list.map((e) => `${e.getComponent("minecraft:item")?.itemStack?.typeId}@${pos(e).replace(/ /g, ",")}`).join(" "));
  }
}

// Say so whenever a player gets hurt, and by what.
world.afterEvents.entityHurt.subscribe((ev) => {
  if (ev.hurtEntity.typeId === "minecraft:player") out(`HURT ${f2(ev.damage)} by=${ev.damageSource.cause}`);
});

// Say so whenever the game tells scripts "a player used an item" (this is what the sword listens for).
world.afterEvents.itemUse.subscribe((ev) => out(`USEEVENT ${ev.itemStack?.typeId}`));

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (!ev.id.startsWith("endxe:")) return;
  try {
    if (cmd(ev.id, ev.message.trim().split(/\s+/).filter(Boolean)) !== "async") out("END");
  } catch (e) {
    out(`ERR ${e}`);
  }
});
