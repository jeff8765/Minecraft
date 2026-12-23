// The Water Park (a Shack Desk upgrade): a park on stilts off the end of the dock (along a boardwalk from the dock),
// with a Ferris wheel and a Dolphin Lagoon. Guests come, ride, watch, splash and pay on their way out.
//
//   Ferris wheel     eight gondolas. Tap the one at the bottom to get in (two seats). The wheel turns while anybody
//                    rides; over every seat there is a sprinkler that sprays you (most of all near the top). Sneak to
//                    get off: you are put back on the platform, floating down gently - nobody falls.
//   Dolphin Lagoon   friendly dolphins swim round and leap. Tap one to ride it (you can breathe under water in the
//                    lagoon and on a dolphin). Getting off puts you on the lagoon's edge.
//   Water Park Desk  how much guests like it (one to five stars), what would make it better, the park's upgrades,
//                    and "Mend the park" (builds every block again as it was).
//   Upgrades         Wheel Lights, Splash Pad, More Dolphins (2 levels), Dolphin Hoops, Water Slide, Big Splash Bucket.
//   A guest          tap one: they tell you what they think.
//
//   Everything that moves is a mob moved by this script every tick (the wheel's angle is a property the model turns
//   by; gondolas, dolphins and the slide's seat are teleported along) - like rides.js. Each carries "ocean:wp" = its
//   tag ("gondola:3"...); every second the mobs are made to match what is bought: none twice, none extra.
//   Guests (ocean:park_guest: the aquarium's visitor model under its own id) are walked by the script along paths
//   over the dock and the park (a path finder of its own: the park is outside the shack's box). They are not saved.
//
// Numbers and words: tools/ocean/waterpark_gen.py (-> waterpark_table.js). Where things are:
// tools/ocean/waterpark_plan.py. Design notes: OceanAddon/design/waterpark.md.
import { world, system } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { UPGRADE, WP, LIKE, STARS, STAR_WORDS, WP_UPGRADES, UP_POINTS, SAYS, HINTS, PLAN, BASE_PARTS, IDS, PARTICLES } from "./waterpark_table.js";
import { POSES, KIDS, GROWN_UPS, DOLPHIN_NAMES, GONDOLA, DOLPHIN_KID, LOOP, LOOP_HOOPS, SLIDE, SLIDE_HIT } from "./waterpark_table.js";
import { addMoney, spend, money, upgradeLevel, $ } from "./state.js";
import { shackSite, shackBounds, at, worldDir, buildParts } from "./shack.js";
import { standable } from "./workers.js";
import { onUpgrade } from "./desk.js";
import { addCallBan } from "./boss.js";
import { OW, tell, tellAll, actionBar, title, sound, ding, particle, rand, randInt, pick, blockAt, load, save, turn, isWater } from "./util.js";
import { showForm, onTap } from "./ui.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";

const KEY = "ocean:waterpark"; // saved: the park's upgrades, where it was built, the wheel's angle, guests and pay
const TAG = "ocean:wp"; // on a park mob: its tag ("wheel", "gondola:3", "dolphin:0", "hoop:1", "slide", "bucket")
const YAW = { south: 0, west: 90, north: 180, east: -90 };
const W = PLAN.wheel;
const now = () => system.currentTick;
const DEG = Math.PI / 180;

let saved;
const D = () => {
  if (!saved) {
    saved = { up: {}, site: null, pending: null, angle: 0, guests: 0, earned: 0, best: 0, rides: 0, slides: 0, ...load(KEY, {}) };
    saved.up ??= {};
  }
  return saved;
};
const store = () => save(KEY, D());

const valid = (e) => {
  try {
    return !!e && e.isValid;
  } catch {
    return false;
  }
};
const entityById = (id) => {
  try {
    const e = id ? world.getEntity(id) : undefined;
    return e?.isValid ? e : undefined;
  } catch {
    return undefined;
  }
};
const setProp = (e, name, value) => {
  try {
    e?.setProperty(name, value);
  } catch {}
};
const r2 = (v) => Math.round(v * 100) / 100;
export const starText = (n) => "§6" + "★".repeat(n) + "§8" + "★".repeat(5 - n) + "§r";

// ------------------------------------------------------------------------------- where things are
export const hasPark = () => upgradeLevel(UPGRADE) > 0 && !!shackSite()?.built;
export const wpLevel = (key) => D().up[key] ?? 0;
const WP_UP = Object.fromEntries(WP_UPGRADES.map((u) => [u.key, u]));
/** A place in the plan given with fractions (the square (x, z) runs from x to x + 1) -> the same place in the world. */
function point(lx, ly, lz) {
  const site = shackSite();
  const [dx, dz] = turn(lx - 0.5, lz - 0.5, site.facing);
  return { x: site.x + 0.5 + dx, y: site.y + ly, z: site.z + 0.5 + dz };
}
/** A place in the world -> the plan, with fractions (the opposite of point). */
function planOf(pos) {
  const site = shackSite();
  const [x, z] = turn(pos.x - site.x - 0.5, pos.z - site.z - 0.5, (4 - site.facing) & 3);
  return { x: x + 0.5, y: pos.y - site.y, z: z + 0.5 };
}
/** A square of the plan at height y (1 = standing on the deck) -> the world block. */
const cell = (x, z, y = 1) => at(shackSite(), x, y, z);
const cellMid = (c) => ({ x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
const yawOf = (look) => YAW[worldDir(shackSite(), look)];
const yawTo = (dx, dz) => (Math.atan2(-dx, dz) * 180) / Math.PI;
/** The world yaw for a way in the plan (plan dx, dz). */
function planYaw(dx, dz) {
  const [a, b] = turn(dx, dz, shackSite().facing);
  return yawTo(a, b);
}
const mid = () => point(PLAN.mid[0] + 0.5, 1, PLAN.mid[1] + 0.5);
const playersNear = (r, from = mid()) =>
  world.getAllPlayers().filter((p) => p.dimension.id === "minecraft:overworld" && (p.location.x - from.x) ** 2 + (p.location.z - from.z) ** 2 <= r * r);
const inPlanBox = (q, x0, x1, z0, z1) => q.x >= x0 && q.x <= x1 && q.z >= z0 && q.z <= z1;
/** Is the whole park's ground loaded (its four corners)? */
function loaded() {
  const [x0, x1, z0, z1] = PLAN.box;
  const dim = OW();
  return [[x0, z0], [x1, z0], [x0, z1], [x1, z1], PLAN.mid].every(([x, z]) => !!blockAt(dim, cell(x, z, 0)));
}
const siteKey = () => {
  const s = shackSite();
  return s ? `${s.x},${s.y},${s.z},${s.facing}` : null;
};
const riding = (p) => {
  try {
    return p.getComponent("minecraft:riding")?.entityRidingOn;
  } catch {
    return undefined;
  }
};
const ridersOf = (e) => {
  try {
    return e?.getComponent("minecraft:rideable")?.getRiders() ?? [];
  } catch {
    return [];
  }
};
const breathe = (p) => {
  try {
    p.addEffect("water_breathing", WP.BREATHE * 20, { amplifier: 0, showParticles: false });
  } catch {}
};
const floatDown = (p) => {
  try {
    p.addEffect("slow_falling", 60, { amplifier: 0, showParticles: false });
  } catch {}
};
const spray = (id, plan) => {
  try {
    OW().spawnParticle(id, point(plan.x, plan.y, plan.z));
  } catch {}
};

// ------------------------------------------------------------------------------- building
const partsNow = () => [...BASE_PARTS, ...WP_UPGRADES.filter((u) => u.part && wpLevel(u.key) > 0).map((u) => u.part)];
let buildLog = [];
/** Build these parts of the park now, or (the park's ground not loaded: nobody near) as soon as someone comes near.
 *  -> "building" | "later" | "busy" */
function buildPark(parts = partsNow(), then) {
  const d = D();
  if (!loaded()) {
    d.pending = [...new Set([...(d.pending ?? []), ...parts])];
    store();
    buildLog.push(`${now()} later ${parts}`);
    return "later";
  }
  const ok = buildParts(parts, () => {
    const dd = D();
    dd.site = siteKey();
    if (dd.pending) dd.pending = dd.pending.filter((p) => !parts.includes(p));
    if (!dd.pending?.length) dd.pending = null;
    store();
    lagoonOk = undefined;
    lookAround();
    syncMobs();
    buildLog.push(`${now()} built ${parts}`);
    try {
      then?.();
    } catch (e) {
      console.warn(`[ocean] waterpark: after building: ${e}`);
    }
  });
  buildLog.push(`${now()} ${ok ? "building" : "busy"} ${parts}`);
  if (buildLog.length > 20) buildLog = buildLog.slice(-20);
  return ok ? "building" : "busy";
}
/** Build the park again as it was (every block of every part bought). */
export function mend() {
  if (!hasPark()) return false;
  return buildPark(partsNow(), () => tellAll("§bWater Park§r: the builders have mended the park."));
}
// a new park, a shack built somewhere else, or parts still waiting to be built: build them (when the ground is there)
function checkBuilt() {
  const d = D();
  if (!hasPark()) return;
  const moved = d.site !== siteKey();
  if (!moved && !d.pending?.length) return;
  if (!loaded()) return;
  buildPark(moved ? partsNow() : d.pending);
}
onUpgrade((key) => {
  if (key !== UPGRADE) return;
  D().site = null; // (build it all)
  const how = shackSite() ? buildPark(partsNow(), () => tellAll("§bThe Water Park is open!§r Walk along the boardwalk from the dock. Tap the §lWater Park Desk§r by the gate.")) : "later";
  if (how === "later") tellAll("§bWater Park§r: the builders start as soon as somebody walks over to the end of the dock.");
});

// ------------------------------------------------------------------------------- how much guests like it
let lagoonOk; // does the lagoon have its water? (from the last look; undefined: not looked yet)
function lookAround() {
  if (!hasPark() || D().site !== siteKey()) return;
  const dim = OW();
  const [x0, x1, z0, z1] = PLAN.pool;
  const cells = [[x0, z0], [x1, z1], [x0, z1], [x1, z0], [Math.floor((x0 + x1) / 2), Math.floor((z0 + z1) / 2)]];
  let wet = 0, seen = 0;
  for (const [x, z] of cells) {
    for (const y of [PLAN.pool_y[1], PLAN.pool_y[2]]) {
      const b = blockAt(dim, cell(x, z, y));
      if (!b) continue;
      seen++;
      if (isWater(b)) wet++;
    }
  }
  if (seen) lagoonOk = wet === seen;
}
const dolphinCount = () => 1 + Math.min(2, wpLevel("dolphins"));

export function score() {
  const lines = [];
  const hints = [];
  let points = LIKE.wheel;
  const pool = lagoonOk !== false;
  if (pool) points += LIKE.dolphin * dolphinCount();
  else hints.push(HINTS.lagoon);
  for (const u of WP_UPGRADES) {
    if (u.key === "dolphins") continue;
    const level = wpLevel(u.key);
    if (u.key === "hoops" && !pool) continue;
    points += UP_POINTS[u.key] * level;
  }
  for (const u of WP_UPGRADES) if (wpLevel(u.key) < u.prices.length && (!u.needs || wpLevel(u.needs) > 0)) hints.push(HINTS[u.key]);
  if (!hints.length) hints.push(HINTS.best);
  let stars = 0;
  while (stars < STARS.length && points >= STARS[stars]) stars++;
  const next = stars < STARS.length ? STARS[stars] - points : 0;
  lines.push(`${dolphinCount()} dolphin${dolphinCount() > 1 ? "s" : ""}: ${DOLPHIN_NAMES.slice(0, dolphinCount()).join(", ")}.${pool ? "" : " §c(The lagoon has no water!)§r"}`);
  return { points, stars, next, lines, hints };
}
const payNow = (stars, v) => (stars ? WP.PAY[stars - 1] + (v?.wheel ? WP.TIP.wheel : 0) + (v?.slid ? WP.TIP.slide : 0) : 0);

// ------------------------------------------------------------------------------- the mobs
const mobs = {}; // tag -> entity
const mobOf = (tag) => (valid(mobs[tag]) ? mobs[tag] : undefined);
let mobStats = { spawned: 0, removed: 0 };
const TYPES = [IDS.wheel, IDS.gondola, IDS.dolphin, IDS.hoop, IDS.slide, IDS.bucket];

function wantedMobs() {
  const out = new Map();
  out.set("wheel", IDS.wheel);
  for (let k = 0; k < W.gondolas; k++) out.set(`gondola:${k}`, IDS.gondola);
  for (let i = 0; i < dolphinCount(); i++) out.set(`dolphin:${i}`, IDS.dolphin);
  if (wpLevel("hoops") > 0) PLAN.hoops.forEach((_, i) => out.set(`hoop:${i}`, IDS.hoop));
  if (wpLevel("slide") > 0) out.set("slide", IDS.slide);
  if (wpLevel("bucket") > 0) out.set("bucket", IDS.bucket);
  return out;
}
/** Where a park mob is now: {x, y, z (world), yaw, pitch}. */
function placeOf(tag) {
  const [kind, n] = tag.split(":");
  const i = Number(n);
  const Y0 = yawOf("+z");
  if (kind === "wheel") return { ...point(W.centre[0], W.axle, W.centre[1]), yaw: Y0 };
  if (kind === "gondola") {
    const g = gondolaPlan(i);
    return { ...point(g.x, g.y, g.z), yaw: Y0 };
  }
  if (kind === "dolphin") return dolphinPlace(i);
  if (kind === "hoop") return { ...point(PLAN.hoops[i][0], 0, PLAN.hoops[i][1]), yaw: Y0 };
  if (kind === "slide") return { ...point(PLAN.slide_x, SLIDE[0][1] + 0.02, PLAN.slide_top[2]), yaw: Y0 };
  if (kind === "bucket") return { ...point(PLAN.bucket[0], PLAN.bucket[1], PLAN.bucket[2]), yaw: Y0 };
  return { ...mid(), yaw: Y0 };
}
function spawnMob(tag, type) {
  const p = placeOf(tag);
  try {
    const e = OW().spawnEntity(type, { x: p.x, y: p.y, z: p.z });
    e.setRotation({ x: p.pitch ?? 0, y: p.yaw });
    e.setDynamicProperty(TAG, tag);
    const [kind, n] = tag.split(":");
    if (kind === "gondola") setProp(e, "ocean:colour", Number(n) % GONDOLA.colours);
    if (kind === "dolphin") {
      setProp(e, "ocean:kind", Number(n));
      try {
        e.nameTag = DOLPHIN_NAMES[Number(n)] ?? "";
      } catch {}
    }
    mobStats.spawned++;
    return e;
  } catch (err) {
    console.warn(`[ocean] waterpark: ${tag}: ${err}`);
    return undefined;
  }
}
/** Make the park's mobs match what is bought: none twice, none extra, missing ones made. */
function syncMobs() {
  if (!hasPark() || D().site !== siteKey() || !loaded()) return;
  const dim = OW();
  const want = wantedMobs();
  const have = new Map();
  for (const type of TYPES) {
    let all = [];
    try {
      all = dim.getEntities({ type });
    } catch {}
    for (const e of all) {
      const tag = e.getDynamicProperty(TAG);
      if (want.get(tag) !== type || have.has(tag)) {
        try {
          for (const r of ridersOf(e)) e.getComponent("minecraft:rideable").ejectRider(r);
          e.remove();
          mobStats.removed++;
        } catch {}
        continue;
      }
      have.set(tag, e);
    }
  }
  for (const k of Object.keys(mobs)) delete mobs[k];
  for (const [tag, type] of want) {
    const e = have.get(tag) ?? spawnMob(tag, type);
    if (e) mobs[tag] = e;
  }
  const lights = wpLevel("lights") > 0 ? 1 : 0;
  for (const [tag, e] of Object.entries(mobs)) {
    if (tag === "wheel" || tag.startsWith("gondola")) {
      try {
        if (e.getProperty("ocean:lights") !== lights) e.setProperty("ocean:lights", lights);
      } catch {}
    }
  }
  try {
    const w = mobOf("wheel");
    if (w && Math.abs((w.getProperty("ocean:angle") ?? 0) - wheel.angle) > 0.01) w.setProperty("ocean:angle", wheel.angle);
  } catch {}
}
function removeAllMobs() {
  const dim = OW();
  for (const type of [...TYPES, IDS.seat, IDS.guest]) {
    try {
      for (const e of dim.getEntities({ type })) {
        for (const r of ridersOf(e)) e.getComponent("minecraft:rideable").ejectRider(r);
        e.remove();
      }
    } catch {}
  }
}

// ------------------------------------------------------------------------------- the Ferris wheel
const wheel = { angle: null, omega: 0, sprayed: {}, placed: false };
/** Gondola k's floor in the plan (x, y, z) and its angle round the axle (degrees; -90 = at the bottom). */
function gondolaPlan(k, angle = (wheel.angle ??= D().angle ?? 0)) {
  const a = 90 - 45 * k - angle;
  return { x: W.centre[0] + W.radius * Math.cos(a * DEG), y: W.axle + W.radius * Math.sin(a * DEG) - W.hang, z: W.centre[1], a };
}
const bottomGondola = () => (((Math.round((180 - wheel.angle) / 45) % 8) + 8) % 8);
/** How far (degrees, 0..180) an angle round the axle is from another one. */
const apart = (a, b) => Math.abs(((((a - b) % 360) + 540) % 360) - 180);
const offBottom = (k) => apart(gondolaPlan(k).a, -90);
const rideGuests = {}; // gondola k -> guest riding it
const queue = []; // guests waiting at the board square
function gondolaRiders(k) {
  return ridersOf(mobOf(`gondola:${k}`)).filter((r) => r.typeId === "minecraft:player");
}
function stepWheel() {
  const gs = [...Array(W.gondolas).keys()];
  if (!mobOf("wheel") || gs.some((k) => !mobOf(`gondola:${k}`))) return;
  wheel.angle ??= D().angle ?? 0;
  if (!wheel.placed) {
    // (after a reload or a restart: every gondola where the wheel's angle says - it may have stopped half way round)
    wheel.placed = true;
    moveWheel(0);
  }
  const ridden = gs.filter((k) => gondolaRiders(k).length || rideGuests[k]);
  const full = 360 / WP.REV; // degrees a second
  const step = full / (WP.SPIN_UP * 20);
  if (ridden.length) wheel.omega = Math.min(full, wheel.omega + step);
  else if (wheel.omega > 0) {
    // nobody on: slow down, and stop with a gondola right at the bottom (to get in)
    const crawl = full * 0.25;
    const before = wheel.angle;
    wheel.omega = Math.max(crawl, wheel.omega - step);
    const after = before + wheel.omega / 20;
    if (Math.floor(after / 45) !== Math.floor(before / 45) && wheel.omega <= crawl + 1e-6) {
      wheel.angle = (Math.floor(after / 45) * 45) % 360;
      wheel.omega = 0;
      moveWheel(0);
      D().angle = wheel.angle;
      store();
      return;
    }
  }
  if (wheel.omega <= 0) {
    // stopped: a guest waiting gets in the gondola at the bottom (if nobody is in it)
    boardGuests();
    return;
  }
  const da = wheel.omega / 20;
  wheel.angle = (wheel.angle + da) % 360;
  moveWheel(da);
  boardGuests();
}
function moveWheel(da) {
  const w = mobOf("wheel");
  setProp(w, "ocean:angle", Math.round(wheel.angle * 100) / 100);
  const Y0 = yawOf("+z");
  for (let k = 0; k < W.gondolas; k++) {
    const g = gondolaPlan(k);
    const e = mobOf(`gondola:${k}`);
    try {
      e.teleport(point(g.x, g.y, g.z), { rotation: { x: 0, y: Y0 } });
    } catch {}
    const v = rideGuests[k];
    if (v) {
      const m = guestMob(v);
      if (!m) {
        delete rideGuests[k];
        continue;
      }
      const [sx, , sz] = GONDOLA.seats[1];
      try {
        m.teleport(point(g.x + sx, g.y + GONDOLA.kid, g.z + sz), { rotation: { x: 0, y: Y0 } });
      } catch {}
      v.turned += da;
      if (v.turned >= 350 && offBottom(k) <= Math.max(WP.BOARD_ARC, (wheel.omega / 20) * 1.5)) guestOffWheel(v, k);
    }
    sprinkle(k, g);
  }
}
let sprays = 0; // (for tests) sprinkler sprays so far
function sprinkle(k, g) {
  const players = gondolaRiders(k);
  const v = rideGuests[k];
  if (!players.length && !v) return;
  const top = apart(g.a, 90) <= WP.TOP;
  const t = now() + k * 5;
  const big = top && !wheel.sprayed[k];
  if (!big && t % WP.SPRAY !== 0) return;
  if (top) wheel.sprayed[k] = true;
  else if (apart(g.a, -90) < 30) wheel.sprayed[k] = false; // (near the bottom again: a big shower next time at the top)
  for (const [nx, ny, nz] of GONDOLA.nozzles) {
    for (let n = 0; n < (big ? 3 : 1); n++) spray(PARTICLES.spray, { x: g.x + nx, y: g.y + ny - 0.05, z: g.z - nz });
  }
  sprays++;
  if (big) {
    try {
      OW().playSound("random.splash", point(g.x, g.y + 2, g.z), { pitch: 1.3, volume: 0.8 });
    } catch {}
    for (const p of players) actionBar(p, `§b${pick(SAYS.spray)}§r`);
    if (v) guestSay(v, `§b${pick(SAYS.spray)}`);
  } else {
    try {
      OW().playSound("random.splash", point(g.x, g.y + 2, g.z), { pitch: 1.8, volume: 0.25 });
    } catch {}
  }
}
function boardGuests() {
  if (!queue.length) return;
  const k = bottomGondola();
  if (offBottom(k) > WP.BOARD_ARC || rideGuests[k] || gondolaRiders(k).length) return;
  const v = queue.shift();
  if (!guests.includes(v) || !guestMob(v)) return;
  v.state = "wheel";
  v.walk = v.line = v.track = null;
  v.turned = 0;
  v.wheel = true;
  rideGuests[k] = v;
  setPose(v, "ride");
  guestSay(v, `§f${pick(SAYS.wheel)}`);
  D().rides++;
}
function guestOffWheel(v, k) {
  delete rideGuests[k];
  const out = cell(W.out[0], W.out[1]);
  try {
    guestMob(v)?.teleport(cellMid(out), { rotation: { x: 0, y: yawOf("-z") } });
  } catch {}
  setPose(v, "happy");
  v.state = "rest";
  v.until = now() + 20;
}
/** Players: tap the gondola at the bottom (the game puts you in). Getting off: back on the platform, floating down. */
function offGondola(p) {
  const out = cell(W.out[0], W.out[1]);
  system.run(() => {
    try {
      if (!valid(p) || riding(p)) return;
      const high = p.location.y - out.y > 1.5;
      p.teleport(cellMid(out));
      if (high) floatDown(p);
    } catch {}
  });
}

// ------------------------------------------------------------------------------- the dolphins
const dol = { t: 0, last: {} };
const trackNow = () => (wpLevel("hoops") > 0 ? LOOP_HOOPS : LOOP);
function dolphinRow(i) {
  const tr = trackNow();
  const half = Math.floor(tr.length / 2);
  const off = [0, half, half - DOLPHIN_KID * 20][i] ?? 0;
  return tr[(((dol.t + Math.round(off)) % tr.length) + tr.length) % tr.length];
}
function dolphinPlace(i) {
  const [x, y, z, heading, pitch] = dolphinRow(i);
  return { ...point(x, y, z), yaw: planYaw(Math.cos(heading * DEG), Math.sin(heading * DEG)), pitch: -pitch };
}
let leaps = 0; // (for tests) leaps out of the water so far
function stepDolphins() {
  dol.t++;
  const n = dolphinCount();
  for (let i = 0; i < n; i++) {
    const e = mobOf(`dolphin:${i}`);
    if (!e) continue;
    const p = dolphinPlace(i);
    try {
      e.teleport({ x: p.x, y: p.y, z: p.z }, { rotation: { x: p.pitch, y: p.yaw } });
    } catch {}
    const y = dolphinRow(i)[1];
    const was = dol.last[i];
    dol.last[i] = y;
    if (was === undefined) continue;
    if ((was < 0.05 && y >= 0.05) || (was > 0.05 && y <= 0.05)) {
      const [x, , z] = dolphinRow(i);
      spray(PARTICLES.splash, { x, y: 0.0, z });
      if (was < y) leaps++;
      try {
        OW().playSound(was < y ? "random.swim" : "random.splash", point(x, 0, z), { pitch: i === 2 ? 1.5 : 1.1, volume: 0.6 });
      } catch {}
      for (const r of ridersOf(e)) if (r.typeId === "minecraft:player" && was < y) actionBar(r, `§b${pick(wpLevel("hoops") ? SAYS.hoop : SAYS.dolphin)}§r`);
    }
  }
}
/** Off a dolphin: on the lagoon's edge, at the nearest way out. */
function offDolphin(p) {
  system.run(() => {
    try {
      if (!valid(p) || riding(p)) return;
      const q = planOf(p.location);
      const best = PLAN.pool_exits.reduce((a, b) => (Math.hypot(b[0] + 0.5 - q.x, b[1] + 0.5 - q.z) < Math.hypot(a[0] + 0.5 - q.x, a[1] + 0.5 - q.z) ? b : a));
      p.teleport(cellMid(cell(best[0], best[1])));
      breathe(p);
    } catch {}
  });
}

// ------------------------------------------------------------------------------- the Water Slide
const slides = new Map(); // number -> {seat, rider (player) or guest, i, start}
let slideNo = 0;
let lastSlideStart = -999;
let slideLog = null; // (for tests) the last ride: {who, samples: [[tick, x, y, z]], ok}
const again = new Map(); // player id -> tick before which stepping onto the slide does not sit them down
const slideOk = () => wpLevel("slide") > 0 && !!mobOf("slide");
function slidePoint(i, up = 0) {
  const [x, y, z] = SLIDE[Math.min(i, SLIDE.length - 1)];
  return point(x, y + up, z);
}
function playerSlide(p) {
  if (!valid(p) || !slideOk() || riding(p) || now() - lastSlideStart < 16) return false;
  let seat;
  try {
    seat = OW().spawnEntity(IDS.seat, slidePoint(0, WP.SEAT_UP));
    seat.setDynamicProperty(TAG, "seat");
    seat.setRotation({ x: 0, y: yawOf("-z") });
  } catch (e) {
    console.warn(`[ocean] waterpark: no seat: ${e}`);
    return false;
  }
  let sat = false;
  try {
    sat = seat.getComponent("minecraft:rideable").addRider(p);
  } catch {}
  if (!sat) {
    try {
      seat.remove();
    } catch {}
    return false;
  }
  lastSlideStart = now();
  const m = { no: ++slideNo, seat, rider: p, i: 0, start: now() };
  slideLog = { who: "player", samples: [], ok: null };
  slides.set(m.no, m);
  ding(p, "random.levelup", 1.8, 0.4);
  actionBar(p, `§b${pick(SAYS.slide)}§r`);
  D().slides++;
  return true;
}
function guestSlide(v, then) {
  lastSlideStart = now();
  v.walk = v.line = null;
  v.track = { i: 0, then };
  setPose(v, "slide");
  guestSay(v, `§f${pick(SAYS.slide)}`);
}
function landSplash() {
  const [x, , z] = SLIDE[SLIDE_HIT];
  spray(PARTICLES.splash, { x, y: 0.0, z });
  try {
    OW().playSound("random.splash", point(x, 0, z), { pitch: 0.9, volume: 1 });
  } catch {}
}
function stepSlides() {
  const Y = yawOf("-z");
  for (const m of [...slides.values()]) {
    const end = (ok) => {
      slides.delete(m.no);
      if (slideLog) slideLog.ok = ok;
      const p = m.rider;
      try {
        if (valid(m.seat) && valid(p)) m.seat.getComponent("minecraft:rideable").ejectRider(p);
      } catch {}
      try {
        if (valid(m.seat)) m.seat.remove();
      } catch {}
      if (!valid(p)) return;
      again.set(p.id, now() + WP.AGAIN);
      if (ok) {
        const last = slidePoint(SLIDE.length - 1);
        system.run(() => {
          try {
            if (valid(p) && !riding(p)) p.teleport(last);
          } catch {}
        });
        breathe(p);
        actionBar(p, `§b${pick(SAYS.land)}§r`);
      } else if (planOf(p.location).y > 2) floatDown(p);
    };
    if (!valid(m.seat)) {
      end(false);
      continue;
    }
    if (now() - m.start > 3 && (!valid(m.rider) || !ridersOf(m.seat).some((r) => r.id === m.rider.id))) {
      end(false);
      continue;
    }
    if (m.i >= SLIDE.length - 1) {
      end(true);
      continue;
    }
    m.i++;
    try {
      m.seat.teleport(slidePoint(m.i, WP.SEAT_UP), { rotation: { x: 0, y: Y } });
    } catch {}
    if (m.i === SLIDE_HIT) landSplash();
    try {
      const l = m.rider.location;
      if (slideLog && slideLog.samples.length < 80) slideLog.samples.push([m.i, r2(l.x), r2(l.y), r2(l.z)]);
    } catch {}
  }
}

// ------------------------------------------------------------------------------- the Splash Pad and the Big Splash Bucket
const PAD_MID = () => point((PLAN.pad[0] + PLAN.pad[1] + 1) / 2, 1, (PLAN.pad[2] + PLAN.pad[3] + 1) / 2);
let jets = 0; // (for tests)
function stepPad() {
  if (wpLevel("splash") <= 0) return;
  const m = PAD_MID();
  const someone = playersNear(12, m).length || guests.some((v) => v.state === "splash");
  if (!someone) return;
  for (let n = 0; n < WP.PAD_JETS; n++) {
    const [x, z] = pick(PLAN.nozzles);
    spray(PARTICLES.fountain, { x: x + 0.5, y: 1.15, z: z + 0.5 });
    jets++;
  }
  if (now() % 30 < WP.PAD_EVERY) {
    try {
      OW().playSound("random.splash", m, { pitch: 1.6, volume: 0.3 });
    } catch {}
  }
}
const bucket = { phase: "wait", t: 0, next: 0, tips: 0 };
const UNDER = () => [PLAN.bucket[0] - 2.5, PLAN.bucket[0] + 2.5, PLAN.bucket[2] - 2.5, PLAN.bucket[2] + 2.5];
function stepBucket() {
  const e = mobOf("bucket");
  if (!e || wpLevel("bucket") <= 0) return;
  const t = now();
  if (!bucket.next) bucket.next = t + WP.BUCKET_EVERY * 20;
  const ticks = (s) => Math.max(1, Math.round(s * 20));
  const [bx, by, bz] = PLAN.bucket;
  if (bucket.phase === "wait") {
    if (t >= bucket.next - ticks(WP.BUCKET_WARN)) {
      bucket.phase = "warn";
      bucket.t = t;
    }
    return;
  }
  const u = t - bucket.t;
  if (bucket.phase === "warn") {
    setProp(e, "ocean:tip", Math.max(0, 0.04 * Math.sin(u * 0.9)));
    if (u % 10 === 0) {
      try {
        OW().playSound("note.bell", point(bx, by, bz), { pitch: 1.2 + (u / 10) * 0.1, volume: 0.8 });
      } catch {}
    }
    if (u >= ticks(WP.BUCKET_WARN)) [bucket.phase, bucket.t] = ["tip", t];
    return;
  }
  if (bucket.phase === "tip") {
    setProp(e, "ocean:tip", Math.min(1, u / ticks(WP.BUCKET_TIP)));
    if (u >= ticks(WP.BUCKET_TIP)) {
      [bucket.phase, bucket.t] = ["pour", t];
      bucket.tips++;
      try {
        OW().playSound("random.splash", point(bx, 1, bz), { pitch: 0.6, volume: 1 });
      } catch {}
      const [x0, x1, z0, z1] = UNDER();
      for (const p of playersNear(16, PAD_MID())) {
        const q = planOf(p.location);
        if (inPlanBox(q, x0, x1, z0, z1)) title(p, "§bSPLOOOSH!", "§fThe Big Splash Bucket got you!", 30);
      }
      for (const v of guests) if (v.state === "splash") guestSay(v, `§b${pick(SAYS.bucket)}`);
    }
    return;
  }
  if (bucket.phase === "pour") {
    if (u % 2 === 0) spray(PARTICLES.pour, { x: bx, y: by - 1.2, z: bz });
    if (u % 6 === 0) spray(PARTICLES.splash, { x: bx, y: 1.0, z: bz });
    if (u >= ticks(WP.BUCKET_HOLD)) [bucket.phase, bucket.t] = ["back", t];
    return;
  }
  if (bucket.phase === "back") {
    setProp(e, "ocean:tip", Math.max(0, 1 - u / ticks(WP.BUCKET_BACK)));
    if (u >= ticks(WP.BUCKET_BACK)) {
      setProp(e, "ocean:tip", 0);
      bucket.phase = "wait";
      bucket.next = t + WP.BUCKET_EVERY * 20;
    }
  }
}

// ------------------------------------------------------------------------------- players in the park
const rode = new Map(); // player id -> what they rode last time we looked ("gondola" | "dolphin" | null)
function watchPlayers() {
  const [px0, px1, pz0, pz1] = PLAN.pool;
  const top = PLAN.slide_top;
  for (const p of playersNear(60)) {
    const on = riding(p);
    const what = on?.typeId === IDS.gondola ? "gondola" : on?.typeId === IDS.dolphin ? "dolphin" : on ? "other" : null;
    const was = rode.get(p.id) ?? null;
    if (was !== what) {
      rode.set(p.id, what);
      if (was === "gondola") offGondola(p);
      if (was === "dolphin") offDolphin(p);
      if (what === "gondola") {
        actionBar(p, "§bUp you go!§r Sneak to get off.");
        D().rides++;
      }
      if (what === "dolphin") {
        breathe(p);
        actionBar(p, `§bYou're riding ${on.nameTag || "a dolphin"}!§r Sneak to get off.`);
      }
    }
    const q = planOf(p.location);
    if (what === "dolphin" || (inPlanBox(q, px0, px1 + 1, pz0, pz1 + 1) && q.y < 0.6)) {
      if (now() % 40 < 2) breathe(p);
    }
    // the top of the Water Slide: step onto the front square
    if (!what && !p.isSneaking && slideOk() && now() >= (again.get(p.id) ?? 0)) {
      if (q.x >= top[0] && q.x <= top[0] + 1 && q.z >= top[2] && q.z <= top[2] + 1 && q.y >= top[1] - 0.2 && q.y <= top[1] + 0.5) playerSlide(p);
    }
  }
}
// sea creatures that swim (or are carried) into the lagoon go back to the sea
const STRAY = /^minecraft:(cod|salmon|tropicalfish|pufferfish|squid|glow_squid|drowned|guardian|elder_guardian|turtle|axolotl|dolphin|nautilus)$/;
let strays = 0;
function clearStrays() {
  const [x0, x1, z0, z1] = PLAN.pool;
  const a = point(x0, PLAN.pool_y[0], z0);
  const b = point(x1 + 1, 4, z1 + 1);
  const lo = { x: Math.min(a.x, b.x), y: a.y, z: Math.min(a.z, b.z) };
  let all = [];
  try {
    all = OW().getEntities({ location: lo, volume: { x: Math.abs(b.x - a.x), y: b.y - a.y, z: Math.abs(b.z - a.z) } });
  } catch {
    return;
  }
  const away = point(PLAN.box[1] + 4, -2, PLAN.mid[1]);
  for (const e of all) {
    try {
      const fam = e.matches({ families: ["ocean_swimmer"] }) && !e.matches({ families: ["ocean_boss"] });
      if (!fam && !STRAY.test(e.typeId)) continue;
      e.teleport(away);
      strays++;
    } catch {}
  }
}

// ------------------------------------------------------------------------------- guests
const guests = []; // {eid, no, kid, look, steps, i, state, walk, line, track, until, wheel, slid, paid, from}
let guestNo = 0;
let nextGuest = 0;
let emptySince = 0;
let wasNear = false;
let quiet = false; // (for tests: no guests by the clock)
const guestMob = (v) => entityById(v.eid);
function setPose(v, pose) {
  setProp(guestMob(v), "ocean:pose", POSES[pose] ?? 0);
  v.pose = pose;
}
function guestSay(v, text) {
  try {
    const e = guestMob(v);
    if (e) e.nameTag = text;
  } catch {}
}
/** Where guests come from: the land end of the bridge (or the dock). */
function arrival() {
  const site = shackSite();
  const dim = OW();
  const far = (site.bridge ?? 0) + 2;
  for (const [x, z] of [[0, -far], [1, -far], [-1, -far], [0, -far - 1], [0, -far + 1], [0, -1], [0, 1], PLAN.dock]) {
    const c = at(site, x, 1, z);
    if (standable(dim, c)) return c;
  }
  return cell(PLAN.walk[0][0], PLAN.walk[0][1]);
}
/** The squares guests may walk on: the shack's box and the park's. */
function walkBox() {
  const s = shackBounds();
  const [x0, x1, z0, z1] = PLAN.box;
  const a = cell(x0, z0);
  const b = cell(x1, z1);
  return { x0: Math.min(s.x0, a.x, b.x), x1: Math.max(s.x1, a.x, b.x), z0: Math.min(s.z0, a.z, b.z), z1: Math.max(s.z1, a.z, b.z), y: s.y };
}
/** The squares under the gondola at the bottom (nobody walks through it). */
const AVOID = () => {
  const out = new Set();
  for (let x = Math.floor(W.centre[0]) - 1; x <= Math.floor(W.centre[0]) + 1; x++)
    for (let z = W.sweep[2]; z <= W.sweep[3]; z++) {
      const c = cell(x, z);
      out.add(`${c.x},${c.z}`);
    }
  return out;
};
/** A path of squares (world) from one to another at one height, or undefined. */
function findWay(dim, from, to) {
  const box = walkBox();
  const y = box.y;
  const inBox = (c) => c.x >= box.x0 && c.x <= box.x1 && c.z >= box.z0 && c.z <= box.z1;
  if (!inBox(from) || !inBox(to)) return undefined;
  const avoid = AVOID();
  const ok = new Map();
  const free = (x, z) => {
    const k = `${x},${z}`;
    if (!ok.has(k)) ok.set(k, !avoid.has(k) && standable(dim, { x, y, z }));
    return ok.get(k);
  };
  const prev = new Map([[`${from.x},${from.z}`, null]]);
  const q = [{ x: from.x, z: from.z }];
  for (let qi = 0; qi < q.length && qi < 9000; qi++) {
    const c = q[qi];
    if (c.x === to.x && c.z === to.z) {
      const path = [];
      for (let k = `${c.x},${c.z}`; k; k = prev.get(k)) {
        const [x, z] = k.split(",").map(Number);
        path.unshift({ x, y, z });
      }
      return path;
    }
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const n = { x: c.x + dx, z: c.z + dz };
      const k = `${n.x},${n.z}`;
      if (prev.has(k) || !inBox(n) || !free(n.x, n.z)) continue;
      prev.set(k, `${c.x},${c.z}`);
      q.push(n);
    }
  }
  return undefined;
}
const cellOf = (e) => ({ x: Math.floor(e.location.x), y: Math.floor(e.location.y + 0.2), z: Math.floor(e.location.z) });
/** Walk a guest to a world square; then(). -> false if there is no way (nothing changes then). */
function walkTo(v, to, then) {
  const e = guestMob(v);
  if (!e) return false;
  const dim = OW();
  const from = cellOf(e);
  from.y = walkBox().y;
  if (from.x === to.x && from.z === to.z) {
    v.walk = v.line = v.track = null;
    system.run(() => then?.());
    return true;
  }
  const path = findWay(dim, from, to);
  if (!path) return false;
  const p = e.location;
  v.line = v.track = null;
  v.walk = { pts: path.slice(1).map(cellMid), i: 0, pos: { x: p.x, y: path[0].y, z: p.z }, y: path[0].y, then };
  setPose(v, "walk");
  return true;
}
const walkToPlan = (v, x, z, then) => walkTo(v, cell(x, z), then);
/** Move a guest in a straight line to a world place in `secs` seconds (climbing, swimming). */
function lineTo(v, to, secs, yaw, then) {
  const e = guestMob(v);
  if (!e) return;
  v.walk = v.track = null;
  v.line = { from: { ...e.location }, to, n: Math.max(1, Math.round(secs * 20)), t: 0, yaw, then };
}

/** A new guest walks up (a kid or a grown-up, or whoever). steps: just these (for tests). -> the guest, or why not */
export function newGuest(kind, only) {
  if (!hasPark()) return "no water park";
  if (D().site !== siteKey()) return "not built yet";
  const sc = score();
  const kid = kind === "kid" ? true : kind === "adult" ? false : Math.random() < WP.KIDS;
  const dim = OW();
  const from = arrival();
  let e;
  try {
    e = dim.spawnEntity(IDS.guest, cellMid(from));
  } catch (err) {
    return `can't spawn: ${err}`;
  }
  const v = { eid: e.id, no: ++guestNo, kid, look: pick(kid ? KIDS : GROWN_UPS), i: -1, state: "coming", slid: 0, wheel: false, paid: null, from, t0: now() };
  setProp(e, "ocean:look", v.look);
  let steps = [];
  if (only?.length) steps = only.map((k) => ({ k }));
  else {
    steps.push({ k: "watch" });
    if (kid || Math.random() < WP.WHEEL_GO) steps.push({ k: "wheel" });
    if (wpLevel("splash") > 0 && (kid || Math.random() < 0.3)) steps.push({ k: "splash" });
    if (kid && wpLevel("slide") > 0) for (let n = randInt(WP.SLIDES[0], WP.SLIDES[1]); n > 0; n--) steps.push({ k: "slide" });
    steps = steps.sort(() => Math.random() - 0.5);
  }
  v.steps = [...steps, { k: "leave" }];
  guests.push(v);
  guestSay(v, `§f${pick(SAYS.come)}`);
  if (!walkToPlan(v, PLAN.gate[0], PLAN.gate[1], () => next(v))) {
    // no way in on foot: they are just there, at the gate
    const gate = cell(PLAN.gate[0], PLAN.gate[1]);
    if (!standable(dim, gate)) {
      removeGuest(v);
      return "no way in";
    }
    try {
      e.teleport(cellMid(gate));
    } catch {}
    particle(dim, "minecraft:villager_happy", cellMid(gate));
    next(v);
  }
  return v;
}
function next(v) {
  v.i++;
  v.walk = v.line = v.track = null;
  const step = v.steps[v.i];
  if (!step) return removeGuest(v);
  const go = { watch: goWatch, wheel: goWheel, splash: goSplash, slide: goSlide, leave }[step.k];
  if (!go) return next(v);
  try {
    go(v);
  } catch (err) {
    console.warn(`[ocean] waterpark guest ${step.k}: ${err}`);
    next(v);
  }
}
function goWatch(v) {
  const spots = PLAN.rim.filter(([x, z]) => standable(OW(), cell(x, z)));
  const s = pick(spots.length ? spots : PLAN.rim);
  v.state = "going";
  if (!walkToPlan(v, s[0], s[1], () => watch(v, s))) next(v);
}
function watch(v, s) {
  v.state = "watch";
  setPose(v, "look");
  try {
    guestMob(v)?.setRotation({ x: 0, y: yawOf(s[2]) });
  } catch {}
  v.until = now() + Math.round(rand(WP.WATCH[0], WP.WATCH[1]) * 20);
  v.leaps = leaps;
}
function goWheel(v) {
  v.state = "going";
  if (!walkToPlan(v, W.board[0], W.board[1], () => {
    v.state = "queue";
    v.until = now() + 60 * 20;
    setPose(v, "stand");
    try {
      guestMob(v)?.setRotation({ x: 0, y: yawOf("+z") });
    } catch {}
    queue.push(v);
  })) next(v);
}
function goSplash(v) {
  const [x0, x1, z0, z1] = PLAN.pad;
  const dim = OW();
  const free = [];
  for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) if (standable(dim, cell(x, z))) free.push([x, z]);
  if (!free.length) return next(v);
  const [x, z] = pick(free);
  v.state = "going";
  if (!walkToPlan(v, x, z, () => {
    v.state = "splash";
    setPose(v, "happy");
    guestSay(v, `§b${pick(SAYS.splash)}`);
    let secs = rand(WP.PLAY[0], WP.PLAY[1]);
    // (the Big Splash Bucket tips soon: wait for it!)
    if (mobOf("bucket") && bucket.phase === "wait" && bucket.next - now() < 20 * 20) secs = Math.max(secs, (bucket.next - now()) / 20 + WP.BUCKET_TIP + 2);
    v.until = now() + Math.round(secs * 20);
  })) next(v);
}
function goSlide(v) {
  if (!slideOk()) return next(v);
  const [fx, fz] = PLAN.ladder_foot;
  v.state = "going";
  if (!walkToPlan(v, fx, fz, () => {
    v.state = "climb";
    setPose(v, "climb");
    guestSay(v, `§f${pick(SAYS.climb)}`);
    const [tx, ty, tz] = PLAN.slide_top;
    lineTo(v, point(fx + 0.5, ty, fz + 0.5), WP.CLIMB, yawOf("-z"), () =>
      lineTo(v, point(tx + 0.5, ty, tz + 0.6), 1.0, yawOf("-z"), () => waitSlide(v))
    );
  })) next(v);
}
function waitSlide(v) {
  if (slides.size || now() - lastSlideStart < 20) {
    v.state = "wait_slide";
    v.until = now() + 10;
    return;
  }
  v.state = "slide";
  guestSlide(v, () => {
    v.slid++;
    v.state = "swim";
    setPose(v, "happy");
    guestSay(v, `§b${pick(SAYS.land)}`);
    // swim to the nearest ladder, and up it onto the edge
    const here = SLIDE[SLIDE.length - 1];
    const k = PLAN.ladders.reduce((a, b, i) => (Math.hypot(b[0] - here[0], b[1] - here[2]) < Math.hypot(PLAN.ladders[a][0] - here[0], PLAN.ladders[a][1] - here[2]) ? i : a), 0);
    const [lx, lz] = PLAN.ladders[k];
    const [ox, oz] = PLAN.pool_exits[k];
    lineTo(v, point(lx + 0.5, -0.6, lz + 0.5), WP.SWIM, planYaw(lx + 0.5 - here[0], lz + 0.5 - here[2]), () =>
      lineTo(v, point(ox + 0.5, 1, oz + 0.5), 0.8, planYaw(ox - lx, oz - lz), () => {
        setPose(v, "happy");
        v.state = "rest";
        v.until = now() + 20;
      })
    );
  });
}
function leave(v) {
  v.state = "leaving";
  if (v.paid === null) {
    const sc = score();
    const pay = payNow(sc.stars, v);
    v.paid = pay;
    v.stars = sc.stars;
    if (pay > 0) {
      addMoney(pay);
      const d = D();
      d.guests++;
      d.earned += pay;
      d.best = Math.max(d.best, pay);
      store();
      for (const p of playersNear(WP.NEAR)) actionBar(p, `§a+${pay} Sand Dollars§r from a ${v.kid ? "kid" : "guest"} at the Water Park ${starText(sc.stars)}`);
    }
    guestSay(v, `§a${pick(SAYS.bye[Math.max(1, sc.stars)])}\n${starText(sc.stars)}`);
  }
  if (!walkTo(v, v.from, () => removeGuest(v))) {
    const e = guestMob(v);
    if (e) particle(e.dimension, "minecraft:villager_happy", e.location);
    removeGuest(v);
  }
}
function removeGuest(v) {
  for (const k of Object.keys(rideGuests)) if (rideGuests[k] === v) delete rideGuests[k];
  const qi = queue.indexOf(v);
  if (qi >= 0) queue.splice(qi, 1);
  try {
    guestMob(v)?.remove();
  } catch {}
  const i = guests.indexOf(v);
  if (i >= 0) guests.splice(i, 1);
}
function talk(player, v) {
  const sc = score();
  const words = v.state === "leaving" ? pick(SAYS.bye[Math.max(1, sc.stars)]) : sc.hints[0];
  tell(player, `§b${v.kid ? "Kid" : "Guest"}§r: "I'd give it ${starText(sc.stars)}§r! ${words}"`);
}

// every tick: walking, climbing, sliding, swimming
function moveGuest(v) {
  const e = v.walk || v.line || v.track ? guestMob(v) : undefined;
  if (!e) return;
  if (v.track) {
    const T = v.track;
    T.i++;
    try {
      e.teleport(slidePoint(T.i), { rotation: { x: 0, y: yawOf("-z") } });
    } catch {}
    if (T.i === SLIDE_HIT) landSplash();
    if (T.i >= SLIDE.length - 1) {
      v.track = null;
      T.then?.();
    }
    return;
  }
  if (v.line) {
    const L = v.line;
    L.t++;
    const u = Math.min(1, L.t / L.n);
    const p = { x: L.from.x + (L.to.x - L.from.x) * u, y: L.from.y + (L.to.y - L.from.y) * u, z: L.from.z + (L.to.z - L.from.z) * u };
    try {
      e.teleport(p, { rotation: { x: 0, y: L.yaw } });
    } catch {}
    if (L.t >= L.n) {
      v.line = null;
      L.then?.();
    }
    return;
  }
  const w = v.walk;
  let left = WP.WALK / 20;
  let yaw;
  while (left > 0 && w.i < w.pts.length) {
    const t = w.pts[w.i];
    const dx = t.x - w.pos.x;
    const dz = t.z - w.pos.z;
    const d = Math.hypot(dx, dz);
    if (d > 0.001) yaw = yawTo(dx, dz);
    if (d <= left) {
      w.pos = { x: t.x, y: w.y, z: t.z };
      w.i++;
      left -= d;
    } else {
      w.pos = { x: w.pos.x + (dx / d) * left, y: w.y, z: w.pos.z + (dz / d) * left };
      left = 0;
    }
  }
  try {
    e.teleport(w.pos, yaw === undefined ? undefined : { rotation: { x: 0, y: yaw } });
  } catch {}
  if (w.i >= w.pts.length) {
    v.walk = null;
    w.then?.();
  }
}
// every second: who comes, who has had long enough
function checkGuests() {
  if (!hasPark() || D().site !== siteKey()) {
    for (const v of [...guests]) removeGuest(v);
    return;
  }
  const t = now();
  const someone = playersNear(WP.NEAR).length > 0;
  if (someone) {
    if (!wasNear) nextGuest = Math.max(nextGuest, t + WP.FIRST * 20);
    emptySince = 0;
  } else if (guests.length) {
    emptySince ||= t;
    if (t - emptySince >= WP.AWAY * 20) for (const v of [...guests]) removeGuest(v);
  }
  wasNear = someone;
  for (const v of [...guests]) {
    try {
      checkGuest(v, t, someone);
    } catch (err) {
      console.warn(`[ocean] waterpark guest: ${err}`);
      removeGuest(v);
    }
  }
  const sc = score();
  const here = guests.filter((v) => v.state !== "leaving").length;
  if (!quiet && someone && sc.stars && t >= nextGuest && here < WP.MOST[sc.stars - 1]) {
    newGuest();
    const [lo, hi] = WP.EVERY[sc.stars - 1];
    nextGuest = t + Math.round(rand(lo, hi) * 20);
  }
}
function checkGuest(v, t, someone) {
  const e = guestMob(v);
  if (!e) {
    v.lost = (v.lost ?? 0) + 1;
    if (v.lost > 20 && someone) removeGuest(v);
    return;
  }
  v.lost = 0;
  if (t - v.t0 > 10 * 60 * 20 && v.state !== "leaving") return leave(v); // (ten minutes: time to go home)
  if (v.walk || v.line || v.track) return;
  if (v.state === "watch") {
    if (leaps > (v.leaps ?? 0)) {
      v.leaps = leaps;
      setPose(v, Math.random() < 0.5 ? "point" : "happy");
      guestSay(v, `§f${pick(wpLevel("hoops") ? [...SAYS.dolphin, ...SAYS.hoop] : SAYS.dolphin)}`);
    } else if (v.pose !== "look" && Math.random() < 0.3) setPose(v, "look");
  }
  if (v.state === "splash" && Math.random() < 0.25) {
    setPose(v, v.pose === "happy" ? "look" : "happy");
    if (Math.random() < 0.3) guestSay(v, `§b${pick(SAYS.splash)}`);
  }
  if (v.state === "queue" && t >= v.until) {
    const qi = queue.indexOf(v);
    if (qi >= 0) queue.splice(qi, 1);
    return next(v);
  }
  if (v.state === "wait_slide" && t >= v.until) return waitSlide(v);
  if ((v.state === "watch" || v.state === "splash" || v.state === "rest") && t >= v.until) return next(v);
  if (v.state === "coming" || v.state === "going") return next(v); // (a walk that went nowhere)
  if (v.state === "leaving") removeGuest(v);
}
// guests nobody knows about (after a reload) are taken away; so are slide seats nobody sits on
function sweep() {
  const known = new Set(guests.map((v) => v.eid));
  const seats = new Set([...slides.values()].map((m) => m.seat?.id));
  try {
    for (const e of OW().getEntities({ type: IDS.guest })) if (!known.has(e.id)) e.remove();
    for (const e of OW().getEntities({ type: IDS.seat })) {
      if (seats.has(e.id)) continue;
      // (a slide seat left over from before a reload: whoever sits on it floats down gently)
      for (const r of ridersOf(e)) {
        e.getComponent("minecraft:rideable").ejectRider(r);
        if (r.typeId === "minecraft:player") floatDown(r);
      }
      e.remove();
    }
  } catch {}
}

// ------------------------------------------------------------------------------- the Water Park Desk
/** Buy the next level of a park upgrade with the shack's Sand Dollars. -> what to say (null = bought) */
export function buyWpUpgrade(player, key) {
  if (!hasPark()) return "Buy the Water Park at the Shack Desk first.";
  const up = WP_UP[key];
  if (!up) return "No such upgrade.";
  if (up.needs && wpLevel(up.needs) <= 0) return `§7The ${up.name} needs the ${WP_UP[up.needs].name} first.`;
  const level = wpLevel(key);
  if (level >= up.prices.length) return `§7${up.name} is already as good as it gets!`;
  const price = up.prices[level];
  if (!spend(price)) return `§cNot enough Sand Dollars.§r ${up.name} costs ${$(price)}; the shack has ${$(money())}.`;
  giveUpgrade(key, level + 1);
  const name = up.prices.length > 1 ? `${up.name} ${level + 1}` : up.name;
  if (player) {
    title(player, `§b${name}!`, "§fWater Park upgrade bought", 50);
    ding(player, "random.levelup", 1.3);
  }
  tellAll(`§b${player?.name ?? "Someone"} bought §l${name}§r§b for the Water Park!§r ${up.says[level]}`);
  return null;
}
function giveUpgrade(key, level) {
  const up = WP_UP[key];
  D().up[key] = level;
  store();
  if (up.part) buildPark([up.part]);
  else syncMobs();
}
function deskText() {
  const sc = score();
  const d = D();
  return [
    `§lGuests like it: ${starText(sc.stars)}§r  §7${STAR_WORDS[sc.stars]}§r`,
    sc.next ? `§7${sc.points} points - ${sc.next} more for the next star§r` : `§7${sc.points} points - the most stars there are!§r`,
    "",
    ...sc.lines,
    `A guest pays ${$(payNow(sc.stars))}, a bit more for every ride they have.`,
    `Guests so far: ${d.guests}, and they paid ${$(d.earned)}.`,
    "",
    "§eHow to play:§r tap the gondola at the bottom of the Ferris wheel to ride it. Jump in the lagoon and tap a dolphin to ride it - you can breathe in the lagoon. Sneak to get off.",
    "",
    "§eTo make it better:§r",
    ...sc.hints.slice(0, 3).map((h) => `- ${h}`),
  ].join("\n");
}
async function upgradesMenu(player) {
  const form = new ActionFormData().title("Water Park Upgrades").body(`The shack has ${$(money())}.`);
  for (const up of WP_UPGRADES) {
    const level = wpLevel(up.key);
    const max = level >= up.prices.length;
    const levels = up.prices.length > 1 ? ` (${level}/${up.prices.length})` : level ? " (bought)" : "";
    if (!max && up.needs && wpLevel(up.needs) <= 0) form.button(`§8${up.name}\n§8needs the ${WP_UP[up.needs].name} first`, up.icon);
    else form.button(max ? `§2${up.name}${levels}\n§8all done!` : `${up.name}${levels}\n§8${up.prices[level]} Sand Dollars`, up.icon);
  }
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const up = WP_UPGRADES[r.selection];
  if (!up) return openDesk(player);
  const level = wpLevel(up.key);
  if (level >= up.prices.length) {
    tell(player, `§7${up.name} is already as good as it gets!`);
    return upgradesMenu(player);
  }
  if (up.needs && wpLevel(up.needs) <= 0) {
    tell(player, `§7The ${up.name} needs the ${WP_UP[up.needs].name} first: buy that, then come back!`);
    return upgradesMenu(player);
  }
  const ask = new MessageFormData()
    .title(up.name)
    .body(`${up.says[level]}\n\nGuests like it: +${UP_POINTS[up.key]} points.\n\nPrice: ${$(up.prices[level])}\nThe shack has: ${$(money())}`)
    .button1("Buy it!")
    .button2("Not now");
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return upgradesMenu(player);
  const say = buyWpUpgrade(player, up.key);
  if (say) tell(player, say);
}
export async function openDesk(player) {
  if (!hasPark()) return tell(player, "§bWater Park Desk§r: buy the §lWater Park§r at the Shack Desk first.");
  const form = new ActionFormData().title("Water Park Desk").body(deskText());
  const buttons = [
    { label: "Water Park Upgrades", icon: "textures/ui/icon_book_writable", run: () => upgradesMenu(player) },
    {
      label: `${lagoonOk === false ? "§c" : ""}Mend the park§r\n§8puts back every block as it was built`,
      icon: "textures/items/iron_pickaxe",
      run: () => {
        const how = mend();
        tell(player, how === "later" ? "§bWater Park Desk§r: the builders will mend it when somebody is near." : "§bWater Park Desk§r: the builders are mending the park...");
      },
    },
  ];
  for (const b of buttons) form.button(b.label, b.icon);
  form.button("Close");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  await buttons[r.selection]?.run();
}

// ------------------------------------------------------------------------------- no boss battles at the park
// (a boss fight swims round where it is called: not in the lagoon, not under the park's deck, not close by)
export function nearPark(location, margin = WP.NO_BOSS) {
  if (!hasPark() || D().site !== siteKey()) return false;
  const q = planOf(location);
  const [x0, x1, z0, z1] = PLAN.box;
  return q.x >= x0 - margin && q.x <= x1 + 1 + margin && q.z >= z0 - margin && q.z <= z1 + 1 + margin;
}
addCallBan((location) => (nearPark(location) ? "§7Not at the Water Park - the dolphins would be scared! Go a bit further out to sea." : null));

// ------------------------------------------------------------------------------- the clocks
let active = false; // a player near enough for the rides to move
system.runInterval(() => {
  try {
    if (!hasPark() || D().site !== siteKey()) return;
    if (slides.size) stepSlides();
    for (const v of [...guests]) {
      try {
        moveGuest(v);
      } catch (err) {
        console.warn(`[ocean] waterpark guest: ${err}`);
        removeGuest(v);
      }
    }
    if (!active) return;
    stepWheel();
    stepDolphins();
    stepBucket();
    if (now() % WP.PAD_EVERY === 0) stepPad();
  } catch (e) {
    console.warn(`[ocean] waterpark: ${e}`);
  }
}, 1);
system.runInterval(() => {
  try {
    if (hasPark() && D().site === siteKey()) watchPlayers();
  } catch (e) {
    console.warn(`[ocean] waterpark: ${e}`);
  }
}, 2);
system.runInterval(() => {
  try {
    if (!hasPark()) return;
    checkBuilt();
    active = D().site === siteKey() && playersNear(WP.ACTIVE).length > 0;
    if (!active) return;
    lookAround();
    syncMobs();
    if (now() % 40 < 20) clearStrays();
  } catch (e) {
    console.warn(`[ocean] waterpark: ${e}`);
  }
}, 20);
system.runInterval(() => {
  try {
    checkGuests();
  } catch (e) {
    console.warn(`[ocean] waterpark guests: ${e}`);
  }
}, 20);
system.runInterval(() => {
  try {
    if (hasPark()) sweep();
  } catch {}
}, 100);

// ------------------------------------------------------------------------------- taps
world.beforeEvents.playerInteractWithBlock.subscribe(onTap(IDS.desk, (player) => openDesk(player)));
const tapped = new Map(); // player id -> tick
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  if (ev.target?.typeId !== IDS.guest) return;
  ev.cancel = true;
  const { player, target } = ev;
  if (now() - (tapped.get(player.id) ?? -99) < 6) return;
  tapped.set(player.id, now());
  system.run(() => {
    const v = guests.find((q) => q.eid === target.id);
    if (v && player.isValid) talk(player, v);
  });
});
world.afterEvents.dataDrivenEntityTrigger.subscribe(
  (ev) => {
    const e = ev.entity;
    if (e?.typeId !== IDS.guest) return;
    const v = guests.find((q) => q.eid === e.id);
    const player = e.dimension.getPlayers({ location: e.location, maxDistance: 8, closest: 1 })[0];
    if (!v || !player || now() - (tapped.get(player.id) ?? -99) < 6) return;
    tapped.set(player.id, now());
    system.run(() => talk(player, v));
  },
  { eventTypes: ["ocean:park_guest_tapped"] }
);

// ------------------------------------------------------------------------------- for tests and grown-ups
//   /scriptevent ocean:park guest [kid|adult]   a guest walks up now
//   /scriptevent ocean:park mend                build the park again as it was
//   /scriptevent ocean:park stars               the points and stars, and what would make it better
addCommand("park", (player, words) => {
  const say = (text) => (player ? tell(player, `§bWater Park§r: ${text}`) : console.warn(`[ocean] waterpark: ${text}`));
  if (!hasPark()) return say("buy the Water Park at the Shack Desk first.");
  if (words[0] === "guest") {
    const v = newGuest(words[1]);
    return say(typeof v === "string" ? `no guest: ${v}` : `a ${v.kid ? "kid" : "grown-up"} is on the way.`);
  }
  if (words[0] === "mend") return say(`${mend()}`);
  const sc = score();
  say(`${starText(sc.stars)} (${sc.points} points). ${sc.hints[0]}`);
});

const planR = (e) => {
  try {
    const q = planOf(e.location);
    return [r2(q.x), r2(q.y), r2(q.z)];
  } catch {
    return null;
  }
};
function where() {
  const out = {};
  for (const [tag, e] of Object.entries(mobs)) if (valid(e)) out[tag] = planR(e);
  return out;
}
addDebug("park", () => {
  const d = D();
  const counts = {};
  for (const type of [...TYPES, IDS.seat, IDS.guest]) {
    try {
      counts[type] = OW().getEntities({ type }).length;
    } catch {}
  }
  return {
    has: hasPark(),
    up: d.up,
    site: d.site,
    built: d.site === siteKey(),
    pending: d.pending,
    active,
    lagoonOk,
    score: score(),
    wheel: { angle: r2(wheel.angle ?? d.angle ?? 0), omega: r2(wheel.omega), bottom: wheel.angle === null ? null : bottomGondola(), riders: Object.keys(rideGuests), queue: queue.map((v) => v.no) },
    sprays,
    leaps,
    jets,
    strays,
    bucket: { ...bucket },
    slides: slides.size,
    slideLog,
    counts,
    mobStats,
    guests: guests.map((v) => ({ no: v.no, kid: v.kid, state: v.state, step: v.steps[v.i]?.k, steps: v.steps.map((s) => s.k), wheel: v.wheel, slid: v.slid, paid: v.paid, at: planR(guestMob(v) ?? { location: { x: 0, y: 0, z: 0 } }) })),
    totals: { guests: d.guests, earned: d.earned, rides: d.rides, slides: d.slides },
    riders: Object.fromEntries(Object.entries(mobs).filter(([, e]) => ridersOf(e).length).map(([tag, e]) => [tag, ridersOf(e).map((r) => {
      try {
        return `${r.typeId}:${r.name ?? r.nameTag ?? "?"}:${r.isValid}`;
      } catch {
        return "?";
      }
    })])),
    buildLog,
  };
});
addDebugCommand("park", (player, words) => {
  const [what, a, b] = words;
  if (what === "set") {
    if (a in WP) WP[a] = Number(b);
    return reply(WP);
  }
  if (!shackSite()) return reply(null);
  if (what === "where") return reply(where());
  if (what === "quiet") {
    quiet = a !== "0";
    if (quiet) for (const v of [...guests]) removeGuest(v);
    return reply(quiet);
  }
  if (what === "buy") return reply(buyWpUpgrade(player, a) ?? "bought");
  if (what === "give") {
    giveUpgrade(a, Number(b ?? 1));
    return reply(D().up);
  }
  if (what === "build") return reply(buildPark());
  if (what === "mend") return reply(mend());
  if (what === "sync") {
    syncMobs();
    return reply(where());
  }
  if (what === "guest") {
    const v = newGuest(a, words.slice(2));
    return reply(typeof v === "string" ? v : { no: v.no, steps: v.steps.map((s) => s.k) });
  }
  if (what === "ride" && player) {
    // ride gondola (the one at the bottom) | dolphin [n]
    const e = a === "dolphin" ? mobOf(`dolphin:${Number(b ?? 0)}`) : mobOf(`gondola:${bottomGondola()}`);
    let ok = false;
    try {
      ok = !!e && e.getComponent("minecraft:rideable").addRider(player);
    } catch {}
    return reply({ ok, tag: e?.getDynamicProperty(TAG) ?? null });
  }
  if (what === "off" && player) {
    const on = riding(player);
    try {
      on?.getComponent("minecraft:rideable").ejectRider(player);
    } catch {}
    return reply(!!on);
  }
  if (what === "slide" && player) return reply(playerSlide(player));
  if (what === "tip") {
    bucket.next = now() + WP.BUCKET_WARN * 20;
    bucket.phase = "wait";
    return reply(bucket);
  }
  if (what === "point") {
    // the world place of a plan place (for tests): point x y z
    return reply(point(Number(a), Number(b), Number(words[3])));
  }
  if (what === "clear") {
    for (const v of [...guests]) removeGuest(v);
    removeAllMobs();
    return reply(true);
  }
  if (what === "forget") {
    for (const v of [...guests]) removeGuest(v);
    removeAllMobs();
    saved = { up: {}, site: null, pending: null, angle: 0, guests: 0, earned: 0, best: 0, rides: 0, slides: 0 };
    wheel.angle = 0;
    wheel.omega = 0;
    store();
    return reply(true);
  }
  reply(`no park command "${what}"`);
});
