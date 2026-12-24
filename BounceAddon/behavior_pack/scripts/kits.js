// Kits: every thing for the park comes as a kit item (bounce:kit_<key>). Hold it and look at the ground: sparkles
// show where it would go (green: it fits, flames: it does not). Tap the ground to build it. The thing's entrance
// goes on the square you tap, and it is built away from you.
// Also here: the welcome (a new park's two starter kits and the Park Guide), packing a thing up, and mending it.
import { world, system, ItemStack } from "@minecraft/server";
import { OW, tell, tellAll, actionBar, title, ding, sound, particle, giveItem, takeItem, heldItem } from "./util.js";
import { PARK, IDS } from "./park_table.js";
import { THING } from "./things_table.js";
import { state, saveState, addMoney, addThing, dropThing, things, thingById, defOf, me, saveMe, siteThing, $ } from "./state.js";
import { canPlace, originFor, rectOf, enterOf, buildThing, clearThing, isBusy, isLoaded, isSoft } from "./build.js";
import { markDirty } from "./grid.js";
import { ensureMobs, removeMobs, forget } from "./rides.js";
import { evictFrom } from "./guests.js";
import { guardReach } from "./security.js";
import { addonByKey } from "./addons.js";
import { newWorldLand, landBusy } from "./land.js";
import { WINTER } from "./winter_table.js";
import { own, lodge, addBucks, W } from "./winter.js";
import { makeWinterLand, meltWinterLand, winterLandBusy } from "./winter_land.js";
import { addCommand, addDebugCommand, reply } from "./commands.js";

const KIT = "bounce:kit_";
export const kitKey = (item) => (item?.typeId?.startsWith(KIT) ? item.typeId.slice(KIT.length) : undefined);
export function giveKit(player, key, n = 1) {
  giveItem(player, new ItemStack(KIT + key, n));
}

/** Which way a player looks: 0 south (+z), 1 west, 2 north, 3 east. */
function facingOf(player) {
  const d = player.getViewDirection();
  if (Math.abs(d.x) > Math.abs(d.z)) return d.x > 0 ? 3 : 1;
  return d.z > 0 ? 0 : 2;
}

/** Where a thing would go if this player tapped (or looks at) this block: { x, y, z, f } of its own square (0, 0, 0). */
function target(player, def, block) {
  let b = block;
  for (let i = 0; i < 2 && b && isSoft(b); i++) b = b.below(); // tapping the grass on the ground means the ground
  return originFor(def, (b ?? block).location, facingOf(player));
}

const builtHooks = [];
/** onBuilt((th, def) => ...) - after a thing has been built. */
export const onBuilt = (fn) => builtHooks.push(fn);

const packHooks = [];
/** onPackUp((player, th) => ...) - a thing is about to be packed up. */
export const onPackUp = (fn) => packHooks.push(fn);

export function finishBuild(th) {
  const def = defOf(th);
  th.built = true;
  if (def.rev) th.rev = def.rev;
  saveState();
  markDirty();
  ensureMobs(th, def);
  for (const fn of builtHooks) {
    try {
      fn(th, def);
    } catch (e) {
      console.warn(`[bounce] onBuilt: ${e}`);
    }
  }
}

/** Build the thing of a kit where the player tapped. -> what to say if it can't be done, or null */
export function placeKit(player, key, block) {
  const def = THING[key];
  if (!def) return "This kit is from an older park.";
  if (landBusy()) return "The builders are still getting your land ready. Just a moment!";
  const o = target(player, def, block);
  const res = canPlace(def, o);
  if (!res.ok) return res.why;
  if (def.zone === "winter" && winterLandBusy()) return "The builders are busy with the snow. Just a moment!";
  if (!takeItem(player, KIT + key, 1)) return "You don't have that kit any more.";
  if (def.brain === "lodge") {
    raiseLodge(player, addThing(key, o.x, o.y, o.z, o.f));
    return null;
  }
  const th = addThing(key, o.x, o.y, o.z, o.f);
  const s = state();
  let first = false;
  if (def.brain === "checkin") {
    s.site = th.id;
    if (!s.founded) {
      s.founded = first = true;
      addMoney(PARK.START_MONEY);
    }
    saveState();
  }
  markDirty();
  sound(OW(), "dig.wood", enterOf(th, def), { volume: 1 });
  buildThing(th, () => {
    finishBuild(th);
    sound(OW(), "random.levelup", enterOf(th, def), { volume: 0.6, pitch: 1.3 });
    if (first) {
      title(player, "§bYour Trampoline Park!", "§fNow build the Mini Trampoline near it", 70);
      tellAll(`§b${player.name} opened a trampoline park!§r It has ${$(s.money)}. Build the §lMini Trampoline§r near the Check-In Station and guests will come.`);
    } else tellAll(`§aThe ${def.name} is ready!§r`);
  });
  return null;
}

// The Winter Lodge: first the builders make its land (winter_land.js), then the house. If the land won't do, the kit comes back.
function raiseLodge(player, th) {
  const def = defOf(th);
  sound(OW(), "dig.snow", enterOf(th, def), { volume: 1 });
  makeWinterLand(enterOf(th, def))
    .catch((e) => {
      console.warn(`[bounce] winter land: ${e}`);
      return { why: "The builders could not make the snow." };
    })
    .then((r) => {
      if (r.why) {
        dropThing(th.id);
        if (!player?.isValid) return;
        giveKit(player, th.key);
        tell(player, `§c${r.why}§r The kit is back in your bag.`);
        return ding(player, "note.bass", 0.8);
      }
      th.y = r.y;
      saveState();
      markDirty();
      buildThing(th, () => {
        finishBuild(th);
        sound(OW(), "random.levelup", enterOf(th, def), { volume: 0.8, pitch: 1.4 });
        const w = own();
        if (w.founded) return tellAll(`§b${WINTER.NAME} is open!§r`);
        w.founded = true;
        addBucks(WINTER.START);
        const to = player?.isValid ? player : world.getAllPlayers()[0];
        if (to) {
          giveKit(to, "tube_hill");
          title(to, `§b${WINTER.NAME}!`, "§fYour winter park", 70);
        }
        tellAll(`§b§l${WINTER.NAME}§r§b is open!§r Winter guests pay in §bWinter Bucks§r: you have ${W(WINTER.START)} to start with. Build the free §lTumble Tube Hill§r on the snow, and tap the Lodge's desk for more. And hush... somebody is snoring.`);
      });
    });
}
// (a game closed while the builders were at it: they go on when somebody is near)
system.runInterval(() => {
  const th = lodge();
  if (!th || th.built || isBusy(th) || winterLandBusy() || landBusy()) return;
  if (!world.getAllPlayers().some((p) => p.dimension.id === "minecraft:overworld" && Math.abs(p.location.x - th.x) < 200 && Math.abs(p.location.z - th.z) < 200)) return;
  raiseLodge(undefined, th);
}, 100);

/** Take a thing down and give its kit back. -> what to say if it can't be done, or null */
export function packUp(player, th) {
  const def = defOf(th);
  if (!def) return "That thing is from an older park.";
  if (isBusy(th)) return "The builders are still busy with it.";
  if (!isLoaded(th, def)) return "It is too far away. Go closer first.";
  if (def.brain === "lodge") {
    if (winterLandBusy()) return "The builders are busy with the snow. Just a moment!";
    const n = things().filter((o) => o.id !== th.id && defOf(o)?.zone === "winter").length;
    if (n) return `Pack up the other winter things first (${n} left). Then the Lodge can go, and the snow melts.`;
  }
  for (const fn of packHooks) fn(player, th);
  evictFrom(th);
  removeMobs(th, def);
  th.built = false;
  const key = th.key;
  const adds = (th.adds ?? []).map(([k]) => addonByKey(k)).filter(Boolean);
  clearThing(th, () => {
    forget(th);
    dropThing(th.id);
    markDirty();
    if (def.brain === "lodge") meltWinterLand().catch((e) => console.warn(`[bounce] melting: ${e}`));
    // (a thing the shop doesn't sell any more gives its dollars back instead of its kit; so do a cafeteria's add-ons)
    const money = def.retired || def.REFUND; // (REFUND: a gift shop at a ride's exit)
    const back = (money && !def.zone ? def.price : 0) + adds.reduce((n, a) => n + a.price, 0);
    if (back) {
      addMoney(back);
      if (player?.isValid) tell(player, `§eThe park gets ${$(back)} back for ${money ? `the ${def.name}` : `its add-ons (${adds.map((a) => a.name).join(", ")})`}.`);
    }
    if (money && def.zone) {
      addBucks(def.price);
      if (player?.isValid) tell(player, `§eYou get ${W(def.price)}§e back for the ${def.name}.`);
    }
    if (money) {
      if (player?.isValid) ding(player, "random.pop", 0.9);
    } else if (player?.isValid) {
      giveKit(player, key);
      ding(player, "random.pop", 0.9);
      tell(player, `§eThe ${def.name} is packed up.§r Its kit is in your bag: build it wherever you like.`);
    } else OW().spawnItem(new ItemStack(KIT + key, 1), { x: th.x + 0.5, y: th.y + 1, z: th.z + 0.5 });
  });
  return null;
}

/** Build a thing's blocks again. */
export function mend(player, th) {
  const def = defOf(th);
  if (!def) return "That thing is from an older park.";
  if (isBusy(th)) return "The builders are still busy with it.";
  if (!isLoaded(th, def)) return "It is too far away. Go closer first.";
  evictFrom(th);
  th.broken = false;
  buildThing(th, () => {
    finishBuild(th);
    if (player?.isValid) tell(player, `§aThe ${def.name} is as good as new.§r`);
  });
  return null;
}

// A thing whose plan has changed since it was built (its table entry's `rev` went up: the cafeteria got fries and soda)
// is built again by itself when somebody is near, one at a time.
system.runInterval(() => {
  if (landBusy()) return;
  const old = things().find((th) => {
    const def = defOf(th);
    return def?.rev && th.built && !th.broken && (th.rev ?? 1) < def.rev && !isBusy(th) && isLoaded(th, def);
  });
  if (old) mend(undefined, old);
}, 100);

// ------------------------------------------------------------------------------- tapping the ground with a kit
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const key = kitKey(ev.itemStack);
  if (!key) return;
  ev.cancel = true;
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  system.run(() => {
    try {
      if (!player.isValid || !block.isValid) return;
      const say = placeKit(player, key, block);
      if (say) {
        tell(player, `§c${say}§r`);
        ding(player, "note.bass", 0.8);
      }
    } catch (e) {
      console.warn(`[bounce] kit ${key}: ${e}`);
    }
  });
});

world.afterEvents.itemUse.subscribe((ev) => {
  if (kitKey(ev.itemStack)) actionBar(ev.source, "§eLook at the ground and tap it to build.");
});

// ------------------------------------------------------------------------------- the sparkles
const OK = "minecraft:villager_happy";
const BAD = "minecraft:basic_flame_particle";
const looked = new Map(); // player id -> { k: the place looked at, t: when, res: whether the kit fits there }
system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    const key = kitKey(heldItem(player));
    const def = key && THING[key];
    if (!def) continue;
    let hit;
    try {
      hit = player.getBlockFromViewDirection({ maxDistance: 14 });
    } catch {}
    if (!hit?.block) {
      actionBar(player, `§e${def.name} Kit:§f look at the ground where it should go.`);
      continue;
    }
    const o = target(player, def, hit.block);
    // (looking at every block of a big ride's place takes a moment: ask again only when the place changes, or
    // after a second)
    const now = system.currentTick;
    const k = `${key},${o.x},${o.y},${o.z},${o.f}`;
    let seen = looked.get(player.id);
    if (!seen || seen.k !== k || now - seen.t >= 20) {
      seen = { k, t: now, res: canPlace(def, o) };
      looked.set(player.id, seen);
    }
    const res = seen.res;
    const r = rectOf(o, def);
    const y = o.y + 1.2;
    const dim = player.dimension;
    const id = res.ok ? OK : BAD;
    for (let x = r.x0; x <= r.x1 + 1; x++) {
      particle(dim, id, { x, y, z: r.z0 });
      particle(dim, id, { x, y, z: r.z1 + 1 });
    }
    for (let z = r.z0 + 1; z <= r.z1; z++) {
      particle(dim, id, { x: r.x0, y, z });
      particle(dim, id, { x: r.x1 + 1, y, z });
    }
    const e = enterOf(o, def);
    if (def.brain === "lodge") {
      // (the whole snowy square)
      for (let i = -WINTER.HALF; i <= WINTER.HALF; i += 3)
        for (const [px, pz] of [[i, -WINTER.HALF], [i, WINTER.HALF], [-WINTER.HALF, i], [WINTER.HALF, i]]) particle(dim, id, { x: e.x + px + 0.5, y: y + 0.4, z: e.z + pz + 0.5 });
    }
    particle(dim, "minecraft:endrod", { x: e.x + 0.5, y: y + 0.3, z: e.z + 0.5 });
    // (a guard is for the Check-In Desk: say whether it would reach it from here)
    const reach = res.ok ? guardReach(o, def) : undefined;
    const fits = !reach
      ? `§a${def.name}§f (${def.size[0]} x ${def.size[1]}): tap the ground to build it here`
      : reach.ok
        ? `§a${def.name}§f: guards the Check-In Desk from here. Tap the ground to build it`
        : `§e${def.name}§f: too far to guard the Check-In Desk (${reach.far} blocks, it reaches ${def.GUARD.radius}). Go closer`;
    actionBar(player, !res.ok ? `§c${res.why}` : def.brain === "lodge" ? `§b${def.name}§f: tap the ground and the builders make ${2 * WINTER.HALF + 1} x ${2 * WINTER.HALF + 1} blocks of snow round it` : fits);
  }
}, 8);

// ------------------------------------------------------------------------------- the welcome
async function welcome(player) {
  if (me(player).welcomed) return;
  await newWorldLand(player); // (a new world: a big flat field first)
  if (!player.isValid) return;
  const rec = me(player);
  if (rec.welcomed) return;
  rec.welcomed = true;
  saveMe(player, rec);
  giveItem(player, new ItemStack(IDS.guide, 1));
  const s = state();
  if (!s.kits && !siteThing()) {
    s.kits = true;
    saveState();
    giveKit(player, "checkin1");
    giveKit(player, "mini_tramp");
    tell(player, "§b§lTrampoline Park§r§b: you have a §fNewbie Check-In Station§b kit and a §fMini Trampoline§b kit.§r Hold a kit, look at the ground and tap to build it. Build the Check-In Station first!");
  } else tell(player, "§b§lTrampoline Park§r§b:§r tap the Check-In Desk to see the park's dollars and buy rides. Your Park Guide tells you more.");
}
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (!ev.initialSpawn) return;
  const player = ev.player;
  system.runTimeout(() => {
    if (player.isValid) welcome(player).catch((e) => console.warn(`[bounce] welcome: ${e}`));
  }, 60);
});

// ------------------------------------------------------------------------------- cheats and tests
addCommand("kit", (player, words) => {
  if (!player) return;
  if (!THING[words[0]]) return tell(player, `Kits: ${Object.keys(THING).join(", ")}`);
  giveKit(player, words[0], Number(words[1]) || 1);
});
addCommand("start", (player) => {
  if (!player) return;
  giveKit(player, "checkin1");
  giveKit(player, "mini_tramp");
  giveItem(player, new ItemStack(IDS.guide, 1));
});
// place <key> <x> <y> <z> <f>: build a thing with its entrance on that block, turned f (no kit needed)
addDebugCommand("place", (player, words) => {
  const def = THING[words[0]];
  const [x, y, z, f] = words.slice(1).map(Number);
  if (!def) return reply("no such thing");
  const o = originFor(def, { x, y, z }, f || 0);
  const res = canPlace(def, o);
  if (!res.ok) return reply(res.why);
  const th = addThing(def.key, o.x, o.y, o.z, o.f);
  if (def.brain === "checkin") {
    state().site = th.id;
    if (!state().founded) {
      state().founded = true;
      addMoney(PARK.START_MONEY);
    }
  }
  markDirty();
  if (def.brain === "lodge") raiseLodge(player, th);
  else buildThing(th, () => finishBuild(th));
  reply(th.id);
});
// oldplan <id>: as if the thing was built before its plan changed
addDebugCommand("oldplan", (player, words) => {
  const th = thingById(Number(words[0]));
  if (th) th.rev = 1;
  reply(!!th);
});
addDebugCommand("can", (player, words) => {
  const def = THING[words[0]];
  const [x, y, z, f] = words.slice(1).map(Number);
  reply(def ? canPlace(def, originFor(def, { x, y, z }, f || 0)) : "no such thing");
});
