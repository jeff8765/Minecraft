// The four winter play rides (tools/park/things/winter_play.py): what happens on them.
//
//   "snowman_yard"  Build-a-Snowman Yard. The player's snowman ("work") and the ones that live here (th.snow, saved with the
//                   park: { work: [balls, hat, nose, scarf, arms], men: [[place, hat, nose, scarf, arms, dance], ...] oldest
//                   first }). Guests build small ones at places of their own (never saved, never in the way of the player's).
//   "curling"       Human Curling. Teapots wait at the left; one after another they go to the red line, aim and slide. The
//                   sums are the Bumper Boats' (thrill.js) with ice: they only slow down slowly.
//   "snow_globe"    Shake-Me Snow Globe. H is how high the snow flies now; everybody in the ring round the village goes up
//                   with it (a player on a seat nobody can see) and comes down softly with it.
//   "yeti_toss"     Yeti Toss. One trip is a function* that says for every tick where Socks' arms and the basket are.
//
// Sneak to get off: from up high you float down (Slow Falling), and any player falling inside a ride floats too.
import { system, world } from "@minecraft/server";
import { OW, pick, rand, randInt, particle, sound, actionBar, title, turn, dist2 } from "../util.js";
import { defOf, thingById, saveState } from "../state.js";
import { pt, yawOf, rectOf } from "../build.js";
import { setPose, say, glide, place, face, yawTo } from "../people.js";
import { addBrain, rt, spawnMob, mobsOf, backToEntrance } from "../rides.js";
import { parkActive } from "../guests.js";
import { addDebugCommand, reply } from "../commands.js";
import { IDS, FX, TAPPED, SOUNDS, SAYS, YARD, CURL, GLOBE, TOSS } from "../winter_play_table.js";

const now = () => system.currentTick;
const DEG = Math.PI / 180;
const WALK = 3; // guests walk this fast on a ride
const SAFE_FALL = 2.5;
const AGAIN = 30; // ticks after a ride before a player can get on again
const r3 = (n) => Math.round(n * 1000) / 1000;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const lerp = (a, b, k) => a + (b - a) * k;
const smooth = (k) => ((k = clamp(k, 0, 1)), k * k * (3 - 2 * k));
const norm = (a) => ((a % 360) + 540) % 360 - 180;
const valid = (e) => {
  try {
    return !!e?.isValid;
  } catch {
    return false;
  }
};
const P = (th, p) => pt(th, p[0], p[1], p[2]);
function toLocal(th, pos) {
  const [x, z] = turn(pos.x - th.x - 0.5, pos.z - th.z - 0.5, (4 - th.f) & 3);
  return { x: x + 0.5, y: pos.y - th.y, z: z + 0.5 };
}
const riderOf = (e) => {
  try {
    return e.getComponent("minecraft:rideable")?.getRiders().find((p) => p.typeId === "minecraft:player");
  } catch {
    return undefined;
  }
};
const ridingOn = (p) => {
  try {
    return p.getComponent("minecraft:riding")?.entityRidingOn;
  } catch {
    return undefined;
  }
};
const eject = (seat, p) => {
  try {
    if (valid(seat) && valid(p)) seat.getComponent("minecraft:rideable").ejectRider(p);
  } catch {}
};
const kill = (e) => {
  try {
    if (valid(e)) e.remove();
  } catch {}
};
const play = (where, name, up = 1) => sound(OW(), SOUNDS[name][0], where, { pitch: SOUNDS[name][1] * up, volume: SOUNDS[name][2] });
const puff = (where, id = FX.puff) => particle(OW(), id, where);
function floatDown(p, ticks = 200) {
  try {
    if (!p.getEffect("slow_falling")) p.addEffect("slow_falling", ticks, { amplifier: 0, showParticles: false });
  } catch {}
}
function playersAt(th, def, grow = 2) {
  const r = rectOf(th, def, grow);
  return world.getAllPlayers().filter((p) => {
    try {
      const l = p.location;
      return p.dimension.id === "minecraft:overworld" && l.x >= r.x0 && l.x < r.x1 + 1 && l.z >= r.z0 && l.z < r.z1 + 1 && l.y >= th.y - 2 && l.y <= th.y + def.high + 6;
    } catch {
      return false;
    }
  });
}
function watchFalls(th, def) {
  for (const p of playersAt(th, def, 0)) {
    try {
      if (!ridingOn(p) && !p.isOnGround && p.getVelocity().y < -0.25 && p.location.y - th.y > SAFE_FALL) floatDown(p);
    } catch {}
  }
}
const teleport = (e, pos, yaw) => {
  try {
    e.teleport(pos, { rotation: { x: 0, y: yaw } });
  } catch {}
};
const setProp = (e, id, value) => {
  try {
    e.setProperty(`park:${id}`, value);
  } catch {}
};
const maybe = (g, list, chance = 0.5) => {
  if (Math.random() < chance) say(g, pick(list));
};
/** A mob says something for a while (words over its head). */
const talking = new Map(); // mob id -> { e, until }
function speak(e, text, ticks = YARD.TALK) {
  if (!valid(e)) return;
  try {
    e.nameTag = text;
    talking.set(e.id, { e, until: now() + ticks });
  } catch {}
}
function hushMobs() {
  for (const [id, t] of talking) {
    if (now() < t.until) continue;
    talking.delete(id);
    try {
      if (valid(t.e)) t.e.nameTag = "";
    } catch {}
  }
}
/** A heap of snow on a guest's head for about ten seconds (park:hat, tools/park/people.py: 3 = snow, 0 = nothing). */
const SNOW_HAT = 3;
const snowy = new Map(); // guest mob -> until
function snowOn(g) {
  if (g.party) return; // (party hats stay on)
  setProp(g.e, "hat", SNOW_HAT);
  snowy.set(g.e, now() + randInt(180, 220));
}
function brushOff() {
  for (const [e, until] of snowy) {
    if (valid(e) && now() < until) continue;
    snowy.delete(e);
    try {
      if (valid(e) && e.getProperty("park:hat") === SNOW_HAT) setProp(e, "hat", 0);
    } catch {}
  }
}
const setLegs = (u, list) => {
  u.legs = list;
  u.leg = 0;
};
/** Walk a guest along u.legs. -> true when all are done */
function legs(th, g, u) {
  if (u.leg >= u.legs.length) return true;
  setPose(g, "walk");
  if (glide(g, P(th, u.legs[u.leg]), WALK)) u.leg++;
  return u.leg >= u.legs.length;
}
/** A guest hops to a point (own x, y, z): a little arc. -> true when there */
function hop(th, g, u, to, ticks = 16, high = 1.5) {
  const goal = P(th, to);
  u.hop ??= { from: { ...g.pos }, k: 0 };
  const h = u.hop;
  const k = ++h.k / ticks;
  setPose(g, "happy");
  place(g, { x: lerp(h.from.x, goal.x, k), y: lerp(h.from.y, goal.y, k) + high * 4 * k * (1 - k), z: lerp(h.from.z, goal.z, k) });
  if (k < 1) return false;
  u.hop = undefined;
  return true;
}
/** Keep exactly the mobs a ride should have: wants = [[name, id, at, yaw, props]]. -> the names that had to be made */
function keep(th, wants) {
  const have = mobsOf(th);
  const made = [];
  for (const [name, id, at, yaw, props] of wants) {
    const mine = have.filter((e) => e.typeId === id && e.hasTag(`park_m_${name}`));
    for (const extra of mine.slice(1)) kill(extra);
    if (mine[0]) continue;
    spawnMob(th, id, name, at, yaw, props);
    made.push(name);
  }
  return made;
}
/** Find a ride's mobs by name, and keep them while they are there. */
function finder(names) {
  return (th, v) => {
    if (v.mob && names.every((n) => valid(v.mob[n]))) return true;
    const have = mobsOf(th);
    v.mob = {};
    v.still = false;
    for (const n of names) v.mob[n] = have.find((e) => e.hasTag(`park_m_${n}`));
    return names.every((n) => valid(v.mob[n]));
  };
}
function firstFree(th, g, key = "spot") {
  const taken = new Set([...rt(th).riders].filter((o) => o !== g).map((o) => o.use?.[key]));
  let i = 0;
  while (taken.has(i)) i++;
  return i;
}

// ---- (for tests) what a guest did on his last whole go
const guestLogs = {};
let watching = false;
function note(th, def, g) {
  if (!watching) return;
  const u = g.use;
  const L = (u.log ??= { id: th.id, phases: [], poses: {}, big: 0, top: 0, walls: {}, last: undefined });
  const p = g.pos;
  if (L.phases[L.phases.length - 1] !== u.phase) L.phases.push(u.phase);
  L.poses[g.pose] = 1;
  if (L.last) L.big = Math.max(L.big, Math.sqrt(dist2(p, L.last)));
  L.last = { ...p };
  L.top = Math.max(L.top, p.y - th.y);
  for (const up of [0.7, 1.4]) {
    try {
      const b = OW().getBlock({ x: Math.floor(p.x), y: Math.floor(p.y + up), z: Math.floor(p.z) });
      if (b && !b.isAir && !/stairs|ride_sign/.test(b.typeId)) L.walls[`${b.typeId} ${u.phase}`] = Object.values(toLocal(th, p)).map(r3);
    } catch {}
  }
}
function home(th, def, g) {
  if (!backToEntrance(th, def, g)) return false;
  if (g.use?.log) guestLogs[def.key] = g.use.log;
  return true;
}

// ================================================================================== the snowman yard
const LOOK = ["hat", "nose", "scarf", "arms"];
const NAMES = [SAYS.hats, SAYS.noses, SAYS.scarves, SAYS.arms];
const snowOf = (th) => (th.snow ??= { work: [0, 0, 0, 0, 0], men: [] });
const randomLook = () => YARD.most.map((n) => randInt(1, n));
const yardRt = (th) => (rt(th).yard ??= { hops: [], party: 0, tune: 0, chat: now() + 200, small: YARD.guests.map(() => ({ stage: 0 })) });
function dress(e, look) {
  LOOK.forEach((k, i) => setProp(e, k, look[i]));
}
const manProps = (m) => ({ "park:stage": 3, "park:hat": m[1], "park:nose": m[2], "park:scarf": m[3], "park:arms": m[4], "park:dance": m[5], "park:mood": 1 });
const workProps = (w) => ({ "park:stage": w[0], "park:hat": w[1], "park:nose": w[2], "park:scarf": w[3], "park:arms": w[4], "park:mood": 0 });
const named = (th, name) => mobsOf(th, IDS.snowman).find((e) => e.hasTag(`park_m_${name}`));
const wordsOf = (nose) => (Math.random() < 0.4 ? SAYS.nose[nose - 1] : pick(SAYS.man));

function patWork(th, player) {
  const s = snowOf(th);
  const e = named(th, "work");
  if (!e || s.work[0] >= 3) return;
  s.work[0]++;
  setProp(e, "stage", s.work[0]);
  saveState();
  const at = P(th, YARD.work);
  puff({ ...at, y: at.y + s.work[0] * 0.8 });
  play(at, "puff", 1 + s.work[0] * 0.1);
  if (player) actionBar(player, SAYS.stage[s.work[0] - 1]);
}
function change(th, player, i) {
  const s = snowOf(th);
  if (s.work[0] < 3) return player && actionBar(player, SAYS.first);
  const e = named(th, "work");
  if (!e) return;
  s.work[i + 1] = (s.work[i + 1] % YARD.most[i]) + 1;
  setProp(e, LOOK[i], s.work[i + 1]);
  saveState();
  const at = P(th, YARD.work);
  play(at, "swap", 0.9 + s.work[i + 1] * 0.08);
  if (player) actionBar(player, `§e${NAMES[i][s.work[i + 1] - 1]}!`);
}
function wakeUp(th, player) {
  const s = snowOf(th);
  if (s.work[0] < 3) return player && actionBar(player, SAYS.first);
  const v = yardRt(th);
  const auto = randomLook();
  const look = s.work.slice(1).map((n, i) => n || auto[i]); // (what nobody chose he finds himself)
  const used = new Set(s.men.map((m) => m[0]));
  let spot = YARD.men.findIndex((_, i) => !used.has(i));
  if (spot < 0) {
    const old = s.men.shift();
    spot = old[0];
    const e = named(th, `man${spot}`);
    if (e) {
      puff({ ...e.location, y: e.location.y + 1.2 });
      e.remove();
    }
    if (player) player.sendMessage?.(SAYS.bye);
  }
  const m = [spot, ...look, randInt(0, YARD.DANCES - 1)];
  s.men.push(m);
  s.work = [0, 0, 0, 0, 0];
  saveState();
  const at = P(th, YARD.work);
  const e = spawnMob(th, IDS.snowman, `man${spot}`, YARD.work, 180, manProps(m));
  v.hops.push({ spot, e, k: 0 });
  const w = named(th, "work");
  if (w) {
    dress(w, [0, 0, 0, 0]);
    setProp(w, "stage", 0);
  }
  const words = Math.random() < 0.4 ? SAYS.nose[m[2] - 1] : pick(SAYS.wake);
  speak(e, words, 100);
  if (player) actionBar(player, SAYS.awake + words);
  play(at, "wake");
  particle(OW(), FX.heart, { ...at, y: at.y + 3.4 });
  puff({ ...at, y: at.y + 1 }, FX.confetti);
  v.party = now() + YARD.DANCE;
  v.tune = 0;
}
/** Everybody in the yard dances (on) or stands about. */
function mood(th, on) {
  for (const e of mobsOf(th, IDS.snowman)) if (e.getTags().some((t) => t.startsWith("park_m_man"))) setProp(e, "mood", on ? 2 : 1);
}
const BOOGIE = [1, 0, 1.26, 0, 1.5, 1.26, 1.5, 0, 1.68, 0, 1.5, 0, 1.26, 1.12, 1, 0]; // (the Snowman Boogie, a note every 4 ticks)
/** Which part of the snowman is this player pointing at? (touch screens: roughly where they look) */
function partOf(th, player) {
  try {
    const at = P(th, YARD.work);
    const h = player.getHeadLocation();
    const d = player.getViewDirection();
    const far2 = d.x * d.x + d.z * d.z;
    if (far2 < 0.02) return -1;
    const k = ((at.x - h.x) * d.x + (at.z - h.z) * d.z) / far2;
    const y = h.y + d.y * k - at.y;
    const side = Math.abs((at.x - h.x) * d.z - (at.z - h.z) * d.x) / Math.sqrt(far2);
    if (y > 2.95) return 0;
    if (y > 2.32) return 1;
    if (y > 1.98) return 2;
    return y > 1 && side > 0.5 ? 3 : -1;
  } catch {
    return -1;
  }
}
function tapYard(th, name, e, player) {
  if (name === "work") {
    if (snowOf(th).work[0] < 3) return patWork(th, player);
    const i = partOf(th, player);
    if (i >= 0) return change(th, player, i);
    play(e.location, "pop", 1.4);
    return actionBar(player, SAYS.belly);
  }
  if (name[0] === "c") return name === "c4" ? wakeUp(th, player) : change(th, player, Number(name[1]));
  const m = snowOf(th).men.find((q) => `man${q[0]}` === name);
  if (m) {
    speak(e, wordsOf(m[2]));
    setProp(e, "mood", 2);
    system.runTimeout(() => valid(e) && now() >= yardRt(th).party && setProp(e, "mood", 1), YARD.TALK);
    play(e.location, "pop", 1.3);
    return particle(OW(), FX.heart, { ...e.location, y: e.location.y + 3.3 });
  }
  puff({ ...e.location, y: e.location.y + 1 });
  play(e.location, "puff");
}

addBrain("snowman_yard", {
  start(th, def, g) {
    const spot = firstFree(th, g) % YARD.guests.length;
    const [x, , z] = YARD.guests[spot].stand;
    g.use = { phase: "in", spot, stage: 0, legs: [YARD.gate, [x, 1, YARD.aisle], [x, 1, z]], leg: 0 };
  },
  step(th, def, g) {
    const u = g.use;
    note(th, def, g);
    const T = now();
    const at = P(th, YARD.guests[u.spot].man);
    const e = u.phase === "in" || u.phase === "out" || u.phase === "home" ? undefined : named(th, `small${u.spot}`);
    switch (u.phase) {
      case "in":
        if (!legs(th, g, u)) return false;
        u.phase = "build";
        u.next = T + 12;
        face(g, yawTo(g.pos, at));
        return false;
      case "build":
        setPose(g, "climb");
        if (T < u.next) return false;
        if (u.stage === 0) {
          // (the one before him makes room)
          setProp(e, "stage", 0);
          setProp(e, "mood", 0);
          dress(e, [0, 0, 0, 0]);
        }
        if (u.stage < 3) {
          setProp(e, "stage", ++u.stage);
          yardRt(th).small[u.spot].stage = u.stage;
          puff({ ...at, y: at.y + u.stage * 0.5 });
          play(at, "puff", 1 + u.stage * 0.1);
          if (u.stage === 2) maybe(g, SAYS.builder, 0.6);
          u.next = T + randInt(...YARD.BUILD);
          return false;
        }
        dress(e, randomLook());
        play(at, "swap");
        u.phase = "wake";
        u.next = T + 24;
        setPose(g, "point");
        return false;
      case "wake":
        if (T < u.next) return false;
        setProp(e, "dance", randInt(0, YARD.DANCES - 1));
        setProp(e, "mood", 2);
        speak(e, pick(SAYS.wake), 60);
        play(at, "pop");
        setPose(g, "happy");
        u.phase = "glad";
        u.next = T + 60;
        return false;
      case "glad":
        if (T < u.next) return false;
        setProp(e, "mood", 1);
        u.phase = "out";
        setLegs(u, [[YARD.guests[u.spot].stand[0], 1, YARD.aisle], YARD.gate]);
        return false;
      case "out":
        if (legs(th, g, u)) u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop() {},
  tick(th, def, T) {
    const v = yardRt(th);
    for (const h of [...v.hops]) {
      // the new one hops to his place, turning round once
      const k = ++h.k / YARD.HOP;
      const [a, b] = [YARD.work, YARD.men[h.spot]];
      if (!valid(h.e) || k >= 1) {
        v.hops.splice(v.hops.indexOf(h), 1);
        if (valid(h.e)) teleport(h.e, P(th, b), yawOf(th, 180));
        continue;
      }
      teleport(h.e, pt(th, lerp(a[0], b[0], k), 1 + 0.7 * Math.abs(Math.sin(k * 6 * Math.PI)), lerp(a[2], b[2], k)), yawOf(th, 180 + 360 * smooth(k)));
      if (h.k % 12 === 0) play(h.e.location, "puff", 1.3);
    }
    if (v.party) {
      if (v.tune === 0) mood(th, true);
      if (T % 4 === 0) {
        const n = BOOGIE[v.tune++ % BOOGIE.length];
        const mid = P(th, YARD.work);
        if (n) play(mid, "tune", n);
        if (v.tune % 2 === 0) play(mid, "drum");
      }
      if (T >= v.party) {
        v.party = 0;
        mood(th, false);
      }
    } else if (T >= v.chat) {
      v.chat = T + randInt(200, 420);
      const men = snowOf(th).men;
      if (men.length && playersAt(th, def, 3).length) {
        const m = pick(men);
        speak(named(th, `man${m[0]}`), wordsOf(m[2]));
      }
    }
  },
  setup(th) {
    const s = snowOf(th);
    const v = yardRt(th);
    keep(th, [
      ["work", IDS.snowman, YARD.work, 180, workProps(s.work)],
      ...YARD.choices.map((c, i) => [`c${i}`, IDS.choice, c, 180, { "park:kind": i }]),
      ...YARD.guests.map((q, i) => [`small${i}`, IDS.snowman, q.man, 180, { "park:size": YARD.SMALL }]),
      ...s.men.map((m) => [`man${m[0]}`, IDS.snowman, YARD.men[m[0]], 180, manProps(m)]),
    ]);
    for (const m of s.men) {
      // (the game was closed while he was hopping, or in the middle of a dance)
      const e = named(th, `man${m[0]}`);
      if (!e || v.hops.some((h) => h.spot === m[0])) continue;
      const to = P(th, YARD.men[m[0]]);
      if (dist2(e.location, to) > 0.05) teleport(e, to, yawOf(th, 180));
      if (!v.party && !talking.has(e.id)) setProp(e, "mood", 1);
    }
    for (let i = 0; i < SAYS.choices.length; i++) {
      const e = mobsOf(th, IDS.choice).find((q) => q.hasTag(`park_m_c${i}`));
      if (e && e.nameTag !== SAYS.choices[i]) e.nameTag = SAYS.choices[i];
    }
  },
});

// ================================================================================== Human Curling
const R = CURL.R;
const [HX, HZ] = CURL.hack;
const [GX, GZ] = CURL.goal;
const AHEAD = -90; // own yaw that looks down the ice
const curlNames = [...CURL.rack.map((_, n) => `pot${n}`), "arrow", "sweep0", "sweep1"];
const findCurl = finder(curlNames);
function curlRt(th) {
  const r = rt(th);
  r.curl ??= {
    pots: CURL.rack.map(([x, z], n) => ({ n, x, z, vx: 0, vz: 0, y: 1, spin: 0, mode: "home", g: null, p: undefined, aim: 0, power: 0.5, score: 9 })),
    on: false, count: -1, held: 0, cur: null, next: 0, thrown: 0, quiet: 0, ends: 0, slid: 0, bumps: 0, lastBump: 0, scores: [], again: new Map(),
    sweep: CURL.sweepers.map(([x, z]) => ({ x, z, busy: 0 })),
  };
  return r.curl;
}
const potSeat = (th, b) => ({ pos: pt(th, b.x, b.y + CURL.bench, b.z), yaw: yawOf(th, AHEAD + b.spin) });
const freePot = (v) => v.pots.find((b) => b.mode === "home" && !b.g && !b.p);
/** Push so that it slides this far. */
const speedFor = (far) => Math.sqrt(2 * CURL.SLOW * far);
const farFor = (power) => (power < 0.5 ? lerp(CURL.FAR[0], GX - HX, power * 2) : lerp(GX - HX, CURL.FAR[1], power * 2 - 1));
function readAim(th, b) {
  const { x, y } = b.p.getRotation();
  const [weak, mid, strong] = CURL.PITCH;
  const off = Math.sign(x - mid) * Math.max(0, Math.abs(x - mid) - CURL.EVEN); // (about level is just right)
  const power = off > 0 ? 0.5 * clamp(1 - off / (weak - mid - CURL.EVEN), 0, 1) : 0.5 + 0.5 * clamp(-off / (mid - strong - CURL.EVEN), 0, 1);
  b.aim += (clamp(norm(y - th.f * 90 - AHEAD), -CURL.TURN, CURL.TURN) - b.aim) * 0.3;
  b.power += (power - b.power) * 0.3;
}
const bar = (k) => "§a" + "|".repeat(Math.round(k * 20)) + "§8" + "|".repeat(20 - Math.round(k * 20)) + "§r";
function showArrow(th, v, b) {
  if (b) setProp(v.mob.arrow, "power", clamp(b.power, 0, 1));
  teleport(v.mob.arrow, pt(th, b ? b.x : HX, b ? 1.03 : -1, b ? b.z : HZ), yawOf(th, AHEAD + (b ? b.aim : 0)));
}
function launch(th, v, b) {
  const s = speedFor(farFor(b.power));
  const a = b.aim * DEG;
  b.vx = Math.cos(a) * s;
  b.vz = Math.sin(a) * s;
  b.mode = "slide";
  b.score = 9;
  b.passed = false;
  v.cur = null;
  v.next = now() + CURL.NEXT;
  v.thrown++;
  showArrow(th, v, undefined);
  play(pt(th, b.x, 1.5, b.z), "whoosh");
  puff(pt(th, b.x - 0.8, 1.3, b.z));
  if (b.p) actionBar(b.p, SAYS.go);
  if (b.g) maybe(b.g, SAYS.slide, 0.6);
}
function judge(th, v, b) {
  const d = Math.hypot(b.x - GX, b.z - GZ);
  let n = CURL.rings.findIndex((r) => d < r);
  if (n < 0) n = 4;
  if (n >= b.score) return; // (bumped, but no better)
  b.score = n;
  v.scores = [...v.scores, [b.n, n, r3(d), b.p ? 1 : 0]].slice(-12);
  const at = pt(th, b.x, 2.4, b.z);
  if (b.p) title(b.p, SAYS.score[n], SAYS.score_small[n], 36);
  if (b.g) say(b.g, SAYS.score[n].replace(/§./g, ""));
  if (n === 0) {
    puff(at, FX.confetti);
    puff({ ...at, y: at.y + 1 }, FX.confetti);
    play(at, "bullseye");
  } else if (n < 3) {
    puff(at, FX.confetti);
    play(at, "cheer");
  } else play(at, "pop");
}
function clink(th, v, a, b, hit) {
  if (hit < 0.35 || now() - v.lastBump < 5) return;
  v.lastBump = now();
  v.bumps++;
  const p = pt(th, (a.x + b.x) / 2, 1.7, (a.z + b.z) / 2);
  play(p, "clink", rand(0.9, 1.2));
  play(p, "bump");
  puff(p);
  for (const q of [a, b]) {
    if (q.g) maybe(q.g, SAYS.bump, 0.5);
    if (q.p) actionBar(q.p, `§e${pick(SAYS.bump)}`);
  }
}
/** The teapots on the ice: sliding, bumping, coming to rest. */
function stepIce(th, v) {
  const dt = 0.05;
  const [x0, x1, z0, z1] = CURL.box;
  const ice = v.pots.filter((b) => b.mode === "slide" || b.mode === "rest");
  for (const b of ice) {
    const s = Math.hypot(b.vx, b.vz);
    if (s === 0) continue;
    const k = Math.max(0, s - CURL.SLOW * dt) / s;
    b.x += b.vx * dt * (1 + k) * 0.5;
    b.z += b.vz * dt * (1 + k) * 0.5;
    b.vx *= k;
    b.vz *= k;
    b.spin = (b.spin + s * 1.1) % 360;
    if (b.x > HX + 2.2) b.passed = true;
  }
  for (let i = 0; i < ice.length; i++)
    for (let j = i + 1; j < ice.length; j++) {
      const a = ice[i], b = ice[j];
      let nx = b.x - a.x, nz = b.z - a.z;
      let d = Math.hypot(nx, nz);
      if (d >= 2 * R) continue;
      if (d < 1e-3) [nx, nz, d] = [1, 0, 1];
      nx /= d;
      nz /= d;
      const over = (2 * R - d + 0.001) / 2;
      a.x -= nx * over;
      a.z -= nz * over;
      b.x += nx * over;
      b.z += nz * over;
      const hit = (a.vx - b.vx) * nx + (a.vz - b.vz) * nz;
      if (hit <= 0) continue;
      const push = ((1 + CURL.BOUNCE) * hit) / 2;
      a.vx -= nx * push;
      a.vz -= nz * push;
      b.vx += nx * push;
      b.vz += nz * push;
      a.mode = b.mode = "slide";
      clink(th, v, a, b, hit);
    }
  for (const b of ice) {
    const lo = b.passed ? HX + 2 : x0 + R;
    if (b.x < lo || b.x > x1 - R) {
      b.x = clamp(b.x, lo, x1 - R);
      b.vx *= -CURL.WALL;
      if (Math.abs(b.vx) > 0.4) play(pt(th, b.x, 1.4, b.z), "bump");
    }
    if (b.z < z0 + R || b.z > z1 - R) {
      b.z = clamp(b.z, z0 + R, z1 - R);
      b.vz *= -CURL.WALL;
      if (Math.abs(b.vz) > 0.4) play(pt(th, b.x, 1.4, b.z), "bump");
    }
    if (b.mode === "slide" && b.vx === 0 && b.vz === 0) {
      b.mode = "rest";
      v.slid++;
      judge(th, v, b);
    }
  }
}
function moveTo(b, x, z, speed) {
  const d = Math.hypot(x - b.x, z - b.z);
  const s = speed / 20;
  if (d <= s) {
    b.x = x;
    b.z = z;
    return true;
  }
  b.x += ((x - b.x) / d) * s;
  b.z += ((z - b.z) / d) * s;
  return false;
}
function stepSweepers(th, v, T) {
  const fast = v.pots.filter((b) => b.mode === "slide" && Math.hypot(b.vx, b.vz) > 0.7 && b.x < 27).sort((a, b) => Math.hypot(b.vx, b.vz) - Math.hypot(a.vx, a.vz))[0];
  v.sweep.forEach((s, i) => {
    const side = i ? 1 : -1;
    let x, z, yaw;
    if (fast) {
      const n = Math.hypot(fast.vx, fast.vz);
      x = clamp(fast.x + (fast.vx / n) * 1.9, 1.5, 28.4);
      z = clamp(fast.z + (fast.vz / n) * 1.9 + side * 0.8, 2.4, 7.6);
      yaw = i ? 180 : 0; // (they look at each other, the brooms in the middle)
      if (T % 5 === 0) {
        play(pt(th, x, 1, z), "sweep", rand(0.9, 1.3));
      }
    } else {
      [x, z] = CURL.sweepers[i];
      yaw = i ? 180 : 0;
    }
    const ox = s.x, oz = s.z;
    moveTo(s, x, z, fast ? 9 : 3);
    const busy = fast ? 1 : 0;
    if (busy !== s.busy) {
      s.busy = busy;
      setProp(v.mob[`sweep${i}`], "busy", busy);
    }
    if (s.x !== ox || s.z !== oz || !v.still) teleport(v.mob[`sweep${i}`], pt(th, s.x, 1, s.z), yawOf(th, yaw));
  });
}
function endOfGame(th, v) {
  v.on = false;
  v.ends++;
  v.count = -1;
  for (const b of v.pots) {
    if (b.mode === "home") continue;
    const p = b.p;
    if (p) {
      eject(b.e, p);
      v.again.set(p.id, now() + AGAIN);
      const x = b.x;
      system.run(() => {
        try {
          if (valid(p) && !ridingOn(p)) p.teleport(pt(th, x, 1, CURL.front), { rotation: { x: 0, y: yawOf(th, 0) } });
        } catch {}
      });
    }
    b.p = undefined;
    b.mode = "back";
    if (b.g?.use) b.g.use.phase = "off";
  }
}
function curlTurn(th, v, T) {
  const seated = (b) => b.p || b.g?.use?.phase === "seated";
  if (!v.on) {
    const sitting = v.pots.filter((b) => b.mode === "home" && seated(b));
    if (!sitting.length) {
      v.count = -1;
      return;
    }
    if (v.count < 0) {
      v.count = CURL.WAIT;
      v.held = 0;
    }
    if (v.count > 0) return void v.count--;
    if ((v.pots.some((b) => b.g && !seated(b)) || v.pots.some((b) => b.mode === "back")) && v.held++ < CURL.HOLD) return;
    v.on = true;
    v.thrown = 0;
    v.quiet = 0;
    v.next = T;
  }
  const b = v.cur;
  if (!b) {
    if (T < v.next) return;
    const wait = v.pots.filter((q) => q.mode === "home" && seated(q));
    // one guest first (something to bump into), then the players, then the others
    const next = (v.thrown === 0 && wait.find((q) => q.g)) || wait.find((q) => q.p) || wait[0];
    if (next) {
      v.quiet = 0;
      v.cur = next;
      next.mode = "go";
      return;
    }
    v.quiet = v.pots.some((q) => q.mode === "slide") ? 0 : v.quiet + 1;
    if (v.quiet > CURL.END) endOfGame(th, v);
    return;
  }
  if (!b.p && !b.g) {
    // whoever sat in it got off: back with it
    b.mode = "back";
    v.cur = null;
    showArrow(th, v, undefined);
    return;
  }
  if (b.mode === "go") {
    if (!moveTo(b, HX, HZ, CURL.GO)) return;
    b.mode = "aim";
    b.t = T + (b.p ? CURL.AIM : CURL.AIM_GUEST);
    b.aim = 0;
    b.power = 0.5;
    b.want = [rand(-6, 6), rand(0.3, 0.72)];
    return;
  }
  const left = b.t - T;
  if (b.p) {
    readAim(th, b);
    const n = Math.ceil(left / 20);
    if (left % 4 === 0) actionBar(b.p, left > 60 ? `${SAYS.aim}\n${bar(b.power)}` : `${SAYS.count[3 - Math.max(1, n)]}  ${bar(b.power)}`);
    if (left === 60 || left === 40 || left === 20) play(pt(th, b.x, 2, b.z), "tick", 1 + (60 - left) / 100);
  } else {
    b.aim += (b.want[0] - b.aim) * 0.08;
    b.power += (b.want[1] - b.power) * 0.08;
  }
  showArrow(th, v, b);
  if (left <= 0) launch(th, v, b);
}

addBrain("curling", {
  start(th, def, g) {
    const spot = firstFree(th, g);
    g.use = { phase: "queue", spot, legs: [CURL.queue[spot % CURL.queue.length]], leg: 0 };
  },
  step(th, def, g) {
    const v = curlRt(th);
    const u = g.use;
    note(th, def, g);
    const b = u.b;
    if (b && b.g !== g && (u.phase === "walk" || u.phase === "in" || u.phase === "seated")) {
      // a player took our teapot: wait for another one
      u.b = undefined;
      u.hop = undefined;
      u.phase = u.phase === "walk" ? "queue" : "out";
      setLegs(u, [CURL.queue[u.spot % CURL.queue.length]]);
      u.x = b.x;
      return false;
    }
    switch (u.phase) {
      case "queue": {
        if (!legs(th, g, u)) return false;
        setPose(g, "stand");
        face(g, yawOf(th, AHEAD + 180));
        if (v.on || (v.count >= 0 && v.count < 16)) return false;
        const free = freePot(v);
        if (!free) return false;
        free.g = g;
        u.b = free;
        u.phase = "walk";
        setLegs(u, [[free.x, 1, CURL.front]]);
        return false;
      }
      case "walk":
        if (legs(th, g, u)) u.phase = "in";
        return false;
      case "in":
        if (!hop(th, g, u, [b.x, 1 + CURL.bench, b.z], 18, 1.7)) return false;
        u.phase = "seated";
        maybe(g, SAYS.slide, 0.3);
        return false;
      case "seated": {
        const s = potSeat(th, b);
        setPose(g, "ride");
        place(g, s.pos, s.yaw);
        return false;
      }
      case "off":
      case "out":
        u.x ??= b.x;
        if (!hop(th, g, u, [u.x, 1, CURL.front], 18, 1.4)) return false;
        if (b && b.g === g) b.g = null;
        u.b = undefined;
        if (u.phase === "out") {
          u.phase = "queue";
          u.x = undefined;
          return false;
        }
        u.phase = "along";
        setLegs(u, [[6.5, 1, 0.8]]);
        return false;
      case "along":
        if (legs(th, g, u)) u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop(th, def, g) {
    for (const b of curlRt(th).pots) if (b.g === g) b.g = null;
  },
  tick(th, def, T) {
    const v = curlRt(th);
    if (!findCurl(th, v)) return;
    for (const b of v.pots) {
      b.e = v.mob[`pot${b.n}`];
      const was = b.p;
      b.p = riderOf(b.e);
      if (b.p && !was) {
        actionBar(b.p, SAYS.sit);
        b.g = null; // (the guest who sat here looks for another one)
      }
      if (was && b.p?.id !== was.id) v.again.set(was.id, T + AGAIN);
      b.was = [b.x, b.z, b.y, b.spin];
    }
    curlTurn(th, v, T);
    stepIce(th, v);
    for (const b of v.pots) {
      if (b.mode === "back" && !b.g) {
        const [x, z] = CURL.rack[b.n];
        b.y = 1 + 0.3 * Math.abs(Math.sin(T * 0.45)); // (it trots home)
        if (moveTo(b, x, z, CURL.BACK)) {
          b.mode = "home";
          b.y = 1;
          b.spin = 0;
        }
      }
      if (!v.still || b.was[0] !== b.x || b.was[1] !== b.z || b.was[2] !== b.y || b.was[3] !== b.spin) {
        teleport(b.e, pt(th, b.x, b.y, b.z), yawOf(th, AHEAD));
        setProp(b.e, "spin", (b.spin % 360 + 360) % 360);
        if (b.mode === "slide" && T % 3 === 0) puff(pt(th, b.x - 0.7, 1.15, b.z), "park:steam");
      }
    }
    stepSweepers(th, v, T);
    v.still = true;
  },
  setup(th) {
    const v = curlRt(th);
    const made = keep(th, [
      ...v.pots.map((b) => [`pot${b.n}`, IDS.pot, [b.x, 1, b.z], AHEAD, { "park:colour": b.n }]),
      ["rings", IDS.rings, [GX, 1.005, GZ], 0, {}], ["arrow", IDS.arrow, [HX, -1, HZ], AHEAD, {}],
      ...CURL.sweepers.map(([x, z], i) => [`sweep${i}`, IDS.sweeper, [x, 1, z], i ? 180 : 0, {}]),
    ]);
    if (made.length) v.still = false;
  },
  cleanup(th) {
    const v = curlRt(th);
    for (const b of v.pots) if (valid(b.e) && riderOf(b.e)) eject(b.e, riderOf(b.e));
  },
});

// ================================================================================== the snow globe
const [MX, MY, MZ] = GLOBE.mid;
const RING = GLOBE.ring;
const DOOR = -90; // (the ring's angle at the door: 0 = +x, 90 = the back)
const STEP = (2.2 / 20 / RING) / DEG; // degrees a tick when a guest walks round the ring
const globeNames = ["flakes", ...Array.from({ length: GLOBE.seats }, (_, i) => `seat${i}`)];
const findGlobe = finder(globeNames);
const globeRt = (th) => (rt(th).globe ??= { H: 0, speed: 0, turn: 0, wild: 0, until: 0, last: now(), shakes: 0, on: new Map(), no: new Map(), flew: 0 });
const ringPt = (a, h, r = RING) => [MX + r * Math.cos(a * DEG), MY + h, MZ + r * Math.sin(a * DEG)];
const floating = (v) => v.H > 0.05;
function shake(th, player) {
  const v = globeRt(th);
  const T = now();
  v.wild = T < v.until ? Math.min(3, v.wild + 1) : 1;
  v.until = T + GLOBE.LAST[0] + GLOBE.LAST[1] * (v.wild - 1);
  v.last = T;
  v.shakes++;
  const at = pt(th, MX, MY + 2, MZ);
  play(at, "shake", 0.8 + v.wild * 0.2);
  play(at, "puff");
  for (let i = 0; i < v.wild * 2; i++) puff(P(th, ringPt(rand(0, 360), 0.4, 2.6)));
  if (player) actionBar(player, SAYS.shake[v.wild - 1]);
}
const to = (a, b, most) => a + clamp(b - a, -most, most);

addBrain("snow_globe", {
  start(th, def, g) {
    g.use = { phase: "in", spot: firstFree(th, g), legs: GLOBE.way, leg: 0, h: 0, a: DOOR, look: 0 };
  },
  step(th, def, g) {
    const v = globeRt(th);
    const u = g.use;
    note(th, def, g);
    const T = now();
    switch (u.phase) {
      case "in": {
        if (!legs(th, g, u)) return false;
        // a place as far from the others as can be (and not in the door)
        const others = [...rt(th).riders].filter((o) => o !== g && o.use?.goal !== undefined).map((o) => o.use.goal);
        const gap = (a) => Math.min(180, ...others.map((o) => Math.abs(norm(a - o))));
        const places = [0, 1, 2, 3, 4, 5].map((i) => DOOR + 45 + i * 54).sort((a, b) => gap(b) - gap(a));
        u.goal = places[0];
        u.phase = "ring";
        u.until = T + Math.round(rand(def.time[0], def.time[1]) * 20);
        return false;
      }
      case "ring":
      case "out": {
        const up = v.H * (0.5 + 0.1 * (u.spot % 6)) + (floating(v) ? 0.25 * Math.sin(T * 0.06 + u.spot * 1.7) * Math.min(1, v.H) : 0);
        u.h = to(u.h, Math.max(0, up), GLOBE.RISE * 1.2);
        if (u.h > 0.04 || floating(v)) {
          u.a += v.speed;
          if (u.goal !== undefined) u.goal += v.speed;
          if (u.phase === "out") u.goal = DOOR;
          u.look = norm((u.look || g.yaw) + 1.6);
          setPose(g, ["swim", "happy", "splash"][u.spot % 3]);
          place(g, P(th, ringPt(u.a, u.h)), u.look);
          if (T % 40 === u.spot) maybe(g, SAYS.floating, 0.18);
          return false;
        }
        if (u.h > 0) snowOn(g); // (just come down: the snow came down on him too)
        u.h = 0;
        u.look = 0;
        const off = norm(u.goal - u.a);
        if (Math.abs(off) > STEP) {
          u.a += Math.sign(off) * STEP;
          setPose(g, "walk");
          const p = P(th, ringPt(u.a, 0));
          place(g, p, yawTo(g.pos, p));
          return false;
        }
        if (u.phase === "out") {
          u.phase = "leave";
          setLegs(u, [...GLOBE.way].reverse());
          return false;
        }
        const p = P(th, ringPt(u.a, 0));
        place(g, p, yawTo(p, pt(th, MX, MY, MZ)));
        setPose(g, u.spot % 2 ? "look" : "happy");
        if (T >= u.until) {
          u.phase = "out";
          u.goal = DOOR;
        }
        return false;
      }
      case "leave":
        if (legs(th, g, u)) u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop() {},
  tap(th, def, player, block) {
    if (block.typeId !== IDS.base && block.typeId !== IDS.button) return false;
    if (player.isSneaking) return false; // (sneak and tap: how the globe is doing)
    shake(th, player);
    return true;
  },
  tick(th, def, T) {
    const v = globeRt(th);
    if (!findGlobe(th, v)) return;
    if (T % 2 === 0) watchFalls(th, def);
    const before = v.H;
    const want = T < v.until ? GLOBE.UP[v.wild - 1] : 0;
    v.H = to(v.H, want, want > v.H ? GLOBE.RISE : GLOBE.SINK);
    v.speed = GLOBE.SPIN * Math.min(1, v.H / 4);
    v.turn = (v.turn + v.speed) % 360;
    if (v.H !== before || v.H > 0 || !v.still) {
      setProp(v.mob.flakes, "up", v.H);
      setProp(v.mob.flakes, "turn", v.turn);
      v.still = true;
    }
    if (v.H > 0.1 && T % (8 - 2 * v.wild) === 0) puff(pt(th, MX, MY + 1.5 + Math.min(3, v.H * 0.6), MZ), FX.snow);
    if (v.H > 0.5 && T % 14 === 0) play(pt(th, MX, MY + 3, MZ), "twinkle", pick([1, 1.12, 1.26, 1.5]));
    // guests inside and nobody shakes it: it shakes itself
    if (T - v.last > GLOBE.AUTO + (v.until > v.last ? v.until - v.last : 0) && !floating(v) && [...rt(th).riders].some((g) => g.use?.phase === "ring" && Math.abs(norm(g.use.goal - g.use.a)) < 3)) {
      shake(th);
      if (Math.random() < 0.5) system.runTimeout(() => th.built && shake(th), 20);
    }
    // (first who got off, then who gets on: or a player who sneaks off is put back at once)
    for (const [i, f] of [...v.on]) {
      const seat = v.mob[`seat${i}`];
      if (T - f.t > 2 && riderOf(seat)?.id !== f.p.id) {
        // sneaked off: not again until the next shake
        v.on.delete(i);
        v.no.set(f.p.id, v.shakes);
        if (valid(f.p) && f.h > 1) floatDown(f.p);
        teleport(seat, pt(th, MX, MY, MZ), yawOf(th, 0));
        continue;
      }
      const up = v.H * (0.62 + 0.1 * i) + (floating(v) ? 0.25 * Math.sin(T * 0.06 + i) * Math.min(1, v.H) : 0);
      f.h = to(f.h, Math.max(0, up), GLOBE.RISE * 1.2);
      f.r = to(f.r, RING, 0.04);
      f.a += v.speed;
      const spot = P(th, ringPt(f.a, f.h, f.r));
      f.top = Math.max(f.top ?? 0, f.h);
      if (f.h < 0.05 && !floating(v)) {
        v.on.delete(i);
        eject(seat, f.p);
        system.run(() => {
          try {
            if (valid(f.p) && !ridingOn(f.p)) f.p.teleport(spot);
          } catch {}
        });
        teleport(seat, pt(th, MX, MY, MZ), yawOf(th, 0));
        continue;
      }
      teleport(seat, spot, f.yaw); // (always the way they looked when they took off: their view stays theirs)
    }
    // players inside float too
    if (v.H > 0.1 && T < v.until) {
      for (const p of playersAt(th, def, 0)) {
        if (ridingOn(p) || v.no.get(p.id) === v.shakes) continue;
        const q = toLocal(th, p.location);
        const r = Math.hypot(q.x - MX, q.z - MZ);
        if (r > GLOBE.INSIDE || q.y < MY - 0.3 || q.y > MY + 8) continue;
        const i = globeNames.slice(1).findIndex((_, n) => !v.on.has(n) && !riderOf(v.mob[`seat${n}`]));
        if (i < 0) break;
        const seat = v.mob[`seat${i}`];
        const yaw = p.getRotation().y;
        teleport(seat, p.location, yaw);
        let ok = false;
        try {
          ok = seat.getComponent("minecraft:rideable").addRider(p);
        } catch {}
        if (!ok) continue;
        v.on.set(i, { p, yaw, a: Math.atan2(q.z - MZ, q.x - MX) / DEG, r, h: Math.max(0, q.y - MY), t: T });
        v.flew++;
        actionBar(p, SAYS.float);
      }
    }
  },
  setup(th) {
    keep(th, [["flakes", IDS.flakes, GLOBE.mid, 0, {}], ...globeNames.slice(1).map((n) => [n, IDS.seat, GLOBE.mid, 0, {}])]);
  },
  cleanup(th) {
    const v = globeRt(th);
    for (const f of v.on.values()) floatDown(f.p);
    if (findGlobe(th, v)) for (const n of globeNames.slice(1)) if (riderOf(v.mob[n])) eject(v.mob[n], riderOf(v.mob[n]));
  },
});

// ================================================================================== Yeti Toss
const [YX, YY, YZ] = TOSS.at;
const tossNames = ["yeti", "basket", ...TOSS.seats.map((_, i) => `s${i}`)];
const findToss = finder(tossNames);
const heldY = (c, a) => YY + TOSS.shoulder - c - TOSS.arm * Math.cos(a * DEG) - TOSS.hang;
const heldZ = (a) => YZ - TOSS.arm * Math.sin(a * DEG);
const REST_Y = heldY(TOSS.SIT, TOSS.LOW), REST_Z = heldZ(TOSS.LOW);
function tossRt(th) {
  const r = rt(th);
  r.toss ??= {
    seats: TOSS.seats.map(() => null), riding: new Map(), again: new Map(), trip: null, k: 0, trips: 0, count: -1, held: 0,
    y: REST_Y, z: REST_Z, tops: [], log: null, chat: now() + 200,
  };
  return r.toss;
}
const tossSeat = (th, v, i) => {
  const [x, y, z, yaw] = TOSS.seats[i];
  return { pos: pt(th, YX + x, v.y + y, v.z + z), yaw: yawOf(th, yaw) };
};
function socks(v, c, a, look = 0, face0 = 0) {
  const e = v.mob.yeti;
  setProp(e, "crouch", clamp(c, 0, 4));
  setProp(e, "arm", clamp(a, -180, 180));
  setProp(e, "look", clamp(look, -90, 90));
  if (v.face !== face0) setProp(e, "face", (v.face = face0));
}
function hold(v, c, a, look = 0, face0 = 0) {
  v.y = heldY(c, a);
  v.z = heldZ(a);
  socks(v, c, a, look, face0);
}
/** What the players in the basket ask for: -1 gentle .. 1 wild (nobody there: Socks decides). */
function wish(v) {
  const asked = [...v.riding.values()].map((p) => {
    try {
      const x = p.getRotation().x;
      return x < 0 ? clamp(-x / 35, 0, 1) : -clamp(x / 25, 0, 1);
    } catch {
      return 0;
    }
  });
  return asked.length ? asked.reduce((a, b) => a + b, 0) / asked.length : rand(-0.6, 0.9);
}
const height = ([low, usual, wild], w) => (w < 0 ? lerp(usual, low, -w) : lerp(usual, wild, w));
const DUCK = 1.5; // how far he ducks when the basket flies over him
function* throwIt(th, v, side) {
  // he holds it low and waits for the word (side 1: in front of him, -1: behind his back)
  const T = TOSS;
  for (let k = 0; k < T.PAUSE; k++) {
    hold(v, T.DIP, side * T.LOW, 10);
    if (side > 0 && k % 4 === 0) for (const p of v.riding.values()) actionBar(p, `${SAYS.look}\n${bar((wish(v) + 1) / 2)}`);
    yield;
  }
  const w = wish(v);
  for (let k = 1; k <= T.SWING; k++) {
    const e = (k / T.SWING) ** 2;
    hold(v, lerp(T.DIP, 0, e), side * lerp(T.LOW, T.HIGH, e), 20);
    yield;
  }
  play(v.mob.basket.location, "throw");
  play(v.mob.yeti.location, "yeti", rand(0.9, 1.2));
  puff(v.mob.basket.location);
  return w;
}
function* fly(th, v, top, from, into) {
  const T = TOSS;
  const y0 = heldY(0, T.HIGH);
  const z0 = heldZ(from * T.HIGH), z1 = heldZ(into * T.HIGH);
  const n = Math.round((2 * Math.sqrt(2 * T.G * (top - y0))) / T.G);
  const s = (T.G * n) / 2;
  const over = from !== into;
  v.tops = [...v.tops, r3(top)].slice(-8);
  for (let k = 1; k <= n; k++) {
    v.y = y0 + s * k - (T.G * k * k) / 2;
    v.z = lerp(z0, z1, k / n);
    const f = k / n;
    const look = clamp(Math.atan2(v.y - 9, Math.max(1.5, Math.abs(v.z - YZ))) / DEG, -10, 70);
    if (!over) socks(v, 0, T.HIGH + 25 * Math.min(1, k / 8, (n - k) / 8), look);
    else {
      const duck = DUCK * smooth(f / 0.14) * (1 - smooth((f - 0.84) / 0.12));
      const oops = into < 0 && f > 0.3 && f < 0.93;
      socks(v, duck, lerp(from, into, smooth((f - 0.1) / 0.8)) * T.HIGH, oops ? 55 : 15, oops ? 1 : 0);
      if (into < 0 && k === Math.round(n * 0.32)) {
        for (const p of v.riding.values()) actionBar(p, SAYS.oops);
        speak(v.mob.yeti, SAYS.yeti_oops, 40);
        play(v.mob.yeti.location, "oops");
      }
    }
    if (k === Math.round(n * 0.45)) for (const g of v.seats) if (g?.use?.phase === "seated") maybe(g, SAYS.fly, 0.35);
    yield;
  }
}
function* caught(th, v, side) {
  const T = TOSS;
  play(v.mob.basket.location, "land");
  puff(v.mob.basket.location);
  for (let k = 1; k <= T.CATCH; k++) {
    const e = 1 - (1 - k / T.CATCH) ** 2;
    hold(v, lerp(0, T.DIP, e), side * lerp(T.HIGH, T.LOW, e), 10);
    yield;
  }
}
function* wholeTrip(th, v) {
  const T = TOSS;
  for (let k = 1; k <= T.LIFT; k++) {
    hold(v, lerp(T.SIT, T.DIP, smooth(k / T.LIFT)), T.LOW, 0);
    yield;
  }
  for (let i = 0; i < 2; i++) {
    const w = yield* throwIt(th, v, 1);
    const n = w < -0.33 ? 0 : w > 0.5 ? 2 : 1;
    for (const p of v.riding.values()) actionBar(p, SAYS.threw[n]);
    if (i === 0) speak(v.mob.yeti, pick(SAYS.yeti), 40);
    yield* fly(th, v, height(T.UP, w), 1, 1);
    yield* caught(th, v, 1);
  }
  // the third time he pretends to miss
  const w = yield* throwIt(th, v, 1);
  yield* fly(th, v, height(T.OVER, w), 1, -1);
  yield* caught(th, v, -1);
  for (const p of v.riding.values()) actionBar(p, SAYS.tada);
  speak(v.mob.yeti, SAYS.yeti_tada, 60);
  play(v.mob.yeti.location, "tada");
  puff({ ...v.mob.yeti.location, y: v.mob.yeti.location.y + 9 }, FX.confetti);
  for (let k = 0; k < T.LAUGH; k++) {
    hold(v, T.DIP + 0.35 * Math.sin(k * 0.55) * Math.min(1, k / 8, (T.LAUGH - 1 - k) / 8), -T.LOW, 0);
    yield;
  }
  yield* throwIt(th, v, -1);
  yield* fly(th, v, T.BACK, -1, 1);
  yield* caught(th, v, 1);
  for (let k = 1; k <= T.DOWN; k++) {
    hold(v, lerp(T.DIP, T.SIT, smooth(k / T.DOWN)), T.LOW, 0);
    yield;
  }
}
function moveBasket(th, v, everyone) {
  teleport(v.mob.basket, pt(th, YX, v.y, v.z), yawOf(th, 0));
  for (let i = 0; i < TOSS.seats.length; i++) {
    if (!everyone && !v.riding.has(i)) continue;
    const s = tossSeat(th, v, i);
    teleport(v.mob[`s${i}`], s.pos, s.yaw);
  }
}
function settle(th, v) {
  hold(v, TOSS.SIT, TOSS.LOW);
  setProp(v.mob.yeti, "busy", 0);
  teleport(v.mob.yeti, P(th, TOSS.at), yawOf(th, 0));
  moveBasket(th, v, true);
  v.still = true;
}
function endToss(th, v) {
  v.trip = null;
  v.trips++;
  for (const [i, p] of v.riding) {
    eject(v.mob[`s${i}`], p);
    v.again.set(p.id, now() + AGAIN);
    system.run(() => {
      try {
        if (valid(p) && !ridingOn(p)) p.teleport(P(th, TOSS.platform), { rotation: { x: 0, y: yawOf(th, 0) } });
      } catch {}
    });
    actionBar(p, SAYS.bye_toss);
  }
  v.riding = new Map();
  settle(th, v);
}
const lastToss = {}; // (for tests) the last trip: [tick, basket y, z, crouch, arm] and where a player was
const seatedOn = (v) => v.seats.filter((g) => g?.use?.phase === "seated").length;
const freeTossSeat = (v, players) => v.seats.findIndex((g, i) => !g && !players.has(i));

addBrain("yeti_toss", {
  start(th, def, g) {
    const spot = firstFree(th, g);
    g.use = { phase: "queue", spot, seat: -1, legs: [TOSS.queue[spot % TOSS.queue.length]], leg: 0 };
  },
  step(th, def, g) {
    const v = tossRt(th);
    const u = g.use;
    note(th, def, g);
    const requeue = () => {
      if (v.seats[u.seat] === g) v.seats[u.seat] = null;
      u.seat = -1;
      u.phase = "queue";
      setLegs(u, [TOSS.queue[u.spot % TOSS.queue.length]]);
    };
    switch (u.phase) {
      case "queue": {
        if (!legs(th, g, u)) return false;
        setPose(g, "stand");
        face(g, yawOf(th, 0));
        if (v.trip || (v.count >= 0 && v.count < 30) || !findToss(th, v)) return false;
        const players = new Set(v.mob ? TOSS.seats.map((_, i) => i).filter((i) => riderOf(v.mob[`s${i}`])) : []);
        const i = freeTossSeat(v, players);
        if (i < 0) return false;
        v.seats[i] = g;
        u.seat = i;
        u.phase = "walk";
        setLegs(u, [TOSS.hop]);
        return false;
      }
      case "walk":
        if (v.trip || v.seats[u.seat] !== g) requeue();
        else if (legs(th, g, u)) u.phase = "in";
        return false;
      case "in": {
        const [x, y, z, yaw] = TOSS.seats[u.seat];
        if (!hop(th, g, u, [YX + x, REST_Y + y, REST_Z + z], 18, 1.5)) return false;
        if (v.trip || v.seats[u.seat] !== g) {
          u.phase = "out"; // (it left without him, or somebody sits there)
          return false;
        }
        u.phase = "seated";
        face(g, yawOf(th, yaw));
        setPose(g, "ride");
        return false;
      }
      case "seated": {
        if (v.seats[u.seat] !== g) {
          u.phase = "out";
          return false;
        }
        const s = tossSeat(th, v, u.seat);
        setPose(g, "ride");
        place(g, s.pos, s.yaw);
        if (!v.trip && u.flew) {
          u.phase = "off";
          snowOn(g);
        }
        else if (v.trip) u.flew = true;
        return false;
      }
      case "out":
      case "off":
        if (!hop(th, g, u, TOSS.hop, 18, 1.5)) return false;
        if (u.phase === "out") requeue();
        else {
          v.seats[u.seat] = null;
          u.phase = "back";
          setLegs(u, [TOSS.platform]);
        }
        return false;
      case "back":
        if (legs(th, g, u)) u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop(th, def, g) {
    const v = tossRt(th);
    v.seats.forEach((o, i) => o === g && (v.seats[i] = null));
  },
  tick(th, def, T) {
    const v = tossRt(th);
    if (!findToss(th, v)) return;
    if (T % 2 === 0) watchFalls(th, def);
    if (v.trip) {
      const done = v.trip.next().done;
      v.k++;
      for (const [i, p] of [...v.riding]) {
        if (valid(p) && riderOf(v.mob[`s${i}`])?.id === p.id) continue;
        v.riding.delete(i); // got off on the way
        if (!valid(p)) continue;
        v.again.set(p.id, T + AGAIN);
        if (p.location.y - th.y > SAFE_FALL) floatDown(p);
      }
      moveBasket(th, v, false);
      if (v.log) {
        const [i, p] = [...v.riding][0] ?? [];
        const l = p && toLocal(th, p.location);
        v.log.rows.push([v.k, r3(v.y), r3(v.z), l ? r3(l.x) : 0, l ? r3(l.y) : 0, l ? r3(l.z) : 0, i ?? -1]);
      }
      if (done) {
        if (v.log) lastToss[th.id] = v.log;
        endToss(th, v);
      }
      return;
    }
    if (!v.still) settle(th, v);
    if (T % 4 !== 0) return;
    const players = new Map();
    for (let i = 0; i < TOSS.seats.length; i++) {
      const p = riderOf(v.mob[`s${i}`]);
      if (p) players.set(i, p);
      if (p && v.seats[i]) v.seats[i] = null; // (the guest who sat here finds another place)
    }
    if (!seatedOn(v) && !players.size) {
      v.count = -1;
      if (T >= v.chat) {
        v.chat = T + randInt(300, 600);
        if (playersAt(th, def, 6).length) speak(v.mob.yeti, pick(SAYS.yeti_idle));
      }
      return;
    }
    if (v.count < 0) {
      v.count = TOSS.WAIT;
      v.held = 0;
      for (const p of players.values()) actionBar(p, SAYS.onb);
    }
    v.count = Math.max(0, v.count - 4);
    if (v.count > 0) return;
    if (v.seats.some((g) => g && g.use?.phase !== "seated") && v.held < TOSS.HOLD) return void (v.held += 4);
    v.riding = players;
    v.k = 0;
    v.count = -1;
    v.still = false;
    v.tops = [];
    v.log = { rows: [] };
    setProp(v.mob.yeti, "busy", 1);
    v.trip = wholeTrip(th, v);
  },
  setup(th) {
    const v = tossRt(th);
    const made = keep(th, [
      ["yeti", IDS.yeti, TOSS.at, 0, {}], ["basket", IDS.basket, [YX, REST_Y, REST_Z], 0, {}],
      ...TOSS.seats.map(([x, y, z, yaw], i) => [`s${i}`, IDS.seat, [YX + x, REST_Y + y, REST_Z + z], yaw, {}]),
    ]);
    if (made.length) v.mob = undefined;
  },
  cleanup(th) {
    const v = tossRt(th);
    if (!findToss(th, v)) return;
    for (let i = 0; i < TOSS.seats.length; i++) {
      const p = riderOf(v.mob[`s${i}`]);
      if (!p) continue;
      eject(v.mob[`s${i}`], p);
      floatDown(p);
    }
  },
});

// ================================================================================== taps on our mobs
const thingOf = (e) => {
  const tag = e.getTags().find((t) => t.startsWith("park_t"));
  return tag && thingById(Number(tag.slice(6)));
};
const lastTap = new Map(); // mob id -> tick (a tap can come in more than one way at once)
function tapped(e, player) {
  if (!valid(e) || player?.typeId !== "minecraft:player") return;
  if (e.typeId !== IDS.snowman && e.typeId !== IDS.choice && e.typeId !== IDS.village) return;
  if (now() - (lastTap.get(e.id) ?? -100) < 5) return;
  lastTap.set(e.id, now());
  try {
    const th = thingOf(e);
    if (!th?.built) return;
    if (e.typeId === IDS.village) return shake(th, player);
    tapYard(th, e.getTags().find((t) => t.startsWith("park_m_")).slice(7), e, player);
  } catch (err) {
    console.warn(`[park] winter play tap: ${err}`);
  }
}
world.afterEvents.playerInteractWithEntity.subscribe((ev) => tapped(ev.target, ev.player));
world.afterEvents.entityHitEntity.subscribe((ev) => tapped(ev.hitEntity, ev.damagingEntity));
world.afterEvents.dataDrivenEntityTrigger.subscribe((ev) => {
  if (ev.eventId !== TAPPED) return;
  const e = ev.entity;
  system.run(() => {
    if (!valid(e)) return;
    const near = world.getAllPlayers().filter((p) => p.dimension.id === e.dimension.id).sort((a, b) => dist2(a.location, e.location) - dist2(b.location, e.location))[0];
    tapped(e, near);
  });
});
// a ride that is moving can't be got into (and not again at once after a ride)
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const e = ev.target;
  if (e.typeId !== IDS.seat && e.typeId !== IDS.pot) return;
  const p = ev.player;
  const th = thingOf(e);
  if (!th) return;
  let v, words;
  if (e.typeId === IDS.pot) {
    v = rt(th).curl;
    const b = v?.pots.find((q) => q.e?.id === e.id);
    if (b && b.mode !== "home") words = SAYS.busy;
  } else {
    v = rt(th).toss;
    if (!v) return void (ev.cancel = true); // (the globe's seats: nobody gets on those by hand)
    if (v.trip) words = SAYS.busy_toss;
  }
  if (!words && now() >= (v?.again.get(p.id) ?? 0)) return;
  ev.cancel = true;
  if (words) system.run(() => actionBar(p, words));
});
system.runInterval(() => {
  if (parkActive()) hushMobs();
  brushOff();
}, 10);

// ================================================================================== for tests
// wplay <id>: a ride's state now
addDebugCommand("wplay", (player, words) => {
  const th = thingById(Number(words[0]));
  const def = th && defOf(th);
  const r = th && rt(th);
  if (def?.brain === "snowman_yard") return reply({ ...snowOf(th), party: r.yard?.party ?? 0, hops: r.yard?.hops.length ?? 0, small: r.yard?.small.map((s) => s.stage) });
  if (def?.brain === "curling") {
    const v = curlRt(th);
    findCurl(th, v);
    return reply({
      on: v.on, count: v.count, cur: v.cur?.n ?? -1, ends: v.ends, slid: v.slid, bumps: v.bumps, scores: v.scores,
      pots: v.pots.map((b) => [r3(b.x), r3(b.z), b.mode, b.p ? "player" : b.g ? b.g.use?.phase : "", r3(b.aim), r3(b.power), v.mob[`pot${b.n}`]?.id ?? null]),
      sweep: v.sweep.map((s) => [r3(s.x), r3(s.z), s.busy]),
    });
  }
  if (def?.brain === "snow_globe") {
    const v = globeRt(th);
    return reply({ H: r3(v.H), wild: v.wild, shakes: v.shakes, flew: v.flew, turn: r3(v.turn), on: [...v.on.values()].map((f) => [f.p.name, r3(f.h), r3(f.a), r3(f.r)]), guests: [...r.riders].map((g) => [g.use?.phase, r3(g.use?.h ?? 0)]) });
  }
  if (def?.brain === "yeti_toss") {
    const v = tossRt(th);
    findToss(th, v);
    return reply({ go: !!v.trip, k: v.k, trips: v.trips, count: v.count, y: r3(v.y), z: r3(v.z), tops: v.tops, riding: [...v.riding.keys()], seats: v.seats.map((g) => (g ? g.use?.phase ?? "?" : 0)), mobs: TOSS.seats.map((_, i) => v.mob[`s${i}`]?.id ?? null) });
  }
  reply(null);
});
// wpguest <key>: a guest's last whole go;  wpwatch on|off: keep such logs
addDebugCommand("wpwatch", (player, words) => reply((watching = words[0] === "on")));
addDebugCommand("wpguest", (player, words) => {
  const L = guestLogs[words[0]];
  reply(L ? { ...L, last: undefined, end: L.last } : null);
});
// wptoss <id> <from> <n>: the last trip of the basket, tick by tick
addDebugCommand("wptoss", (player, words) => {
  const L = lastToss[words[0]];
  const from = Number(words[1]) || 0;
  reply(L ? { n: L.rows.length, rows: L.rows.slice(from, from + (Number(words[2]) || 0)) } : null);
});
