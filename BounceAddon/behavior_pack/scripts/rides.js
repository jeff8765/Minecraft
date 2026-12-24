// What happens AT a thing: its helpers (mobs), its water effects, and its "brain" - what a guest does there.
//
// A brain is added with addBrain(name, brain); a thing's table entry names it ("brain": "spots"). The brains here
// do for most things; a ride with moving parts brings its own (scripts/brains/*.js). A brain may have:
//   room(th, def, g)    -> can this guest start now? (left out: fewer than def.cap guests are on it)
//   start(th, def, g)   the guest has paid and starts; keep what you need in g.use
//   step(th, def, g)    every tick while the guest is on it; -> true when the guest is done AND back on the
//                       entrance square (use backToEntrance)
//   stop(th, def, g)    the guest is done, or was taken away in the middle: free what it held
//   tick(th, def, T)    every tick while the park runs (moving parts)
//   setup(th, def)      the thing was built or came back into view: put its own mobs there
//   cleanup(th, def)    the thing is being packed up
//   tap(th, def, player, block) -> true if tapping one of the thing's blocks did something
// Guests are moved with people.js (glide, setPose, say...). rt(th) is a thing's scratch space while the game runs:
// rt(th).riders = the guests on it now.
import { system, ItemStack } from "@minecraft/server";
import { OW, pick, rand, randInt, giveItem, ding, tell, particle, sound } from "./util.js";
import { PARK, SAYS } from "./park_table.js";
import { things, defOf } from "./state.js";
import { pt, yawOf, enterOf, isBusy, isLoaded } from "./build.js";
import { setPose, say, glide, face, yawTo } from "./people.js";

const brains = {};
export function addBrain(name, brain) {
  if (brains[name]) console.warn(`[bounce] two brains are called "${name}"`);
  brains[name] = brain;
}
export const brainOf = (def) => brains[def.brain];

const runtime = new Map();
/** A thing's scratch space while the game runs (not saved). */
export function rt(th) {
  let r = runtime.get(th.id);
  if (!r) {
    r = { riders: new Set(), spots: new Map() };
    runtime.set(th.id, r);
  }
  return r;
}
export const forget = (th) => runtime.delete(th.id);

/** The point just in front of a thing where guests arrive (the middle of its entrance square, on the ground). */
export function entrancePoint(th, def = defOf(th)) {
  const e = enterOf(th, def);
  return { x: e.x + 0.5, y: e.y + 1, z: e.z + 0.5 };
}
/** exitHooks.wayOut(th, def, g): brains/shops.js takes guests out through the ride's gift shop instead. -> undefined: no shop */
export const exitHooks = {};
/** For a brain's step: walk the guest back to the entrance. -> true when there */
export function backToEntrance(th, def, g) {
  const out = exitHooks.wayOut?.(th, def, g);
  if (out !== undefined) return out;
  setPose(g, "walk");
  const e = entrancePoint(th, def);
  return glide(g, { x: e.x, y: g.enterY ?? e.y, z: e.z });
}
/** Something for a guest to say about a thing, now and then. */
export function cheer(def, g, chance = PARK.SAY_CHANCE) {
  if (Math.random() < chance) say(g, pick(SAYS[def.says_key] ?? SAYS.ride));
}

// ------------------------------------------------------------------------------- a thing's own mobs
const tagOf = (th) => `bounce_t${th.id}`;
/** The mobs that belong to a thing (those in loaded chunks). */
export function mobsOf(th, type) {
  try {
    return OW().getEntities({ tags: [tagOf(th)], ...(type ? { type } : {}) });
  } catch {
    return [];
  }
}
/** Put a mob of a thing at one of its own points. `name`: told apart from the thing's other mobs by this tag. */
export function spawnMob(th, id, name, at, yaw = 0, props = {}) {
  const e = OW().spawnEntity(id, pt(th, ...at));
  e.addTag(tagOf(th));
  e.addTag(`bounce_m_${name}`);
  for (const [k, v] of Object.entries(props)) {
    try {
      e.setProperty(k, v);
    } catch {}
  }
  e.teleport(pt(th, ...at), { rotation: { x: 0, y: yawOf(th, yaw) } });
  return e;
}
export const mobNamed = (th, name) => mobsOf(th).find((e) => e.hasTag(`bounce_m_${name}`));

/** Make sure a built thing has the mobs its table entry lists (and let its brain set up). */
export function ensureMobs(th, def = defOf(th)) {
  if (!th.built || isBusy(th) || !isLoaded(th, def)) return;
  try {
    if (def.mobs?.length) {
      const have = mobsOf(th);
      def.mobs.forEach((m, i) => {
        if (have.some((e) => e.hasTag(`bounce_m_${i}`))) return;
        spawnMob(th, m.id, i, m.at, m.yaw ?? 0, m.props ?? {});
      });
    }
    brainOf(def)?.setup?.(th, def);
  } catch (e) {
    console.warn(`[bounce] mobs of ${def.key}: ${e}`);
  }
}
export function removeMobs(th, def = defOf(th)) {
  try {
    brainOf(def)?.cleanup?.(th, def);
  } catch (e) {
    console.warn(`[bounce] cleanup of ${def?.key}: ${e}`);
  }
  for (const e of mobsOf(th)) {
    try {
      e.remove();
    } catch {}
  }
}

/** Every tick while the park runs: water effects and the brains' moving parts. */
export function tickThings() {
  const T = system.currentTick;
  const dim = OW();
  for (const th of things()) {
    if (!th.built || isBusy(th)) continue;
    const def = defOf(th);
    if (!def) continue;
    for (const fx of def.fx ?? []) {
      if ((T + th.id * 3) % fx.every !== 0) continue;
      const p = pt(th, ...fx.at);
      particle(dim, fx.id, p);
      if (fx.sound && (T + th.id * 3) % (fx.every * 8) === 0) sound(dim, fx.sound, p, { volume: 0.4 });
    }
    const brain = brains[def.brain];
    if (brain?.tick) {
      try {
        brain.tick(th, def, T);
      } catch (e) {
        console.warn(`[bounce] ${def.key} tick: ${e}`);
      }
    }
  }
}

// ------------------------------------------------------------------------------- "spots": go in, play at a spot
// def.spots = points; def.pose = { kid, big }; def.spot_yaw = the way to look there (left out: at the middle);
// def.roam false = stay on one spot. "rest" is the same brain (guests.js lets a rested guest stay for one more go).
function freeSpot(th, def, g) {
  const taken = rt(th).spots;
  const free = def.spots.map((_, i) => i).filter((i) => !taken.has(i) || taken.get(i) === g);
  return free.length ? pick(free) : -1;
}
function takeSpot(th, g, i) {
  const taken = rt(th).spots;
  for (const [k, who] of taken) if (who === g) taken.delete(k);
  if (i >= 0) taken.set(i, g);
}
const spots = {
  room: (th, def, g) => rt(th).riders.size < def.cap && freeSpot(th, def, g) >= 0,
  start(th, def, g) {
    const i = freeSpot(th, def, g);
    takeSpot(th, g, i);
    const T = system.currentTick;
    g.use = { spot: i, phase: 0, until: T + Math.round(rand(def.time[0], def.time[1]) * 20), hop: 0 };
  },
  step(th, def, g) {
    const u = g.use;
    const T = system.currentTick;
    if (u.phase === 0) {
      setPose(g, "walk");
      const p = pt(th, ...def.spots[u.spot]);
      if (!glide(g, p)) return false;
      setPose(g, def.pose[g.kid ? "kid" : "big"] ?? "happy");
      if (def.spot_yaw !== undefined) face(g, yawOf(th, def.spot_yaw));
      else {
        const mid = pt(th, def.size[0] / 2, 0, def.size[1] / 2);
        face(g, (mid.x - p.x) ** 2 + (mid.z - p.z) ** 2 > 0.3 ? yawTo(p, mid) : rand(-180, 180));
      }
      if (!u.cheered) cheer(def, g);
      u.cheered = true;
      u.hop = T + randInt(60, 110);
      u.phase = 1;
      return false;
    }
    if (u.phase === 1) {
      if (T >= u.until) u.phase = 2;
      else if (def.roam !== false && def.brain === "spots" && T >= u.hop && u.until - T > 50) {
        const i = freeSpot(th, def, g);
        if (i >= 0 && i !== u.spot) {
          takeSpot(th, g, i);
          u.spot = i;
          u.phase = 0;
        } else u.hop = T + 40;
      }
      return false;
    }
    return backToEntrance(th, def, g);
  },
  stop(th, def, g) {
    takeSpot(th, g, -1);
  },
};
addBrain("spots", spots);
addBrain("rest", spots);

// ------------------------------------------------------------------------------- "stall": buy a treat at the counter
// The guest stands on the entrance square, asks, pays (guests.js) and eats. def.treat = the item a PLAYER gets
// for tapping the stand.
const lastTreat = new Map();
addBrain("stall", {
  start(th, def, g) {
    g.use = { phase: 0, until: system.currentTick + Math.round(rand(def.time[0], def.time[1]) * 20) };
    setPose(g, "point");
    face(g, yawOf(th, 0));
  },
  step(th, def, g) {
    const u = g.use;
    const T = system.currentTick;
    if (T < u.until) return false;
    if (u.phase === 0) {
      rt(th).riders.delete(g); // the next guest can come to the counter while this one eats
      setPose(g, "eat");
      cheer(def, g);
      u.phase = 1;
      u.until = T + randInt(70, 100);
      return false;
    }
    return true;
  },
  tap(th, def, player) {
    if (!def.treat || player.isSneaking) return false;
    const T = system.currentTick;
    if (T - (lastTreat.get(player.id) ?? -100) < 30) return true;
    lastTreat.set(player.id, T);
    giveItem(player, new ItemStack(def.treat, 1));
    ding(player, "random.pop", 1.2);
    tell(player, `§eHere you go!§r It's your park, so it's free. §7(Sneak and tap to see how the ${def.name} is doing.)`);
    return true;
  },
});
