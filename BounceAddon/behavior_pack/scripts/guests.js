// The park's guests: they walk up to the Check-In Station, pay to get in, pick things to do (and pay for each),
// get hungry, grumble or cheer, and walk home again. A guest is a mob (bounce:guest) moved by this script.
//
// A guest (not saved: when nobody is near the park the guests go home, and new ones come when you are back):
//   state   "come" walking to the Check-In Station    "checkin" paying there     "pick" choosing what to do next
//           "go" walking to a thing    "wait" it is full    "use" on it (its brain moves the guest)    "leave"
//   mood    0..100 (PARK.MOOD)      goes  things they still want to do      done  { thing key: times }
//   cell    the walk-map square they stand on (grid.js)
//   way     squares to walk through first on the way in (the Main Gate);  back: the same on the way out
//   zone    which park they are in: WARM (the trampoline park) or COLD (the winter park), each with its own Check-In or Lodge,
//           walk map, money, words and clock. Guests never go from one to the other
// security.js hooks in through `hooks` (sneaks among the guests, stink bombs, broken rides).
import { system, world } from "@minecraft/server";
import { OW, playersNow, pick, pickWeighted, rand, randInt, tell, sound } from "./util.js";
import { PARK, SAYS, IDS, KIDS, GROWN_UPS } from "./park_table.js";
import { state, things, thingById, defOf, siteThing, addMoney } from "./state.js";
import { at, enterOf, isBusy, yawOf } from "./build.js";
import { waterGrid, makeGrid, FAR } from "./grid.js";
import { setPose, say, isSaying, hush, place, face, glide, flush } from "./people.js";
import { brainOf, rt, tickThings, ensureMobs } from "./rides.js";
import { stars, checkin, mostGuests, gateMore, happiness, noteMood } from "./park.js";
import { upAmount, payTimes, wholeDollars } from "./upgrades.js";
import { WINTER, WINTER_SAYS, WINTER_KIDS, WINTER_GROWN_UPS } from "./winter_table.js";
import { lodge, lodgeLevel, flakes, addBucks, winterOpen, noteWinterMood, winterMood } from "./winter.js";
import { keepPark, keepWinter } from "./land.js";
import { addDebug, addDebugCommand, reply } from "./commands.js";

const guests = new Map(); // mob id -> guest
let count = 0; // (every guest gets a number)
const M = PARK.MOOD;
export const T = { rate: 1 }; // tests: guests come this many times as often
let active = false;

// ------------------------------------------------------------------------------- the two parks
// nextAt: when the next guest comes;  why: why nobody is coming (for the desk);  lost: ids of things guests could not
// walk to;  wantLog: what the last guests to leave wished for ("food", "more", "room" or "")
const clock = () => ({ nextAt: 0, why: "", lost: new Set(), wantLog: [], homes: [], homesOf: "" });
const WARM = {
  ...clock(), grid: waterGrid, site: siteThing, says: SAYS, kids: KIDS, grownUps: GROWN_UPS, every: PARK.EVERY, goes: PARK.GOES, tip: PARK.TIP,
  level: stars, most: mostGuests, open: () => state().open, fee: () => checkin().now?.fee ?? 1, pay: addMoney, coin: "§a+$",
  note: noteMood, happy: happiness, more: () => gateMore() * (1 + WINTER.MORE * flakes()) * (1 + upAmount("ads")),
  desk: "the Check-In Station", first: "Guests won't come until there is something to do. Build the Mini Trampoline!",
};
const COLD = {
  ...clock(), grid: makeGrid(WINTER.GRID, lodge, (def) => def.zone === "winter"), site: lodge, says: WINTER_SAYS, kids: WINTER_KIDS, grownUps: WINTER_GROWN_UPS,
  every: WINTER.EVERY, goes: WINTER.GOES, tip: WINTER.TIP,
  level: flakes, open: winterOpen, fee: () => lodgeLevel()?.fee ?? 1, pay: addBucks, coin: "§b+W$",
  // (both parks together never have more than ALL guests, but there is always room for a few here)
  most: () => {
    const n = flakes();
    return n ? Math.max(WINTER.LEAST, Math.min(WINTER.MOST[n - 1], lodgeLevel()?.most ?? 0, WINTER.ALL - guestCount())) : 0;
  },
  note: noteWinterMood, happy: winterMood, more: () => 1,
  desk: "the Lodge", first: "Guests won't come until there is something to do. Build the Tumble Tube Hill!",
};
const PARKS = [WARM, COLD];
const parkOf = (def) => (def?.zone === "winter" ? COLD : WARM);
const zoned = (word) => (word === "winter" ? COLD : WARM);

/** Other files hook in here (each may be left unset):
 *    plan()            -> { look, sneak } for the next guest, or undefined for an ordinary one
 *    checkedIn(g)      a guest has just paid at the Check-In Station; -> true if it was dealt with
 *    tapped(g, player) -> true if the tap was dealt with
 *    partyIn(g), partyTapped(g, player)   the same two for a birthday party's guests (party.js)
 *    coming()          how many people are on their way in cars (the park keeps room for them)
 *    byCar(free)       guests are due, there is room for `free`: -> true if a car or bus brings them (brains/parking.js)
 *    toCar(g)          one tick of g (who came in g.car) walking back to it -> false if the car is gone
 *    paid(g, th, def)   a guest has just paid for a go (brains/supply.js: more for fresh food)
 *    fresh(g, th, def)  -> how many times the price a guest pays for something out of the shop's stock
 *    finished(g)        a guest is done with a thing -> true if they went straight on into its gift shop (brains/shops.js)
 *    mayCome()         -> words: why no new guest may come just now ("" = they may) */
export const hooks = {};
export const allGuests = () => guests.values();
/** How many guests there are in the trampoline park, or with "winter" in the winter park. */
export const guestCount = (zone) => {
  let n = 0;
  for (const g of guests.values()) if (g.zone === zoned(zone)) n++;
  return n;
};
export const isWinterGuest = (g) => g.zone === COLD;
export const winterGuests = () => [...guests.values()].filter(isWinterGuest);
export const winterGrid = COLD.grid;
export const mostWinterGuests = COLD.most;
export const hasGuest = (g) => guests.get(g.id) === g;
/** Is the trampoline park running? (and: is any park running) */
export const parkActive = () => active && !!siteThing()?.built;
export const anyActive = () => active;
export const whyNobody = (zone) => zoned(zone).why;
/** Things guests can't walk to (their entrance is not on the walk map). */
export const lostThings = (zone) => things().filter((th) => zoned(zone).lost.has(th.id));
/** How many of the last dozen guests left wishing for "food", "more" to do or "room" on the rides. */
export const wants = (what, zone) => zoned(zone).wantLog.filter((w) => w === what).length;

// ------------------------------------------------------------------------------- money
let lastCoin = 0;
/** A guest pays. th: the thing that earned it; tip: it is a tip. (In the trampoline park upgrades make it more.) */
function pay(g, th, amount, tip = false) {
  if (g.zone === WARM) amount = wholeDollars(amount * payTimes(defOf(th), tip));
  if (amount <= 0) return;
  th.cash = (th.cash ?? 0) + amount;
  g.zone.pay(amount);
  g.paid += amount;
  if (!isSaying(g)) say(g, `${g.zone.coin}${amount}`, 1.2);
  const now = system.currentTick;
  if (now - lastCoin >= 6) {
    lastCoin = now;
    sound(OW(), "random.orb", g.pos, { volume: 0.25, pitch: 1.7 });
  }
}

/** A guest pays for something at a thing's till (a thing with LATER: its ticket is not paid at the door). */
export const charge = (g, th, amount) => pay(g, th, amount);

// ------------------------------------------------------------------------------- coming and going
/** The park's Main Gate (a thing with GATE), if it has one: the thing and the squares in front of and behind it. */
function gateOf() {
  for (const th of things()) {
    const def = defOf(th);
    if (def?.GATE && th.built && !isBusy(th)) return { th, def, a: enterOf(th, def), b: at(th, def.enter[0], 0, def.size[1]) };
  }
  return undefined;
}

/** The words guests say on the way out: the list for the most stars that is not above the park's. */
const byeWords = (s, Z) => Array.isArray(Z.says.bye) ? Z.says.bye : SAYS.bye[Object.keys(SAYS.bye).map(Number).filter((k) => k <= s).pop() ?? 1];

// Guests walk home to one of a few squares, the same ones for everybody (every goal needs a field of its own).
const HOMES = 6;
function homeFor(c, Z) {
  const site = enterOf(Z.site());
  const key = `${site.x},${site.z}`; // (the middle of the map they are on)
  if (key !== Z.homesOf) Z.homes = [];
  Z.homesOf = key;
  Z.homes = Z.homes.filter(Z.grid.onMap);
  if (Z.homes.length < HOMES && !Z.homes.includes(c)) Z.homes.push(c);
  return Z.homes.includes(c) ? c : pick(Z.homes);
}

/** who (left out: an ordinary guest): { look, kid, party, with: a guest to walk in behind, cell: the walk-map square they
 *  start on, car: what they came in }; who.g = the new guest
 *  -> words: why nobody could come ("" = somebody did) */
function spawnGuest(who, Z = WARM) {
  const { fieldTo, cellIndex, onMap, cellAtSteps, standAt } = Z.grid;
  const cantReach = `Guests can't reach ${Z.desk}. Clear the ground in front of its desk.`;
  const site = Z.site();
  const e = enterOf(site);
  const F = fieldTo(e.x, e.z);
  if (!F) return cantReach;
  // with a Main Gate guests turn up outside it and walk in through it (whichever way round it was built)
  const ahead = who?.with;
  const from = who?.cell;
  let c = ahead && onMap(ahead.c0) ? ahead.c0 : -1;
  let way = c >= 0 ? [...ahead.way0] : [];
  const gate = c >= 0 || Z !== WARM ? undefined : gateOf();
  if (gate) {
    const ia = cellIndex(gate.a.x, gate.a.z);
    const ib = cellIndex(gate.b.x, gate.b.z);
    if (onMap(ia) && onMap(ib) && F[ia] !== FAR && F[ib] !== FAR) {
      const [out, inn] = F[ia] >= F[ib] ? [gate.a, gate.b] : [gate.b, gate.a];
      const Fo = fieldTo(out.x, out.z);
      const io = cellIndex(out.x, out.z);
      if (from !== undefined) {
        // (from a car: through the gate if the car is on the outside of it)
        if (Fo && onMap(from) && F[from] !== FAR && F[from] > F[io] && Fo[from] !== FAR) c = from;
      } else for (let i = 0; Fo && i < 12 && c < 0; i++) {
        const k = cellAtSteps(Fo, 5, 10);
        if (k >= 0 && F[k] !== FAR && F[k] > F[io] && Fo[k] >= 2) c = k;
      }
      if (c >= 0) way = [out, inn];
    }
  }
  if (c < 0) c = from ?? cellAtSteps(F, PARK.FROM[0], PARK.FROM[1]);
  if (c < 0 || !onMap(c) || F[c] === FAR || F[c] < 2) return cantReach;
  const pos = standAt(c);
  const plan = who ?? (Z === WARM ? hooks.plan?.() : undefined);
  const kid = who ? who.kid : !plan && Math.random() < PARK.KIDS;
  const look = plan?.look ?? pick(kid ? Z.kids : Z.grownUps);
  let e2;
  try {
    e2 = OW().spawnEntity(IDS.guest, pos);
    e2.setProperty("bounce:look", look);
  } catch {
    return "";
  }
  const s = Math.max(1, Z.level());
  const g = {
    zone: Z, e: e2, id: e2.id, no: ++count, kid, look, mood: M.start, goes: randInt(...Z.goes[s - 1]) + (Z === WARM ? upAmount("stay") : 0), hungry: false, done: {}, skip: {},
    state: "come", cell: c, home: homeFor(from === undefined ? c : cellAtSteps(F, PARK.FROM[0], PARK.FROM[1]), Z), pos, yaw: 0, wob: { x: rand(-0.22, 0.22), z: rand(-0.22, 0.22) }, next: -1,
    t: 0, pose: "", paid: 0, stuck: 0, moved: true, way, back: way.length ? [way[1], way[0]] : [], sneak: plan?.sneak,
    party: !!who?.party, car: who?.car, c0: c, way0: [...way],
  };
  guests.set(g.id, g);
  if (who) who.g = g;
  setPose(g, "walk");
  if (!plan && Math.random() < 0.5) say(g, pick(Z.says.come));
  return "";
}

export const addGuest = (who) => (spawnGuest(who) ? undefined : who.g);

export function drop(g) {
  if (g.state === "use" || g.state === "wait") leaveThing(g);
  guests.delete(g.id);
  try {
    g.e.remove();
  } catch {}
}
function dropAll() {
  for (const g of [...guests.values()]) drop(g);
}

/** Take a guest off the thing it is on (or waiting for). */
function leaveThing(g) {
  const th = thingById(g.dest);
  if (!th) return;
  const def = defOf(th);
  try {
    if (g.state === "use") brainOf(def)?.stop?.(th, def, g);
  } catch (e) {
    console.warn(`[bounce] ${def?.key} stop: ${e}`);
  }
  rt(th).riders.delete(g);
  g.use = undefined;
}

/** A thing is being packed up or rebuilt: its guests step out and pick something else. */
export function evictFrom(th) {
  for (const g of guests.values()) {
    if (g.dest !== th.id) continue;
    const { cellIndex, onMap, standAt } = g.zone.grid;
    if (g.state === "use") {
      leaveThing(g);
      const c = cellIndex(enterOf(th).x, enterOf(th).z);
      if (onMap(c)) {
        place(g, standAt(c));
        g.cell = c;
      }
    }
    if (g.state === "use" || g.state === "wait" || g.state === "go") {
      g.state = "pick";
      g.next = -1;
    }
  }
}

// ------------------------------------------------------------------------------- walking
/** Take one tick's walk along a field. -> "there" | "going" | "stuck" */
export function walk(g, F, speed = PARK.WALK) {
  const { onMap, nearestCell, nextStep, standAt } = g.zone?.grid ?? waterGrid; // (robbers have no zone)
  if (!onMap(g.cell)) {
    const n = nearestCell(g.pos.x, g.pos.z, 6);
    if (n < 0) return "stuck";
    g.cell = n;
    g.next = -1;
  }
  if (g.next >= 0 && !onMap(g.next)) g.next = -1;
  if (g.next < 0) {
    if (F[g.cell] === 0) return "there";
    if (F[g.cell] === FAR) return "stuck";
    g.next = nextStep(F, g.cell);
    if (g.next < 0) return "stuck";
  }
  const to = standAt(g.next);
  if (F[g.next] !== 0) {
    to.x += g.wob.x;
    to.z += g.wob.z;
  }
  setPose(g, "walk");
  if (glide(g, to, g.far ? speed * 2.15 : speed)) {     // (far: see the park's clock)
    g.cell = g.next;
    g.next = -1;
    if (F[g.cell] === 0) return "there";
  }
  return "going";
}

// ------------------------------------------------------------------------------- choosing
const fits = (def, g) => def.who === "all" || (def.who === "kids") === g.kid;

function choose(g) {
  // (a closed park: guests finish what they are doing, then head home)
  const { lost, says, open, grid } = g.zone;
  if (g.goes <= 0 || !open()) return goHome(g);
  const now = system.currentTick;
  const opts = [];
  for (const th of things()) {
    const def = defOf(th);
    if (!def || parkOf(def) !== g.zone || !th.built || th.broken || isBusy(th) || def.brain === "checkin" || def.brain === "lodge" || def.PARKING || def.STAFF_ONLY || !brainOf(def) || !fits(def, g)) continue;
    const e = enterOf(th, def);
    const F = grid.fieldTo(e.x, e.z);
    if (!F || F[g.cell] === FAR) {
      lost.add(th.id);
      continue;
    }
    lost.delete(th.id);
    if ((g.skip[th.id] ?? 0) > now) continue;
    opts.push([th, def]);
  }
  if (g.hungry) {
    const food = opts.filter(([, def]) => def.food);
    g.hungry = false;
    if (food.length) return setOff(g, pick(food)[0]);
    if (!g.grumbled) {
      g.grumbled = true;
      say(g, pick(says.hungry));
      g.mood += M.hungry;
      g.want = "food";
    }
  }
  const rides = opts.filter(([, def]) => !(def.brain === "rest" && g.rested));
  if (!rides.length) {
    say(g, pick(lost.size ? says.lost : says.nothing));
    g.mood += M.nothing;
    g.want = "more";
    return goHome(g);
  }
  // done it all already, and there isn't much here: some guests call it a day
  if (rides.every(([, def]) => g.done[def.key]) && rides.length < 3 && Math.random() < 0.4) {
    say(g, pick(says.nothing));
    g.mood += M.nothing / 2;
    g.want = "more";
    return goHome(g);
  }
  const rows = rides.map(([th, def]) => {
    // (the cheap rides get plenty of guests too: PARK.PULL evens out how much a big ride pulls more than a small one)
    let w = PARK.PULL[0] + PARK.PULL[1] * (def.pull ?? def.fun);
    if (g.done[def.key]) w *= PARK.AGAIN;
    if (th.id === g.last) w *= 0.3;
    if (def.food) w *= 0.3;
    if (def.brain === "rest") w *= 0.6;
    if (def.SHOP) w *= def.LATER && def.theme ? 0.2 : 0.5;
    if (def.SHOP && g.bought) w *= g.bought > 1 ? 0.1 : 0.4; // (their hands are full)
    if (rt(th).riders.size >= def.cap) w *= 0.4;
    return [th, w];
  });
  setOff(g, pickWeighted(rows));
}

function setOff(g, th) {
  g.dest = th.id;
  g.state = "go";
  g.next = -1;
  g.stuck = 0;
}

export function goHome(g) {
  g.state = "leave";
  g.next = -1;
  g.dest = undefined;
  const Z = g.zone;
  const site = Z.site();
  const s = Math.max(1, Z.level());
  g.mood = Math.max(0, Math.min(100, g.mood));
  Z.note(g.mood);
  Z.wantLog = [...Z.wantLog, g.want ?? ""].slice(-12);
  if (g.mood >= M.tip && site) {
    pay(g, site, Z.tip, true);
    say(g, pick(Z.says.tip));
  } else if (!isSaying(g) && Math.random() < 0.7) say(g, pick(byeWords(g.mood < M.sad ? 1 : s, Z)));
}

// ------------------------------------------------------------------------------- at a thing
function roomAt(th, def, g) {
  const brain = brainOf(def);
  return brain.room ? brain.room(th, def, g) : rt(th).riders.size < def.cap;
}

function begin(g, th, def) {
  if (!def.LATER) pay(g, th, def.ticket);
  hooks.paid?.(g, th, def);
  th.n = (th.n ?? 0) + 1;
  rt(th).riders.add(g);
  g.enterY = g.pos.y;
  g.state = "use";
  try {
    brainOf(def).start(th, def, g);
  } catch (e) {
    console.warn(`[bounce] ${def.key} start: ${e}`);
    finish(g, th, def);
  }
}

/** Start a guest at a thing at once, wherever they stand (out of a ride and into its gift shop). */
export const enterThing = begin;

function finish(g, th, def) {
  leaveThing(g);
  g.mood += (def.pull ?? def.fun) * 2 * (g.done[def.key] ? M.repeat : 1);
  g.done[def.key] = (g.done[def.key] ?? 0) + 1;
  g.last = th.id;
  if (def.brain === "rest") g.rested = true;
  else if (!g.pass && !(def.group === "rides" && def.fun <= PARK.CHEAP_FUN && Math.random() < PARK.CHEAP_FREE)) g.goes--; // (a quick go on a small ride is often one extra)   (pass: they only walked out through a ride's gift shop)
  g.pass = false;
  if (def.food) g.hungry = false;
  else if (def.brain !== "rest" && !def.SHOP && Math.random() < PARK.HUNGRY) g.hungry = true;
  const { cellIndex, onMap } = g.zone.grid;
  const c = cellIndex(enterOf(th, def).x, enterOf(th, def).z);
  if (onMap(c)) g.cell = c;
  g.next = -1;
  if (hooks.finished?.(g)) return;
  g.state = "pick";
  setPose(g, "stand");
}

// ------------------------------------------------------------------------------- one guest, one tick
function stepGuest(g) {
  const now = system.currentTick;
  const Z = g.zone;
  const { fieldTo, standAt } = Z.grid;
  switch (g.state) {
    case "come": {
      const site = Z.site();
      if (!site) return drop(g);
      const e = g.way.length ? g.way[0] : enterOf(site);
      const F = fieldTo(e.x, e.z);
      const r = F ? walk(g, F) : "stuck";
      if (g.way.length) {
        // through the gate first (if that does not work out, straight to the Check-In Station)
        if (r === "there") {
          g.way.shift();
          g.next = -1;
          g.stuck = 0;
        } else if (r === "stuck" && ++g.stuck > 40) {
          g.way = [];
          g.back = [];
          g.stuck = 0;
        }
        return;
      }
      if (r === "there") {
        g.state = "checkin";
        g.t = now + 30;
        setPose(g, "point");
        face(g, yawOf(site, 0));
        if (Math.random() < 0.5) say(g, pick(Z.says.checkin));
      } else if (r === "stuck" && ++g.stuck > 60) drop(g);
      return;
    }
    case "checkin": {
      if (now < g.t) return;
      const site = Z.site();
      if (!site) return drop(g);
      pay(g, site, Z.fee());
      site.n = (site.n ?? 0) + 1;
      g.state = "pick";
      if (Z !== WARM) return;
      if (!g.party || !hooks.partyIn?.(g)) hooks.checkedIn?.(g);
      return;
    }
    case "act":
      // (somebody else's doing: g.act moves the guest until it puts it in another state)
      g.act(g);
      return;
    case "pick":
      setPose(g, "stand");
      choose(g);
      return;
    case "go": {
      const th = thingById(g.dest);
      const def = th && defOf(th);
      if (!th || !def || !th.built || isBusy(th)) {
        g.state = "pick";
        return;
      }
      const e = enterOf(th, def);
      const F = fieldTo(e.x, e.z);
      const r = F ? walk(g, F) : "stuck";
      if (r === "there") {
        if (roomAt(th, def, g)) begin(g, th, def);
        else {
          g.state = "wait";
          g.t = now + PARK.PATIENCE * 20 * (Z === WARM ? 1 + upAmount("mood") : 1);
          setPose(g, "stand");
          face(g, yawOf(th, 0));
        }
      } else if (r === "stuck" && ++g.stuck > 40) {
        g.skip[th.id] = now + 1200;
        g.state = "pick";
      }
      return;
    }
    case "wait": {
      if (now % 10 !== g.id.length % 10) return;
      const th = thingById(g.dest);
      const def = th && defOf(th);
      if (!th || !def || !th.built || isBusy(th)) {
        g.state = "pick";
        return;
      }
      if (roomAt(th, def, g)) begin(g, th, def);
      else if (now >= g.t) {
        say(g, pick(Z.says.wait));
        g.mood += M.wait;
        g.want = "room";
        g.skip[th.id] = now + 900;
        g.state = "pick";
      }
      return;
    }
    case "use": {
      const th = thingById(g.dest);
      const def = th && defOf(th);
      if (!th || !def) {
        g.state = "pick";
        return;
      }
      let done = true;
      try {
        done = brainOf(def).step(th, def, g);
      } catch (e) {
        console.warn(`[bounce] ${def.key} step: ${e}`);
      }
      if (done) finish(g, th, def);
      return;
    }
    case "leave": {
      if (g.back.length) {
        // out through the gate
        const F = fieldTo(g.back[0].x, g.back[0].z);
        const r = F ? walk(g, F, g.hurry) : "stuck";
        if (r === "there") {
          g.back.shift();
          g.next = -1;
          g.stuck = 0;
        } else if (r === "stuck" && ++g.stuck > 30) {
          g.back = [];
          g.stuck = 0;
        }
        return;
      }
      if (g.car && hooks.toCar?.(g)) return;
      const p = standAt(g.home);
      const F = fieldTo(Math.floor(p.x), Math.floor(p.z));
      const r = F ? walk(g, F, g.hurry) : "stuck";
      if (r === "there" || (r === "stuck" && ++g.stuck > 20)) drop(g);
      return;
    }
  }
}

// ------------------------------------------------------------------------------- the park's clock
const seenBy = (near, q) => near.some(({ l }) => (l.x - q.x) ** 2 + (l.z - q.z) ** 2 < 48 * 48);
const AFOOT = new Set(["come", "go", "leave"]);
system.runInterval(() => {
  if (!active) return;
  tickThings();
  const T = system.currentTick;
  const near = playersNow();
  for (const g of [...guests.values()]) {
    if (!g.e.isValid) {
      drop(g);
      continue;
    }
    // (a guest nobody is near: every other tick, twice as far when walking, and moved every other tick. That is the dearest part of the
    // park, and from there nobody can tell)
    const far = !seenBy(near, g.pos);
    const rest = far && (g.no + T) % 2 === 1;
    if (rest && AFOOT.has(g.state)) continue;
    g.far = far && AFOOT.has(g.state);
    try {
      stepGuest(g);
    } catch (e) {
      console.warn(`[bounce] guest: ${e}`);
      drop(g);
      continue;
    }
    hush(g);
    if (rest || !guests.has(g.id)) continue;
    if (!flush(g)) drop(g);
  }
}, 1);

// (a birthday party comes on top of the guests the park has room for)
const partyGuests = () => [...guests.values()].filter((g) => g.party).length;
const playerNear = (site, far) => {
  if (!site?.built) return false;
  const c = enterOf(site);
  return world.getAllPlayers().some((p) => p.dimension.id === "minecraft:overworld" && (p.location.x - c.x) ** 2 + (p.location.z - c.z) ** 2 <= far ** 2);
};
let second = 0;
system.runInterval(() => {
  const site = siteThing();
  const snow = lodge();
  const now = system.currentTick;
  // (somebody near one of the parks keeps both of them going)
  if (!playerNear(site, PARK.ACTIVE) && !playerNear(snow, WINTER.ACTIVE)) {
    if (active) dropAll();
    active = false;
    keepPark(undefined);
    keepWinter(undefined);
    return;
  }
  if (!active) {
    active = true;
    for (const Z of PARKS) Z.nextAt = now + PARK.FIRST * 20;
  }
  if (second % 5 === 0) {
    keepPark(site?.built ? enterOf(site) : undefined);
    keepWinter(snow?.built ? enterOf(snow) : undefined);
  }
  second++;
  // things' helpers; guests left over from before the game was closed
  if (second % 3 === 0) for (const th of things()) ensureMobs(th);
  if (second % 5 === 1) {
    try {
      for (const e of OW().getEntities({ type: IDS.guest })) if (!guests.has(e.id)) e.remove();
    } catch {}
  }
  for (const Z of PARKS) {
    if (!Z.site()?.built) {
      Z.why = "";
      for (const g of [...guests.values()]) if (g.zone === Z) drop(g);
      continue;
    }
    Z.grid.gridTick();
    newGuest(Z, now);
  }
}, 20);

/** One park's next guest, when it is time. */
function newGuest(Z, now) {
  const s = Z.level();
  const warm = Z === WARM;
  const free = Z.most() - guestCount(warm ? undefined : "winter") + (warm ? partyGuests() - (hooks.coming?.() ?? 0) : 0);
  Z.why = "";
  if (!Z.open()) Z.why = `The park is closed. Open it at the ${warm ? "Check-In Desk" : "Lodge's desk"}.`;
  else if (!s) Z.why = Z.first;
  else if (!Z.grid.gridReady()) Z.why = "";
  else if (warm && (Z.why = hooks.mayCome?.() ?? "")) Z.nextAt = Math.max(Z.nextAt, now + 40);
  else if (free > 0 && now >= Z.nextAt) {
    Z.why = warm && hooks.byCar?.(free) ? "" : spawnGuest(undefined, Z);
    const [lo, hi] = Z.every[s - 1];
    const h = Z.happy();
    const happy = h === undefined ? 1 : 1.25 - 0.5 * (h / 100); // a happy park: up to a quarter more guests
    Z.nextAt = now + Math.round((rand(lo, hi) * 20 * happy) / (T.rate * Z.more()));
  }
}

// ------------------------------------------------------------------------------- talking to a guest
function thought(g) {
  const mood = g.mood >= 80 ? "I love this park!" : g.mood >= 55 ? "I'm having a nice time." : g.mood >= M.sad ? "It's okay, I suppose." : "I'm not having much fun.";
  const th = g.dest !== undefined ? thingById(g.dest) : undefined;
  const name = th ? defOf(th)?.name : undefined;
  let doing = "";
  if (g.state === "go" && name) doing = ` I'm off to the ${name}.`;
  else if (g.state === "wait" && name) doing = ` I'm waiting for the ${name}.`;
  else if (g.state === "use" && name) doing = ` The ${name} is fun!`;
  else if (g.state === "leave") doing = " I'm going home now.";
  else if (g.state === "come" || g.state === "checkin") doing = " I can't wait to get in!";
  const want = g.want === "food" ? " I wish there was something to eat." : g.want === "more" ? " I wish there was more to do." : g.want === "room" ? " The rides are too full." : "";
  return mood + doing + want;
}
world.afterEvents.playerInteractWithEntity.subscribe((ev) => {
  const g = guests.get(ev.target?.id);
  if (!g || hooks.partyTapped?.(g, ev.player) || hooks.tapped?.(g, ev.player)) return;
  tell(ev.player, `§bGuest:§r ${thought(g)}`);
});

// ------------------------------------------------------------------------------- tests
addDebug("guests", () => ({
  n: guestCount(),
  winter: guestCount("winter"),
  active,
  why: WARM.why,
  lost: PARKS.flatMap((Z) => [...Z.lost]),
  more: gateMore(),
  list: [...guests.values()].slice(0, 12).map((g) => [g.state, g.dest ?? -1, Math.round(g.mood), g.goes, g.paid, g.kid ? 1 : 0]),
}));
addDebugCommand("fast", (player, words) => {
  T.rate = Number(words[0]) || 1;
  for (const Z of PARKS) Z.nextAt = Math.min(Z.nextAt, system.currentTick + 20);
  reply(T.rate);
});
addDebugCommand("guest", (player, words) => reply(spawnGuest(undefined, zoned(words[0])) || "ok")); // guest winter: in the winter park
// (the guests' walk-in squares: [[x, z] outside the gate, [x, z] inside] for each of the first few guests still coming)
addDebugCommand("ways", () => reply([...guests.values()].slice(0, 8).map((g) => [g.state, g.way.map((p) => [p.x, p.z]), g.back.map((p) => [p.x, p.z])])));
addDebugCommand("where", () => reply([...guests.values()].slice(0, 10).map((g) => [g.state, Math.round(g.pos.x * 10) / 10, Math.round(g.pos.y * 10) / 10, Math.round(g.pos.z * 10) / 10, g.pose])));
addDebugCommand("thought", () => reply([...guests.values()].slice(0, 6).map(thought)));
addDebugCommand("goes", (player, words) => {
  for (const g of guests.values()) g.goes = Number(words[0]) || 0;
  reply(guests.size);
});
