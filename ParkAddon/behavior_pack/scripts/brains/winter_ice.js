// The two ice rides (tools/park/things/winter_ice.py): what happens on them.
//
//   "ice_fishing"  Penguin Fishing Holes. Every hole is used by one player or one guest at a time. The hole's rod is the mob to tap
//                  (its float dips: tap!); what comes up is a mob of its own for a moment. What a player has found is saved on the
//                  player (POND.KEY): { got: [kinds], prize: 1 }. A player may sit on the stool (a seat nobody can see) or stand.
//   "disco_rink"   Penguin Disco Rink. Everybody who goes round by himself (the five dancing penguins, the leader, guests) is a
//                  "looper": an angle and a lane round the stage. Players sit in giant skates ("boots") that keep their momentum and
//                  are pulled toward where the player looks. The conga line follows the leader's own trail, tick by tick.
//
// All sums are in the thing's own squares (x across, z to the back); pt and yawOf turn them into the world.
// The lights are one mob whose spots grow and fade by themselves, slowly (winter_ice_models.py): the script never touches them.
import { system, world, ItemStack } from "@minecraft/server";
import { OW, playersNow, pick, rand, randInt, particle, sound, actionBar, title, tell, turn, dist2, giveItem, ding, loadP, saveP } from "../util.js";
import { defOf, thingById } from "../state.js";
import { pt, yawOf, rectOf } from "../build.js";
import { setPose, say, glide, place, face } from "../people.js";
import { addBrain, rt, spawnMob, mobsOf, backToEntrance } from "../rides.js";
import { hooks } from "../guests.js";
import { addBucks, W } from "../winter.js";
import { addDebugCommand, reply } from "../commands.js";
import { IDS, FX, TAPPED, SOUNDS, SAYS, POND, RINK, TUNES, BASS, TUNE_NAMES } from "../winter_ice_table.js";

const now = () => system.currentTick;
const DEG = Math.PI / 180;
const WALK = 3; // guests walk this fast on a ride
const AGAIN = 30; // ticks after getting off before a player can get on again
const r3 = (n) => Math.round(n * 1000) / 1000;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const lerp = (a, b, k) => a + (b - a) * k;
const norm = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
const fillIn = (text, more) => text.replace(/\{(\w+)\}/g, (_, k) => more[k]);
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
const putOn = (seat, p) => {
  try {
    return seat.getComponent("minecraft:rideable").addRider(p);
  } catch {
    return false;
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
const play = (where, name, up = 1, loud = 1) => sound(OW(), SOUNDS[name][0], where, { pitch: SOUNDS[name][1] * up, volume: SOUNDS[name][2] * loud });
const puff = (where, id = FX.puff) => particle(OW(), id, where);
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
function playersAt(th, def, grow = 2) {
  const r = rectOf(th, def, grow);
  return playersNow().filter(({ l }) => l.x >= r.x0 && l.x < r.x1 + 1 && l.z >= r.z0 && l.z < r.z1 + 1 && l.y >= th.y - 2 && l.y <= th.y + def.high + 6).map(({ p }) => p);
}
/** A mob says something for a while (words over its head). */
const talking = new Map(); // mob id -> { e, until }
function speak(e, text, ticks = 50) {
  if (!valid(e)) return;
  try {
    e.nameTag = text;
    talking.set(e.id, { e, until: now() + ticks });
  } catch {}
}
system.runInterval(() => {
  for (const [id, t] of talking) {
    if (now() < t.until) continue;
    talking.delete(id);
    try {
      if (valid(t.e)) t.e.nameTag = "";
    } catch {}
  }
}, 10);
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
function hop(th, g, u, to, ticks = 14, high = 0.5) {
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
/** Keep exactly the mobs a ride should have: wants = [[name, id, at, yaw, props]]; any other mob of the ride that `extra` does not know goes. */
function keep(th, wants, extra = () => false) {
  const have = mobsOf(th);
  const mine = new Set();
  for (const [name, id, at, yaw, props] of wants) {
    const e = have.find((q) => q.typeId === id && q.hasTag(`park_m_${name}`));
    if (e) mine.add(e.id);
    else spawnMob(th, id, name, at, yaw, props);
  }
  for (const e of have) if (!mine.has(e.id) && !extra(e)) kill(e);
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

// ---- (for tests) what a guest did on his last whole go
const guestLogs = {};
let watching = false;
function note(th, g) {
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
      if (b && !b.isAir && !/ride_sign|fish_stool/.test(b.typeId)) L.walls[`${b.typeId} ${u.phase}`] = Object.values(toLocal(th, p)).map(r3);
    } catch {}
  }
}
function home(th, def, g) {
  if (!backToEntrance(th, def, g)) return false;
  if (g.use?.log) guestLogs[def.key] = g.use.log;
  return true;
}

// ================================================================================== Penguin Fishing Holes
const KINDS = POND.kinds;
const KING = KINDS - 1;
const COMMON = Array.from({ length: KING }, (_, k) => k); // (all but the King Fish)
const HOLES = POND.holes.map((_, i) => i);
const LEFT = (i) => i < HOLES.length / 2; // (these look to -x, the others to +x)
const HELPERS = ["pip", "pop"];
const pondNames = [...HOLES.flatMap((i) => [`rod${i}`, `seat${i}`]), ...HELPERS, "captain"];
const findPond = finder(pondNames);
const stoolAt = (i) => [POND.stools[i][0], 1 + POND.bench, POND.stools[i][1]];
const besideStool = (i) => [POND.aisle, 1, POND.stools[i][1]];
function pondRt(th) {
  return (rt(th).pond ??= {
    holes: HOLES.map((i) => ({ i, g: null, p: undefined, sit: false, mode: "idle", t: 0, miss: 0, c: undefined, state: -1, tag: undefined })),
    helpers: POND.lanes.map((x, s) => ({ x, z: POND.holes[1][1], s, goal: 1, next: 0, do: -1, joy: 0, yaw: 0 })), again: new Map(), caught: 0, missed: 0, chat: now() + 200,
  });
}
const holePt = (th, i, y = 1) => pt(th, POND.holes[i][0], y, POND.holes[i][1]);
function setRod(v, h, state) {
  if (h.state === state) return;
  h.state = state;
  setProp(v.mob?.[`rod${h.i}`], "state", state);
}
function tagRod(v, h, words) {
  if (h.tag === words) return;
  h.tag = words;
  try {
    v.mob[`rod${h.i}`].nameTag = words;
  } catch {}
}
const recordOf = (player) => {
  const r = loadP(player, POND.KEY, {});
  return { got: Array.isArray(r.got) ? r.got : [], prize: r.prize ? 1 : 0 };
};
/** What comes up next: mostly something new; the King Fish only when all the others were found. */
function nextKind(got) {
  const left = COMMON.filter((k) => !got.includes(k));
  if (!left.length && !got.includes(KING)) return KING;
  if (left.length && (got.length < POND.SURE || Math.random() < POND.NEW)) return pick(left);
  return pick(got);
}
/** Something hangs over the hole for everybody to see. */
function showCatch(th, h, kind) {
  dropCatch(h);
  const e = spawnMob(th, IDS.catch, `catch${h.i}`, [POND.holes[h.i][0], 0.7, POND.holes[h.i][1]], LEFT(h.i) ? -90 : 90, { "park:kind": kind });
  h.c = { e, k: 0, kind };
  try {
    e.nameTag = `§e${SAYS.short[kind]}`;
  } catch {}
  puff(holePt(th, h.i, 1.05), FX.drops);
  play(holePt(th, h.i), "plop");
  play(holePt(th, h.i), "land");
}
function dropCatch(h) {
  if (!h.c) return;
  if (valid(h.c.e)) puff(h.c.e.location, FX.drops);
  kill(h.c.e);
  h.c = undefined;
}
function moveCatch(th, h) {
  const c = h.c;
  if (!c || c.k >= 14) return;
  const k = ++c.k / 14;
  const side = LEFT(h.i) ? 1 : -1;
  teleport(c.e, pt(th, POND.holes[h.i][0] + side * 0.35 * k, 0.7 + 1.75 * k + 1.2 * k * (1 - k), POND.holes[h.i][1]), yawOf(th, side * -90));
}
function castLine(th, v, h, ticks) {
  h.mode = "wait";
  h.t = now() + ticks;
  setRod(v, h, 1);
  play(holePt(th, h.i), "cast");
  puff(holePt(th, h.i, 1.05), FX.drops);
}
function dip(th, v, h, ticks) {
  h.mode = "dip";
  h.t = now() + ticks;
  setRod(v, h, 2);
  tagRod(v, h, SAYS.pull);
  play(holePt(th, h.i), "bite");
  play(holePt(th, h.i), "plop");
  puff(holePt(th, h.i, 1.05), FX.drops);
}
function rest(v, h) {
  h.mode = "idle";
  h.p = undefined;
  h.sit = false;
  h.miss = 0;
  dropCatch(h);
  setRod(v, h, 0);
}
/** A player starts at a hole. -> false if somebody else plays there */
function beginFishing(th, v, h, player, sit = false) {
  if (h.p && h.p.id !== player.id) return false;
  if (h.p) {
    h.sit = h.sit || sit;
    return true;
  }
  for (const o of v.holes) if (o.p?.id === player.id) rest(v, o);
  // (a guest who sits here lets the player have a go)
  if (h.g) {
    dropCatch(h);
    say(h.g, pick(SAYS.guest_moved));
    h.g = null;
  }
  Object.assign(h, { p: player, sit, miss: 0, t0: now() });
  castLine(th, v, h, randInt(...POND.FIRST));
  actionBar(player, sit ? SAYS.sat : SAYS.cast);
  return true;
}
function sitDown(th, v, i, player) {
  const h = v.holes[i];
  if (h.p && h.p.id !== player.id) return actionBar(player, SAYS.busy);
  if (ridingOn(player) || !beginFishing(th, v, h, player)) return;
  if (putOn(v.mob[`seat${i}`], player)) {
    h.sit = true;
    h.t0 = now();
    actionBar(player, SAYS.sat);
  }
}
/** A tap on a hole or its rod: begin, or pull. */
function tapHole(th, v, i, player) {
  const h = v.holes[i];
  const T = now();
  if (h.p && h.p.id !== player.id) return actionBar(player, SAYS.busy);
  if (!h.p) return void beginFishing(th, v, h, player);
  if (h.mode === "dip" || (h.mode === "wait" && T - (h.missedAt ?? -100) <= POND.LATE)) return landIt(th, v, h, player);
  if (h.mode === "wait") {
    actionBar(player, SAYS.wait);
    play(holePt(th, i), "early");
  }
}
function landIt(th, v, h, player) {
  const rec = recordOf(player);
  const kind = nextKind(rec.got);
  const fresh = !rec.got.includes(kind);
  h.mode = "show";
  h.t = now() + POND.SHOW;
  h.miss = 0;
  h.missedAt = undefined;
  setRod(v, h, 0);
  showCatch(th, h, kind);
  v.caught++;
  if (fresh) {
    rec.got.push(kind);
    saveP(player, POND.KEY, rec);
  }
  const count = { n: rec.got.length, all: KINDS };
  title(player, `§e§l${SAYS.short[kind]}!`, SAYS.what[kind], 36);
  actionBar(player, fillIn(fresh ? SAYS.new : SAYS.again, count));
  play(holePt(th, h.i), fresh ? "new" : "got");
  if (fresh) puff(holePt(th, h.i, 2.6), FX.confetti);
  const helper = v.helpers[LEFT(h.i) ? 0 : 1];
  helper.joy = now() + 40;
  speak(v.mob[HELPERS[helper.s]], pick(SAYS.cheers), 40);
  if (rec.got.length >= KINDS && !rec.prize) {
    saveP(player, POND.KEY, { ...rec, prize: 1 }); // (first noted, then given: never twice)
    system.runTimeout(() => valid(player) && givePrize(th, v, player), 40);
  } else if (fresh && rec.got.length === KINDS - 1) tell(player, SAYS.king_next);
}
function givePrize(th, v, player) {
  giveItem(player, new ItemStack(IDS.trophy, 1));
  addBucks(POND.PRIZE);
  title(player, SAYS.all, SAYS.all_small, 60);
  tell(player, SAYS.prize + W(POND.PRIZE) + "!");
  ding(player, SOUNDS.all[0], SOUNDS.all[1], SOUNDS.all[2]);
  for (const h of v.holes) puff(holePt(th, h.i, 2.4), FX.confetti);
  for (const s of v.helpers) s.joy = now() + 100;
  speak(v.mob?.captain, SAYS.short[KING] + "!!!", 80);
}
/** One tick of a hole a player fishes at. */
function stepHole(th, v, h, T) {
  const p = h.p;
  if (!valid(p)) return rest(v, h);
  const seated = ridingOn(p);
  const [hx, hz] = POND.holes[h.i];
  const l = toLocal(th, p.location);
  if ((h.sit && T - h.t0 > 4 && !seated) || Math.hypot(l.x - hx, l.z - hz) > POND.FAR || Math.abs(l.y - 1) > 4 || p.dimension.id !== "minecraft:overworld") {
    actionBar(p, SAYS.bye);
    if (h.sit) v.again.set(p.id, T + AGAIN);
    return rest(v, h);
  }
  if (h.mode === "wait") {
    if (T < h.t) return;
    dip(th, v, h, POND.DIP + POND.HELP * Math.min(4, h.miss));
    title(p, SAYS.pull, SAYS.pull_small, 20);
    speak(v.mob[HELPERS[LEFT(h.i) ? 0 : 1]], pick(SAYS.look), 40);
  } else if (h.mode === "dip") {
    if (T < h.t) return;
    h.missedAt = T;
    v.missed++;
    actionBar(p, SAYS.miss[Math.min(h.miss, SAYS.miss.length - 1)]);
    h.miss++;
    castLine(th, v, h, randInt(...POND.FIRST));
    play(holePt(th, h.i), "miss");
  } else if (h.mode === "show" && T >= h.t) {
    dropCatch(h);
    castLine(th, v, h, randInt(...POND.WAIT));
  }
}
/** The two penguins who help: each looks after the three holes on its side. */
function stepHelper(th, v, m, T) {
  const mine = v.holes.filter((h) => LEFT(h.i) === (m.s === 0));
  const used = mine.filter((h) => h.p || h.g);
  const need = mine.find((h) => h.mode === "dip" && h.p) ?? mine.find((h) => h.mode === "dip") ?? used.find((h) => h.p) ?? undefined;
  if (need) m.goal = mine.indexOf(need);
  else if (T >= m.next) {
    m.next = T + randInt(120, 260);
    m.goal = randInt(0, mine.length - 1);
  }
  const h = mine[m.goal];
  const to = POND.holes[h.i][1];
  const d = to - m.z;
  const was = [m.z, m.yaw];
  const fast = need?.mode === "dip" ? 5 : 2;
  if (Math.abs(d) > 0.02) {
    m.z += clamp(d, -fast / 20, fast / 20);
    m.yaw = d > 0 ? 0 : 180;
  } else m.yaw = m.s === 0 ? -90 : 90; // (looking at the hole)
  const act = T < m.joy ? 2 : h.mode === "dip" ? 4 : Math.abs(d) > 0.02 ? 1 : 0;
  const e = v.mob[HELPERS[m.s]];
  if (act !== m.do) setProp(e, "do", (m.do = act));
  if (was[0] !== m.z || was[1] !== m.yaw || !v.still) teleport(e, pt(th, m.x, 1, m.z), yawOf(th, m.yaw));
}
function askCaptain(th, v, player) {
  const { got } = recordOf(player);
  const e = v.mob?.captain;
  const names = got.map((k) => SAYS.short[k]).join(", ");
  const words = !got.length ? SAYS.captain_none : got.length >= KINDS ? SAYS.captain_all
    : fillIn(SAYS.captain_some, { n: got.length, all: KINDS, list: names, rest: KINDS - got.length }) + (got.length === KING ? ` ${SAYS.captain_king}` : "");
  tell(player, SAYS.captain + words);
  speak(e, pick(SAYS.captain_says));
  play(e.location, "clap");
}

addBrain("ice_fishing", {
  room: (th, def, g) => rt(th).riders.size < def.cap && pondRt(th).holes.some((h) => !h.p && !h.g),
  start(th, def, g) {
    const h = pick(pondRt(th).holes.filter((q) => !q.p && !q.g));
    h.g = g;
    g.use = { phase: "in", hole: h.i, legs: [POND.gate, besideStool(h.i)], leg: 0, goes: randInt(...POND.GUEST_GOES), got: [] };
  },
  step(th, def, g) {
    const v = pondRt(th);
    const u = g.use;
    const h = v.holes[u.hole];
    const T = now();
    note(th, g);
    if (h.g !== g && u.phase !== "up" && u.phase !== "out" && u.phase !== "home") {
      // a player wants to fish here
      const seated = u.phase !== "in" || u.hop;
      u.hop = undefined;
      u.phase = seated ? "up" : "out";
      setLegs(u, [POND.gate]);
      return false;
    }
    switch (u.phase) {
      case "in":
        if (!legs(th, g, u)) return false;
        u.phase = "sit";
        return false;
      case "sit":
        if (!hop(th, g, u, stoolAt(u.hole))) return false;
        setPose(g, "sit");
        face(g, yawOf(th, LEFT(u.hole) ? 90 : -90));
        maybe(g, SAYS.guest_cast, 0.5);
        castLine(th, v, h, randInt(...POND.GUEST_WAIT));
        u.phase = "fish";
        return false;
      case "fish":
        if (T < h.t) return false;
        if (h.mode === "wait") dip(th, v, h, POND.GUEST_DIP);
        else if (h.mode === "dip") {
          const kind = pick(COMMON.filter((k) => !u.got.includes(k)));
          u.got.push(kind);
          showCatch(th, h, kind);
          setRod(v, h, 0);
          h.mode = "show";
          h.t = T + POND.SHOW;
          v.helpers[LEFT(h.i) ? 0 : 1].joy = T + 30;
          setPose(g, "munch"); // (hands to the mouth: what IS that?)
          say(g, SAYS.guest_got[kind]);
        } else {
          dropCatch(h);
          if (--u.goes > 0) {
            setPose(g, "sit");
            castLine(th, v, h, randInt(...POND.GUEST_WAIT));
          } else {
            h.g = null;
            h.mode = "idle";
            u.phase = "up";
            setLegs(u, [POND.gate]);
          }
        }
        return false;
      case "up":
        if (!hop(th, g, u, besideStool(u.hole))) return false;
        u.phase = "out";
        return false;
      case "out":
        if (legs(th, g, u)) u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop(th, def, g) {
    const v = pondRt(th);
    for (const h of v.holes) {
      if (h.g !== g) continue;
      h.g = null;
      if (!h.p) rest(v, h);
    }
  },
  tick(th, def, T) {
    const v = pondRt(th);
    if (!findPond(th, v)) return;
    if (!v.still) {
      for (const h of v.holes) h.tag = h.state = undefined;
      for (const m of v.helpers) m.do = -1;
    }
    for (const h of v.holes) {
      if (T % 2 === 0) {
        const p = riderOf(v.mob[`seat${h.i}`]);
        if (p && !(h.sit && h.p?.id === p.id) && !beginFishing(th, v, h, p, true)) eject(v.mob[`seat${h.i}`], p);
      }
      if (h.p) stepHole(th, v, h, T);
      else if (!h.g && h.mode !== "idle") rest(v, h);
      if (h.state === undefined) setRod(v, h, h.mode === "dip" ? 2 : h.mode === "wait" ? 1 : 0);
      moveCatch(th, h);
    }
    for (const m of v.helpers) stepHelper(th, v, m, T);
    if (T % 10 === 0) {
      // "Tap to fish!" over the free holes while somebody stands here with nothing to do
      const idle = playersAt(th, def, 1).some((p) => !v.holes.some((h) => h.p?.id === p.id));
      for (const h of v.holes) tagRod(v, h, h.mode === "dip" ? SAYS.pull : idle && !h.p && !h.g ? SAYS.tap : "");
    }
    if (T >= v.chat) {
      v.chat = T + randInt(300, 600);
      if (playersAt(th, def, 4).length) speak(v.mob.captain, pick(SAYS.captain_says), 60);
    }
    v.still = true;
  },
  tap(th, def, player, block) {
    if (block.typeId !== IDS.hole && block.typeId !== IDS.stool && block.typeId !== IDS.ice) return false;
    const v = pondRt(th);
    if (block.typeId === IDS.ice || !findPond(th, v)) return true;
    const l = toLocal(th, { x: block.location.x + 0.5, y: block.location.y, z: block.location.z + 0.5 });
    const at = block.typeId === IDS.hole ? POND.holes : POND.stools;
    const i = at.findIndex(([x, z]) => Math.abs(x - l.x) < 0.3 && Math.abs(z - l.z) < 0.3);
    if (i < 0 || twice(player)) return true;
    if (at === POND.holes) tapHole(th, v, i, player);
    else sitDown(th, v, i, player);
    return true;
  },
  setup(th) {
    const v = pondRt(th);
    keep(
      th,
      [
        ...HOLES.flatMap((i) => [[`rod${i}`, IDS.rod, [POND.holes[i][0], 1, POND.holes[i][1]], LEFT(i) ? 0 : 180, {}], [`seat${i}`, IDS.seat, stoolAt(i), LEFT(i) ? 90 : -90, {}]]),
        ...v.helpers.map((m) => [HELPERS[m.s], IDS.penguin, [m.x, 1, m.z], 0, { "park:kind": m.s ? 0 : 2 }]),
        ["captain", IDS.penguin, POND.captain, 180, { "park:kind": 7 }],
      ],
      (e) => v.holes.some((h) => h.c?.e.id === e.id) // (what hangs over a hole just now)
    );
  },
  cleanup(th) {
    const v = pondRt(th);
    for (const h of v.holes) {
      const seat = v.mob?.[`seat${h.i}`];
      if (riderOf(seat)) eject(seat, riderOf(seat));
      h.p = undefined;
    }
  },
});

// ================================================================================== Penguin Disco Rink
const [MX, MZ] = RINK.mid;
const [ICE_X0, ICE_X1, ICE_Z0, ICE_Z1] = RINK.ice;
const NAMES = RINK.penguins.map((_, i) => `p${i}`);
const BOOTS = RINK.racks.map((_, i) => `boot${i}`);
const rinkNames = [...NAMES, "lead", "dj", "lights", ...BOOTS];
const findRink = finder(rinkNames);
const DO = { still: 0, glide: 1, dance: 2, conga: 3, jump: 4 };
/** A place on the ice: a degrees round the stage, lane 0 (inner) .. 1 (outer). */
function track(a, lane) {
  const ax = lerp(RINK.inner[0], RINK.outer[0], lane);
  const az = lerp(RINK.inner[1], RINK.outer[1], lane);
  return [MX + ax * Math.cos(a * DEG), MZ + az * Math.sin(a * DEG), Math.hypot(ax * Math.sin(a * DEG), az * Math.cos(a * DEG)) * DEG]; // (x, z, blocks a degree)
}
function looper(who) {
  const [x, z] = track(who.a, who.lane);
  return { ...who, base: who.lane, x, z, yaw: norm(who.a), px: 0, pz: 0, twirl: 0, again: 0, ph: rand(0, 6), oops: 0, dance: 0, next: now() + randInt(60, 200) };
}
/** The angle and lane somebody stands on. */
function onTrack(L) {
  const az = lerp(RINK.inner[1], RINK.outer[1], 0.5) / lerp(RINK.inner[0], RINK.outer[0], 0.5);
  L.a = Math.atan2((L.z - MZ) / az, L.x - MX) / DEG;
  let best = 9;
  for (let k = 0; k <= 20; k++) {
    const [x, z] = track(L.a, k / 20);
    const d = Math.hypot(x - L.x, z - L.z);
    if (d < best) [best, L.lane] = [d, k / 20];
  }
}
function rinkRt(th) {
  return (rt(th).rink ??= {
    peng: RINK.penguins.map((q, i) => looper({ ...q, name: NAMES[i] })), lead: looper({ ...RINK.leader, name: "lead" }), dj: { do: -1 },
    boots: RINK.racks.map(([x, z], n) => ({ n, name: BOOTS[n], x, z, vx: 0, vz: 0, head: 0, lean: 0, mode: "home", p: undefined, t: 0, near: 0, stars: 0 })),
    trail: [], conga: undefined, cheer: 0, next: 0, quiet: now() + 600, off: new Set(), again: new Map(), bumps: 0, congas: 0, last: undefined,
    tune: randInt(0, TUNES.length - 1), step: 0, music: 0, near: [],
  });
}
const riding = (v) => v.boots.filter((b) => b.mode === "ride");
const skaters = (th) => [...rt(th).riders].filter((g) => g.use?.phase === "skate").map((g) => g.use.L);

/** Keep somebody (half width r) on the ice and off the stage. -> the push that was needed: [nx, nz] or undefined */
function stayOn(o, r) {
  let hit;
  const x = clamp(o.x, ICE_X0 + r, ICE_X1 - r);
  const z = clamp(o.z, ICE_Z0 + r, ICE_Z1 - r);
  if (x !== o.x || z !== o.z) hit = [Math.sign(x - o.x), Math.sign(z - o.z)];
  o.x = x;
  o.z = z;
  const d = Math.hypot(o.x - MX, o.z - MZ);
  const most = RINK.island + r;
  if (d < most) {
    const n = d < 0.01 ? [0, -1] : [(o.x - MX) / d, (o.z - MZ) / d];
    o.x = MX + n[0] * most;
    o.z = MZ + n[1] * most;
    hit = n;
  }
  return hit;
}
function moveTo(o, x, z, step) {
  const d = Math.hypot(x - o.x, z - o.z);
  if (d <= step) {
    o.x = x;
    o.z = z;
    return true;
  }
  o.x += ((x - o.x) / d) * step;
  o.z += ((z - o.z) / d) * step;
  return false;
}
/** Where the k-th in the line (1, 2, ...) belongs: where the leader was a little while ago. */
function slotOf(v, k) {
  const t = v.trail;
  return t[Math.max(0, t.length - 1 - Math.round((RINK.GAP * k * 20) / RINK.PACE))];
}
/** The line behind the leader: the players first, then the penguins, then the guests. */
const lineOf = (th, v) => [...riding(v), ...v.peng, ...skaters(th)];

/** One tick of somebody who goes round by himself. */
function stepLooper(v, L, T, others, slot) {
  const was = [L.x, L.z];
  if (L.twirl > 0) L.twirl--;
  if (slot) moveTo(L, slot[0], slot[1], 4.4 / 20);
  else if (L.oops > T || v.cheer > T) {
    // (sitting on his bottom, or clapping)
  } else {
    const ahead = [-Math.sin(L.yaw * DEG), Math.cos(L.yaw * DEG)];
    const full = others.some((o) => {
      if (o === L) return false;
      const d = [o.x - L.x, o.z - L.z];
      return Math.hypot(...d) < 1.3 && d[0] * ahead[0] + d[1] * ahead[1] > 0.35;
    });
    const speed = L.speed * (full ? 0.3 : 1) * (L.dance > T ? 0.55 : 1);
    L.lane += clamp(L.base + 0.09 * Math.sin(T * 0.013 + L.ph) - L.lane, -0.006, 0.006);
    let [x, z, per] = track(L.a, L.lane);
    if (Math.hypot(x - L.x, z - L.z) < 0.8) {
      L.a = norm(L.a + speed / 20 / per);
      [x, z] = track(L.a, L.lane);
    }
    moveTo(L, x, z, (speed * 1.7) / 20);
  }
  if (L.px || L.pz) {
    L.x += L.px;
    L.z += L.pz;
    L.px *= 0.86;
    L.pz *= 0.86;
    if (Math.hypot(L.px, L.pz) < 0.004) L.px = L.pz = 0;
  }
  stayOn(L, RINK.BUMP);
  const dx = L.x - was[0];
  const dz = L.z - was[1];
  if (Math.hypot(dx, dz) > 0.02 && !L.twirl) L.yaw = norm(L.yaw + norm(Math.atan2(-dx, dz) / DEG - L.yaw) * 0.3);
}
/** How far round somebody who was bumped has spun (degrees): fast first, then slower. */
const twirlOf = (L) => {
  const k = L.twirl / RINK.TWIRL;
  return 720 * (1 - k * k);
};

/** The leader dances a flower round the stage. */
function stepLeader(v, T) {
  const L = v.lead;
  const c = v.conga;
  if (L.twirl > 0) L.twirl--;
  const want = 0.5 + RINK.WIGGLE * Math.sin(L.a * RINK.LOBES * DEG);
  L.lane += clamp(want - L.lane, -0.02, 0.02);
  const a = track(L.a, L.lane);
  const b = track(L.a + 1, clamp(L.lane + (0.5 + RINK.WIGGLE * Math.sin((L.a + 1) * RINK.LOBES * DEG) - want), 0, 1));
  L.a = norm(L.a + RINK.PACE / 20 / Math.max(0.03, Math.hypot(b[0] - a[0], b[1] - a[1])));
  const was = [L.x, L.z];
  const [x, z] = track(L.a, L.lane);
  moveTo(L, x, z, (RINK.PACE * 1.25) / 20);
  if (Math.hypot(L.x - was[0], L.z - was[1]) > 0.01) L.yaw = norm(L.yaw + norm(Math.atan2(-(L.x - was[0]), L.z - was[1]) / DEG - L.yaw) * 0.35);
}

function startConga(th, v, T) {
  v.conga = { t0: T, end: T + RINK.CONGA };
  v.congas++;
  onTrack(v.lead);
  play(pt(th, MX, 2, MZ), "horn", 1);
  system.runTimeout(() => play(pt(th, MX, 2, MZ), "horn", 1.5), 6);
  speak(v.mob.lead, pick(SAYS.lead), 80);
  for (const b of v.boots) {
    b.near = b.stars = 0;
    if (b.mode === "ride") title(b.p, SAYS.conga, SAYS.conga_small, 40);
  }
  for (const g of rt(th).riders) if (g.use?.phase === "skate") maybe(g, SAYS.conga_guests, 0.5);
}
function endConga(th, v, T) {
  v.last = { stars: riding(v).map((b) => [b.p.name, b.stars]), line: lineOf(th, v).length };
  v.conga = undefined;
  v.cheer = T + RINK.CHEER;
  v.next = T + randInt(...RINK.EVERY);
  v.quiet = T + RINK.QUIET;
  for (const b of riding(v)) {
    title(b.p, SAYS.done[b.stars >= RINK.STARS ? 2 : b.stars >= 3 ? 1 : 0], starText(b.stars) + " §f" + SAYS.done_small, 50);
    puff(pt(th, b.x, 3, b.z), FX.confetti);
  }
  for (const L of [v.lead, ...v.peng]) {
    puff(pt(th, L.x, 2.2, L.z), FX.confetti);
    if (Math.random() < 0.5) speak(v.mob[L.name], pick(SAYS.cheer), RINK.CHEER);
    onTrack(L);
  }
  for (const L of skaters(th)) onTrack(L);
  play(pt(th, MX, 2, MZ), "cheer");
}
const starText = (n) => "§e" + "\u2605".repeat(n) + "§8" + "\u2605".repeat(RINK.STARS - n) + "§r";

/** Somebody is bumped into: he spins like a top. n: the way he is pushed, hard: how fast. */
function bumped(th, v, L, n, hard, T) {
  L.px += n[0] * clamp(hard * 0.035, 0.03, 0.13);
  L.pz += n[1] * clamp(hard * 0.035, 0.03, 0.13);
  if (T < L.again) return;
  L.again = T + RINK.TWIRL + 24;
  L.twirl = RINK.TWIRL;
  v.bumps++;
  const p = pt(th, L.x, 1.6, L.z);
  play(p, "bump", rand(0.9, 1.2));
  play(p, "whee", rand(0.9, 1.3));
  puff(p);
  if (L.g) say(L.g, pick(SAYS.bump_guest));
  else speak(v.mob[L.name], pick(SAYS.bump), 34);
}
/** A player's skate, one tick: momentum, and a pull toward where the player looks. */
function stepBoot(th, v, b, T, others, slot) {
  const p = b.p;
  const look = p.getRotation();
  const own = norm(look.y - th.f * 90);
  const dir = [-Math.sin(own * DEG), Math.cos(own * DEG)];
  let speed = look.x > RINK.BRAKE ? 0 : RINK.SPEED;
  try {
    const { y } = p.inputInfo.getMovementVector(); // (the stick, for who uses it: forward = faster, back = slower)
    if (y > 0.3) speed = RINK.FAST;
    else if (y < -0.3) speed = RINK.SLOW;
  } catch {}
  let wx = dir[0] * speed;
  let wz = dir[1] * speed;
  if (slot) {
    // in the conga line the ice helps a little: toward your own place behind the leader
    const d = Math.hypot(slot[0] - b.x, slot[1] - b.z);
    const near = d < RINK.NEAR;
    const s = d < 0.15 ? 0 : Math.min(RINK.FAST, RINK.PACE * Math.min(1, d) + d * 1.2) / d;
    const k = near ? RINK.PULL : RINK.PULL * 0.55;
    wx = lerp(wx, (slot[0] - b.x) * s, k);
    wz = lerp(wz, (slot[1] - b.z) * s, k);
    if (near) b.near++;
    const stars = Math.min(RINK.STARS, Math.floor(b.near / RINK.STAR));
    if (stars > b.stars) {
      b.stars = stars;
      ding(p, SOUNDS.star[0], [1, 1.12, 1.26, 1.5, 2][stars - 1], SOUNDS.star[2]);
    }
    if (T % 8 === 0) actionBar(p, (near ? SAYS.conga_near : SAYS.conga_bar) + starText(b.stars));
  } else if (T - b.t === 90) actionBar(p, SAYS.drive);
  const grip = RINK.GRIP * (slot ? 1.5 : speed === 0 ? 1.6 : 1);
  b.vx += (wx - b.vx) * grip;
  b.vz += (wz - b.vz) * grip;
  b.x += b.vx / 20;
  b.z += b.vz / 20;
  const n = stayOn(b, RINK.edge);
  if (n) {
    // (a soft bounce off the edge; along the edge it glides on)
    let into = 0;
    for (const m of Math.abs(n[0]) === 1 && Math.abs(n[1]) === 1 ? [[n[0], 0], [0, n[1]]] : [n]) {
      const q = b.vx * m[0] + b.vz * m[1];
      if (q >= 0) continue;
      into = Math.max(into, -q);
      b.vx -= m[0] * q * (1 + RINK.BOUNCE);
      b.vz -= m[1] * q * (1 + RINK.BOUNCE);
    }
    if (into > 1.2) play(pt(th, b.x, 1.3, b.z), "wall");
  }
  for (const L of others) {
    const dx = L.x - b.x;
    const dz = L.z - b.z;
    const d = Math.hypot(dx, dz);
    const most = b.mode === "ride" && L.mode ? 2 * RINK.R : RINK.R + RINK.BUMP;
    if (L === b || d >= most || d < 0.001) continue;
    const m = [dx / d, dz / d];
    const hard = b.vx * m[0] + b.vz * m[1];
    b.x -= m[0] * (most - d) * (L.mode ? 0.5 : 0.8);
    b.z -= m[1] * (most - d) * (L.mode ? 0.5 : 0.8);
    if (hard <= 0.2) continue;
    b.vx -= m[0] * hard * 1.35;
    b.vz -= m[1] * hard * 1.35;
    if (L.mode) {
      // (another player's skate: it gets the push)
      L.vx += m[0] * hard;
      L.vz += m[1] * hard;
      play(pt(th, b.x, 1.3, b.z), "bump");
    } else bumped(th, v, L, m, hard, T);
  }
  stayOn(b, RINK.edge);
  const by = norm(own - b.head);
  b.head = norm(b.head + by * 0.25);
  b.lean += (clamp(by / 40, -1, 1) - b.lean) * 0.2;
  if (T % 4 === 0 && Math.hypot(b.vx, b.vz) > 1.8) puff(pt(th, b.x + 0.7 * Math.sin(b.head * DEG), 1.05, b.z - 0.7 * Math.cos(b.head * DEG)));
}
function getOn(th, v, b, p, T) {
  const own = norm(p.getRotation().y - th.f * 90);
  if (!riding(v).length) v.next = T + RINK.FIRST;
  Object.assign(b, { mode: "ride", p, t: T, vx: -Math.sin(own * DEG), vz: Math.cos(own * DEG), near: 0, stars: 0 });
  v.off.delete(p.id);
  actionBar(p, SAYS.on);
  play(pt(th, b.x, 1.5, b.z), "on");
  puff(pt(th, b.x, 1.1, b.z));
}
/** A free skate comes to a player who stands on the ice. -> true if they sit in it now */
function fetchBoot(th, v, p) {
  const l = toLocal(th, p.location);
  const b = v.boots.filter((q) => q.mode !== "ride" && !riderOf(v.mob[q.name])).sort((a, c) => Math.hypot(a.x - l.x, a.z - l.z) - Math.hypot(c.x - l.x, c.z - l.z))[0];
  if (!b) return void actionBar(p, SAYS.full);
  Object.assign(b, { x: l.x, z: l.z, head: norm(p.getRotation().y - th.f * 90) });
  stayOn(b, RINK.edge);
  sendBoot(th, v, b, true);
  if (!putOn(v.mob[b.name], p)) {
    b.mode = "back";
    return false;
  }
  getOn(th, v, b, p, now());
  return true;
}
function sendBoot(th, v, b, all) {
  const sent = [r3(b.x), r3(b.z), r3((b.head + 360) % 360), r3(b.lean)];
  if (!all && b.sent && sent.every((n, i) => n === b.sent[i])) return;
  b.sent = sent;
  const e = v.mob[b.name];
  teleport(e, pt(th, b.x, 1, b.z), yawOf(th, 0)); // (the mob never turns, or the view of who sits in it would: its model does)
  setProp(e, "spin", sent[2]);
  setProp(e, "lean", sent[3]);
}
/** Who stands on the ice (not in a skate) gets one. */
function lookForPlayers(th, def, v, T) {
  for (const p of playersAt(th, def, 0)) {
    if (ridingOn(p)) continue;
    const l = toLocal(th, p.location);
    if (l.x < ICE_X0 || l.x > ICE_X1 || l.z < ICE_Z0 || l.z > ICE_Z1) {
      v.off.delete(p.id); // (off the ice: the next step on it counts again)
      continue;
    }
    if (l.y < 0.8 || l.y > 1.6 || l.z < ICE_Z0 + 0.3) continue;
    if (v.off.has(p.id) || p.isSneaking || T < (v.again.get(p.id) ?? 0) || !p.isOnGround) continue;
    if (Math.hypot(l.x - MX, l.z - MZ) < RINK.island) continue;
    fetchBoot(th, v, p);
  }
}
/** The disco tune, a step every BEAT ticks: while somebody is skating (for guests alone only now and then). */
function music(th, v, T) {
  const on = v.near.length > 0 && (riding(v).length > 0 || T < v.music);
  const act = on ? DO.dance : DO.still;
  if (v.dj.do !== act) setProp(v.mob.dj, "do", (v.dj.do = act));
  if (!on) {
    if (v.step) v.step = 0;
    if (T >= v.music + 500 && v.near.length && skaters(th).length) v.music = T + 32 * RINK.BEAT;
    return;
  }
  if (T % RINK.BEAT !== 0) return;
  const at = pt(th, MX, 2.5, MZ);
  const n = v.step % 32;
  const tone = TUNES[v.tune][n];
  if (tone !== null) play(at, "tune", 2 ** (tone / 12));
  if (n % 4 === 0) play(at, "bass", 2 ** (BASS[v.tune][n >> 3] / 12));
  play(at, n % 2 ? "hat" : "kick");
  if (n % 8 === 0) puff(pt(th, MX, 6.4, MZ), FX.twinkle);
  if (++v.step >= 64) {
    v.step = 0;
    v.tune = (v.tune + 1) % TUNES.length;
  }
}
function doOf(v, L, T) {
  if (v.cheer > T) return DO.jump;
  if (v.conga) return DO.conga;
  return L.dance > T || L.twirl ? DO.dance : DO.glide;
}

addBrain("disco_rink", {
  start(th, def, g) {
    g.use = { phase: "in", legs: RINK.in, leg: 0 };
  },
  step(th, def, g) {
    const v = rinkRt(th);
    const u = g.use;
    const T = now();
    note(th, g);
    switch (u.phase) {
      case "in": {
        if (!legs(th, g, u)) return false;
        const l = toLocal(th, g.pos);
        u.L = looper({ a: -88, lane: 1, speed: rand(...RINK.GUEST) });
        Object.assign(u.L, { x: l.x, z: l.z, base: rand(0.1, 1), g });
        u.until = T + Math.round(rand(def.time[0], def.time[1]) * 20);
        u.phase = "skate";
        maybe(g, SAYS.skating, 0.5);
        return false;
      }
      case "skate": {
        // (the rink's tick moves him: here only how he looks, and when he goes)
        const L = u.L;
        const busy = v.conga || v.cheer > T;
        setPose(g, L.oops > T ? "ride" : busy || L.twirl ? "happy" : (T + Math.round(L.ph * 20)) % 46 < 20 ? "walk" : "look");
        place(g, pt(th, L.x, 1, L.z), yawOf(th, L.yaw + (L.twirl ? twirlOf(L) : 0)));
        if (!busy && !L.twirl && L.oops < T - 400 && Math.random() < RINK.OOPS) {
          L.oops = T + 30;
          say(g, pick(SAYS.oops));
          play(g.pos, "bump", 0.7);
        }
        if (T >= u.until && !busy && !L.twirl && L.oops < T && Math.abs(norm(L.a - RINK.leave_at)) < 5) {
          u.phase = "out";
          setLegs(u, RINK.out);
        }
        return false;
      }
      case "out":
        if (legs(th, g, u)) u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop() {},
  tick(th, def, T) {
    const v = rinkRt(th);
    if (!findRink(th, v)) return;
    if (T % 20 === 0) v.near = playersAt(th, def, 14);
    if (!v.still) v.dj.do = -1;
    // who sits in the skates
    for (const b of v.boots) {
      const p = riderOf(v.mob[b.name]);
      if (p && b.mode !== "ride") getOn(th, v, b, p, T);
      else if (b.mode === "ride" && T - b.t > 3 && p?.id !== b.p.id) {
        // got off: no skate for them until they step off the ice (or tap it)
        v.again.set(b.p.id, T + AGAIN);
        v.off.add(b.p.id);
        if (valid(b.p)) actionBar(b.p, SAYS.off);
        b.mode = "back";
        b.p = undefined;
      }
    }
    if (T % 4 === 0) lookForPlayers(th, def, v, T);
    const go = riding(v);
    const guests = skaters(th);
    // follow the penguin!
    if (!v.conga && v.cheer <= T && ((go.length && T >= v.next) || (!go.length && v.near.length && guests.length > 2 && T >= v.quiet))) startConga(th, v, T);
    else if (v.conga && T >= v.conga.end) endConga(th, v, T);
    const all = [...v.peng, v.lead, ...guests, ...v.boots.filter((b) => b.mode !== "home")];
    if (v.conga) stepLeader(v, T);
    else stepLooper(v, v.lead, T, all);
    v.trail.push([v.lead.x, v.lead.z]);
    if (v.trail.length > 260) v.trail.shift();
    const line = v.conga ? lineOf(th, v) : [];
    const slot = (o) => (v.conga ? slotOf(v, line.indexOf(o) + 1) : undefined);
    for (const L of [...v.peng, ...guests]) stepLooper(v, L, T, all, slot(L));
    for (const b of go) {
      try {
        stepBoot(th, v, b, T, [...v.peng, v.lead, ...guests, ...go], slot(b));
      } catch {} // (a player who has just left the game)
    }
    for (const b of v.boots) {
      if (b.mode === "back") {
        // it glides home by itself, round the stage
        const [x, z] = RINK.racks[b.n];
        const there = moveTo(b, x, z, 4 / 20);
        if (stayOn(b, RINK.edge) && !there) b.x += b.x < MX ? -0.12 : 0.12;
        b.head = there ? norm(b.head - clamp(norm(b.head), -12, 12)) : norm(b.head + norm(Math.atan2(-(x - b.x), z - b.z) / DEG - b.head) * 0.2);
        b.lean *= 0.8;
        if (there && Math.abs(b.head) < 0.5) Object.assign(b, { mode: "home", head: 0, lean: 0, vx: 0, vz: 0 });
      }
      sendBoot(th, v, b, !v.still);
    }
    for (const L of [...v.peng, v.lead]) {
      if (!v.conga && T >= L.next) {
        L.dance = T + randInt(50, 100);
        L.next = L.dance + randInt(80, 240);
      }
      const act = doOf(v, L, T);
      const e = v.mob[L.name];
      if (act !== L.do || !v.still) setProp(e, "do", (L.do = act));
      teleport(e, pt(th, L.x, 1, L.z), yawOf(th, L.yaw + (L.twirl ? twirlOf(L) : 0)));
    }
    music(th, v, T);
    v.still = true;
  },
  tap(th, def, player, block) {
    if (block.typeId !== IDS.ice) return false;
    const v = rinkRt(th);
    if (ridingOn(player) || !findRink(th, v) || twice(player)) return true;
    v.off.delete(player.id);
    v.again.delete(player.id);
    lookForPlayers(th, def, v, now());
    return true;
  },
  setup(th) {
    const v = rinkRt(th);
    keep(th, [
      ...v.peng.map((L) => [L.name, IDS.penguin, [L.x, 1, L.z], L.yaw, { "park:kind": L.kind }]),
      ["lead", IDS.penguin, [v.lead.x, 1, v.lead.z], v.lead.yaw, { "park:kind": v.lead.kind }], ["dj", IDS.penguin, RINK.dj, 180, { "park:kind": 6 }], ["lights", IDS.lights, [MX, 1, MZ], 0, {}],
      ...v.boots.map((b) => [b.name, IDS.skate, [b.x, 1, b.z], 0, { "park:colour": b.n }]),
    ]);
  },
  cleanup(th) {
    const v = rinkRt(th);
    for (const b of v.boots) {
      const e = v.mob?.[b.name];
      if (riderOf(e)) eject(e, riderOf(e));
      b.p = undefined;
      b.mode = "back";
    }
  },
});

// ================================================================================== taps on our mobs
const thingOf = (e) => {
  const tag = e.getTags().find((t) => t.startsWith("park_t"));
  return tag && thingById(Number(tag.slice(6)));
};
const nameOf = (e) => e.getTags().find((t) => t.startsWith("park_m_"))?.slice(7) ?? "";
// (one tap can come in more than one way: at the mob, by its own event, and at the block behind it)
const lastTap = new Map(); // player id -> tick
function twice(player) {
  if (now() - (lastTap.get(player.id) ?? -100) < 5) return true;
  lastTap.set(player.id, now());
  return false;
}
function tapped(e, player) {
  if (!valid(e) || player?.typeId !== "minecraft:player" || (e.typeId !== IDS.rod && e.typeId !== IDS.penguin) || twice(player)) return;
  try {
    const th = thingOf(e);
    if (!th?.built) return;
    const name = nameOf(e);
    if (e.typeId === IDS.rod) {
      const v = pondRt(th);
      return void (findPond(th, v) && tapHole(th, v, Number(name.slice(3)), player));
    }
    if (name === "captain") return void (findPond(th, pondRt(th)) && askCaptain(th, pondRt(th), player));
    if (HELPERS.includes(name)) {
      pondRt(th).helpers[HELPERS.indexOf(name)].joy = now() + 40;
      play(e.location, "whee");
      return speak(e, pick(SAYS.cheers));
    }
    const v = rinkRt(th);
    if (!findRink(th, v)) return;
    if (name === "dj") {
      v.tune = (v.tune + 1) % TUNES.length;
      v.step = 0;
      v.music = now() + 32 * RINK.BEAT;
      v.near = [player];
      play(e.location, "swap");
      return actionBar(player, SAYS.dj + TUNE_NAMES[v.tune]);
    }
    const L = [v.lead, ...v.peng].find((q) => q.name === name);
    if (L) bumped(th, v, L, [0, 0], 0, now());
  } catch (err) {
    console.warn(`[park] winter ice tap: ${err}`);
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
// a stool or a skate somebody has just left can't be got on again at once; a stool where another player fishes neither
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const e = ev.target;
  if (e.typeId !== IDS.seat && e.typeId !== IDS.skate) return;
  const p = ev.player;
  const th = thingOf(e);
  const v = th && (e.typeId === IDS.seat ? rt(th).pond : rt(th).rink);
  if (!v) return void (ev.cancel = true);
  const h = e.typeId === IDS.seat ? v.holes[Number(nameOf(e).slice(4))] : undefined;
  const taken = h?.p && h.p.id !== p.id;
  if (!taken && now() >= (v.again.get(p.id) ?? 0)) return;
  ev.cancel = true;
  if (taken) system.run(() => actionBar(p, SAYS.busy));
});
// the prize stands somewhere: a tap makes it shine (desk.js asks hooks.toyTapped, which belongs to the gift shops: ask them too)
system.run(() => {
  const before = hooks.toyTapped;
  hooks.toyTapped = (player, block) => {
    if (block.typeId !== IDS.trophy) return before?.(player, block) ?? false;
    const p = { x: block.location.x + 0.5, y: block.location.y + 1, z: block.location.z + 0.5 };
    puff(p, FX.confetti);
    play(p, "got", 1.2);
    actionBar(player, SAYS.trophy);
    return true;
  };
});

// ================================================================================== for tests
// wice <id>: a ride's state now
addDebugCommand("wice", (player, words) => {
  const th = thingById(Number(words[0]));
  const def = th && defOf(th);
  if (def?.brain === "ice_fishing") {
    const v = pondRt(th);
    findPond(th, v);
    return reply({
      caught: v.caught, missed: v.missed, helpers: v.helpers.map((m) => [r3(m.x), r3(m.z), m.do]),
      holes: v.holes.map((h) => [h.mode, h.p ? "player" : h.g ? h.g.use?.phase ?? "?" : "", h.sit ? 1 : 0, h.miss, h.c?.kind ?? -1, h.t - now(), v.mob[`rod${h.i}`]?.id ?? null, v.mob[`seat${h.i}`]?.id ?? null]),
      captain: v.mob.captain?.id ?? null,
    });
  }
  if (def?.brain === "disco_rink") {
    const v = rinkRt(th);
    findRink(th, v);
    return reply({
      conga: v.conga ? v.conga.end - now() : 0, cheer: Math.max(0, v.cheer - now()), next: v.next - now(), congas: v.congas, bumps: v.bumps, last: v.last ?? null, tune: v.tune, step: v.step, dj: v.mob.dj?.id ?? null,
      boots: v.boots.map((b) => [b.mode, r3(b.x), r3(b.z), r3(Math.hypot(b.vx, b.vz)), r3(b.head), b.stars, v.mob[b.name]?.id ?? null]),
      peng: [...v.peng, v.lead].map((L) => [r3(L.x), r3(L.z), L.twirl, L.do, v.mob[L.name]?.id ?? null]), guests: skaters(th).map((L) => [r3(L.x), r3(L.z), L.oops > now() ? 1 : 0]),
    });
  }
  reply(null);
});
// wiguest <key>: a guest's last whole go;  wiwatch on|off: keep such logs
addDebugCommand("wiwatch", (player, words) => reply((watching = words[0] === "on")));
addDebugCommand("wiguest", (player, words) => {
  const L = guestLogs[words[0]];
  reply(L ? { ...L, last: undefined, end: L.last } : null);
});
// wigot: what this player has found (read from where it is saved);  wigot <n>: as if the first n kinds were found
addDebugCommand("wigot", (player, words) => {
  if (words.length && player) saveP(player, POND.KEY, { got: Array.from({ length: Number(words[0]) }, (_, i) => i) });
  reply(player ? recordOf(player) : null);
});
// wiconga <id>: the leader calls now
addDebugCommand("wiconga", (player, words) => {
  const th = thingById(Number(words[0]));
  const v = th && rinkRt(th);
  if (v?.mob && !v.conga) startConga(th, v, now());
  reply(!!v?.conga);
});
