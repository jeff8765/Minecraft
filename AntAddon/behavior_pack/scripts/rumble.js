// The Ultimate Bug Rumble: a bonus raid. It unlocks once your colony has beaten The Anteater (the last raid).
//
// Start it from the Ant Guide's Raids page. You (and every other player standing within R.BRING blocks) are
// teleported up to an ARENA built high in the sky right above you, and fight TEN ROUNDS of bugs, each harder
// than the last (the ROUNDS table below). Between rounds everybody is healed. Win all ten and you are the
// Bug Rumble Champion: Ant Points, and every tool you own becomes REINFORCED CRYSTAL (the fourth tool level,
// shop.js unlockReinforced). Then you are sent back to exactly where you were, and the arena disappears.
//
// Nobody dies up there: a player who drops to R.KO health is "knocked out" and sent home, healed. When
// everybody is out the Rumble is lost (you still get points for the rounds you cleared). If a player dies
// anyway (one huge hit), whatever they dropped is carried back down when the arena is taken away.
//
// Saved: world property ants:rumble (where the arena is, so it is cleaned up after a crash or reload) and
// player property ants:rumble_back (where to send that player home to).
import { world, system, BlockVolume } from "@minecraft/server";
import { tell, actionBar, statusBar, sound, particle, effect, dist, later } from "./util.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { award } from "./points.js";
import { addBonusRaid, raidWon, raidActive } from "./raids.js";
import { queenOf } from "./colony.js";
import { unlockReinforced, reinforcedUnlocked } from "./shop.js";

// ---- things you can tune -------------------------------------------------------------
export const R = {
  HIGH: 250, // the arena floor is at this height (lower if the world is not that tall)...
  HALF: 11, // ...and reaches this many blocks out from the middle (23 x 23 blocks)
  WALL: 4, // wall height (invisible barrier above it up to the roof, so spiders and bedbugs can't climb out)
  ROOF: 9, // the invisible roof is this many blocks above the floor
  BRING: 16, // players this close to the one who starts it come along
  KO: 4, // health: at this or less you are knocked out (sent home, healed). 4 = two hearts
  INTRO: 6, // seconds before round 1
  REST: 10, // seconds between rounds (everybody is healed)
  AT_ONCE: 4, // most bugs in the arena at a time (bosses don't count); the rest come in through the gates one by one
  ROUND_TIME: 240, // a round nobody finishes in this many seconds ends anyway (the bugs that are left run off)
  MORE_PER_PLAYER: 0.5, // every extra player brings this many more bugs per bug in the table (bosses stay one)
  SWIPE_EVERY: 12, // the anteater swipes (knocks everyone near it back) this often
};
// One row per round. foes: [what, how many, tough]
//   what: "bedbug", "beetle", "king" (the Beetle King), "antlion", "anteater", or "ant:<kind>" (trapjaw, army,
//         ghost, green, bullet, bulldog, weaver, dinosaur, carpenter, honeypot); "captain" = the Army Ant Captain
//   tough: how much of its normal health it has (1 = all)
export const ROUNDS = [
  { name: "Bedbug Brawl", foes: [["bedbug", 3, 1]] },
  { name: "Scout Squad", foes: [["ant:trapjaw", 3, 0.6]] },
  { name: "Bug Mix", foes: [["bedbug", 2, 1], ["ant:green", 2, 0.7], ["beetle", 1, 0.8]] },
  { name: "Beetle Buddies", foes: [["beetle", 3, 0.8]] },
  { name: "Army Charge", foes: [["ant:army", 4, 0.6], ["captain", 1, 0.8]] },
  { name: "Ghost Gang", foes: [["ant:ghost", 5, 0.8], ["bedbug", 2, 1]] },
  { name: "The Antlion Pit", foes: [["antlion", 1, 0.6], ["ant:bullet", 3, 0.5]] },
  { name: "Royal Beetles", foes: [["king", 1, 0.8], ["beetle", 2, 0.7]] },
  { name: "Bullet Storm", foes: [["ant:bullet", 5, 0.6], ["beetle", 2, 0.8]] },
  { name: "THE ANTEATER", foes: [["anteater", 1, 0.6], ["beetle", 2, 0.7], ["bedbug", 2, 1]] },
];
const BOSSES = ["king", "antlion", "anteater", "captain"];
const OVERWORLD = "minecraft:overworld";
const STEP = 10; // ticks between two thinks
const PER_S = 20 / STEP;
// how the arena looks
const LOOK = {
  floor: "minecraft:smooth_sandstone", ring: "minecraft:red_terracotta", middle: "minecraft:yellow_glazed_terracotta",
  wall: "minecraft:mud_bricks", top: "minecraft:packed_mud", lamp: "minecraft:ochre_froglight", gate: "minecraft:red_nether_brick",
};
// ---------------------------------------------------------------------------------------

let run; // the Rumble going on now (one at a time in a world), or undefined
let enabled = true;
const results = []; // the last few: { result, round, players, tick }

const json = (text, fallback) => {
  try {
    return typeof text === "string" ? JSON.parse(text) : fallback;
  } catch {
    return fallback;
  }
};
function hp(e) {
  try {
    return e.getComponent("minecraft:health");
  } catch {
    return undefined;
  }
}
function title(player, text, subtitle, stay = 60) {
  try {
    player.onScreenDisplay.setTitle(text, { subtitle, fadeInDuration: 5, stayDuration: stay, fadeOutDuration: 10 });
  } catch {}
}
function hear(player, id, options) {
  try {
    player.playSound(id, options);
  } catch {}
}
const peaceful = () => String(world.getDifficulty()).toLowerCase() === "peaceful";
const vol = (a, b) => new BlockVolume(a, b);

// ---- the arena ---------------------------------------------------------------------------------
function arenaBox(c, y) {
  const h = R.HALF;
  return { lo: { x: c.x - h, y, z: c.z - h }, hi: { x: c.x + h, y: y + R.ROOF, z: c.z + h } };
}

/** The floor height for an arena above `at` in `dim`, or undefined when the sky there is not empty. */
function findSky(dim, at) {
  const top = dim.heightRange.max - 1 - R.ROOF;
  const c = { x: Math.floor(at.x), z: Math.floor(at.z) };
  for (const y of [Math.min(R.HIGH, top), Math.min(R.HIGH, top) - 20, Math.min(R.HIGH, top) - 40]) {
    if (y < at.y + 20) continue;
    const { lo, hi } = arenaBox(c, y);
    try {
      let busy = false;
      for (const _ of dim.getBlocks(vol(lo, hi), { excludeTypes: ["minecraft:air"] }, true).getBlockLocationIterator()) {
        busy = true;
        break;
      }
      if (!busy) return y;
    } catch {}
  }
  return undefined;
}

function buildArena(dim, c, y) {
  const h = R.HALF;
  const fill = (a, b, block) => dim.fillBlocks(vol(a, b), block);
  fill({ x: c.x - h, y, z: c.z - h }, { x: c.x + h, y, z: c.z + h }, LOOK.floor);
  // a red ring round the middle, a yellow spot in the middle, red gates in the four corners
  for (let dx = -h + 1; dx < h; dx++) {
    for (let dz = -h + 1; dz < h; dz++) {
      const r = Math.hypot(dx, dz);
      if (r >= 6.5 && r < 7.5) dim.getBlock({ x: c.x + dx, y, z: c.z + dz })?.setType(LOOK.ring);
    }
  }
  fill({ x: c.x - 1, y, z: c.z - 1 }, { x: c.x + 1, y, z: c.z + 1 }, LOOK.middle);
  for (const g of gates(c)) fill({ x: g.x - 1, y, z: g.z - 1 }, { x: g.x + 1, y, z: g.z + 1 }, LOOK.gate);
  // walls with lamps, a rim on top, invisible barrier above them and an invisible roof
  const walls = [
    [{ x: c.x - h, z: c.z - h }, { x: c.x + h, z: c.z - h }],
    [{ x: c.x - h, z: c.z + h }, { x: c.x + h, z: c.z + h }],
    [{ x: c.x - h, z: c.z - h }, { x: c.x - h, z: c.z + h }],
    [{ x: c.x + h, z: c.z - h }, { x: c.x + h, z: c.z + h }],
  ];
  for (const [a, b] of walls) {
    fill({ x: a.x, y: y + 1, z: a.z }, { x: b.x, y: y + R.WALL - 1, z: b.z }, LOOK.wall);
    fill({ x: a.x, y: y + R.WALL, z: a.z }, { x: b.x, y: y + R.WALL, z: b.z }, LOOK.top);
    fill({ x: a.x, y: y + R.WALL + 1, z: a.z }, { x: b.x, y: y + R.ROOF, z: b.z }, "minecraft:barrier");
  }
  fill({ x: c.x - h, y: y + R.ROOF, z: c.z - h }, { x: c.x + h, y: y + R.ROOF, z: c.z + h }, "minecraft:barrier");
  for (let i = -h + 3; i <= h - 3; i += 4) {
    for (const p of [{ x: c.x + i, z: c.z - h }, { x: c.x + i, z: c.z + h }, { x: c.x - h, z: c.z + i }, { x: c.x + h, z: c.z + i }]) {
      dim.getBlock({ x: p.x, y: y + 2, z: p.z })?.setType(LOOK.lamp);
    }
  }
}

function clearArena(dim, c, y) {
  const { lo, hi } = arenaBox(c, y);
  dim.fillBlocks(vol(lo, hi), "minecraft:air");
}

/** The four gates bugs come in through: just inside the corners. */
const gates = (c) => [-1, 1].flatMap((sx) => [-1, 1].map((sz) => ({ x: c.x + sx * (R.HALF - 3), z: c.z + sz * (R.HALF - 3) })));
const inArena = (rn, p) => p.dimension.id === rn.dim.id && Math.abs(p.location.x - (rn.c.x + 0.5)) <= R.HALF + 1 &&
  Math.abs(p.location.z - (rn.c.z + 0.5)) <= R.HALF + 1 && p.location.y > rn.y - 3 && p.location.y < rn.y + R.ROOF + 2;

// ---- starting -----------------------------------------------------------------------------------
let lastWhy = ""; // why the last start was refused (for tests)
/** Start the Rumble for `player` (and the players near them). Returns { ok } or { ok: false, why }. */
export function startRumble(player) {
  const res = tryStart(player);
  lastWhy = res.ok ? "" : res.why;
  return res;
}

function tryStart(player) {
  if (!enabled) return { ok: false, why: "The Bug Rumble is switched off in this world." };
  if (run) return { ok: false, why: "A Bug Rumble is already going on!" };
  if (player.dimension.id !== OVERWORLD) return { ok: false, why: "The Bug Rumble arena can only be built in the Overworld." };
  if (peaceful()) return { ok: false, why: "No bugs come to fight on Peaceful." };
  if (raidActive(player)) return { ok: false, why: "Finish the raid on your nest first!" };
  const dim = player.dimension;
  const y = findSky(dim, player.location);
  if (y === undefined) return { ok: false, why: "Something is in the sky up here. Try somewhere else." };
  const c = { x: Math.floor(player.location.x), z: Math.floor(player.location.z) };
  try {
    buildArena(dim, c, y);
  } catch (e) {
    try {
      clearArena(dim, c, y); // (take away whatever half of it was built)
    } catch {}
    return { ok: false, why: `The arena could not be built here (${e}).` };
  }
  world.setDynamicProperty("ants:rumble", JSON.stringify({ c, y, dim: dim.id }));
  const team = world.getAllPlayers().filter((p) => p.id === player.id || (p.dimension.id === dim.id && dist(p.location, player.location) <= R.BRING));
  run = { dim, c, y, starter: player.id, back0: null, players: new Map(), round: 0, cleared: 0, state: "intro", age: 0, total: 0, queue: [], foes: new Map(), gate: 0, swipe: 0 };
  team.forEach((p, i) => {
    const back = { x: p.location.x, y: p.location.y, z: p.location.z, dim: p.dimension.id };
    if (p.id === player.id) run.back0 = back;
    p.setDynamicProperty("ants:rumble_back", JSON.stringify(back));
    run.players.set(p.id, { name: p.name, out: false });
    const a = (i / team.length) * Math.PI * 2;
    const spot = { x: c.x + 0.5 + (team.length > 1 ? Math.cos(a) * 1.5 : 0), y: y + 1.05, z: c.z + 0.5 + (team.length > 1 ? Math.sin(a) * 1.5 : 0) };
    try {
      p.teleport(spot, { dimension: dim });
    } catch {}
    heal(p);
    effect(p, "resistance", 60, 4); // (a moment to land and look round)
    title(p, "§6§lBUG RUMBLE!", `§eTen rounds. Beat them all to become the champion!`, 80);
    hear(p, "raid.horn", { volume: 0.8 });
  });
  return { ok: true };
}

function heal(p) {
  const h = hp(p);
  try {
    if (h) h.setCurrentValue(h.effectiveMax);
  } catch {}
}

// ---- foes ------------------------------------------------------------------------------------------
function buildRound(n, players) {
  const out = [];
  const more = 1 + R.MORE_PER_PLAYER * Math.max(0, players - 1);
  for (const [what, count, tough] of ROUNDS[n - 1].foes) {
    const boss = BOSSES.includes(what);
    const k = boss ? count : Math.ceil(count * more);
    for (let i = 0; i < k; i++) out.push({ what, tough, boss });
  }
  // bosses come in last
  return [...out.filter((f) => !f.boss), ...out.filter((f) => f.boss)];
}

function spawnFoe(rn, f) {
  const g = gates(rn.c)[rn.gate++ % 4];
  const at = { x: g.x + 0.5, y: rn.y + 1.05, z: g.z + 0.5 };
  const dim = rn.dim;
  let e;
  const kind = f.what.startsWith("ant:") ? "ant" : f.what;
  if (kind === "ant") e = dim.spawnEntity("ants:ant", at, { spawnEvent: `ants:raider_${f.what.slice(4)}` });
  else if (kind === "captain") e = dim.spawnEntity("ants:ant", at, { spawnEvent: "ants:raider_army" });
  else if (kind === "bedbug") e = dim.spawnEntity("ants:bedbug", at);
  else if (kind === "beetle") e = dim.spawnEntity("ants:beetle", at, { spawnEvent: "ants:raider" });
  else if (kind === "king") e = dim.spawnEntity("ants:beetle", at, { spawnEvent: "ants:king" });
  else if (kind === "antlion") e = dim.spawnEntity("ants:antlion", at, { spawnEvent: "ants:size_1" });
  else if (kind === "anteater") e = dim.spawnEntity("ants:anteater", at, { spawnEvent: "ants:size_1" });
  else return undefined;
  e.addTag("ants_rumble");
  if (kind === "captain") {
    e.nameTag = "Army Ant Captain";
    effect(e, "strength", 12000, 0);
  }
  if (kind === "king") e.nameTag = "Beetle King";
  if (f.tough < 1) {
    // (a few ticks later, and once more for a slow game: a new mob only gets its own health after it appears)
    for (const wait of [3, 12]) {
      later(wait, () => {
        const h = hp(e);
        if (!h) return;
        const most = Math.max(2, Math.round(h.effectiveMax * f.tough));
        if (h.currentValue > most) h.setCurrentValue(most);
      });
    }
  }
  rn.foes.set(e.id, { what: f.what, boss: f.boss, e });
  particle(dim, "minecraft:large_explosion", at);
  sound(e, "mob.silverfish.step", { pitch: 0.7, volume: 1 });
  return e;
}

function aliveFoes(rn) {
  const out = [];
  for (const [id, rec] of rn.foes) {
    if (rec.e?.isValid) out.push(rec);
    else rn.foes.delete(id);
  }
  return out;
}

function removeFoes(rn) {
  for (const rec of rn.foes.values()) {
    try {
      if (rec.e?.isValid) rec.e.remove();
    } catch {}
  }
  rn.foes.clear();
  try {
    for (const e of rn.dim.getEntities({ tags: ["ants_rumble"] })) e.remove();
  } catch {}
}

// ---- players leaving -------------------------------------------------------------------------------
function sendHome(p) {
  const back = json(p.getDynamicProperty("ants:rumble_back"), undefined);
  p.setDynamicProperty("ants:rumble_back", undefined);
  if (!back) return;
  try {
    p.teleport({ x: back.x, y: back.y, z: back.z }, { dimension: world.getDimension(back.dim ?? OVERWORLD) });
  } catch {}
  effect(p, "slow_falling", 60, 0);
}

/** This player is out of the Rumble. how: "ko" (knocked out), "died", "left" (went out of the arena / logged off). */
function playerOut(p, how) {
  const rn = run;
  const me = rn?.players.get(p.id);
  if (!me || me.out) return;
  me.out = how;
  if (how === "ko") {
    heal(p);
    for (const fx of ["poison", "wither", "weakness", "slowness"]) {
      try {
        p.removeEffect(fx);
      } catch {}
    }
    sendHome(p);
    effect(p, "regeneration", 100, 1);
    title(p, "§cKnocked out!", `§7You cleared ${rn.cleared} of ${ROUNDS.length} rounds. Try again!`, 70);
    hear(p, "random.totem", { volume: 0.6 });
  } else if (how === "died") {
    p.setDynamicProperty("ants:rumble_back", undefined);
  } else if (how === "left") {
    p.setDynamicProperty("ants:rumble_back", undefined);
  }
  const still = [...rn.players.values()].filter((x) => !x.out).length;
  for (const q of teamIn(rn)) tell(q, `§e${me.name} is out of the Bug Rumble${how === "ko" ? " (knocked out)" : ""}. ${still} left!`);
  if (still === 0) later(1, () => finish(rn, "lost"));
}

/** The players still in the arena and in the fight. */
function teamIn(rn) {
  return world.getAllPlayers().filter((p) => rn.players.get(p.id) && !rn.players.get(p.id).out);
}

// ---- one think (twice a second) ---------------------------------------------------------------------
function think() {
  const rn = run;
  if (!rn) return;
  rn.age++;
  rn.total++;
  const seconds = rn.age / PER_S;
  // anybody who got out of the arena by themselves (a Home Trail, a pearl...) is out
  for (const p of rn.total > 2 * PER_S ? world.getAllPlayers() : []) {
    const me = rn.players.get(p.id);
    if (me && !me.out && !inArena(rn, p)) playerOut(p, "left");
  }
  if (run !== rn) return;
  const team = teamIn(rn);
  if (!team.length) return;

  if (rn.state === "intro" || rn.state === "rest") {
    const wait = rn.state === "intro" ? R.INTRO : R.REST;
    if (rn.age === 1 && rn.state === "rest") for (const p of team) heal(p);
    const left = Math.ceil(wait - seconds);
    if (left === 3 && rn.age % PER_S === 0) for (const p of team) hear(p, "block.bell.hit", {});
    if (seconds >= wait) startRound(rn, rn.round + 1);
    else for (const p of team) statusBar(p, `§6Bug Rumble §f· round ${rn.round + 1}/${ROUNDS.length}: §e${ROUNDS[rn.round].name} §7in ${left}s`);
    return;
  }

  // --- fighting: the next bug comes in through a gate (never too many at once; a boss always comes)
  const foes = aliveFoes(rn);
  if (rn.queue.length && (rn.queue[0].boss || foes.filter((f) => !f.boss).length < R.AT_ONCE)) {
    try {
      spawnFoe(rn, rn.queue.shift());
    } catch (e) {
      console.warn(`[ants] rumble: could not make a bug: ${e}`);
      rn.queue.shift();
    }
  }
  // the anteater swipes now and then
  for (const f of foes) {
    if (f.what === "anteater" && rn.age - rn.swipe >= R.SWIPE_EVERY * PER_S && team.some((p) => dist(p.location, f.e.location) < 4)) {
      rn.swipe = rn.age;
      try {
        f.e.triggerEvent("ants:swipe");
      } catch {}
    }
  }
  // a bug that somehow got out of the arena is put back in the middle
  for (const f of foes) {
    if (!inArena(rn, f.e)) {
      try {
        f.e.teleport({ x: rn.c.x + 0.5, y: rn.y + 1.05, z: rn.c.z + 0.5 });
      } catch {}
    }
  }
  if (seconds >= R.ROUND_TIME && (rn.queue.length || foes.length)) {
    for (const p of team) actionBar(p, "§7Time! The last bugs scuttle off.");
    rn.queue = [];
    removeFoes(rn);
  }
  if (!rn.queue.length && aliveFoes(rn).length === 0) {
    rn.cleared = rn.round;
    award(undefined, "rumble_round");
    if (rn.round >= ROUNDS.length) {
      finish(rn, "won");
      return;
    }
    rn.state = "rest";
    rn.age = 0;
    for (const p of team) {
      title(p, `§aRound ${rn.round} cleared!`, `§fNext: §e${ROUNDS[rn.round].name}`, 50);
      hear(p, "random.levelup", { pitch: 1.3 });
    }
    return;
  }
  if (rn.age % PER_S === 0) {
    const left = rn.queue.length + aliveFoes(rn).length;
    const boss = aliveFoes(rn).find((f) => f.boss);
    const h = boss && hp(boss.e);
    const bossText = h ? ` · §6${boss.e.nameTag || bossName(boss.what)} ${Math.round((h.currentValue / h.effectiveMax) * 100)}%` : "";
    for (const p of team) statusBar(p, `§6Bug Rumble §f· round ${rn.round}/${ROUNDS.length}: §e${ROUNDS[rn.round - 1].name} §f· ${left} left${bossText}`);
  }
}
const bossName = (what) => ({ antlion: "Antlion", anteater: "Anteater", king: "Beetle King", captain: "Captain" })[what] ?? what;

function startRound(rn, n) {
  rn.round = n;
  rn.state = "fight";
  rn.age = 0;
  rn.queue = buildRound(n, teamIn(rn).length);
  for (const p of teamIn(rn)) {
    title(p, `§cRound ${n}!`, `§e${ROUNDS[n - 1].name}`, 40);
    hear(p, "raid.horn", { volume: 0.6, pitch: 0.8 + n * 0.04 });
  }
}

// ---- the end ------------------------------------------------------------------------------------------
function finish(rn, result) {
  if (run !== rn) return;
  run = undefined;
  removeFoes(rn);
  const winners = teamIn(rn);
  // things lying in the arena (dropped by somebody who fell, or by beaten bugs) go down with the starter
  const down = rn.back0 ?? { x: rn.c.x, y: 80, z: rn.c.z, dim: rn.dim.id };
  try {
    for (const item of rn.dim.getEntities({ type: "minecraft:item", location: { x: rn.c.x + 0.5, y: rn.y + 2, z: rn.c.z + 0.5 }, maxDistance: R.HALF * 1.6 })) {
      item.teleport({ x: down.x, y: down.y + 0.5, z: down.z }, { dimension: world.getDimension(down.dim) });
    }
  } catch {}
  for (const p of world.getAllPlayers()) {
    if (!rn.players.get(p.id)) continue;
    if (result === "won" && winners.some((w) => w.id === p.id)) {
      const got = champion(p);
      title(p, "§6§lBUG RUMBLE CHAMPION!", got.length ? "§bYour tools are now Reinforced Crystal!" : "§eYou beat all ten rounds!", 100);
      hear(p, "random.levelup", { pitch: 0.9 });
      hear(p, "firework.launch", {});
    } else if (result !== "won" && !rn.players.get(p.id).out) {
      title(p, "§eThe Bug Rumble is over", `§7You cleared ${rn.cleared} of ${ROUNDS.length} rounds.`, 60);
    }
    if (inArena(rn, p) || p.getDynamicProperty("ants:rumble_back")) {
      heal(p);
      sendHome(p);
    }
  }
  if (result === "won") award(undefined, "rumble_won");
  try {
    clearArena(rn.dim, rn.c, rn.y);
    world.setDynamicProperty("ants:rumble", undefined);
  } catch {} // (cleaned up later, when somebody comes near: see tidyUp)
  results.push({ result, round: rn.round, cleared: rn.cleared, players: rn.players.size, tick: system.currentTick });
  if (results.length > 8) results.shift();
}

/** The champion's prize: the fourth tool level. Returns the names of the tools that were upgraded. */
function champion(p) {
  const wins = (p.getDynamicProperty("ants:rumble_wins") ?? 0) + 1;
  p.setDynamicProperty("ants:rumble_wins", wins);
  let got = [];
  try {
    const res = unlockReinforced(p);
    got = res?.upgraded ?? [];
    if (res?.first) tell(p, "§b§lReinforced Crystal unlocked!§r Every tool you own is now Reinforced Crystal, and the Ant Shop sells the fourth level for the rest.");
    else if (got.length) tell(p, `§bReinforced Crystal: ${got.join(", ")}.`);
  } catch (e) {
    console.warn(`[ants] rumble: the tool prize failed: ${e}`);
  }
  return got;
}

/** An arena left over from a Rumble that never finished (the game was closed): take it away when it can. */
function tidyUp() {
  if (run) return;
  const left = json(world.getDynamicProperty("ants:rumble"), undefined);
  if (!left) return;
  const dim = world.getDimension(left.dim ?? OVERWORLD);
  try {
    clearArena(dim, left.c, left.y);
    for (const e of dim.getEntities({ tags: ["ants_rumble"] })) e.remove();
    world.setDynamicProperty("ants:rumble", undefined);
  } catch {} // (not loaded: try again later)
}

// ---- events -----------------------------------------------------------------------------------------
world.afterEvents.entityHurt.subscribe((ev) => {
  const p = ev.hurtEntity;
  if (!run || p?.typeId !== "minecraft:player") return;
  const me = run.players.get(p.id);
  if (!me || me.out) return;
  const h = hp(p);
  if (h && h.currentValue > 0 && h.currentValue <= R.KO) later(1, () => playerOut(p, "ko"));
});

world.afterEvents.entityDie.subscribe((ev) => {
  const p = ev.deadEntity;
  if (!run || p?.typeId !== "minecraft:player") return;
  if (run.players.get(p.id)) playerOut(p, "died");
});

world.afterEvents.playerSpawn.subscribe((ev) => {
  const p = ev.player;
  if (run?.players.get(p.id) && !run.players.get(p.id).out && inArena(run, p)) return;
  if (p.getDynamicProperty("ants:rumble_back")) {
    // back after the game was closed in the middle of a Rumble
    later(20, () => {
      tidyUp();
      sendHome(p);
      tell(p, "§7The Bug Rumble ended while you were away. You are back where you started.");
    });
  }
});

world.afterEvents.playerLeave.subscribe((ev) => {
  const me = run?.players.get(ev.playerId);
  if (!me || me.out) return;
  me.out = "left";
  if ([...run.players.values()].every((x) => x.out)) finish(run, "lost");
});

system.runInterval(() => {
  try {
    think();
  } catch (e) {
    console.warn(`[ants] rumble failed: ${e}`);
  }
}, STEP);
system.runInterval(() => {
  try {
    tidyUp();
  } catch {}
}, 200);

world.afterEvents.worldLoad.subscribe(() => {
  enabled = world.getDynamicProperty("ants:rumble_off") !== true;
});

// ---- the Raids page button --------------------------------------------------------------------------
const unlocked = (player, queen) => raidWon(queen, "anteater") || player.getDynamicProperty("ants:rumble_open") === true;
addBonusRaid({
  unlocked,
  locked: "A bonus raid. Beat The Anteater to find out what it is!",
  label: (player) => {
    const wins = player.getDynamicProperty("ants:rumble_wins") ?? 0;
    return `§5BONUS: The Ultimate Bug Rumble${wins ? " §6★" : ""}\n§8ten rounds in a sky arena${wins ? ` · won ${wins}` : ""}`;
  },
  run: (player) => {
    const res = startRumble(player);
    if (!res.ok) tell(player, `§e${res.why}`);
  },
});

// ---- commands ---------------------------------------------------------------------------------------
function facts(player) {
  const rn = run;
  return {
    on: enabled, running: !!rn, state: rn?.state ?? "idle", round: rn?.round ?? 0, cleared: rn?.cleared ?? 0,
    queued: rn?.queue.length ?? 0, foes: rn ? aliveFoes(rn).map((f) => f.what) : [],
    arena: rn ? { x: rn.c.x, y: rn.y, z: rn.c.z } : json(world.getDynamicProperty("ants:rumble"), null),
    players: rn ? [...rn.players.values()].map((p) => [p.name, p.out || "in"]) : [],
    inArena: rn && player ? inArena(rn, player) : false, back: json(player?.getDynamicProperty("ants:rumble_back"), null),
    wins: player?.getDynamicProperty("ants:rumble_wins") ?? 0, open: player ? unlocked(player, queenOf(player)) : false, why: lastWhy,
    reinforced: player ? reinforcedUnlocked(player) : null, results: results.slice(-4), R,
  };
}

// /scriptevent ants:rumble start | stop | win | lose | next | round <n> | open | close | on | off | status
addCommand("rumble", (player, words) => {
  const [what, arg] = words;
  if (what === "start") {
    const res = startRumble(player);
    if (!res.ok) tell(player, res.why);
  } else if (what === "stop" || what === "lose") {
    if (run) finish(run, "lost");
  } else if (what === "win") {
    if (run) {
      run.cleared = ROUNDS.length;
      finish(run, "won");
    }
  } else if (what === "next") {
    // beat the bugs of this round (or skip the waiting)
    if (run?.state === "fight") {
      run.queue = [];
      removeFoes(run);
    } else if (run) run.age = 99999;
  } else if (what === "round") {
    // jump to round n (it starts straight away)
    const n = Math.max(1, Math.min(ROUNDS.length, Number(arg) || 1));
    if (run) {
      removeFoes(run);
      run.cleared = n - 1;
      startRound(run, n);
    }
  } else if (what === "open" || what === "close") player.setDynamicProperty("ants:rumble_open", what === "open" ? true : undefined);
  else if (what === "on" || what === "off") {
    enabled = what === "on";
    world.setDynamicProperty("ants:rumble_off", !enabled);
  }
  const f = facts(player);
  tell(player, `§7rumble: ${f.state}${f.running ? ` round ${f.round}/${ROUNDS.length}, ${f.foes.length} bugs + ${f.queued} waiting` : ""} · ${f.on ? "on" : "off"} · wins ${f.wins}`);
});

// /scriptevent ants:debug rumbleset KO 2      change one of the R numbers until the world is closed (tests)
addDebugCommand("rumbleset", (player, words) => {
  if (words[0] in R && Number.isFinite(Number(words[1]))) R[words[0]] = Number(words[1]);
});

addDebug("rumble", (player) => facts(player));
