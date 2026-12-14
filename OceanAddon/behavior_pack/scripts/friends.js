// Sea friends: seals, sea lions, dugongs and seagulls (ocean:<key>, made by tools/ocean/friends_gen.py).
// They are never caught and nothing hurts them. Tap one while holding something it eats (fish; the dugong eats
// seagrass) and it becomes your friend: one is eaten, hearts and a happy sound, it is written on the "Sea Friends"
// page of your Catch Book, and the first friend of each kind pays a Sand Dollar bonus. A friend stays around.
// They call now and then (sea lions bark, seagulls squawk), and in the daytime a couple of seagulls fly round
// your shack.
import { world, system } from "@minecraft/server";
import { FRIENDS, FRIEND_BY_ID, FRIEND_BONUS, SHACK_GULLS } from "./friends_table.js";
import { state, saveState, me, saveMe, addMoney, $ } from "./state.js";
import { spot } from "./shack.js";
import { tell, actionBar, title, sound, ding, particle } from "./util.js";
import { addCommand, addDebug, reply } from "./commands.js";

let last = null; // what the last tap did (for tests): { tick, what, key, item, player }
const stats = { fed: 0, refused: 0, calls: 0, gulls: 0 };
const note = (what, key, item, player) =>
  (last = { tick: system.currentTick, what, key: key ?? null, item: item ?? null, player: player?.name ?? null });
const fedAt = new Map(); // friend id -> tick it last ate (one snack at a time)

/** The item in a player's hand and its slot. */
function held(player) {
  const inv = player.getComponent("minecraft:inventory")?.container;
  const slot = player.selectedSlotIndex;
  return { inv, slot, item: inv?.getItem(slot) };
}

function hearts(mob, n = 3) {
  const at = mob.location;
  for (let i = 0; i < n; i++) {
    particle(mob.dimension, "minecraft:heart_particle", {
      x: at.x + (Math.random() - 0.5) * 0.8,
      y: at.y + 0.8 + Math.random() * 0.6,
      z: at.z + (Math.random() - 0.5) * 0.8,
    });
  }
}

function call(mob, friend) {
  const [id, pitch] = friend.call;
  sound(mob.dimension, id, mob.location, { pitch: pitch * (0.9 + Math.random() * 0.2), volume: 0.8 });
}

/** A player taps a sea friend: feed it what they hold (if it eats that) and make friends. */
export function feed(player, mob) {
  const friend = FRIEND_BY_ID[mob?.typeId];
  if (!friend) return note("not a friend");
  const { inv, slot, item } = held(player);
  const name = friend.name.toLowerCase();
  if (!item || !friend.food.includes(item.typeId)) {
    stats.refused++;
    actionBar(player, `§7The ${name} sniffs your hand. Hold some §f${friend.eats}§7 to make friends!`);
    return note("refused", friend.key, item?.typeId, player);
  }
  const now = system.currentTick;
  if (now - (fedAt.get(mob.id) ?? -100) < 10) return note("busy", friend.key, item.typeId, player);
  fedAt.set(mob.id, now);
  // one snack is eaten
  if (item.amount > 1) {
    item.amount -= 1;
    inv.setItem(slot, item);
  } else inv.setItem(slot, undefined);
  stats.fed++;
  const favourite = friend.favourite.includes(item.typeId);
  hearts(mob, favourite ? 6 : 3);
  sound(mob.dimension, "random.eat", mob.location, { volume: 0.8 });
  call(mob, friend);
  ding(player, "random.orb", 1.2);
  try {
    mob.triggerEvent("ocean:befriended");
  } catch {}
  // write it in the Catch Book; a new kind of friend pays a bonus
  const rec = me(player);
  rec.friends ??= {};
  const first = !rec.friends[friend.key];
  rec.friends[friend.key] = (rec.friends[friend.key] ?? 0) + 1;
  saveMe(player, rec);
  if (first) {
    addMoney(FRIEND_BONUS);
    title(player, "§dNew sea friend!", `${friend.name}`, 50);
    tell(player, `§d§lNew sea friend!§r The ${friend.name} is on the Sea Friends page of your Catch Book. +${$(FRIEND_BONUS)}`);
  }
  actionBar(player, `§dThe ${name} loves it!${favourite ? " §eIts favourite!" : ""}`);
  return note(first ? "new friend" : "fed", friend.key, item.typeId, player);
}

// Tapping: the game tells script WHO tapped in one event and THAT the tap worked in another (test players only
// send the second one: then it is the nearest player).
const tapSeen = new Map(); // friend id -> { player, tick }
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  if (FRIEND_BY_ID[ev.target?.typeId]) tapSeen.set(ev.target.id, { player: ev.player, tick: system.currentTick });
});
world.afterEvents.dataDrivenEntityTrigger.subscribe(
  (ev) => {
    const mob = ev.entity;
    if (!FRIEND_BY_ID[mob?.typeId]) return;
    const seen = tapSeen.get(mob.id);
    tapSeen.delete(mob.id);
    let player = seen && system.currentTick - seen.tick <= 2 ? seen.player : undefined;
    player ??= mob.dimension.getPlayers({ location: mob.location, maxDistance: 8, closest: 1 })[0];
    if (!player) return;
    system.run(() => {
      try {
        if (mob.isValid && player.isValid) feed(player, mob);
      } catch (e) {
        console.warn(`[ocean] feeding: ${e}`);
      }
    });
  },
  { eventTypes: ["ocean:friend_tapped"] }
);

// ------------------------------------------------------------------------------- calls, and gulls at the shack
system.runInterval(() => {
  const ow = world.getDimension("overworld");
  for (const player of world.getAllPlayers()) {
    let near;
    try {
      near = ow.getEntities({ families: ["ocean_friend"], location: player.location, maxDistance: 24 });
    } catch {
      continue;
    }
    for (const mob of near) {
      if (Math.random() < 0.25) {
        call(mob, FRIEND_BY_ID[mob.typeId]);
        stats.calls++;
      }
    }
  }
}, 160);

const isDay = () => {
  const t = world.getTimeOfDay();
  return t < 12000 || t > 23500;
};

/** A seagull or two flying round the shack in the daytime, when someone is there. Returns the gull's id or null. */
export function shackGull(force = false) {
  const home = spot("arrive");
  if (!home || (!force && (state().gulls === false || !isDay()))) return null;
  const ow = world.getDimension("overworld");
  if (!force && !ow.getPlayers({ location: home, maxDistance: SHACK_GULLS.range }).length) return null;
  const have = ow.getEntities({ type: "ocean:seagull", location: home, maxDistance: SHACK_GULLS.range }).length;
  if (have >= SHACK_GULLS.most) return null;
  const a = Math.random() * Math.PI * 2;
  const at = { x: home.x + Math.cos(a) * 8, y: home.y + 7, z: home.z + Math.sin(a) * 8 };
  try {
    const gull = ow.spawnEntity("ocean:seagull", at);
    stats.gulls++;
    return gull.id;
  } catch {
    return null; // (that spot isn't loaded or is inside something: next time)
  }
}
system.runInterval(() => {
  try {
    shackGull();
  } catch {}
}, SHACK_GULLS.every * 20);

// ------------------------------------------------------------------------------- cheats and tests
// /scriptevent ocean:friends spawn <seal|sea_lion|dugong|seagull> [n]   sea friends in front of you
// /scriptevent ocean:friends feed <key>     feed the nearest one of that kind what you hold (same as tapping it)
// /scriptevent ocean:friends gulls on|off   seagulls round the shack (on by default)
// /scriptevent ocean:friends list           which sea friends you have made
addCommand("friends", (player, words) => {
  const what = words[0] ?? "list";
  const key = words[1];
  if (what === "spawn") {
    const f = FRIENDS.find((x) => x.key === key);
    if (!f) {
      tell(player, `§7No sea friend called "${key}". Try: ${FRIENDS.map((x) => x.key).join(", ")}`);
      return reply(null);
    }
    const head = player.getHeadLocation();
    const dir = player.getViewDirection();
    const ids = [];
    for (let i = 0; i < Math.min(10, Number(words[2]) || 1); i++) {
      const at = { x: head.x + dir.x * 4 + (i % 3) * 0.8, y: head.y + dir.y * 4, z: head.z + dir.z * 4 + Math.floor(i / 3) * 0.8 };
      ids.push(player.dimension.spawnEntity(f.id, at).id);
    }
    return reply(ids);
  }
  if (what === "feed") {
    const f = FRIENDS.find((x) => x.key === key);
    const mob = f && player.dimension.getEntities({ type: f.id, location: player.location, maxDistance: 8, closest: 1 })[0];
    if (!mob) return reply(null);
    feed(player, mob);
    return reply(last);
  }
  if (what === "gulls") {
    state().gulls = words[1] !== "off";
    saveState();
    return reply({ gulls: state().gulls });
  }
  if (what === "gull") return reply(shackGull(true));
  const made = me(player).friends ?? {};
  tell(player, `Your sea friends: ${FRIENDS.map((f) => `${f.name} ${made[f.key] ? "x" + made[f.key] : "-"}`).join(", ")}`);
  return reply(made);
});
addDebug("friends", (player) => ({ last, stats, made: player ? me(player).friends ?? {} : null }));
