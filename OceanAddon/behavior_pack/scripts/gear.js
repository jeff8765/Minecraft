// The Fishing Net and the Crab Traps.
//
// Fishing Net: use it while looking at water (up to NET.reach blocks away). Splash! A moment later you pull it
//   in, and NET.chance of the time something small is in it (shrimp, starfish, seahorses...). Sea water only.
//   The Fishing Net upgrade's levels 2 and 3 (Big Net, Giant Net; catches.py NET "better") make it reach farther,
//   come up empty less often and be ready again sooner; the Giant Net sometimes scoops up two at once.
// Crab Trap: put it IN the water (it fills with water). Every so often (TRAP.check seconds) it may catch something,
//   up to TRAP.holds things; crabs show inside it. Tap it to empty it. Traps only work while someone is nearby,
//   like crops. The Crab Traps upgrade makes them fill faster (and gives more of them at the Tool Stand).
import { world, system } from "@minecraft/server";
import { NET, TRAP } from "./catch_table.js";
import { contextAt, rollCatch, landCatch, secondCatch } from "./catch.js";
import { upgradeLevel } from "./state.js";
import { actionBar, ding, particle, sound, blockAt, isWater, load, save, isNight, coolDown } from "./util.js";
import { addDebug, addDebugCommand, reply } from "./commands.js";
import { placeLuck } from "./luck.js";

export const G = {
  NET_CHANCE: NET.chance,
  NET_REACH: NET.reach,
  NET_PULL: 25, // ticks from the splash to pulling the net in
  NET_TWO: null, // tests: the chance of two at once instead of the net's own (null = the net's own)
  TRAP_CHANCE: TRAP.chance,
  TRAP_FASTER: [1, 1, 1.5, 2], // how much faster traps fill at each level of the Crab Traps upgrade
  TRAP_DEEP: 6, // water above a trap for "deep water" catches (king crabs)
};
export const TRAPS_ALLOWED = [0, 3, 6, 10]; // how many traps the Tool Stand lets you have, by upgrade level
export const NET_NAMES = ["Fishing Net", "Fishing Net", "Big Net", "Giant Net"]; // by level of the Fishing Net upgrade
/** What the net the shack has bought adds to the first one: { reach, chance, cooldown, two } (catches.py NET "better").
 * (A net from a cheat, with no upgrade bought, is a first net.) */
export const netNow = () => NET.better[Math.max(0, Math.min(upgradeLevel("net"), NET.better.length) - 1)];

// ------------------------------------------------------------------------------- the net
/** The first water block along where the player looks, or undefined (blocked or too far). */
function waterInView(player) {
  const head = player.getHeadLocation();
  const dir = player.getViewDirection();
  const reach = G.NET_REACH + netNow().reach;
  for (let d = 0.5; d <= reach; d += 0.3) {
    const p = { x: head.x + dir.x * d, y: head.y + dir.y * d, z: head.z + dir.z * d };
    const b = blockAt(player.dimension, p);
    if (!b) return undefined;
    if (isWater(b) || b.isWaterlogged) return { x: Math.floor(p.x) + 0.5, y: Math.floor(p.y) + 0.9, z: Math.floor(p.z) + 0.5 };
    if (!b.isAir && !b.isLiquid && !/grass|flower|kelp|seagrass|vine|torch|lantern|fence|ladder|sign/.test(b.typeId)) return undefined;
  }
  return undefined;
}

/** Throw the net (the item's own use, or a test). Returns true if it went into the water. */
export function throwNet(player, item) {
  if (player.getItemCooldown("ocean_net") > 0) return false;
  const spot = waterInView(player);
  if (!spot) {
    actionBar(player, "§7Look at the water and throw the net in!");
    return false;
  }
  const net = netNow();
  coolDown(player, item, "ocean_net", net.cooldown);
  sound(player, "random.bow", undefined, { pitch: 0.6, volume: 0.6 });
  const dim = player.dimension;
  system.runTimeout(() => {
    sound(dim, "random.splash", spot, { volume: 0.7 });
    particle(dim, "minecraft:water_splash_particle_manual", spot);
  }, 6);
  system.runTimeout(() => {
    if (!player.isValid) return;
    const ctx = contextAt(dim, spot, player);
    ctx.luck += placeLuck(ctx);
    if (Math.random() >= G.NET_CHANCE + net.chance) {
      actionBar(player, "§7The net came up empty. Try again!");
      ding(player, "random.splash", 1.4, 0.4);
      return;
    }
    const row = rollCatch("net", ctx);
    if (!row) {
      actionBar(player, "§7Only seaweed... Nets catch sea creatures - try the salty sea!");
      return;
    }
    landCatch(player, row, "net");
    if (Math.random() < (net.two ? G.NET_TWO ?? net.two : 0)) secondCatch(player, "net", ctx, "§b§lGiant Net!§r Two in one throw!");
  }, G.NET_PULL);
  return true;
}

world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== "ocean:fishing_net") return;
  try {
    throwNet(ev.source, ev.itemStack);
  } catch (e) {
    console.warn(`[ocean] net: ${e}`);
  }
});

// ------------------------------------------------------------------------------- crab traps
const TRAP_ID = "ocean:crab_trap";
const PLACED = "ocean:traps"; // where every trap is (to count them for the Tool Stand)
const placed = () => load(PLACED, []);
const posKey = (p) => `${p.x},${p.y},${p.z}`;

/** How many traps are out in the world (checks the ones it can see are still there). */
export function trapsPlaced() {
  const list = placed();
  const dim = world.getDimension("overworld");
  const kept = list.filter((k) => {
    const [x, y, z] = k.split(",").map(Number);
    const b = blockAt(dim, { x, y, z });
    return !b || b.typeId === TRAP_ID; // (an unloaded spot keeps its trap)
  });
  if (kept.length !== list.length) save(PLACED, kept);
  return kept.length;
}

world.afterEvents.playerPlaceBlock.subscribe((ev) => {
  if (ev.block.typeId !== TRAP_ID) return;
  const list = placed();
  const k = posKey(ev.block.location);
  if (!list.includes(k)) list.push(k);
  save(PLACED, list);
  if (!ev.block.isWaterlogged) actionBar(ev.player, "§7Crab traps only catch things when they are §lin the water§r§7.");
  else actionBar(ev.player, "§bTrap set!§r Come back in a little while to see what's inside.");
});
world.afterEvents.playerBreakBlock.subscribe((ev) => {
  if (ev.brokenBlockPermutation.type.id !== TRAP_ID) return;
  save(PLACED, placed().filter((k) => k !== posKey(ev.block.location)));
});

/** Water above a trap (to the surface). */
function waterAbove(block) {
  let n = 0;
  for (let y = block.location.y + 1; n < 32; y++) {
    const b = blockAt(block.dimension, { x: block.location.x, y, z: block.location.z });
    if (!b || !(isWater(b) || b.isWaterlogged)) break;
    n++;
  }
  return n;
}

function trapContext(block) {
  const c = block.location;
  const ctx = contextAt(block.dimension, { x: c.x + 0.5, y: c.y + 0.5, z: c.z + 0.5 });
  ctx.deep = ctx.deep || waterAbove(block) + 1 >= G.TRAP_DEEP;
  ctx.luck = placeLuck(ctx);
  return ctx;
}

/** A trap's clock: maybe something crawls in. */
export function trapTick(block) {
  if (block.typeId !== TRAP_ID || !block.isWaterlogged) return false;
  const fill = block.permutation.getState("ocean:fill") ?? 0;
  if (fill >= TRAP.holds) return false;
  const chance = G.TRAP_CHANCE * G.TRAP_FASTER[Math.min(upgradeLevel("traps"), G.TRAP_FASTER.length - 1)];
  if (Math.random() >= chance) return false;
  if (!rollCatch("trap", trapContext(block))) return false; // nothing lives here (not the sea)
  block.setPermutation(block.permutation.withState("ocean:fill", fill + 1));
  return true;
}

/** Empty a trap into a player's bag. Returns how many things were in it. */
export function emptyTrap(player, block) {
  const fill = block.permutation.getState("ocean:fill") ?? 0;
  if (!fill) {
    if (!block.isWaterlogged) actionBar(player, "§7This trap is not in the water. Put it in the sea!");
    else actionBar(player, "§7Nothing in the trap yet. Come back later!");
    return 0;
  }
  const ctx = trapContext(block);
  block.setPermutation(block.permutation.withState("ocean:fill", 0));
  sound(block.dimension, "random.splash", block.location, { volume: 0.5 });
  let n = 0;
  for (let i = 0; i < fill; i++) {
    const row = rollCatch("trap", ctx);
    if (!row) continue;
    system.runTimeout(() => player.isValid && landCatch(player, row, "trap"), i * 12);
    n++;
  }
  return n;
}

system.beforeEvents.startup.subscribe((ev) => {
  ev.blockComponentRegistry.registerCustomComponent(TRAP_ID, {
    onTick: ({ block }) => {
      try {
        trapTick(block);
      } catch {}
    },
  });
});

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (ev.block.typeId !== TRAP_ID) return;
  if (ev.itemStack?.typeId === TRAP_ID) return; // putting another trap next to it
  ev.cancel = true;
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  system.run(() => {
    try {
      if (block.isValid && block.typeId === TRAP_ID) emptyTrap(player, block);
    } catch (e) {
      console.warn(`[ocean] trap: ${e}`);
    }
  });
});

// ------------------------------------------------------------------------------- tests
addDebugCommand("gearset", (player, words) => {
  if (words[0] in G) G[words[0]] = words[1] === "off" ? null : Number(words[1]);
  reply(G);
});
addDebug("net", () => ({ ...netNow(), reach: G.NET_REACH + netNow().reach, chance: Math.min(1, G.NET_CHANCE + netNow().chance) }));
addDebugCommand("traptick", (player, words) => {
  const [x, y, z] = words.map(Number);
  const b = blockAt(world.getDimension("overworld"), { x, y, z });
  reply(b ? trapTick(b) : null);
});
addDebug("traps", () => ({ placed: placed(), night: isNight() }));
