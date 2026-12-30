// Robbers! Every few minutes one (later on a few) walks up to the front door, picks the lock if there is one, goes through the tubes to a
// hamster, puts it on his head and runs back the way he came. Bonk him until he gives up: he drops the hamster and you get a reward.
// If he gets away, the Hamster Rescue finds the hamster a little later, and you can bring it home for some dollars (menu.js).
//
//   r  { e, kind, pos, yaw, pose, hp, state: "come" | "lock" | "in" | "grab" | "run" | "caught", room: the room he is in (0 = outside),
//        path, target: hamster id or "decoy", loot, stuck: tick until which he can't move, seen, born }
// What fights him: players (hand, Squeaky Hammer, Seed Blaster), Honey Mats, Seed Cannons, the guards. Toy Hamsters fool him; the Squeaky
// Alarm says that he is coming, a Security Camera says where he is and sees Sneaky Robbers.
import { system, world } from "@minecraft/server";
import { OW, tellAll, title, sound, ding, particle, rand, pick, heldItem, blockAt } from "./util.js";
import { RULES, ROBBERS, CALL, UNSEEN, MAN_POSES, SAY, SAFETY, DOORS } from "./table.js";
import { state, saveState, addMoney, parts } from "./state.js";
import { ROOM, awake, homeRoom, roomById, roomHere, corner, ways, doorPoint, isSoft, isBusy } from "./build.js";
import { KIND, hamById, allHams, setPose as petPose, say as petSay, glide, flush, guardLive, guardPost, GUARD, yawTo, dropHamster } from "./hamsters.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";

const KINDS = Object.fromEntries(ROBBERS.map((r) => [r.key, r]));
const SAFE = Object.fromEntries(SAFETY.map((s) => [s.key, s]));
const robbers = new Map();
export const anyRobbers = () => robbers.size > 0;
let nextRaid = 0;
const blocksOf = (key) => state().blocks.filter((b) => b.key === key);
const far2 = (a, b) => (a.x - b.x) ** 2 + (a.z - b.z) ** 2;
const gap = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);

function pose(r, name) {
  if (r.pose === name) return;
  r.pose = name;
  try {
    r.e.setProperty("hamster:pose", MAN_POSES[name]);
  } catch {}
}
function talk(r, text, seconds = 2) {
  r.sayUntil = system.currentTick + seconds * 20;
  try {
    r.e.nameTag = r.hidden ? "" : `§c${text}`;
  } catch {}
}
function hearts(r) {
  if ((r.sayUntil ?? 0) > system.currentTick) return;
  const def = KINDS[r.kind];
  try {
    r.e.nameTag = r.hidden ? "" : `§c${def.name} §4${"\u2665".repeat(Math.max(0, r.hp))}§8${"\u2665".repeat(Math.max(0, def.hp - r.hp))}`;
  } catch {}
}

// ------------------------------------------------------------------------------- they come
const solid = (x, y, z) => {
  const b = blockAt(OW(), { x: Math.floor(x), y, z: Math.floor(z) });
  return !!b && !isSoft(b) && !/carpet|honey_mat|_sign$/.test(b.typeId);
};
/** The ground in the open: looked for from the sky down (y0: about how high it is). */
function groundAt(x, z, y0) {
  for (let y = y0 + 8; y > y0 - 12; y--) if (solid(x, y, z)) return y + 1;
  return y0 + 1;
}
/** Where the next step goes for somebody whose feet are at y: up a step, down a step. (What hangs over his head, like the door's arch, is not ground.) */
function stepAt(x, z, y) {
  const feet = Math.floor(y + 0.3);
  if (solid(x, feet, z)) {
    for (let k = feet + 1; k < feet + 10; k++) if (!solid(x, k, z)) return k;
    return feet;
  }
  for (let k = feet - 1; k > feet - 14; k--) if (solid(x, k, z)) return k + 1;
  return feet;
}
function pickKinds(n) {
  const pool = ROBBERS.filter((k) => k.need <= parts());
  const out = [];
  while (out.length < n) {
    const left = pool.filter((k) => k.key !== "king" || !out.includes("king"));
    let x = Math.random() * left.reduce((sum, k) => sum + k.w, 0);
    out.push((left.find((k) => (x -= k.w) < 0) ?? left[0]).key);
  }
  return out;
}
/** called: a player called them (menu.js) */
export function raid(kinds, called = false) {
  if (!homeRoom() || isBusy()) return 0;
  const s = state();
  let n = 0;
  for (const kind of kinds) {
    const def = KINDS[kind];
    const along = rand(-4, 4) + n * 1.5;
    const from = doorPoint(rand(RULES.RAID_FROM[0], RULES.RAID_FROM[1]), Math.round(along));
    from.y = groundAt(from.x, from.z, s.home.y);
    let e;
    const look = pick(def.looks);
    try {
      e = OW().spawnEntity("hamster:robber", from);
      e.setProperty("hamster:look", look);
    } catch (err) {
      console.warn(`[hamster] no robber: ${err}`);
      continue;
    }
    const r = { id: e.id, e, kind, look, pos: from, start: { ...from }, yaw: 0, pose: "", hp: def.hp, reward: called ? callReward(kind) : def.reward, state: "come", room: 0, path: [], stuck: 0, mats: {}, hidden: false, born: system.currentTick, moved: true };
    robbers.set(e.id, r);
    pose(r, "walk");
    hearts(r);
    n++;
  }
  if (!n) return 0;
  s.raids.n++;
  const alarm = blocksOf("alarm").length > 0;
  if (alarm) announce("§c§lSQUEAK! SQUEAK! SQUEAK!§r§c The alarm! ", n);
  for (const k of new Set(kinds)) {
    if (!KINDS[k].tip || s.raids.met.includes(k)) continue;
    s.raids.met.push(k);
    tellAll(`§7${KINDS[k].tip}`);
  }
  saveState();
  return n;
}
/** What a robber somebody called pays: one who would not come by himself yet only pays what the plain robber does. */
export const callReward = (kind) => (KINDS[kind].need <= parts() ? KINDS[kind].reward : ROBBERS[0].reward);
/** A player calls a robber, or a "gang". It works with robbers switched off as well. -> why not ("" = they are coming) */
export function callRobbers(player, kind) {
  if (!homeRoom()) return "Build your habitat first.";
  if (!awake()) return "You are too far away. Go back to your habitat first.";
  if (isBusy()) return "The builders are still busy. Just a moment!";
  const kinds = kind === "gang" ? pickKinds(CALL.GANG) : [kind];
  if (robbers.size + kinds.length > CALL.MOST) return `There are ${robbers.size} robbers here already! Catch some first.`;
  if (!raid(kinds, true)) return "No robber can get here just now. Try again in a moment.";
  const name = KINDS[kind]?.name;
  tellAll(`§6${player?.name ?? "Somebody"} has called ${kind === "gang" ? "a whole gang of robbers" : kind === "fast" ? name : kind === "king" ? `the ${name}` : `a ${name}`}!§r Get ready at the front door!`);
  for (const p of world.getAllPlayers()) ding(p, "block.bell.hit", 0.8);
  return "";
}
let told = 0;
/** Everybody hears that robbers are here (once a raid). */
function announce(words, n = robbers.size) {
  if (system.currentTick - told < 400) return;
  told = system.currentTick;
  tellAll(`${words}${n > 1 ? `${n} robbers are` : "A robber is"} coming for your hamsters! §fBonk ${n > 1 ? "them" : "him"}!`);
  if (state().raids.n <= 1) tellAll("§7Hit robbers until they give up. If one runs off with a hamster on his head, catch him before he gets away!");
  for (const p of world.getAllPlayers()) {
    title(p, n > 1 ? "§cRobbers!" : "§cRobber!", "§fHe is at your front door", 50);
    ding(p, "block.bell.hit", 1.2);
    if (blocksOf("alarm").length) for (let i = 0; i < 6; i++) system.runTimeout(() => ding(p, "mob.rabbit.hurt", 1.6 + (i % 2) * 0.3), i * 5);
  }
}

// ------------------------------------------------------------------------------- a robber's walk
const toMiddle = (id) => {
  const o = corner(roomById(id).c);
  return { x: o.x + 5.5, y: o.y + 1, z: o.z + 5.5, room: id };
};
/** Something worth stealing: a Toy Hamster if there is one, else a hamster nobody has yet (never the last one). */
function choose(r) {
  r.via = undefined;
  const claimed = new Set([...robbers.values()].filter((x) => x !== r).map((x) => x.target));
  for (const b of blocksOf("decoy")) {
    const room = roomHere({ x: b.x, y: b.y, z: b.z });
    const key = `decoy ${b.x} ${b.y} ${b.z}`;
    if (room && !claimed.has(key) && ways(homeRoom(), room)) return Object.assign(r, { target: key, decoy: { ...b, room: room.id } });
  }
  const hams = [...allHams()].filter((h) => !h.held && !claimed.has(h.id) && h.e.isValid && ways(homeRoom(), roomById(h.rec.room) ?? homeRoom()));
  const safeLeft = [...allHams()].filter((h) => h.held !== "carried").length - [...claimed].filter((c) => typeof c === "number" && hamById(c)?.held !== "carried").length;
  if (!hams.length || safeLeft < 2) return undefined;
  const h = pick(hams);
  h.held = "hide"; // (it hears him, stops when it gets where it is going, and shivers)
  petSay(h, pick(SAY.help));
  r.target = h.id;
  r.decoy = undefined;
  return r;
}
const letGo = (r) => {
  const h = typeof r.target === "number" ? hamById(r.target) : undefined;
  r.target = undefined;
  if (!h) return;
  if (!r.loot && h.doing === "walk") return void (h.held = undefined); // (in a tube perhaps: let it get where it is going)
  h.held = undefined;
  h.doing = "stand";
  h.path = [];
  h.goal = undefined;
  h.until = system.currentTick + 50;
  if (r.loot) {
    // back on its own feet, inside a room (dropped in the yard: it hops home)
    const room = roomHere(r.pos) ?? roomById(r.room) ?? homeRoom();
    h.rec.room = room.id;
    const o = corner(room.c);
    h.pos = roomHere(r.pos) ? { ...r.pos, y: o.y + 1 } : toMiddle(room.id);
    h.yaw = r.yaw;
    h.moved = true;
    petPose(h, "happy");
    petSay(h, "Thank you!", 3);
  }
  r.loot = undefined;
};
function home(r) {
  // out: through the rooms to the door, over the yard, away
  const in_ = r.room ? ways(roomById(r.room), homeRoom()) ?? [toMiddle(homeRoom().id)] : [];
  r.path = [...(r.exit ?? []), ...in_, ...(r.room ? [{ ...doorPoint(0), room: homeRoom().id }] : []), { ...doorPoint(4), room: 0 }, { ...r.start, room: 0 }];
}
function walkOn(r, speed) {
  const p = r.path[0];
  if (!p) return true;
  const to = { ...p };
  if (!p.room && !r.room) {
    // over the ground outside
    const cell = `${Math.floor(r.pos.x)},${Math.floor(r.pos.z)}`;
    if (r.cell !== cell) {
      r.cell = cell;
      r.ground = stepAt(r.pos.x, r.pos.z, r.pos.y);
    }
    to.y = r.pos.y + Math.max(-0.25, Math.min(0.25, r.ground - r.pos.y));
    r.pos = { ...r.pos, y: to.y };
  }
  if (glide(r, to, speed)) {
    r.room = p.room;
    r.path.shift();
  }
  return !r.path.length;
}
function mats(r) {
  for (const b of blocksOf("honey_mat")) {
    if (Math.floor(r.pos.x) !== b.x || Math.floor(r.pos.z) !== b.z || Math.abs(r.pos.y - b.y) > 1.2) continue;
    const key = `${b.x},${b.y},${b.z}`;
    if ((r.mats[key] ?? 0) > system.currentTick) return;
    r.mats[key] = system.currentTick + SAFE.honey_mat.rest * 20;
    r.stuck = system.currentTick + SAFE.honey_mat.stick * 20;
    talk(r, pick(SAY.stuck));
    sound(OW(), "mob.slime.squish", r.pos, { volume: 1, pitch: 0.7 });
    return;
  }
}
function tickRobber(r) {
  const now = system.currentTick;
  const def = KINDS[r.kind];
  if (r.state === "caught") {
    if (now >= r.until) {
      particle(OW(), "minecraft:large_explosion", { x: r.pos.x, y: r.pos.y + 1, z: r.pos.z });
      sound(OW(), "random.pop", r.pos, { volume: 0.8, pitch: 0.7 });
      remove(r);
    }
    return;
  }
  see(r);
  if (now < r.stuck) {
    pose(r, r.loot ? "carry" : "stand");
    if (now % 10 === 0) particle(OW(), "minecraft:basic_smoke_particle", { x: r.pos.x, y: r.pos.y + 0.2, z: r.pos.z });
    carry(r);
    return;
  }
  mats(r);
  if (now < r.stuck) return;
  if (r.state === "come") {
    if (!r.path.length) r.path = [{ ...doorPoint(4), room: 0 }, { ...doorPoint(1), room: 0 }];
    pose(r, "walk");
    if (!walkOn(r, def.walk)) return;
    announce("§c§lSomebody is at the door!§r§c ");
    const lock = DOORS[state().door - 1];
    if (lock) {
      r.state = "lock";
      r.until = now + lock.seconds * 20;
      pose(r, "point");
      talk(r, "Grr, a lock!", 3);
    } else enter(r);
  } else if (r.state === "lock") {
    if (now % 12 === 0) sound(OW(), "random.click", r.pos, { volume: 1, pitch: rand(0.8, 1.6) });
    if (now >= r.until) {
      sound(OW(), "random.door_open", r.pos, { volume: 1 });
      enter(r);
    }
  } else if (r.state === "in") hunt(r, def);
  else if (r.state === "grab") {
    if (now >= r.until) take(r);
  } else if (r.state === "run") {
    pose(r, r.loot ? "carry" : "walk");
    if (r.loot && now % 40 === 0) particle(OW(), "minecraft:villager_angry", { x: r.pos.x, y: r.pos.y + 3, z: r.pos.z });
    if (walkOn(r, def.run)) return gotAway(r);
  }
  carry(r);
  if (now % 20 === 0) hearts(r);
}
function enter(r) {
  r.state = "in";
  r.path = [{ ...doorPoint(0), room: homeRoom().id }, toMiddle(homeRoom().id)];
  pose(r, "walk");
  talk(r, pick(SAY.robber));
  if (!choose(r)) r.target = undefined;
}
/** Through the tubes to what he wants. */
function hunt(r, def) {
  pose(r, "walk");
  if (!walkOn(r, def.walk)) return;
  const h = typeof r.target === "number" ? hamById(r.target) : undefined;
  if (!(h && h.held !== "carried") && !r.decoy) {
    if (choose(r)) return;
    talk(r, "Nothing to steal here!");
    r.state = "run";
    return home(r);
  }
  const roomId = r.decoy ? r.decoy.room : h.rec.room;
  if (r.room !== roomId) {
    const w = ways(roomById(r.room) ?? homeRoom(), roomById(roomId));
    if (!w) r.target = r.decoy = undefined;
    // (one room at a time, from middle to middle: the hamster may still be on its way somewhere)
    else r.path = [...(r.exit ?? []), ...w.slice(0, w.findIndex((p, i) => i > 0 && p.mid) + 1)];
    r.exit = undefined;
    return;
  }
  const at = r.decoy ? { x: r.decoy.x + 0.5, y: r.decoy.y, z: r.decoy.z + 0.5 } : h.pos;
  if (!r.decoy && h.doing === "walk") return pose(r, "stand"); // (wait until it sits still)
  if (Math.hypot(at.x - r.pos.x, at.z - r.pos.z) > 1.3) {
    // (to a toy in the Grand Playroom: along the aisles, as the hamster went)
    const via = h?.exit && !r.decoy && r.via !== h.id ? [...h.exit].reverse() : [];
    if (via.length) Object.assign(r, { via: h.id, exit: h.exit });
    const from = via.at(-1) ?? r.pos;
    const far = Math.hypot(at.x - from.x, at.z - from.z) || 1;
    const k = Math.max(0, 1 - 1.2 / far);
    r.path = [...via, { x: from.x + (at.x - from.x) * k, y: corner(roomById(roomId).c).y + 1, z: from.z + (at.z - from.z) * k, room: roomId }];
    return;
  }
  r.yaw = yawTo(r.pos, at);
  r.moved = true;
  r.state = "grab";
  r.until = system.currentTick + RULES.GRAB * 20;
  pose(r, "point");
  talk(r, pick(SAY.robber));
}
function take(r) {
  if (r.decoy) {
    const b = r.decoy;
    r.decoy = undefined;
    const block = blockAt(OW(), b);
    if (block?.typeId !== "hamster:decoy") return void ((r.state = "in"), (r.target = undefined));
    block.setType("minecraft:air");
    const s = state();
    s.blocks = s.blocks.filter((x) => !(x.x === b.x && x.y === b.y && x.z === b.z));
    r.loot = "decoy";
    r.target = undefined;
    talk(r, "Got one! Heh heh!", 3);
    tellAll(`§eA robber took a Toy Hamster and thinks it is real. Hee hee!`);
  } else {
    const h = hamById(r.target);
    if (!h || h.held === "carried") return void ((r.state = "in"), (r.target = undefined));
    if (gap(h.pos, r.pos) > 4) return void (r.state = "in");
    h.held = "carried";
    h.doing = "";
    h.goal = undefined;
    h.exit = undefined;
    r.loot = "ham";
    petPose(h, "carried");
    petSay(h, pick(SAY.help), 4);
    tellAll(`§c§lOh no!§r§c ${KINDS[r.kind].name === "Robber" ? "A robber" : KINDS[r.kind].name.replace(/^(Sneaky|Muscle)/, "A $1").replace(/^Robber King/, "The Robber King")} has grabbed §e${h.rec.name}§c! §fBonk him before he gets away!`);
    for (const p of world.getAllPlayers()) {
      title(p, `§cSave ${h.rec.name}!`, "§fBonk the robber!", 50);
      ding(p, "mob.rabbit.hurt", 1.3);
    }
  }
  r.state = "run";
  pose(r, "carry");
  home(r);
}
/** The hamster rides on his head. */
function carry(r) {
  if (r.loot !== "ham") return;
  const h = hamById(r.target);
  if (!h) return;
  h.pos = { x: r.pos.x, y: r.pos.y + 2.05 * (r.kind === "muscle" ? 1.3 : r.kind === "king" ? 1.15 : 1), z: r.pos.z };
  h.yaw = r.yaw;
  h.moved = true;
  flush(h);
}
function gotAway(r) {
  if (r.loot === "ham") {
    const s = state();
    const h = hamById(r.target);
    const price = Math.max(RULES.RESCUE_LEAST, Math.round(KIND[h.rec.kind].price * RULES.RESCUE));
    s.lost.push({ ham: { ...h.rec }, price, at: RULES.RESCUE_WAIT });
    s.raids.stolen++;
    dropHamster(h.rec.id);
    tellAll(`§cThe robber got away with ${h.rec.name}! §fDon't worry: the Hamster Rescue is looking for them already.`);
    r.loot = undefined;
  } else if (r.loot === "decoy") tellAll("§aThe robber got away... with a toy! All your hamsters are safe.");
  remove(r);
}
function remove(r) {
  letGo(r);
  robbers.delete(r.id);
  try {
    r.e.remove();
  } catch {}
  if (!robbers.size) for (const h of allHams()) if (h.held) h.held = undefined;
}

// ------------------------------------------------------------------------------- seeing him
const watched = (r) => blocksOf("camera").some((b) => gap(b, r.pos) <= SAFE.camera.reach);
function see(r) {
  if (!KINDS[r.kind].unseen) return;
  // (he shows himself for a moment now and then, so that everybody knows somebody is there)
  const t = (system.currentTick - r.born) % 160;
  const hidden = !r.found && t > 40 && !watched(r);
  if (hidden) {
    if (system.currentTick % 12 === 0) particle(OW(), "minecraft:basic_smoke_particle", { x: r.pos.x, y: r.pos.y + 0.2, z: r.pos.z });
  }
  if (hidden === r.hidden) return;
  r.hidden = hidden;
  try {
    r.e.setProperty("hamster:look", hidden ? UNSEEN : r.look);
    r.e.nameTag = "";
  } catch {}
  particle(OW(), "minecraft:large_explosion", { x: r.pos.x, y: r.pos.y + 1, z: r.pos.z });
}
/** The kind of a robber who is inside the habitat (undefined: none). */
export const robberHere = () => [...robbers.values()].find((r) => r.room && r.state !== "caught")?.kind;
/** Words for the action bar while robbers are about ("" = none, or nobody knows yet). */
export function robberWords() {
  const list = [...robbers.values()].filter((r) => r.state !== "caught");
  if (!list.length || (!blocksOf("alarm").length && list.every((r) => r.state === "come"))) return "";
  const got = list.find((r) => r.loot === "ham");
  const words = got ? `§c§l! A robber has ${hamById(got.target)?.rec.name ?? "a hamster"} !§r` : `§c§l! ${list.length > 1 ? `${list.length} robbers` : "Robber"} !§r`;
  const r = got ?? list[0];
  if (!watched(r)) return words;
  return `${words}  §bCamera: ${r.room ? `in the ${ROOM[roomById(r.room)?.kind]?.name}` : "in front of the door"}§r`;
}

// ------------------------------------------------------------------------------- bonk!
/** hit: how many hearts; by: a player, or the name of what hit him. -> true if it counted */
export function bonk(r, hit, by) {
  if (r.state === "caught") return false;
  r.hp -= hit;
  r.found = true;
  r.stuck = Math.max(r.stuck, system.currentTick + (r.kind === "king" || r.kind === "muscle" ? 6 : 14));
  particle(OW(), "minecraft:critical_hit_emitter", { x: r.pos.x, y: r.pos.y + 1.4, z: r.pos.z });
  sound(OW(), "mob.rabbit.hurt", r.pos, { volume: 1, pitch: 0.8 });
  if (r.hp > 0) {
    if (Math.random() < 0.5) talk(r, pick(SAY.ouch), 1);
    else hearts(r);
    return true;
  }
  // he gives up
  const def = KINDS[r.kind];
  const h = r.loot === "ham" ? hamById(r.target) : undefined;
  letGo(r);
  r.state = "caught";
  r.until = system.currentTick + 50;
  r.hidden = false;
  try {
    r.e.setProperty("hamster:look", r.look);
  } catch {}
  pose(r, "sad");
  talk(r, pick(SAY.caught), 3);
  const reward = r.reward;
  addMoney(reward);
  state().raids.caught++;
  saveState();
  const who = typeof by === "string" ? by : by?.name ?? "You";
  tellAll(`§a§lGot him!§r§a ${who} caught ${def.key === "robber" ? "a robber" : def.key === "fast" ? "Fast Legs" : def.key === "king" ? "the Robber King" : `a ${def.name}`}.${h ? ` §e${h.rec.name}§a is safe!` : ""} §2+$${reward}`);
  sound(OW(), "random.levelup", r.pos, { volume: 0.8, pitch: 1.3 });
  return true;
}
const rest = new Map(); // player id -> tick
function playerHits(target, player) {
  const r = target && robbers.get(target.id);
  if (!r || player?.typeId !== "minecraft:player") return;
  if ((rest.get(player.id) ?? 0) > system.currentTick) return;
  rest.set(player.id, system.currentTick + RULES.BONK_REST);
  const hammer = heldItem(player)?.typeId === "hamster:hammer";
  if (hammer) sound(OW(), "mob.rabbit.idle", r.pos, { volume: 1, pitch: 1.9 });
  bonk(r, hammer ? SAFE.hammer.hit : 1, player);
}
world.afterEvents.playerInteractWithEntity.subscribe((ev) => playerHits(ev.target, ev.player));
world.afterEvents.entityHitEntity.subscribe((ev) => playerHits(ev.hitEntity, ev.damagingEntity));

/** A line of seeds from here to there. */
function seeds(from, to) {
  const n = Math.min(14, Math.ceil(gap(from, to)));
  for (let i = 1; i <= n; i++) particle(OW(), "minecraft:basic_crit_particle", { x: from.x + ((to.x - from.x) * i) / n, y: from.y + ((to.y - from.y) * i) / n, z: from.z + ((to.z - from.z) * i) / n });
}
/** The Seed Blaster: the robber nearest to where the player looks. -> hit? */
export function shoot(player) {
  const eye = player.getHeadLocation();
  const v = player.getViewDirection();
  let best;
  let least = 0.16; // (how far off he may be, in radians: generous)
  for (const r of robbers.values()) {
    if (r.state === "caught") continue;
    const to = { x: r.pos.x - eye.x, y: r.pos.y + 1 - eye.y, z: r.pos.z - eye.z };
    const d = Math.hypot(to.x, to.y, to.z);
    if (d > SAFE.blaster.reach) continue;
    const off = Math.acos(Math.min(1, (to.x * v.x + to.y * v.y + to.z * v.z) / (d || 1))) - Math.min(0.5, 0.7 / d);
    if (off < least) [best, least] = [r, off];
  }
  sound(OW(), "random.bow", eye, { volume: 0.7, pitch: 1.7 });
  const d = SAFE.blaster.reach * 0.6;
  seeds({ x: eye.x + v.x, y: eye.y + v.y - 0.2, z: eye.z + v.z }, best ? { ...best.pos, y: best.pos.y + 1 } : { x: eye.x + v.x * d, y: eye.y + v.y * d, z: eye.z + v.z * d });
  return best ? bonk(best, SAFE.blaster.hit, player) : false;
}
const cannonRest = new Map();
function cannons() {
  const now = system.currentTick;
  for (const b of blocksOf("cannon")) {
    const key = `${b.x},${b.y},${b.z}`;
    if ((cannonRest.get(key) ?? 0) > now) continue;
    const at = { x: b.x + 0.5, y: b.y + 0.6, z: b.z + 0.5 };
    const r = [...robbers.values()].find((x) => x.state !== "caught" && !x.hidden && gap(x.pos, at) <= SAFE.cannon.reach);
    if (!r) continue;
    cannonRest.set(key, now + SAFE.cannon.rest * 20);
    seeds(at, { ...r.pos, y: r.pos.y + 1 });
    sound(OW(), "random.bow", at, { volume: 1, pitch: 0.8 });
    bonk(r, SAFE.cannon.hit, "The Seed Cannon");
  }
}
/** The guards run at robbers in the yard and in the first room, bonk them, and go back to their post. */
function guards() {
  const now = system.currentTick;
  const first = homeRoom()?.id;
  for (const g of guardLive.values()) {
    if (!g.e.isValid) continue;
    const def = GUARD[g.key];
    const post = guardPost(g.key);
    const r = [...robbers.values()].find((x) => x.state !== "caught" && !x.hidden && (!x.room || x.room === first) && far2(x.pos, post) <= def.reach ** 2);
    if (r) {
      if (gap(g.pos, r.pos) > 1.2) {
        glide(g, { x: r.pos.x, y: r.pos.y, z: r.pos.z }, def.speed);
        setPoseG(g, "run");
      } else if (now >= g.next) {
        g.next = now + def.rest * 20;
        setPoseG(g, "bonk");
        g.yaw = yawTo(g.pos, r.pos);
        g.moved = true;
        bonk(r, def.hit, def.name);
      }
    } else if (gap(g.pos, post) > 0.1) {
      setPoseG(g, "walk");
      glide(g, post, 3);
    } else if (g.pose !== "stand") {
      g.yaw = [180, -90, 0, 90][state().home.front];
      g.moved = true;
      setPoseG(g, "stand");
    }
    flush(g);
  }
}
const setPoseG = petPose;

// ------------------------------------------------------------------------------- the clock
system.runInterval(() => {
  if (!awake()) {
    if (robbers.size) for (const r of [...robbers.values()]) remove(r);
    return;
  }
  for (const r of [...robbers.values()]) {
    if (!r.e.isValid) {
      letGo(r);
      robbers.delete(r.id);
      continue;
    }
    try {
      tickRobber(r);
    } catch (e) {
      console.warn(`[hamster] robber: ${e} ${e?.stack}`);
      remove(r);
      continue;
    }
    if (robbers.has(r.id)) flush(r);
  }
  if (robbers.size) cannons();
  guards();
}, 1);
system.runInterval(() => {
  const s = state();
  // (robbers of a closed game are gone)
  if (awake() && !robbers.size) for (const e of OW().getEntities({ type: "hamster:robber" })) if (!robbers.has(e.id)) e.remove();
  if (!awake() || s.raids.off || s.hams.length < 2) return void (nextRaid = 0);
  const now = system.currentTick;
  if (!nextRaid) nextRaid = now + (s.raids.n ? rand(...RULES.RAID) : RULES.FIRST_RAID) * 20;
  if (now < nextRaid || robbers.size) return;
  nextRaid = now + rand(...RULES.RAID) * 20;
  const n = parts();
  raid(pickKinds(n >= 28 ? pick([2, 3]) : n >= 16 ? pick([1, 2]) : 1));
}, 20);

export function setRobbers(on) {
  const s = state();
  s.raids.off = !on;
  if (!on) for (const r of [...robbers.values()]) remove(r);
  saveState();
}
addDebug("robbers", () => [...robbers.values()].map((r) => ({ id: r.id, kind: r.kind, state: r.state, hp: r.hp, room: r.room, pos: [r.pos.x, r.pos.y, r.pos.z].map((n) => Math.round(n * 10) / 10), target: r.target ?? null, loot: r.loot ?? null, hidden: r.hidden, stuck: r.stuck > system.currentTick, words: robberWords() })));
addDebugCommand("raid", (player, w) => {
  if (w[0] === "off" || w[0] === "on") {
    setRobbers(w[0] === "on");
    return reply(w[0]);
  }
  if (w[0] === "soon") {
    nextRaid = system.currentTick + 40;
    return reply("soon");
  }
  if (w[0] === "when") return reply(nextRaid ? Math.round((nextRaid - system.currentTick) / 20) : null);
  reply(raid(w));
});
addDebugCommand("call", (player, w) => reply(callRobbers(player, w[0])));
addDebugCommand("bonk", (player, w) => {
  const r = [...robbers.values()][0];
  reply(r ? bonk(r, Number(w[0] ?? 1), player) : null);
});
addDebugCommand("shoot", (player) => reply(shoot(player)));
addCommand("robber", (player, words) => raid(words.length ? words.filter((w) => KINDS[w]) : ["robber"]));
