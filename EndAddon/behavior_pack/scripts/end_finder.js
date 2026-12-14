// End Finder: "/scriptevent endx:find jungle|village|cave|stone|plains|lake|mountain" (or /function end_jungle etc.)
// takes you to a Voidwood jungle, End Village, End Cave, Void Stone field or End Plains. Works in any world seed.
//
// 1. It remembers every site it has seen (saved in the world), so after the first
//    search it can usually teleport you instantly.
// 2. Villages also remember themselves when they wake up (see end_villages.js).
// 3. Warm-up: while someone is in The End, it quietly checks one new patch every
//    30 seconds until it knows a few of each. Turn off with /function end_warmup_off.
// 4. Using it again takes you to the next remembered site, so you can tour them.
//
// Searching works by loading one patch of The End at a time with a temporary
// ticking area (so you don't have to move) and scanning it for the right blocks.
import { world, system, BlockVolume } from "@minecraft/server";
import {
  KINDS, TARGETS, kindOfBlock, stillThere, getBlock, getSites, recordSite, forgetSite,
  isScanned, markScanned, warmupEnabled, setWarmup, mountainSpot,
} from "./sites.js";
import { mountainsNear } from "./end_mountain_spots.js";

const SIZE = 144; // each search patch is 9x9 chunks (the most a ticking area allows)
const AREA_NAME = "endx_finder";
const MAX_CHECKS_PER_KIND = 300; // blocks to test per kind per patch
const NEW_PATCHES_PER_FIND = 16;
const WARMUP_EVERY_TICKS = 600; // 30 seconds
const WARMUP_GOAL = 3; // stop warming up once we know this many of each

// ---- one thing at a time: searches share a single ticking area ----
let queue = Promise.resolve();
let busy = false;
function exclusive(fn) {
  const run = queue.then(async () => {
    busy = true;
    try {
      return await fn();
    } finally {
      busy = false;
    }
  });
  queue = run.catch(() => {});
  return run;
}

const theEnd = () => world.getDimension("the_end");

// The kinds we find by searching for their blocks. (Mountains aren't searched for: we know where they are.)
const SEARCHED = KINDS.filter((k) => TARGETS[k].blocks.length > 0);

// Two ticking-area names, used in turn: a removed area isn't gone until the next tick,
// so re-adding the same name straight away would silently fail.
let areaCount = 0;
let currentArea;

async function loadArea(x1, z1, x2, z2) {
  const end = theEnd();
  unloadArea();
  currentArea = `${AREA_NAME}_${areaCount++ % 2}`;
  for (let attempt = 0; attempt < 5; attempt++) {
    try {
      if (end.runCommand(`tickingarea add ${x1} 0 ${z1} ${x2} 255 ${z2} ${currentArea}`).successCount > 0) return;
    } catch {}
    await system.waitTicks(2);
  }
  throw new Error("couldn't load that part of The End (too many ticking areas?)");
}

function unloadArea() {
  if (!currentArea) return;
  try {
    theEnd().runCommand(`tickingarea remove ${currentArea}`);
  } catch {}
  currentArea = undefined;
}

async function waitUntilLoaded(points) {
  const end = theEnd();
  for (let tries = 0; tries < 40; tries++) {
    if (points.every(([x, z]) => getBlock(end, x, 64, z) !== undefined)) {
      await system.waitTicks(20); // a moment for the last features to finish
      return true;
    }
    await system.waitTicks(10);
  }
  return false;
}

const align = (v) => Math.floor(v / 16) * 16;

// Patches to search, nearest first: around `center` if it's out in the End
// islands, otherwise in rings around the main island.
function patchesNear(center) {
  const pts = [];
  if (center && Math.hypot(center.x, center.z) > 800) {
    pts.push(center);
    for (const d of [160, 320, 480])
      for (let a = 0; a < 8; a++)
        pts.push({ x: center.x + Math.cos((a * Math.PI) / 4) * d, z: center.z + Math.sin((a * Math.PI) / 4) * d });
  } else {
    [1150, 1450, 1750, 2050].forEach((r, i) => {
      for (let a = 0; a < 8; a++) {
        const ang = (a * Math.PI) / 4 + (i % 2 ? Math.PI / 8 : 0);
        pts.push({ x: Math.cos(ang) * r, z: Math.sin(ang) * r });
      }
    });
  }
  return pts
    .filter((p) => Math.hypot(p.x, p.z) > 700) // stay off the main dragon island
    .map((p) => ({ x: align(p.x - SIZE / 2), z: align(p.z - SIZE / 2) }))
    .filter((p) => !isScanned(p.x, p.z));
}

// Load one patch and remember one jungle, village and cave in it (if any).
// Returns { jungle: spot, village: spot, cave: spot } for whatever it found.
async function scanPatch(x0, z0) {
  await loadArea(x0, z0, x0 + SIZE - 1, z0 + SIZE - 1);
  const ok = await waitUntilLoaded([[x0, z0], [x0 + SIZE - 1, z0], [x0, z0 + SIZE - 1], [x0 + SIZE - 1, z0 + SIZE - 1], [x0 + SIZE / 2, z0 + SIZE / 2]]);
  if (!ok) return {};
  const end = theEnd();
  const found = {};
  const checks = Object.fromEntries(KINDS.map((k) => [k, 0]));
  const allBlocks = KINDS.flatMap((k) => TARGETS[k].blocks);
  await new Promise((resolve) => {
    system.runJob(
      (function* () {
        for (let cx = 0; cx < SIZE; cx += 16) {
          for (let cz = 0; cz < SIZE; cz += 16) {
            try {
              const vol = new BlockVolume({ x: x0 + cx, y: 0, z: z0 + cz }, { x: x0 + cx + 15, y: 200, z: z0 + cz + 15 });
              for (const loc of end.getBlocks(vol, { includeTypes: allBlocks }, true).getBlockLocationIterator()) {
                const kind = kindOfBlock(end.getBlock(loc)?.typeId);
                if (!kind || found[kind] || checks[kind]++ > MAX_CHECKS_PER_KIND) continue;
                const spot = TARGETS[kind].spot(end, loc);
                if (spot) found[kind] = spot;
              }
            } catch {
              // chunk not ready; skip it
            }
            if (SEARCHED.every((k) => found[k])) {
              resolve();
              return;
            }
            yield;
          }
        }
        resolve();
      })()
    );
  });
  markScanned(x0, z0);
  for (const kind of KINDS) if (found[kind]) recordSite(kind, found[kind]);
  return found;
}

// Load the area around a remembered site and make sure it's still there.
// Returns where to stand, or undefined if it's gone.
async function checkSite(kind, spot) {
  const x = Math.floor(spot.x), z = Math.floor(spot.z);
  await loadArea(x - 16, z - 16, x + 16, z + 16);
  // wait for every chunk the check might touch, not just the middle one
  const probes = [[x, z], [x - 12, z - 12], [x + 12, z - 12], [x - 12, z + 12], [x + 12, z + 12]];
  if (!(await waitUntilLoaded(probes))) return undefined;
  return stillThere(theEnd(), kind, spot);
}

// ---- which remembered site to go to next ----
function visitedKey(kind) {
  return `endx:visited_${kind}`;
}
function getVisited(player, kind) {
  try {
    return JSON.parse(player?.getDynamicProperty(visitedKey(kind)) ?? "[]");
  } catch {
    return [];
  }
}
function setVisited(player, kind, list) {
  player?.setDynamicProperty(visitedKey(kind), JSON.stringify(list.slice(-40)));
}
const siteKey = (s) => `${Math.round(s.x)},${Math.round(s.z)}`;

function rememberedCandidates(kind, player) {
  const inEnd = player?.dimension.id === "minecraft:the_end";
  const here = inEnd ? player.location : { x: 0, z: 0 };
  let sites = getSites(kind);
  if (inEnd) sites = sites.filter((s) => Math.hypot(s.x - here.x, s.z - here.z) > 48); // not the one you're at
  let visited = getVisited(player, kind);
  let fresh = sites.filter((s) => !visited.includes(siteKey(s)));
  if (fresh.length === 0 && sites.length > 0) {
    // been to all of them: start the tour over
    setVisited(player, kind, []);
    fresh = sites;
  }
  return fresh.sort((a, b) => Math.hypot(a.x - here.x, a.z - here.z) - Math.hypot(b.x - here.x, b.z - here.z));
}

// site = the remembered site (for the "visited" list); spot = exactly where to stand
function arrive(player, kind, spot, how, site = spot) {
  const where = `${Math.floor(spot.x)} ${Math.floor(spot.y)} ${Math.floor(spot.z)}`;
  if (!player) {
    console.warn(`[EndFinder] FOUND ${kind} at ${where} (${how})`);
    return;
  }
  player.teleport(spot, { dimension: theEnd() });
  player.addEffect("slow_falling", 200, { showParticles: false });
  setVisited(player, kind, [...getVisited(player, kind), siteKey(site)]);
  const known = getSites(kind).length;
  player.sendMessage(`§aHere's ${TARGETS[kind].label}! (${where}) §7- ${known} remembered, use it again for the next one.`);
}

async function find(kind, player) {
  const target = TARGETS[kind];
  const say = (msg) => (player ? player.sendMessage(msg) : console.warn(`[EndFinder] ${msg}`));
  if (!target) {
    say("§cTry: jungle, village, cave, stone, plains, lake or mountain");
    return;
  }
  if (busy) say("§7Finishing a background search first...");
  await exclusive(async () => {
    try {
      // 1. Try remembered sites, nearest first. (Mountains: once you've been to all the remembered
      //    ones, look for a new one first - that's quick - before starting the tour over.)
      const beenToAll = getSites(kind).every((s) => getVisited(player, kind).includes(siteKey(s)));
      const remembered = kind === "mountain" && beenToAll ? [] : rememberedCandidates(kind, player);
      for (const site of remembered.slice(0, 5)) {
        const standHere = await checkSite(kind, site);
        if (standHere) {
          arrive(player, kind, standHere, "remembered", site);
          return;
        }
        forgetSite(kind, site); // it's gone (chopped down, dug up...)
      }
      const center = player?.dimension.id === "minecraft:the_end" ? player.location : undefined;
      if (kind === "mountain") {
        // 2a. Mountains: no searching needed. Look at the nearest ones we haven't been to yet
        //     (a range can turn out to be over the void, with no island under it: skip those).
        const here = center ?? { x: 0, z: 0 };
        const known = getSites(kind);
        const fresh = mountainsNear(here.x, here.z)
          .filter((m) => Math.hypot(m.x - here.x, m.z - here.z) > 48 && !known.some((s) => Math.hypot(s.x - m.x, s.z - m.z) < 80));
        say(`§dLooking for ${target.label}...`);
        for (const m of fresh.slice(0, 12)) {
          await loadArea(m.x - 32, m.z - 32, m.x + 32, m.z + 32);
          if (!(await waitUntilLoaded([[m.x, m.z], [m.x - 28, m.z - 28], [m.x + 28, m.z - 28], [m.x - 28, m.z + 28], [m.x + 28, m.z + 28]]))) continue;
          const spot = mountainSpot(theEnd(), m);
          if (spot) {
            recordSite(kind, spot);
            arrive(player, kind, spot, "searched");
            return;
          }
        }
        // nothing new: go round the ones we know again
        for (const site of rememberedCandidates(kind, player).slice(0, 5)) {
          const standHere = await checkSite(kind, site);
          if (standHere) {
            arrive(player, kind, standHere, "remembered", site);
            return;
          }
        }
        say(`§cNo mountains found nearby. Fly somewhere new in The End and try again!`);
        return;
      }
      // 2. Search new patches, remembering everything we see on the way.
      const patches = patchesNear(center).slice(0, NEW_PATCHES_PER_FIND);
      say(`§dSearching The End for ${target.label}...`);
      for (let i = 0; i < patches.length; i++) {
        if (player) player.onScreenDisplay.setActionBar(`§dSearching for ${target.label}... (${i + 1}/${patches.length})`);
        const found = await scanPatch(patches[i].x, patches[i].z);
        if (found[kind]) {
          arrive(player, kind, found[kind], "searched");
          return;
        }
      }
      say(`§cNo ${target.label} found nearby. Fly somewhere new in The End and try again!`);
    } finally {
      unloadArea();
    }
  });
}

// ---- warm-up: quietly learn a few sites while someone is in The End ----
function needsWarmup() {
  return SEARCHED.some((k) => getSites(k).length < WARMUP_GOAL);
}

async function warmupStep(force = false) {
  if (busy || !needsWarmup()) return;
  if (!force && (!warmupEnabled() || theEnd().getPlayers().length === 0)) return;
  const next = patchesNear(undefined)[0];
  if (!next) return;
  await exclusive(async () => {
    try {
      await scanPatch(next.x, next.z);
    } finally {
      unloadArea();
    }
  });
}

system.runInterval(() => {
  warmupStep().catch(() => {});
}, WARMUP_EVERY_TICKS);

// ---- commands ----
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  const player = ev.sourceEntity?.typeId === "minecraft:player" ? ev.sourceEntity : undefined;
  const say = (msg) => (player ? player.sendMessage(msg) : console.warn(`[EndFinder] ${msg}`));
  const arg = ev.message.trim().toLowerCase();
  if (ev.id === "endx:find") {
    find(arg, player).catch((e) => say(`§cSearch failed: ${e}`));
  } else if (ev.id === "endx:warmup") {
    if (arg === "on" || arg === "off") setWarmup(arg === "on");
    say(`§dBackground End search is ${warmupEnabled() ? "§aON" : "§cOFF"}`);
  } else if (ev.id === "endx:warmup_step") {
    warmupStep(true).then(() => say("warm-up step done"));
  } else if (ev.id === "endx:check_sites") {
    // test helper: re-check every remembered site of a kind without teleporting
    exclusive(async () => {
      for (const site of getSites(arg)) {
        let result;
        try {
          result = await checkSite(arg, site);
        } catch (e) {
          result = `error ${e}`;
        }
        say(`check ${arg} ${Math.floor(site.x)} ${Math.floor(site.y)} ${Math.floor(site.z)} -> ${JSON.stringify(result)}`);
      }
      unloadArea();
      say("check done");
    });
  } else if (ev.id === "endx:sites") {
    for (const kind of KINDS) {
      const list = getSites(kind);
      say(`§d${kind}: §f${list.length} remembered ${list.slice(0, 4).map((s) => `(${Math.floor(s.x)} ${Math.floor(s.y)} ${Math.floor(s.z)})`).join(" ")}`);
    }
    say(`§7Background search: ${warmupEnabled() ? "on" : "off"}`);
  }
});
