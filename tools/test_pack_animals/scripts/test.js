// Test helper for tools/test_animals.py. Answers /scriptevent commands with console
// lines starting with "@@" so the Python side can find them.
import { world, system, ItemStack } from "@minecraft/server";

const out = (s) => console.warn("@@" + s);
const end = () => world.getDimension("the_end");
const fmt = (n) => n.toFixed(2);

function describe(e) {
  const l = e.location;
  const baby = e.getComponent("minecraft:is_baby") ? 1 : 0;
  const breed = e.getComponent("minecraft:breedable") ? 1 : 0;
  const age = e.getComponent("minecraft:ageable") ? 1 : 0;
  const lead = e.getComponent("minecraft:leashable") ? 1 : 0;
  const slow = e.getEffect("slow_falling") ? 1 : 0;
  const hp = e.getComponent("minecraft:health")?.currentValue;
  return `${e.typeId}@${fmt(l.x)},${fmt(l.y)},${fmt(l.z)} baby=${baby} breedable=${breed} ageable=${age} leash=${lead} slowfall=${slow} vy=${fmt(e.getVelocity().y)} hp=${hp}`;
}

function cmd(id, msg) {
  const parts = msg.trim().split(/\s+/);
  if (id === "endxa:list") {
    // list [type] -> every matching entity in The End
    const list = end().getEntities(parts[0] && parts[0] !== "-" ? { type: parts[0] } : {});
    out(`LIST ${list.length}`);
    for (const e of list) out("  " + describe(e));
    out("END");
  } else if (id === "endxa:items") {
    // items x y z r -> dropped item stacks near a spot
    const [x, y, z, r] = parts.map(Number);
    const items = end().getEntities({ type: "minecraft:item", location: { x, y, z }, maxDistance: r });
    const counts = {};
    for (const it of items) {
      const s = it.getComponent("minecraft:item")?.itemStack;
      if (s) counts[s.typeId] = (counts[s.typeId] ?? 0) + s.amount;
    }
    out("ITEMS " + JSON.stringify(counts));
    out("END");
  } else if (id === "endxa:burnkill") {
    // burnkill type -> set every matching mob on fire, then kill it next tick
    const list = end().getEntities({ type: parts[0] });
    for (const e of list) e.setOnFire(10, true);
    system.runTimeout(() => {
      for (const e of list) e.kill();
      out(`BURNED ${list.length}`);
      out("END");
    }, 2);
  } else if (id === "endxa:furnace") {
    // furnace x y z item -> load a furnace with 8 of item + coal
    const [x, y, z] = parts.slice(0, 3).map(Number);
    const inv = end().getBlock({ x, y, z })?.getComponent("minecraft:inventory")?.container;
    if (!inv) { out("ERR no furnace inventory"); out("END"); return; }
    inv.setItem(0, new ItemStack(parts[3], 8));
    inv.setItem(1, new ItemStack("minecraft:coal", 8));
    out("LOADED"); out("END");
  } else if (id === "endxa:slots") {
    const [x, y, z] = parts.map(Number);
    const inv = end().getBlock({ x, y, z })?.getComponent("minecraft:inventory")?.container;
    if (!inv) { out("ERR no inventory"); out("END"); return; }
    const s = [];
    for (let i = 0; i < inv.size; i++) {
      const it = inv.getItem(i);
      s.push(it ? `${it.typeId}x${it.amount}` : "-");
    }
    out("SLOTS " + s.join(" ")); out("END");
  } else if (id === "endxa:count") {
    // count type x1 z1 x2 z2 -> how many in a box, and what block each stands on
    const [type, ...nums] = parts;
    const [x1, z1, x2, z2] = nums.map(Number);
    const by = {};
    let n = 0, near = 0;
    for (const e of end().getEntities({ type })) {
      const l = e.location;
      if (Math.hypot(l.x, l.z) < 600) near++;
      if (l.x < x1 || l.x > x2 || l.z < z1 || l.z > z2) continue;
      n++;
      let below = "?";
      try { below = end().getBlock({ x: Math.floor(l.x), y: Math.floor(l.y - 0.5), z: Math.floor(l.z) })?.typeId; } catch {}
      by[below] = (by[below] ?? 0) + 1;
    }
    out(`COUNT ${type} ${n} near_main=${near} ${JSON.stringify(by)}`);
    out("END");
  } else if (id === "endxa:hurt") {
    // hurt type [amount] -> hurt every matching mob a little; 5 ticks later say how far each
    // one moved sideways and up/down (Ender Chickens blink away when hurt), its health and what it stands on
    const list = end().getEntities({ type: parts[0] });
    const before = list.map((e) => ({ ...e.location }));
    for (const e of list) e.applyDamage(Number(parts[1] ?? 1));
    system.runTimeout(() => {
      const moved = list.map((e, i) => {
        try {
          const l = e.location;
          const hp = e.getComponent("minecraft:health")?.currentValue;
          const under = end().getBlock({ x: Math.floor(l.x), y: Math.floor(l.y - 0.5), z: Math.floor(l.z) })?.typeId;
          return `${fmt(Math.hypot(l.x - before[i].x, l.z - before[i].z))}:${fmt(l.y - before[i].y)}:hp=${hp}:on=${under}`;
        } catch {
          return "gone";
        }
      });
      out(`HURT ${list.length} ${moved.join(" ")}`);
      out("END");
    }, 5);
  } else if (id === "endxa:put") {
    // put x y z slot item [count] -> put an item into a container block (dispenser, crafter...)
    const [x, y, z, slot] = parts.slice(0, 4).map(Number);
    const inv = end().getBlock({ x, y, z })?.getComponent("minecraft:inventory")?.container;
    if (!inv) { out("ERR no inventory"); out("END"); return; }
    inv.setItem(slot, new ItemStack(parts[4], Number(parts[5] ?? 1)));
    out(`PUT ${parts[4]} size=${inv.size}`); out("END");
  } else if (id === "endxa:ground") {
    // ground x z -> y of the highest block
    const [x, z] = parts.map(Number);
    for (let y = 200; y > 0; y--) {
      const b = end().getBlock({ x, y, z });
      if (b && !b.isAir) { out(`GROUND ${y} ${b.typeId}`); out("END"); return; }
    }
    out("GROUND none"); out("END");
  }
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (!ev.id.startsWith("endxa:")) return;
  try {
    cmd(ev.id, ev.message);
  } catch (e) {
    out(`ERR ${e}`);
    out("END");
  }
});
