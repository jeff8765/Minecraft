// Things in a player's hand, and taps: the Habitat Kit, the Handbook, the sponge, the blaster, food (for a hamster or a bowl), hatches,
// ripe food in the rooms, the safety blocks players place themselves, and "please don't break the habitat".
import { system, world, ItemStack } from "@minecraft/server";
import { OW, tell, actionBar, heldItem, giveItem, takeItem, countItem, ding, sound, particle, pick, loadP, saveP } from "./util.js";
import { RULES, SAFETY, FOODS, VANILLA } from "./table.js";
import { state, saveState, saveMap } from "./state.js";
import { ROOM, homeFor, whyNoHome, buildHome, hatchAt, ours, roomHere, roomAt, spotOf, showBowl, showGrow } from "./build.js";
import { pet, feed, wash, FOOD, guardLive, say } from "./hamsters.js";
import { shoot } from "./robbers.js";
import { newWorldLand, landBusy } from "./land.js";
import { openMain, openHatch, openHamster } from "./menu.js";
import { meOf, nibble } from "./me.js";
import { accuse, anyById } from "./odd.js";
import { addCommand, addDebugCommand, reply } from "./commands.js";

const SAFE = Object.fromEntries(SAFETY.map((s) => [s.key, s]));
/** Which food is this item? (the game's own food works as well) */
export const foodOf = (id) => (id?.startsWith("hamster:") && FOOD[id.slice(8)] ? id.slice(8) : VANILLA[id]);
const eatOne = (player, id) => {
  if (player.getGameMode() !== "Creative") takeItem(player, id, 1);
};

// ------------------------------------------------------------------------------- hello
async function welcome(player) {
  await newWorldLand(player).catch((e) => console.warn(`[hamster] land: ${e}`));
  if (!player.isValid) return;
  const me = loadP(player, "hamster:me", {});
  if (me.welcomed) return;
  const s = state();
  if (!s.home && !s.kits) {
    s.kits = true;
    s.money = RULES.START_MONEY;
    saveState();
    giveItem(player, new ItemStack("hamster:home_kit", 1));
  }
  giveItem(player, new ItemStack("hamster:handbook", 1));
  giveItem(player, new ItemStack("hamster:carrot", 8));
  giveItem(player, new ItemStack("hamster:sunflower", 8));
  saveP(player, "hamster:me", { welcomed: true });
  tell(player, "§6§lWelcome to Hamster Habitat!");
  tell(player, s.home ? "§eThis world already has a habitat. The Handbook tells you all about it." : "§eHold the §6Hamster Habitat Kit§e and tap the ground where the front door should be.");
}
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (ev.initialSpawn) system.runTimeout(() => ev.player.isValid && welcome(ev.player), 40);
});

// ------------------------------------------------------------------------------- the Habitat Kit
/** Which way a player looks: a side's number. */
const lookSide = (player) => [2, 3, 0, 1][Math.round((((player.getRotation().y % 360) + 360) % 360) / 90) % 4];
function placeHome(player, block) {
  if (landBusy()) return actionBar(player, "§eYour land is still being made. Just a moment!");
  const h = homeFor(block.location, lookSide(player));
  const why = buildHome(h);
  if (why) {
    tell(player, `§c${why}`);
    ding(player, "note.bass", 0.8);
    return;
  }
  takeItem(player, "hamster:home_kit", 1);
  ding(player, "random.levelup", 1.2);
}
system.runInterval(() => {
  if (state().home) return;
  for (const p of world.getAllPlayers()) {
    if (heldItem(p)?.typeId !== "hamster:home_kit") continue;
    const b = p.getBlockFromViewDirection({ maxDistance: 8 })?.block;
    if (!b) {
      actionBar(p, "§eLook at the ground where the front door should be.");
      continue;
    }
    const h = homeFor(b.location, lookSide(p));
    const why = whyNoHome(h);
    actionBar(p, why ? `§c${why}` : "§aTap to build your habitat here!");
    for (let i = 0; i <= 10; i += 2) for (const [x, z] of [[i, 0], [i, 10], [0, i], [10, i]]) particle(OW(), why ? "minecraft:basic_flame_particle" : "minecraft:villager_happy", { x: h.x + x + 0.5, y: h.y + 1.2, z: h.z + z + 0.5 });
  }
}, 10);

// ------------------------------------------------------------------------------- taps on blocks
/** Food into a bowl: everything the player holds that fits. -> how many pieces */
export function fillBowl(player, r, i, id) {
  const key = foodOf(id);
  const bowl = r.bowls[i];
  const n = Math.min(RULES.BOWL - bowl.length, player.getGameMode() === "Creative" ? 4 : Math.min(4, countItem(player, id)));
  if (n <= 0) return 0;
  for (let k = 0; k < n; k++) bowl.push(key);
  if (player.getGameMode() !== "Creative") takeItem(player, id, n);
  showBowl(r, i);
  saveMap();
  return n;
}
function tapBowl(player, r, i, id) {
  const bowl = r.bowls[i];
  if (!id && meOf(player) && bowl.length) return void nibble(player, r, i);
  if (!foodOf(id)) return actionBar(player, bowl.length ? `§fIn the bowl: ${bowl.map((k) => FOOD[k].name).slice(0, 4).join(", ")}${bowl.length > 4 ? "..." : ""} (${bowl.length}/${RULES.BOWL})` : "§eThe bowl is empty. Hold some food and tap it!");
  const n = fillBowl(player, r, i, id);
  actionBar(player, n ? `§aYum! ${bowl.length}/${RULES.BOWL} in the bowl.` : "§eThis bowl is full.");
  if (n) ding(player, "random.pop", 1.3);
}
/** Pick what has grown. -> the food's key, or undefined if it is not ready */
export function harvest(player, r, i) {
  const g = ROOM[r.kind].grow[i];
  if (r.grown[i] > 0) return undefined;
  const key = pick(FOODS.filter((f) => f.group === g.what)).key;
  r.grown[i] = RULES.GROW;
  showGrow(r, i);
  saveMap();
  giveItem(player, new ItemStack(`hamster:${key}`, g.what === "cheese" ? 4 : 2));
  sound(OW(), "random.pop", player.location, { volume: 0.7, pitch: 1.2 });
  return key;
}
const same = (p, at) => p.x === at.x && p.y === at.y && p.z === at.z;
/** What a tap on one of our blocks does: a function, or undefined (nothing special). */
function action(player, block, id) {
  const type = block.typeId;
  const at = block.location;
  if (id === "hamster:home_kit") return () => placeHome(player, block);
  if (type === "hamster:computer" && ours(at)) return () => openMain(player);
  if (type === "hamster:port") {
    const hatch = hatchAt(at);
    return hatch && (() => openHatch(player, hatch));
  }
  const r = roomHere(at);
  if (!r) return undefined;
  const i = ROOM[r.kind].bowls.findIndex((b) => same(at, spotOf(r, b.at)));
  if (i >= 0) return () => tapBowl(player, r, i, id);
  const g = ROOM[r.kind].grow.findIndex((b) => same(at, spotOf(r, b.at)));
  if (g >= 0)
    return () => {
      const key = harvest(player, r, g);
      actionBar(player, key ? `§aYou got ${FOOD[key].name}!` : `§eNot ready yet: ${Math.ceil(r.grown[g])} more seconds.`);
    };
  return undefined;
}
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (ev.block.dimension.id !== "minecraft:overworld") return;
  const { player, block } = ev;
  const fn = action(player, block, ev.itemStack?.typeId);
  // (cakes, furnaces, note blocks... in the rooms are the hamsters')
  if (!fn && !(ev.itemStack === undefined && ours(block.location) === "room" && /cake|flower_pot|noteblock|jukebox|furnace/.test(block.typeId))) return;
  ev.cancel = true;
  if (!fn || !ev.isFirstEvent) return;
  system.run(() => {
    try {
      fn();
    } catch (e) {
      console.warn(`[hamster] tap on ${block.typeId}: ${e} ${e?.stack}`);
    }
  });
});

// ------------------------------------------------------------------------------- taps on hamsters, tools
export function tapHamster(player, e) {
  const id = e.getDynamicProperty("id");
  const guard = guardLive.get(id);
  if (guard) {
    say(guard, id === "ninja" ? "Hi-YA!" : "For cheese and glory!", 2);
    system.runTimeout(() => guard.e.isValid && (guard.e.nameTag = `§b${id === "ninja" ? "Ninja Nutmeg" : "Sir Nibbles"}`), 45);
    return "guard";
  }
  const h = anyById(id);
  if (!h || h.held || h.caught) return undefined;
  const item = heldItem(player)?.typeId;
  if (item === "hamster:glass") {
    const why = accuse(player, h);
    if (why) {
      actionBar(player, `§e${why}`);
      ding(player, "note.bass", 0.8);
    }
    return "glass";
  }
  if (player.isSneaking || item === "hamster:handbook") return openHamster(player, h.rec), "page";
  const key = foodOf(item);
  if (key) {
    if (feed(h, key, player)) eatOne(player, item);
    return "feed";
  }
  if (item === "hamster:sponge") {
    const was = wash(h, player);
    actionBar(player, was ? `§b${h.rec.name} is squeaky clean! +$${RULES.WASH_TIP}` : `§b${h.rec.name} loves bubbles!`);
    return "wash";
  }
  pet(h, player);
  return "pet";
}
world.afterEvents.playerInteractWithEntity.subscribe((ev) => {
  if (ev.target.typeId === "hamster:pet") tapHamster(ev.player, ev.target);
});
const shot = new Map();
world.afterEvents.itemUse.subscribe((ev) => {
  const id = ev.itemStack?.typeId;
  const player = ev.source;
  if (id === "hamster:handbook") openMain(player);
  else if (id === "hamster:blaster") {
    if ((shot.get(player.id) ?? 0) > system.currentTick) return;
    shot.set(player.id, system.currentTick + SAFE.blaster.rest * 20);
    try {
      player.startItemCooldown("hamster_blaster", SAFE.blaster.rest * 20);
    } catch {}
    shoot(player);
  }
});

// ------------------------------------------------------------------------------- safety blocks
world.afterEvents.playerPlaceBlock.subscribe((ev) => {
  const key = ev.block.typeId.replace("hamster:", "");
  if (!ev.block.typeId.startsWith("hamster:") || SAFE[key]?.kind !== "block") return;
  const s = state();
  const { x, y, z } = ev.block.location;
  if (s.blocks.filter((b) => b.key === key).length >= SAFE[key].most) {
    // (more than that would be no fun)
    ev.block.setType("minecraft:air");
    giveItem(ev.player, new ItemStack(`hamster:${key}`, 1));
    return tell(ev.player, `§eYou can have ${SAFE[key].most} ${SAFE[key].name}${SAFE[key].most > 1 ? "s" : ""}. Break one to move it.`);
  }
  s.blocks.push({ key, x, y, z });
  saveState();
  const inside = roomAt([0, 0, 0]) && roomHere(ev.block.location);
  if (key === "decoy" && !inside) tell(ev.player, "§eA Toy Hamster only fools robbers INSIDE one of your rooms.");
  else actionBar(ev.player, `§a${SAFE[key].name} is on!`);
});
const forget = (at) => {
  const s = state();
  const n = s.blocks.length;
  s.blocks = s.blocks.filter((b) => !(b.x === at.x && b.y === at.y && b.z === at.z));
  if (s.blocks.length !== n) saveState();
};
world.afterEvents.playerBreakBlock.subscribe((ev) => forget(ev.block.location));
// (blown up, pushed away...: look now and then)
system.runInterval(() => {
  for (const b of [...state().blocks]) {
    try {
      const at = OW().getBlock(b);
      if (at && at.typeId !== `hamster:${b.key}`) forget(b);
    } catch {}
  }
}, 100);

world.beforeEvents.playerBreakBlock.subscribe((ev) => {
  if (ev.block.dimension.id !== "minecraft:overworld" || !ours(ev.block.location)) return;
  if (SAFE[ev.block.typeId.replace("hamster:", "")]?.kind === "block") return;
  ev.cancel = true;
  const player = ev.player;
  system.run(() => actionBar(player, "§eThat is part of your habitat. The hamsters need it!"));
});

// ------------------------------------------------------------------------------- commands for grown-ups and tests
addCommand("kit", (player) => player && giveItem(player, new ItemStack("hamster:home_kit", 1)));
addCommand("handbook", (player) => player && giveItem(player, new ItemStack("hamster:handbook", 1)));
addDebugCommand("tap", (player, w) => reply(tapHamster(player, (anyById(w[0]) ?? anyById(Number(w[0]))).e) ?? null));
addDebugCommand("fillbowl", (player, w) => {
  const r = state().rooms.find((x) => x.id === Number(w[0]));
  const id = heldItem(player)?.typeId;
  reply([fillBowl(player, r, Number(w[1]), id), r.bowls[Number(w[1])].length]);
});
