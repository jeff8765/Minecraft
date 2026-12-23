// Kids' rides at the Aquarium. The young designer asked: "is there any way to make the slide more smooth as well as
// adding more rides for kids?"
//
//   Smooth Slide       (free, every aquarium) the kids' corner slide: two yellow lanes. Walk onto the top, or tap the
//                      slide: you sit down and glide down a smooth curve (slow start, faster, a soft stop on the mat).
//   Jelly Trampoline   (Play Floor) stand on the pink pad and you bounce: BOING. Hold sneak to stop.
//   Rocking Whales     (Play Floor) tap a whale to sit on it; it rocks to and fro while you ride.
//   Seahorse Carousel  (Play Floor) tap a seahorse to ride; round and round they go, bobbing, to a music box tune.
//   Giant Slide        (Play Floor) through the door in the Play Floor's sea-side wall: a rainbow slide all along the
//                      outside of the aquarium, round a U-turn and down to a deck by the water; a back door leads in.
//
// Riding a slide: you sit on an invisible seat (ocean:ride_seat) that the script moves along the slide every tick,
// along a path worked out beforehand (rides_gen.py, TRACKS: one place per tick). Sneak to get off at any time; a seat
// nobody sits on goes away. Kid visitors are moved along the same path without a seat.
// The carousel's seahorses and the whales are mobs moved by the script (each carries "carousel:<n>" or "whale:<n>" in
// the dynamic property ocean:ride): every second the script makes them match what was bought (none twice, none extra).
//
// Bought once each at the Aquarium Desk (Rides), with the shack's Sand Dollars; the Play Floor rides need the Play Floor.
// Saved: ocean:rides {bought: {key: 1}, slide: version built, rides, kids}.
// Numbers and words: tools/ocean/rides_gen.py (-> rides_table.js). Where things are: tools/ocean/rides_plan.py.
import { world, system, BlockTypes } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { RIDES, NEEDS, R, MUSIC, SOUNDS, SAYS, HINTS, SPOTS, PIECES, TRACKS, IDS, KID_UP, SEAHORSES } from "./rides_table.js";
import { POSES, PLAN } from "./aquarium_table.js";
import { hasAquarium, hasFloor, slideWorks, addAquariumButton, addLike, addVisitorPlan, addVisitorStep } from "./aquarium.js";
import { visitorWalk, visitorLine, visitorPose, visitorSay, visitorNext, visitorMob } from "./aquarium.js";
import { openDoorFor } from "./workers.js";
import { spend, money, addMoney, $ } from "./state.js";
import { shackSite, worldDir, buildParts, onShackBuilt, addPartsWanted } from "./shack.js";
import { OW, tell, tellAll, actionBar, title, ding, pick, randInt, blockAt, load, save, turn } from "./util.js";
import { showForm } from "./ui.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";

const KEY = "ocean:rides"; // saved
const TAG = "ocean:ride"; // on a ride mob: "carousel:<n>" / "whale:<n>"; on a seat: "seat"
const KID = "ocean:ridekid"; // on a test kid (debug only)
const SLIDE_VERSION = 1; // the smooth slide built in this world (old worlds get it once)
const RIDE = Object.fromEntries(RIDES.map((r) => [r.key, r]));
const YAW = { south: 0, west: 90, north: 180, east: -90 };
const now = () => system.currentTick;

let saved;
const D = () => {
  if (!saved) {
    saved = { bought: {}, slide: 0, rides: 0, kids: 0, ...load(KEY, {}) };
    saved.bought ??= {};
  }
  return saved;
};
const store = () => save(KEY, D());

const setProp = (e, name, value) => {
  try {
    e?.setProperty(name, value);
  } catch {}
};
const r2 = (v) => Math.round(v * 100) / 100;
const r3 = (v) => Math.round(v * 1000) / 1000;
const valid = (e) => {
  try {
    return !!e?.isValid;
  } catch {
    return false;
  }
};

// ------------------------------------------------------------------------------- where things are
/** A place in the plan given with fractions (the square (x, z) runs from x to x + 1) -> the same place in the world. */
function point(lx, ly, lz) {
  const site = shackSite();
  const [dx, dz] = turn(lx - 0.5, lz - 0.5, site.facing);
  return { x: site.x + 0.5 + dx, y: site.y + ly, z: site.z + 0.5 + dz };
}
/** A place in the world -> the same place in the plan (fractions). */
function toPlan(pos) {
  const site = shackSite();
  const [x, z] = turn(pos.x - site.x - 0.5, pos.z - site.z - 0.5, (4 - site.facing) & 3);
  return { x: x + 0.5, y: pos.y - site.y, z: z + 0.5 };
}
/** The block of a square of the plan (x, z) at height y. */
const cellAt = (x, y, z) => point(x + 0.5, y, z + 0.5);
const blockOf = (x, y, z) => blockAt(OW(), floorV(cellAt(x, y, z)));
const floorV = (p) => ({ x: Math.floor(p.x), y: Math.floor(p.y), z: Math.floor(p.z) });
const yawTo = (dx, dz) => (Math.atan2(-dx, dz) * 180) / Math.PI;
/** The yaw of a way in the plan (dx, dz). */
const planYaw = (dx, dz) => {
  const [wx, wz] = turn(dx, dz, shackSite().facing);
  return yawTo(wx, wz);
};
const standAt = (sq) => point(sq.x + 0.5, sq.floor === "ground" ? 1 : 7, sq.z + 0.5);
const playersNear = (centre, r) =>
  world.getAllPlayers().filter((p) => p.dimension.id === "minecraft:overworld" && (p.location.x - centre.x) ** 2 + (p.location.z - centre.z) ** 2 <= r * r);
const mid = () => point(-15.5, 1, 18.5);

// ------------------------------------------------------------------------------- which rides there are
const hasFloor2 = () => hasFloor("floor2");
const bought = (key) => (key === "slide" ? hasAquarium() : hasAquarium() && !!D().bought[key] && (RIDE[key].floor !== "floor2" || hasFloor2()));
const works = {}; // ride key -> are all its blocks there? (from the last look; undefined: not looked yet / not loaded)
/** Does this ride work (bought, and nothing of it broken)? */
export const rideWorks = (key) => bought(key) && works[key] !== false;
export const ridesBought = () => RIDES.filter((r) => bought(r.key)).map((r) => r.key);
/** What a kid who had a go on this ride pays on top. */
export const kidTip = (key) => RIDE[key]?.tip ?? 0;
/** Where the rides are (plan): {slide: {...}, giant: {...}, ...} - see rides_plan.py SPOTS. */
export const rideSpots = () => SPOTS;

/** The blocks each ride needs: [[x, y, z, block id]] */
const NEED = {
  slide: PIECES.little.map(([x, y, z, n]) => [x, y, z, `ocean:${n}`]),
  giant: PIECES.giant.map(([x, y, z, n]) => [x, y, z, `ocean:${n}`]),
  trampoline: [],
  carousel: [],
  whale: [],
};
{
  const [x0, x1, z0, z1] = SPOTS.trampoline.box;
  for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) NEED.trampoline.push([x, 7, z, IDS.pad]);
  const [px, pz] = SPOTS.carousel.pole;
  for (let y = 7; y <= 10; y++) NEED.carousel.push([px, y, pz, IDS.pole]);
}
/** Look at the rides' blocks (when they are loaded). */
function lookAtRides() {
  if (!hasAquarium()) return;
  for (const r of RIDES) {
    if (!bought(r.key)) continue;
    let ok = true;
    for (const [x, y, z, id] of NEED[r.key]) {
      const b = blockOf(x, y, z);
      if (!b) {
        ok = undefined;
        break;
      }
      if (b.typeId !== id) ok = false;
    }
    // the smooth slide also needs what the aquarium needs for its slide: the tower, room on top, the ladder
    if (ok && r.key === "slide") {
      const S = PLAN.slide;
      const b = (q) => blockOf(q[0], q[1], q[2]);
      for (const q of [...S.solid, ...S.room, ...S.ladder]) if (!b(q)) ok = undefined;
      if (ok) {
        if (S.solid.some((q) => b(q).isAir || b(q).isLiquid)) ok = false;
        if (S.room.some((q) => !b(q).isAir)) ok = false;
        if (S.ladder.some((q) => !(b(q).isAir || b(q).typeId === "minecraft:ladder"))) ok = false;
      }
    }
    if (ok !== undefined) works[r.key] = ok;
  }
}

/** How much the rides add to how much visitors like the aquarium: {points, lines, hints}. */
export function ridesScore() {
  const out = { points: 0, lines: [], hints: [] };
  if (!hasAquarium()) return out;
  const on = [];
  for (const r of RIDES) {
    if (r.key === "slide") continue;
    if (rideWorks(r.key)) {
      out.points += r.points;
      on.push(`${r.name} +${r.points}`);
    } else if (bought(r.key)) out.hints.push(HINTS.broken.split("{name}").join(r.name));
    else if (r.floor !== "floor2" || hasFloor2()) out.hints.push(HINTS.buy.split("{name}").join(r.name));
  }
  if (on.length) out.lines.push(`Rides: ${on.join(", ")}`);
  return out;
}

// ------------------------------------------------------------------------------- building the rides
const SLIDE_LANES = SPOTS.slide.lanes.map((z) => `little:${Math.floor(z)}`);
/** The parts the rides need (built again whenever the aquarium or its floors are built or mended). */
const myParts = () => (hasAquarium() ? RIDES.filter((r) => bought(r.key)).map((r) => r.part) : []);
addPartsWanted(myParts);

let rebuildAt = 0;
function rebuildSoon(ticks = 10) {
  rebuildAt = rebuildAt ? Math.min(rebuildAt, now() + ticks) : now() + ticks;
}
function rebuildNow() {
  const parts = myParts();
  if (!parts.length) return true;
  return buildParts(parts, () => {
    D().slide = SLIDE_VERSION;
    store();
    lookAtRides();
    syncRideMobs();
  });
}
// After something else of the aquarium is built (the aquarium mended, a floor bought), its blocks may cover the
// rides': build them again on top. (Builds made only of the rides' own parts are left alone - no going round and round.)
onShackBuilt((names) => {
  if (names.every((n) => n.startsWith("ride_"))) return;
  const mine = myParts();
  if (!mine.length) return;
  let last = -1;
  names.forEach((n, i) => {
    if (!n.startsWith("ride_")) last = i;
  });
  if (mine.every((p) => names.indexOf(p) > last)) return; // (the rides were built last already)
  rebuildSoon();
});

/** Buy a ride with the shack's Sand Dollars. -> what to say (null = bought) */
export function buyRide(player, key) {
  if (!hasAquarium()) return "Buy the Aquarium at the Shack Desk first.";
  const r = RIDE[key];
  if (!r || r.key === "slide") return "No such ride.";
  if (D().bought[key]) return `§7You already have the ${r.name}!`;
  if (r.floor === "floor2" && !hasFloor2()) return `§cThe ${r.name} ${SAYS.need_floor}`;
  if (!spend(r.price)) return `§cNot enough Sand Dollars.§r The ${r.name} costs ${$(r.price)}; the shack has ${$(money())}.`;
  D().bought[key] = 1;
  store();
  buildParts([r.part], () => {
    lookAtRides();
    syncRideMobs();
  });
  if (player) {
    title(player, `§d${r.name}!`, "§fA new ride for the Aquarium", 50);
    ding(player, "random.levelup", 1.2);
  }
  tellAll(`§d${player?.name ?? "Someone"} bought the §l${r.name}§r§d for the Aquarium!§r ${r.says}`);
  return null;
}

export async function openRidesMenu(player) {
  if (!hasAquarium()) return tell(player, "§dRides§r: buy the §lAquarium§r at the Shack Desk first.");
  lookAtRides();
  const sc = ridesScore();
  const body = [`The shack has ${$(money())}.`, "", ...sc.lines, ...(sc.lines.length ? [""] : []), "§7Kids who have a go on a ride pay a little more. Every ride you can buy makes visitors like the aquarium more.§r"];
  const form = new ActionFormData().title("Rides").body(body.join("\n"));
  const buttons = [];
  for (const r of RIDES) {
    let label;
    if (r.key === "slide") label = `${r.name}\n§8free - in the kids' corner`;
    else if (D().bought[r.key]) label = rideWorks(r.key) ? `§2${r.name}\n§8bought - have a go!` : `§c${r.name}\n§8broken - mend it below`;
    else if (r.floor === "floor2" && !hasFloor2()) label = `§8${r.name}\nneeds the Play Floor`;
    else label = `${r.name}\n§8${r.price} Sand Dollars`;
    form.button(label, r.icon);
    buttons.push(() => rideInfo(player, r));
  }
  if (RIDES.some((r) => bought(r.key) && works[r.key] === false)) {
    form.button("§cMend the rides§r\n§8puts every ride back as it was built", "textures/items/iron_pickaxe");
    buttons.push(() => {
      rebuildNow();
      tell(player, "§dRides§r: the builders are mending the rides...");
    });
  }
  form.button("Close");
  const res = await showForm(player, form);
  if (!res || res.canceled || res.selection === undefined) return;
  await buttons[res.selection]?.();
}

async function rideInfo(player, r) {
  const have = r.key === "slide" || D().bought[r.key];
  const ask = new MessageFormData().title(r.name);
  if (have) {
    ask.body(`${r.says}\n\n§2You have this ride.§r`).button1("Back").button2("Close");
    const a = await showForm(player, ask);
    if (a && !a.canceled && a.selection === 0) return openRidesMenu(player);
    return;
  }
  if (r.floor === "floor2" && !hasFloor2()) {
    ask.body(`${r.says}\n\n§cIt ${SAYS.need_floor}§r`).button1("Back").button2("Close");
    const a = await showForm(player, ask);
    if (a && !a.canceled && a.selection === 0) return openRidesMenu(player);
    return;
  }
  ask.body(`${r.says}\n\nVisitors like it: +${r.points} points. Kids who ride pay ${r.tip} more.\n\nPrice: ${$(r.price)}\nThe shack has: ${$(money())}`)
    .button1("Buy it!")
    .button2("Not now");
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return openRidesMenu(player);
  const say = buyRide(player, r.key);
  if (say) tell(player, say);
}

// ------------------------------------------------------------------------------- going down a slide
const motions = new Map(); // number -> a ride down a slide in progress
let motionNo = 0;
const lastStart = {}; // track key -> tick someone last started down it
const again = new Map(); // player id -> tick before which stepping onto a slide does not sit them down
let lastRide = null; // (for tests) the last ride down a slide: {who, key, samples: [[tick, x, y, z, surface y]], ok}
const rideLogs = {}; // (for tests) the last ride of each kind: "player:little", "kid:giant"...

/** The world places of a slide's path (one per tick), with the way they face. */
function trackPoints(key) {
  const t = TRACKS[key];
  if (!t) return null;
  const pts = t.map(([x, y, z]) => point(x, y, z));
  return pts.map((p, i) => {
    const a = pts[Math.max(0, i - 1)],
      b = pts[Math.min(pts.length - 1, i + 1)];
    return { ...p, yaw: yawTo(b.x - a.x, b.z - a.z) };
  });
}

/** THE slide motion: move `entity` down a slide's path, one place every tick, starting now.
 *  key: "little:21" / "little:22" (the smooth slide's two lanes) or "giant".
 *  opts: up (blocks above the chute's surface), rider (the player sitting on `entity`: the ride stops if they get
 *  off), then(ok) (called once at the end: ok = true at the bottom, false if it stopped early).
 *  -> the motion (null if it could not start). */
export function slideAlong(entity, key, opts = {}) {
  if (!valid(entity) || !shackSite()) return null;
  const pts = trackPoints(key);
  if (!pts) return null;
  const m = { no: ++motionNo, ent: entity, key, pts, i: 0, up: opts.up ?? 0, rider: opts.rider, then: opts.then, start: now() };
  m.log = { who: opts.rider ? "player" : entity.typeId, key, samples: [], ok: null };
  lastRide = m.log;
  rideLogs[`${opts.rider ? "player" : "kid"}:${key.split(":")[0]}`] = m.log;
  lastStart[key] = now();
  moveAlong(m);
  motions.set(m.no, m);
  return m;
}
function moveAlong(m) {
  const p = m.pts[m.i];
  try {
    m.ent.teleport({ x: p.x, y: p.y + m.up, z: p.z }, { rotation: { x: 0, y: p.yaw } });
  } catch {}
  const who = m.rider ?? m.ent;
  try {
    const l = who.location;
    m.log.samples.push([now() - m.start, r3(l.x), r3(l.y), r3(l.z), r3(p.y + m.up)]);
  } catch {}
}
function endMotion(m, ok) {
  motions.delete(m.no);
  m.log.ok = ok;
  m.log.ticks = now() - m.start;
  try {
    m.then?.(ok);
  } catch (e) {
    console.warn(`[ocean] rides: after a slide: ${e}`);
  }
}
const riderOf = (e) => {
  try {
    return e.getComponent("minecraft:rideable")?.getRiders() ?? [];
  } catch {
    return [];
  }
};
const isRiding = (p) => {
  try {
    return !!p.getComponent("minecraft:riding")?.entityRidingOn;
  } catch {
    return false;
  }
};
function stepMotions() {
  for (const m of [...motions.values()]) {
    if (!valid(m.ent)) {
      endMotion(m, false);
      continue;
    }
    // a player who got off (sneaked) - the ride stops; (the first ticks: getting on may take a moment)
    if (m.rider && now() - m.start > 3 && (!valid(m.rider) || !riderOf(m.ent).some((r) => r.id === m.rider.id))) {
      endMotion(m, false);
      continue;
    }
    if (m.i >= m.pts.length - 1) {
      endMotion(m, true);
      continue;
    }
    m.i++;
    moveAlong(m);
  }
}

const laneFree = (key) => now() - (lastStart[key] ?? -999) >= 16;
const slideOk = (key) => (key === "giant" ? rideWorks("giant") : rideWorks("slide"));
const offPlace = (key) => {
  const pts = trackPoints(key);
  if (key === "giant") {
    const [x, y, z] = SPOTS.giant.off;
    return point(x, y, z);
  }
  const e = pts[pts.length - 1];
  return { x: e.x, y: e.y + 0.01, z: e.z };
};
const removeSeat = (seat) => {
  try {
    if (valid(seat)) seat.remove();
  } catch {}
};

/** Sit a player down at the top of a slide and send them down it. -> started? */
export function playerSlide(player, key) {
  if (!valid(player) || !TRACKS[key] || !slideOk(key) || isRiding(player)) return false;
  if (!laneFree(key)) return false;
  const pts = trackPoints(key);
  const giant = key === "giant";
  let seat;
  try {
    const p = pts[0];
    seat = OW().spawnEntity(IDS.seat, { x: p.x, y: p.y + R.SEAT_UP, z: p.z });
    seat.setDynamicProperty(TAG, "seat");
    seat.setRotation({ x: 0, y: p.yaw });
  } catch (e) {
    console.warn(`[ocean] rides: no seat: ${e}`);
    return false;
  }
  let sat = false;
  try {
    sat = seat.getComponent("minecraft:rideable").addRider(player);
  } catch {}
  if (!sat) {
    removeSeat(seat);
    return false;
  }
  D().rides++;
  ding(player, SOUNDS.wheee[0], SOUNDS.wheee[1], SOUNDS.wheee[2]);
  actionBar(player, giant ? SAYS.on_giant : SAYS.on_slide);
  slideAlong(seat, key, {
    up: R.SEAT_UP,
    rider: player,
    then: (ok) => {
      // (get off first; the move to where you get up comes a tick later - one in the same tick does not stick)
      try {
        if (valid(seat) && valid(player)) seat.getComponent("minecraft:rideable").ejectRider(player);
      } catch {}
      removeSeat(seat);
      again.set(player.id, now() + R.AGAIN);
      if (!valid(player)) return;
      if (ok) {
        const off = offPlace(key);
        system.run(() => {
          try {
            if (valid(player) && !isRiding(player)) player.teleport(off);
          } catch {}
        });
        ding(player, SOUNDS.land[0], SOUNDS.land[1], SOUNDS.land[2]);
        actionBar(player, pick(SAYS.landed));
      } else {
        // got off on the way down: float down gently from up high
        try {
          const q = toPlan(player.location);
          if (q.y - 1 > R.SAFE_FALL) player.addEffect("slow_falling", 80, { amplifier: 0, showParticles: false });
        } catch {}
      }
    },
  });
  return true;
}

// a seat nobody sits on and no ride moves goes away (after a reload, a crash...)
function sweepSeats() {
  let n = 0;
  const busy = new Set([...motions.values()].map((m) => m.ent.id));
  try {
    for (const e of OW().getEntities({ type: IDS.seat })) {
      if (busy.has(e.id)) continue;
      try {
        e.remove();
        n++;
      } catch {}
    }
  } catch {}
  return n;
}

// ---- kids: the same path, no seat
const kidPose = (mob, pose) => setProp(mob, "ocean:pose", POSES[pose]);
const kidSay = (mob, text) => {
  try {
    mob.nameTag = text;
  } catch {}
};
function kidSlide(mob, key, then) {
  if (!valid(mob) || !shackSite() || !slideOk(key) || !laneFree(key)) return false;
  kidPose(mob, "slide");
  kidSay(mob, pick(key === "giant" ? SAYS.kid_giant : SAYS.kid_slide));
  try {
    mob.dimension.playSound(SOUNDS.wheee[0], mob.location, { pitch: SOUNDS.wheee[1] + 0.2, volume: SOUNDS.wheee[2] * 0.7 });
  } catch {}
  const m = slideAlong(mob, key, {
    up: 0,
    then: (ok) => {
      if (valid(mob)) {
        try {
          if (ok) mob.teleport(offPlace(key));
        } catch {}
        kidPose(mob, ok ? "happy" : "stand");
      }
      if (ok) D().kids++;
      then?.(ok);
    },
  });
  return !!m;
}
/** A kid's go on the smooth slide: from the top of the tower down to the mat (lane 21 or 22, or whichever is free).
 *  -> started? then(ok) is called once at the end (the kid stands on the mat). */
export function kidOnSlide(mob, then, lane) {
  const key = lane ? `little:${lane}` : SLIDE_LANES.find(laneFree) ?? SLIDE_LANES[0];
  return kidSlide(mob, key, then);
}
/** A kid's go on the Giant Slide: from the platform outside the Play Floor's door to the deck by the water
 *  (they stand at SPOTS.giant.off; the way back in is the back door). */
export const kidOnGiantSlide = (mob, then) => kidSlide(mob, "giant", then);

// ------------------------------------------------------------------------------- stepping onto a slide, bouncing
const inBox = (q, [x0, x1, z0, z1, y0, y1]) => q.x >= x0 && q.x <= x1 && q.z >= z0 && q.z <= z1 && q.y >= y0 && q.y <= y1;
const bounced = new Map(); // player id -> tick of their last bounce
function watchPlayers() {
  if (!hasAquarium()) return;
  const m = mid();
  for (const p of playersNear(m, 24)) {
    if (isRiding(p) || p.isSneaking) continue;
    const q = toPlan(p.location);
    if (now() >= (again.get(p.id) ?? 0)) {
      if (inBox(q, SPOTS.slide.start)) {
        const key = q.z < 22 ? SLIDE_LANES[0] : SLIDE_LANES[1];
        if (playerSlide(p, key)) continue;
      }
      if (inBox(q, SPOTS.giant.start) && rideWorks("giant") && playerSlide(p, "giant")) continue;
    }
    // the Jelly Trampoline: feet on a pad, standing - up you go
    const [x0, x1, z0, z1] = SPOTS.trampoline.box;
    const top = SPOTS.trampoline.top;
    if (q.x >= x0 && q.x <= x1 + 1 && q.z >= z0 && q.z <= z1 + 1 && q.y >= top - 0.05 && q.y <= top + 0.12 && rideWorks("trampoline")) {
      if (now() - (bounced.get(p.id) ?? -99) < R.BOUNCE_EVERY) continue;
      let vy = 0;
      try {
        vy = p.getVelocity().y;
      } catch {}
      if (vy > 0.05) continue;
      bounced.set(p.id, now());
      try {
        p.applyKnockback({ x: 0, z: 0 }, R.BOUNCE);
      } catch (e) {
        console.warn(`[ocean] rides: bounce: ${e}`);
      }
      ding(p, SOUNDS.boing[0], SOUNDS.boing[1] + Math.random() * 0.3, SOUNDS.boing[2]);
      if (Math.random() < 0.3) actionBar(p, pick(SAYS.boing));
    }
  }
}

// a tap on a slide: sit down at its top (holding a block, you can still build against it)
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const id = ev.block.typeId;
  if (!id.startsWith(IDS.piece)) return;
  const held = ev.itemStack?.typeId;
  if (held && BlockTypes.get(held)) return;
  ev.cancel = true;
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  const loc = { ...block.location };
  system.run(() => {
    try {
      if (!valid(player) || !shackSite()) return;
      if (id.startsWith(IDS.piece + "g")) return playerSlide(player, "giant") || actionBar(player, "§7Someone is on the slide - wait a moment!");
      const q = toPlan({ x: loc.x + 0.5, y: loc.y, z: loc.z + 0.5 });
      const key = `little:${Math.floor(q.z)}`;
      if (!TRACKS[key]) return;
      if (!playerSlide(player, key)) actionBar(player, "§7Someone is on the slide - wait a moment!");
    } catch (e) {
      console.warn(`[ocean] rides: slide tap: ${e}`);
    }
  });
});

// ------------------------------------------------------------------------------- the ride mobs (seahorses, whales)
const mobs = {}; // tag -> entity
const mobOf = (tag) => (valid(mobs[tag]) ? mobs[tag] : undefined);
const C = SPOTS.carousel;
const carousel = { angle: null, omega: 0, note: 0, kids: {} }; // kids: seahorse number -> {mob, then, until}
const whales = SPOTS.whale.whales.map(() => ({ t: 0, pitch: 0, kid: null }));

function wantedMobs() {
  const out = new Map();
  if (bought("carousel")) for (let i = 0; i < SEAHORSES; i++) out.set(`carousel:${i}`, IDS.seahorse);
  if (bought("whale")) SPOTS.whale.whales.forEach((_, i) => out.set(`whale:${i}`, IDS.whale));
  return out;
}
function seahorsePlace(i) {
  carousel.angle ??= D().angle ?? 0;
  const a = ((carousel.angle + (i * 360) / SEAHORSES) * Math.PI) / 180;
  const bob = Math.sin(((carousel.angle * 3 + i * 90) * Math.PI) / 180) * C.bob;
  const x = C.centre[0] + C.radius * Math.cos(a),
    z = C.centre[1] + C.radius * Math.sin(a);
  return { ...point(x, C.base + bob, z), yaw: planYaw(-Math.sin(a), Math.cos(a)) };
}
C.bob = R.BOB;
function whalePlace(i) {
  const [x, z, look] = SPOTS.whale.whales[i];
  return { ...point(x, SPOTS.whale.y, z), yaw: YAW[worldDir(shackSite(), look)] };
}
function spawnRideMob(tag, type) {
  const [kind, n] = tag.split(":");
  const i = Number(n);
  const p = kind === "carousel" ? seahorsePlace(i) : whalePlace(i);
  try {
    const e = OW().spawnEntity(type, { x: p.x, y: p.y, z: p.z });
    e.setRotation({ x: 0, y: p.yaw });
    e.setDynamicProperty(TAG, tag);
    if (kind === "carousel") setProp(e, "ocean:colour", i % SEAHORSES);
    return e;
  } catch (err) {
    console.warn(`[ocean] rides: ${tag}: ${err}`);
    return undefined;
  }
}
let mobStats = { spawned: 0, removed: 0 };
/** Make the seahorses and whales match the rides bought: none twice, none extra, missing ones made. */
function syncRideMobs() {
  if (!shackSite()?.built) return;
  if (!blockOf(C.pole[0], 6, C.pole[1]) || !blockOf(-15, 6, 22)) return; // (not loaded)
  const dim = OW();
  const want = wantedMobs();
  const have = new Map();
  for (const type of [IDS.seahorse, IDS.whale]) {
    let all = [];
    try {
      all = dim.getEntities({ type });
    } catch {}
    for (const e of all) {
      const tag = e.getDynamicProperty(TAG);
      if (want.get(tag) !== type || have.has(tag)) {
        try {
          for (const r of riderOf(e)) e.getComponent("minecraft:rideable").ejectRider(r);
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
    const e = have.get(tag) ?? spawnRideMob(tag, type);
    if (e && !have.has(tag)) mobStats.spawned++;
    if (e) mobs[tag] = e;
  }
}

const freeSeahorse = () => {
  for (let i = 0; i < SEAHORSES; i++) {
    const e = mobOf(`carousel:${i}`);
    if (e && !carousel.kids[i] && !riderOf(e).length) return i;
  }
  return -1;
};
function stepCarousel() {
  if (!bought("carousel")) return;
  const horses = [...Array(SEAHORSES).keys()].map((i) => mobOf(`carousel:${i}`));
  if (horses.some((e) => !e)) return;
  const riders = horses.some((e, i) => carousel.kids[i] || riderOf(e).length);
  const want = riders ? R.SPIN : 0;
  const step = R.SPIN_UP / 20;
  carousel.omega = carousel.omega < want ? Math.min(want, carousel.omega + step) : Math.max(want, carousel.omega - step);
  if (carousel.omega <= 0 && !riders) {
    if (carousel.moved) {
      // (stopped: remember where, so that after a reload they go on from there)
      carousel.moved = false;
      D().angle = Math.round(carousel.angle);
      store();
    }
    return;
  }
  carousel.moved = true;
  carousel.angle = (carousel.angle + carousel.omega / 20) % 36000;
  horses.forEach((e, i) => {
    const p = seahorsePlace(i);
    try {
      e.teleport({ x: p.x, y: p.y, z: p.z }, { rotation: { x: 0, y: p.yaw } });
    } catch {}
    const k = carousel.kids[i];
    if (!k) return;
    if (!valid(k.mob)) {
      delete carousel.kids[i];
      return k.then?.(false);
    }
    k.turned += carousel.omega / 20;
    try {
      k.mob.teleport({ x: p.x, y: p.y + KID_UP.seahorse, z: p.z }, { rotation: { x: 0, y: p.yaw } });
    } catch {}
    if (k.turned >= R.ROUNDS * 360) {
      delete carousel.kids[i];
      try {
        k.mob.teleport(standAt(SPOTS.carousel.after));
      } catch {}
      kidPose(k.mob, "happy");
      D().kids++;
      k.then?.(true);
    }
  });
  // the music box
  if (carousel.omega > R.SPIN * 0.3 && now() % R.NOTE_EVERY === 0) {
    const n = MUSIC[carousel.note++ % MUSIC.length];
    if (n !== null && n !== undefined) {
      try {
        OW().playSound(SOUNDS.music[0], point(C.centre[0], C.base + 2, C.centre[1]), { pitch: 2 ** ((n - 12) / 12), volume: SOUNDS.music[2] });
      } catch {}
    }
  }
}
/** A kid's go on the Seahorse Carousel: they sit on a free seahorse for R.ROUNDS times round, then stand at
 *  SPOTS.carousel.after. -> started? (false: no free seahorse) */
export function kidOnCarousel(mob, then) {
  if (!valid(mob) || !rideWorks("carousel")) return false;
  const i = freeSeahorse();
  if (i < 0) return false;
  carousel.kids[i] = { mob, then, turned: 0 };
  kidPose(mob, "slide");
  kidSay(mob, pick(SAYS.kid_carousel));
  return true;
}

function stepWhales() {
  if (!bought("whale")) return;
  whales.forEach((w, i) => {
    const e = mobOf(`whale:${i}`);
    if (!e) return;
    const ridden = !!w.kid || riderOf(e).length > 0;
    if (ridden) {
      w.t += 1 / 20;
      w.pitch = R.ROCK * Math.sin((2 * Math.PI * w.t) / R.ROCK_TIME);
    } else if (w.pitch !== 0) {
      w.pitch *= 0.85;
      if (Math.abs(w.pitch) < 0.3) {
        w.pitch = 0;
        w.t = 0;
      }
    } else return;
    const p = whalePlace(i);
    const bob = Math.abs(Math.sin((w.pitch * Math.PI) / 180)) * 0.12;
    try {
      e.teleport({ x: p.x, y: p.y + bob, z: p.z }, { rotation: { x: w.pitch, y: p.yaw } });
    } catch {}
    const k = w.kid;
    if (!k) return;
    if (!valid(k.mob)) {
      w.kid = null;
      return k.then?.(false);
    }
    try {
      k.mob.teleport({ x: p.x, y: p.y + bob + KID_UP.whale, z: p.z }, { rotation: { x: 0, y: p.yaw } });
    } catch {}
    if (now() >= k.until) {
      w.kid = null;
      try {
        k.mob.teleport(standAt(SPOTS.whale.after));
      } catch {}
      kidPose(k.mob, "happy");
      D().kids++;
      k.then?.(true);
    }
  });
}
/** A kid's go on a Rocking Whale (R.KID_ROCK seconds), then they stand at SPOTS.whale.after. -> started? */
export function kidOnWhale(mob, then) {
  if (!valid(mob) || !rideWorks("whale")) return false;
  const i = whales.findIndex((w, n) => !w.kid && mobOf(`whale:${n}`) && !riderOf(mobOf(`whale:${n}`)).length);
  if (i < 0) return false;
  whales[i].kid = { mob, then, until: now() + Math.round(R.KID_ROCK * 20) };
  kidPose(mob, "slide");
  kidSay(mob, pick(SAYS.kid_whale));
  return true;
}

// ---- the Jelly Trampoline for kids: hop, hop, hop on a pad (a few kids at once, each on their own pad)
const hoppers = new Map(); // mob id -> {mob, at, n, t, then}
/** A kid's go on the Jelly Trampoline: R.HOPS hops on a free pad, then back to SPOTS.trampoline.after. -> started? */
export function kidOnTrampoline(mob, then) {
  if (!valid(mob) || !rideWorks("trampoline") || hoppers.has(mob.id)) return false;
  const [x0, x1, z0, z1] = SPOTS.trampoline.box;
  const taken = new Set([...hoppers.values()].map((h) => `${h.x},${h.z}`));
  const free = [];
  for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) if (!taken.has(`${x},${z}`)) free.push([x, z]);
  if (!free.length) return false;
  const [x, z] = pick(free);
  hoppers.set(mob.id, { mob, x, z, t: 0, then, yaw: Math.random() * 360 - 180 });
  kidPose(mob, "happy");
  kidSay(mob, pick(SAYS.kid_bounce));
  return true;
}
function stepHoppers() {
  const each = Math.round(R.HOP_TIME * 20);
  for (const [id, h] of [...hoppers]) {
    if (!valid(h.mob)) {
      hoppers.delete(id);
      h.then?.(false);
      continue;
    }
    h.t++;
    const u = (h.t % each) / each;
    const y = SPOTS.trampoline.top + 4 * R.HOP_HIGH * u * (1 - u);
    try {
      h.mob.teleport(point(h.x + 0.5, y, h.z + 0.5), { rotation: { x: 0, y: h.yaw } });
    } catch {}
    if (h.t % each === 0) {
      try {
        h.mob.dimension.playSound(SOUNDS.boing[0], h.mob.location, { pitch: SOUNDS.boing[1] + 0.3, volume: SOUNDS.boing[2] * 0.7 });
      } catch {}
    }
    if (h.t >= each * R.HOPS) {
      hoppers.delete(id);
      try {
        h.mob.teleport(standAt(SPOTS.trampoline.after));
      } catch {}
      kidPose(h.mob, "stand");
      D().kids++;
      h.then?.(true);
    }
  }
}

// taps on a seahorse or a whale: the game sits you on it (rideable); one with a kid on it is taken
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const t = ev.target;
  if (t?.typeId !== IDS.seahorse && t?.typeId !== IDS.whale) return;
  const tag = t.getDynamicProperty(TAG);
  const [kind, n] = String(tag ?? "").split(":");
  const taken = kind === "carousel" ? !!carousel.kids[Number(n)] : kind === "whale" ? !!whales[Number(n)]?.kid : false;
  if (!taken) {
    const player = ev.player;
    system.run(() => {
      if (!valid(player)) return;
      actionBar(player, kind === "carousel" ? SAYS.on_carousel : SAYS.on_whale);
      // (if the game did not sit them down by itself, do it)
      system.runTimeout(() => {
        try {
          if (valid(player) && valid(t) && !isRiding(player) && !riderOf(t).length) t.getComponent("minecraft:rideable").addRider(player);
        } catch {}
      }, 3);
    });
    return;
  }
  ev.cancel = true;
  const player = ev.player;
  system.run(() => actionBar(player, "§7Someone is riding that one - try another!"));
});

// ------------------------------------------------------------------------------- kid visitors on the rides
// A kid visitor's plan (aquarium.js) gets one or two of the rides that work and that they can get to, and the
// aquarium's own slide steps become smooth-slide steps (the very path players ride). A ride step: walk to the ride,
// have a go (kidOn...), pay a little tip, on to the next step. Busy? Wait a moment (a few times), then skip it.
// A step ALWAYS ends: whatever goes wrong (the ride broken, no way there, an error) the kid goes on to their next step,
// and after its time limit (STEP_TIME) at the latest.
const RIDE_STEP = { slide: "ride_slide", trampoline: "ride_trampoline", whale: "ride_whale", carousel: "ride_carousel", giant: "ride_giant" };
const PLAY_Y = 7; // (you stand at y 7 on the Play Floor)
const num = (v, fallback) => (typeof v === "number" && isFinite(v) ? v : fallback);
const words = (list, fallback) => (Array.isArray(list) && list.length ? pick(list) : fallback);
let forcePlan = null; // (tests: the rides the next kids take)
const visitLog = []; // (tests) [{no, ride, what, tick}]
const logVisit = (v, ride, what) => {
  visitLog.push({ no: v.no, ride, what, tick: now() });
  if (visitLog.length > 200) visitLog.splice(0, 50);
};

addAquariumButton({ label: "Rides", icon: "textures/items/slimeball", open: (player) => openRidesMenu(player) });
addLike(() => ridesScore());
addVisitorPlan((v) => {
  try {
    if (!v?.kid || !hasAquarium() || !Array.isArray(v.steps)) return [];
    for (let i = 0; i < v.steps.length; i++) if (v.steps[i]?.k === "slide") v.steps[i] = { k: RIDE_STEP.slide, ride: "slide" };
    let keys;
    if (forcePlan) keys = forcePlan.filter((k) => RIDE[k] && k !== "slide" && rideWorks(k) && hasFloor(RIDE[k].floor));
    else {
      const can = RIDES.filter((r) => r.key !== "slide" && rideWorks(r.key) && hasFloor(r.floor)).map((r) => r.key);
      can.sort(() => Math.random() - 0.5);
      const [lo, hi] = Array.isArray(R.KID_RIDES) ? R.KID_RIDES : [1, 2];
      keys = can.slice(0, randInt(lo, hi));
    }
    keys.sort((a, b) => (a === "giant") - (b === "giant")); // (the Giant Slide last: it ends outside, on the ground floor)
    return keys.map((k) => ({ k: RIDE_STEP[k], ride: k }));
  } catch (e) {
    console.warn(`[ocean] rides: a visitor's plan: ${e}`);
    return [];
  }
});

const walkTime = (a, b) => Math.max(0.1, Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z) / num(R.WALK, 2.5));
/** A visitor's ride step: start(v, step, done, safe) runs it; done(ok) pays the tip and sends them on (once).
 *  safe(fn) wraps every later callback: it does nothing once the step is over, and an error ends the step. */
function rideStep(key, start) {
  addVisitorStep(RIDE_STEP[key], (v, step) => {
    let over = false;
    const still = () => !over && v.steps?.[v.i] === step;
    const done = (ok) => {
      if (over) return;
      over = true;
      logVisit(v, key, ok ? "rode" : "skipped");
      if (v.steps?.[v.i] !== step || !visitorMob(v)) return; // (the aquarium sent them on already, or they are gone)
      const tip = ok ? kidTip(key) : 0;
      if (tip > 0) {
        addMoney(tip);
        D().tips = (D().tips ?? 0) + tip;
        store();
      }
      try {
        visitorPose(v, "stand");
      } catch {}
      visitorNext(v);
    };
    const safe =
      (fn) =>
      (...args) => {
        if (!still()) return;
        try {
          fn(...args);
        } catch (e) {
          console.warn(`[ocean] rides: a kid on the ${key}: ${e}`);
          done(false);
        }
      };
    const limit = Math.round(num(R.STEP_TIME?.[key] ?? R.STEP_TIME, 45) * 20);
    v.until = now() + limit + 40; // (the aquarium's own safety net, a little after ours)
    system.runTimeout(
      safe(() => done(false)),
      limit
    );
    safe(() => {
      lookAtRides(); // (a fresh look: it may have broken a moment ago)
      if (!rideWorks(key) || !hasFloor(RIDE[key].floor)) return done(false);
      if (key === "slide" && !slideWorks()) return done(false); // (the aquarium's own look: tower, slide, room, ladder, mat)
      logVisit(v, key, "going");
      start(v, step, done, safe);
    })();
  });
}
/** Have a go: go(mob) -> started? Busy: wait a moment and try again (R.TRIES times), then give up. */
function tryTurn(v, safe, go, done, n = 0, pose = "slide") {
  const m = visitorMob(v);
  if (!m) return done(false);
  if (go(m)) return visitorPose(v, pose); // (the aquarium keeps the pose too: its dump shows it)
  if (n >= num(R.TRIES, 4)) {
    visitorSay(v, `§7${words(SAYS.kid_busy, "Maybe next time!")}`);
    return done(false);
  }
  visitorPose(v, "stand");
  if (n === 0) visitorSay(v, `§7${words(SAYS.kid_wait, "My turn next!")}`);
  system.runTimeout(
    safe(() => tryTurn(v, safe, go, done, n + 1, pose)),
    30
  );
}
/** Lines one after another through plan places [[x, y, z], ...] (walking pace), opening doors on the way, then(). */
function walkLines(v, safe, places, then) {
  const m = visitorMob(v);
  if (!m) return then(false);
  const go = (i, from) => {
    if (i >= places.length) return then(true);
    const to = point(...places[i]);
    try {
      openDoorFor(OW(), to);
    } catch {}
    const yaw = Math.hypot(to.x - from.x, to.z - from.z) > 0.01 ? yawTo(to.x - from.x, to.z - from.z) : 0;
    visitorLine(v, to, walkTime(from, to), yaw, safe(() => go(i + 1, to)));
  };
  visitorPose(v, "walk");
  go(0, { ...m.location });
}
const cheer = (v) => {
  visitorPose(v, "happy");
  visitorSay(v, `§a${words(SAYS.kid_land, "Yay!")}`);
};

// the smooth slide: to the ladder, climb, onto the tower, line up at a free lane, slide, cheer on the mat, get up
rideStep("slide", (v, step, done, safe) => {
  const S = PLAN.slide;
  const climbUp = safe(() => {
    const face = planYaw(0, 1);
    try {
      visitorMob(v)?.teleport(point(S.foot[0] + 0.5, 1, S.foot[1] + 0.5), { rotation: { x: 0, y: face } });
    } catch {}
    visitorPose(v, "climb");
    visitorSay(v, `§f${words(SAYS.kid_climb, "Up I go!")}`);
    visitorLine(v, point(S.foot[0] + 0.5, S.up, S.foot[1] + 0.5), num(R.CLIMB, 1.6), face, safe(onTop));
  });
  const onTop = () => {
    visitorPose(v, "walk");
    visitorLine(v, point(...S.top), 0.3, planYaw(0, 1), safe(lineUp));
  };
  const lineUp = () => {
    const lane = SLIDE_LANES.find(laneFree) ?? SLIDE_LANES[0];
    const p = trackPoints(lane)[0];
    visitorLine(v, { x: p.x, y: p.y, z: p.z }, 0.4, p.yaw, safe(() => tryTurn(v, safe, (m) => kidSlide(m, lane, safe(landed)), done)));
  };
  const landed = (rode) => {
    if (!rode) return done(false);
    v.slid = (v.slid ?? 0) + 1; // (the aquarium's own KID_TIP for the slide: payNow reads v.slid when they leave)
    cheer(v);
    system.runTimeout(
      safe(() =>
        walkLines(v, safe, [[S.out[0] + 0.5, 1, S.out[1] + 0.5]], () => {
          v.floor = "ground";
          done(true);
        })
      ),
      Math.round(num(R.LAND, 1.5) * 20)
    );
  };
  if (!visitorWalk(v, { floor: "ground", x: S.foot[0], z: S.foot[1] }, climbUp)) done(false);
});

// the Play Floor rides: walk to the ride, have a go, stand next to it after
const playRide = (key, kidOn) =>
  rideStep(key, (v, step, done, safe) => {
    const turnNow = safe(() =>
      tryTurn(
        v,
        safe,
        (m) =>
          kidOn(
            m,
            safe((rode) => {
              if (rode) cheer(v);
              done(rode);
            })
          ),
        done,
        0,
        key === "trampoline" ? "happy" : "slide"
      )
    );
    if (!visitorWalk(v, SPOTS[key].board, turnNow)) done(false);
  });
playRide("trampoline", kidOnTrampoline);
playRide("whale", kidOnWhale);
playRide("carousel", kidOnCarousel);

// the Giant Slide: out of the Play Floor's door onto the platform, slide, then round the deck and in at the back door
rideStep("giant", (v, step, done, safe) => {
  const G = SPOTS.giant;
  const [dx, , dz] = G.play_door;
  const [bx, , bz] = G.back_door;
  const backIn = (rode) => walkLines(v, safe, [[dx + 0.5, PLAY_Y, dz + 0.5], [dx + 0.5, PLAY_Y, dz - 0.5]], () => done(rode));
  const landed = (rode) => {
    if (!rode) return done(false);
    cheer(v);
    system.runTimeout(
      safe(() =>
        walkLines(v, safe, [[bx + 0.5, 1, G.off[2]], [bx + 0.5, 1, bz + 1.5], [bx + 0.5, 1, bz + 0.5], [bx + 0.5, 1, bz - 0.5]], () => {
          v.floor = "ground";
          done(true);
        })
      ),
      Math.round(num(R.LAND, 1.5) * 20)
    );
  };
  const outside = safe(() =>
    walkLines(v, safe, [[dx + 0.5, PLAY_Y, dz + 0.5], [dx + 0.5, PLAY_Y, dz + 1.5]], () =>
      tryTurn(v, safe, (m) => kidSlide(m, "giant", safe(landed)), backIn)
    )
  );
  if (!visitorWalk(v, G.board, outside)) done(false);
});

// ------------------------------------------------------------------------------- the clock
system.runInterval(() => {
  try {
    if (motions.size) stepMotions();
    if (hoppers.size) stepHoppers();
    if (shackSite()?.built && hasAquarium()) {
      stepCarousel();
      stepWhales();
    }
  } catch (e) {
    console.warn(`[ocean] rides: ${e}`);
  }
}, 1);
system.runInterval(() => {
  try {
    if (shackSite()?.built && hasAquarium()) watchPlayers();
  } catch (e) {
    console.warn(`[ocean] rides: ${e}`);
  }
}, 2);
// The smooth slide's blocks can go (a kid mines them; a build of the aquarium cut short when the game closes leaves
// the old copper slide): put them back by themselves - only into squares holding nothing or our own (old) slide
// blocks, so nothing anybody built is ever taken; a few times a session at most. It waits a little first: while the
// aquarium is being built or mended its slide squares are empty or copper for a few seconds, and that build puts
// the smooth slide back itself when it ends.
const SLIDE_HEALS = 3; // (times a session at most)
const SLIDE_HEAL_AFTER = 8; // (looks in a row, one a second, that find the slide's blocks missing)
let slideHeals = 0;
let slideMissing = 0;
const OLD_SLIDE = new Set(["minecraft:air", "minecraft:waxed_cut_copper", "minecraft:waxed_cut_copper_slab"]);
function slideNeedsBlocks() {
  if (!bought("slide") || slideHeals >= SLIDE_HEALS) return false;
  let missing = false;
  for (const [x, y, z, id] of NEED.slide) {
    const b = blockOf(x, y, z);
    if (!b) return false; // (not loaded)
    if (b.typeId === id) continue;
    if (!OLD_SLIDE.has(b.typeId)) return false; // something of somebody's is there: leave it
    missing = true;
  }
  return missing;
}
system.runInterval(() => {
  try {
    if (!shackSite()?.built || !hasAquarium()) return;
    if (!playersNear(mid(), R.NEAR).length) return;
    lookAtRides();
    // an old world (or a new aquarium): the smooth slide in place of the old one, once
    if (D().slide !== SLIDE_VERSION && blockOf(-13, 1, 21)) rebuildSoon(0);
    else if (!rebuildAt && slideNeedsBlocks()) {
      if (++slideMissing >= SLIDE_HEAL_AFTER) {
        slideMissing = 0;
        slideHeals++;
        buildParts([RIDE.slide.part], () => lookAtRides());
      }
    } else slideMissing = 0;
    if (rebuildAt && now() >= rebuildAt) {
      if (rebuildNow()) rebuildAt = 0;
      else rebuildAt = now() + 40; // (still building: try again)
    }
    syncRideMobs();
  } catch (e) {
    console.warn(`[ocean] rides: ${e}`);
  }
}, 20);
system.runInterval(() => {
  try {
    sweepSeats();
  } catch {}
}, 100);

// ------------------------------------------------------------------------------- commands
addCommand("rides", (player) => player && openRidesMenu(player));

function spawnKid(at) {
  const e = OW().spawnEntity("minecraft:villager_v2", at);
  e.setDynamicProperty(KID, true);
  return e;
}
let kidLog = [];
addDebugCommand("rides", (player, words) => {
  const [what, a, b] = words;
  if (what === "set") {
    if (a in R) R[a] = Number(b);
    C.bob = R.BOB;
    return reply(R);
  }
  if (!shackSite()) return reply(null);
  if (what === "buy") return reply(buyRide(player, a) ?? "bought");
  if (what === "give") {
    D().bought[a] = 1;
    store();
    buildParts([RIDE[a].part], () => {
      lookAtRides();
      syncRideMobs();
    });
    return reply(D());
  }
  if (what === "unbuy") {
    delete D().bought[a];
    store();
    return reply(D());
  }
  if (what === "build") {
    rebuildSoon(0);
    return reply(myParts());
  }
  if (what === "unslide") {
    D().slide = 0;
    store();
    return reply(D());
  }
  if (what === "where") {
    const w = {};
    for (const k of Object.keys(TRACKS)) {
      const pts = trackPoints(k);
      w[k] = { start: pts[0], end: pts[pts.length - 1], ticks: pts.length, off: offPlace(k) };
    }
    const piece = (k) => PIECES[k].map(([x, y, z, n]) => ({ ...floorV(cellAt(x, y, z)), n }));
    return reply({
      tracks: w,
      little: piece("little"),
      giant: piece("giant"),
      trampoline: SPOTS.trampoline.box,
      padTop: point(SPOTS.trampoline.box[0] + 1.5, SPOTS.trampoline.top, SPOTS.trampoline.box[2] + 1.5),
      carousel: point(C.centre[0], C.base, C.centre[1]),
      whales: SPOTS.whale.whales.map((_, i) => whalePlace(i)),
      boards: Object.fromEntries(Object.entries(SPOTS).map(([k, s]) => [k, standAt(s.board)])),
      afters: Object.fromEntries(Object.entries(SPOTS).map(([k, s]) => [k, standAt(s.after)])),
      giantOff: offPlace("giant"),
      giantStart: point(-13.5, 7, 24.5),
      slideStart: point(-12.5, 3, 21.5),
      backDoor: floorV(cellAt(-17, 1, 23)),
      playDoor: floorV(cellAt(-13, 7, 23)),
      oldSlide: floorV(cellAt(-14, 1, 22)),
    });
  }
  if (what === "slide") return reply(playerSlide(player, a));
  if (what === "kid") {
    // a test kid (a villager) has a go on a ride: rides kid slide|giant|trampoline|carousel|whale [lane]
    let started = false;
    const done = (ok) => kidLog.push({ ride: a, ok, tick: now() });
    try {
      if (a === "slide" || a === "giant") {
        const key = a === "giant" ? "giant" : `little:${b ?? 21}`;
        const p = trackPoints(key)[0];
        const mob = spawnKid(p);
        started = a === "giant" ? kidOnGiantSlide(mob, done) : kidOnSlide(mob, done, Number(b ?? 21));
        return reply({ started, id: mob.id });
      }
      const mob = spawnKid(standAt(SPOTS[a].board));
      started = { trampoline: kidOnTrampoline, carousel: kidOnCarousel, whale: kidOnWhale }[a]?.(mob, done) ?? false;
      return reply({ started, id: mob.id });
    } catch (e) {
      return reply(`ERROR ${e}`);
    }
  }
  if (what === "kids") return reply(kidLog);
  if (what === "mobs") {
    const out = [];
    for (const type of [IDS.seahorse, IDS.whale, IDS.seat]) for (const e of OW().getEntities({ type })) out.push([type, e.getDynamicProperty(TAG) ?? "-"]);
    return reply(out);
  }
  if (what === "visits") return reply(visitLog.slice(-40));
  if (what === "plan") {
    // plan <ride,ride>: the next kid visitors' rides (for tests); plan off: back to picking by themselves
    forcePlan = a && a !== "off" ? a.split(",") : null;
    return reply(forcePlan);
  }
  if (what === "log") return reply(a ? rideLogs[a] ?? null : lastRide);
  if (what === "sweep") {
    const seats = sweepSeats();
    syncRideMobs();
    return reply({ seats, ...mobStats });
  }
  if (what === "works") {
    lookAtRides();
    return reply(works);
  }
  if (what === "score") return reply(ridesScore());
  reply(`no rides command "${what}"`);
});

addDebug("rides", () => ({
  saved: D(),
  works,
  bought: ridesBought(),
  motions: [...motions.values()].map((m) => ({ key: m.key, i: m.i, n: m.pts.length, who: m.log.who })),
  carousel: { angle: r2(carousel.angle), omega: r2(carousel.omega), kids: Object.keys(carousel.kids).length },
  whales: whales.map((w) => ({ pitch: r2(w.pitch), kid: !!w.kid })),
  hoppers: hoppers.size,
  mobs: Object.fromEntries(Object.entries(mobs).map(([k, e]) => [k, valid(e) ? e.id : null])),
  mobStats,
  rebuildAt,
  slideHeals,
}));
