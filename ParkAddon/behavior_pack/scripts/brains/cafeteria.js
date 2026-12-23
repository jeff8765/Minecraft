// What guests do at the cafeteria of tools/park/things/cafeteria.py (all three levels: Cafeteria, Big Cafeteria,
// Food Court, each with any of its add-ons: ../addons.js), brain "cafeteria":
//   a guest is given a free seat as it comes in (cap = the seats, so there is always one), walks in along the
//   front row and up to the counter with the shortest queue, waits its turn (pose "look"), orders at the front
//   (pose "point"; the ticket was paid when the go started), walks along the row in front of the counters to its
//   table's aisle and down to its chair, sits and eats (pose "munch" if the core has it, else "sit" with a little
//   look round now and then), says "Yum!", and walks back out along the aisle and the front row to the entrance.
// A PLAYER who taps a counter gets that counter's treat (def.treats: counter block -> item).
// The thing's table entry gives: counters [[x, z]], seats [{at: [x, y, z], yaw, aisle, counters: the
// counters a guest with this seat may go to (left out: any; an add-on has its own counters and seats)}], queue_z (where the front
// of a queue stands), front_z (the free front row), order (ticks at the front of the queue), time (seconds eating).
import { system, ItemStack } from "@minecraft/server";
import { rand, randInt, pick, giveItem, ding, tell, turn } from "../util.js";
import { POSES } from "../park_table.js";
import { thingById, defOf } from "../state.js";
import { pt, yawOf } from "../build.js";
import { setPose, glide, face, place, say } from "../people.js";
import { addBrain, rt, backToEntrance } from "../rides.js";
import { addDebugCommand, reply } from "../commands.js";
import { allGuests } from "../guests.js";
import { registerAddons } from "../addons.js";
import { WINGS, WING_SPECS, TREAT_NAMES, TOP, SIGN_SPEC } from "../cafeteria_table.js";

const now = () => system.currentTick;
const EAT_POSE = POSES.munch !== undefined ? "munch" : "sit";
const YUM = ["Yum!", "Yum yum!", "Yummy!", "So tasty!", "Mmm, yum!"];
const marked = new Set(); // (tests) guests made hungry by "cafehungry"
registerAddons(WINGS, WING_SPECS, TOP, SIGN_SPEC);

/** The cafeteria's own scratch: the queues (one list of guests a counter), who holds which seat, what was seen. */
function cafe(th, def) {
  const r = rt(th);
  if (!r.cafe || r.cafe.key !== (def.id ?? def.key)) {
    r.cafe = { key: def.id ?? def.key, lines: def.counters.map(() => []), seats: new Map() };
  }
  const c = r.cafe;
  for (const line of c.lines) for (let i = line.length - 1; i >= 0; i--) if (!r.riders.has(line[i])) line.splice(i, 1);
  for (const [i, who] of c.seats) if (!r.riders.has(who)) c.seats.delete(i);
  r.log ??= { n: 0, queued: 0, ordered: 0, sat: 0, yum: 0, back: 0, fed: 0, most: 0, sits: [], looks: 0 };
  return c;
}
const freeSeats = (def, c) => def.seats.map((_, i) => i).filter((i) => !c.seats.has(i));
const seated = (th) => [...rt(th).riders].filter((g) => g.use?.phase === "eat").length;

/** Where the guest at place i of counter k's queue stands (own squares). */
function queueSpot(def, k, i) {
  const [cx] = def.counters[k];
  return [cx + 0.5, 1, Math.max(def.front_z, def.queue_z - i)];
}

addBrain("cafeteria", {
  room(th, def) {
    const c = cafe(th, def);
    return rt(th).riders.size < def.cap && freeSeats(def, c).length > 0;
  },
  start(th, def, g) {
    const c = cafe(th, def);
    const seat = pick(freeSeats(def, c));
    c.seats.set(seat, g);
    const mine = def.seats[seat].counters ?? c.lines.map((_, i) => i);
    let k = mine[0];
    for (const i of mine) if (c.lines[i].length < c.lines[k].length) k = i;
    c.lines[k].push(g);
    const ex = def.enter[0] + 0.5;
    g.use = { phase: "in", seat, k, path: [[ex, 1, def.front_z], [def.counters[k][0] + 0.5, 1, def.front_z]], looked: false };
    rt(th).log.n++;
    if (marked.has(g.id)) rt(th).log.fed++;
  },
  step(th, def, g) {
    const u = g.use;
    const c = cafe(th, def);
    const log = rt(th).log;
    const T = now();
    switch (u.phase) {
      case "in": // along the front row to the bottom of the queue's column
        setPose(g, "walk");
        if (!glide(g, pt(th, ...u.path[0]))) return false;
        u.path.shift();
        if (!u.path.length) u.phase = "line";
        return false;
      case "line": {
        const i = Math.max(0, c.lines[u.k].indexOf(g));
        const p = pt(th, ...queueSpot(def, u.k, i));
        if (!glide(g, p)) {
          setPose(g, "walk");
          return false;
        }
        face(g, yawOf(th, 0));
        if (i > 0) {
          setPose(g, "look");
          if (!u.looked) (u.looked = true), log.queued++;
          return false;
        }
        setPose(g, "point");
        u.phase = "order";
        u.until = T + (def.order ?? 40);
        return false;
      }
      case "order":
        if (T < u.until) return false;
        log.ordered++;
        c.lines[u.k] = c.lines[u.k].filter((x) => x !== g); // the next guest steps up
        {
          const s = def.seats[u.seat];
          const ax = s.aisle;
          u.path = [[ax, 1, def.queue_z], [ax, 1, s.at[2]], s.at];
        }
        u.phase = "toSeat";
        return false;
      case "toSeat":
        setPose(g, "walk");
        if (!glide(g, pt(th, ...u.path[0]))) return false;
        u.path.shift();
        if (u.path.length) return false;
        {
          const s = def.seats[u.seat];
          place(g, pt(th, ...s.at), yawOf(th, s.yaw));
          setPose(g, EAT_POSE);
          u.phase = "eat";
          u.until = T + Math.round(rand(def.time[0], def.time[1]) * 20);
          u.bob = T + randInt(20, 40);
          log.sat++;
          const n = seated(th);
          if (n > log.most) log.most = n;
          if (log.sits.length < 40) log.sits.push([...s.at, u.seat]);
        }
        return false;
      case "eat": {
        const s = def.seats[u.seat];
        if (T >= u.bob) {
          // a little look round between bites (or a munch, when the core has the pose)
          u.bob = T + randInt(25, 45);
          face(g, yawOf(th, s.yaw + (EAT_POSE === "sit" ? rand(-25, 25) : rand(-8, 8))));
          log.looks++;
        }
        if (T < u.until) return false;
        say(g, pick(YUM));
        log.yum++;
        face(g, yawOf(th, s.yaw));
        setPose(g, "happy");
        u.phase = "full";
        u.until = T + 20;
        return false;
      }
      case "full":
        if (T < u.until) return false;
        {
          const s = def.seats[u.seat];
          u.path = [[s.aisle, 1, s.at[2]], [s.aisle, 1, def.front_z]];
        }
        u.phase = "out";
        return false;
      case "out":
        if (u.path.length) {
          setPose(g, "walk");
          if (glide(g, pt(th, ...u.path[0]))) {
            u.path.shift();
            if (!u.path.length) cafe(th, def).seats.delete(u.seat); // out of the chair's row: the seat is free
          }
          return false;
        }
        if (!backToEntrance(th, def, g)) return false;
        rt(th).log.back++;
        return true;
    }
    return true;
  },
  stop(th, def, g) {
    const r = rt(th);
    if (!r.cafe) return;
    for (const line of r.cafe.lines) {
      const i = line.indexOf(g);
      if (i >= 0) line.splice(i, 1);
    }
    for (const [i, who] of r.cafe.seats) if (who === g) r.cafe.seats.delete(i);
  },
  cleanup(th) {
    delete rt(th).cafe;
  },
  tap(th, def, player, block) {
    const treat = def.treats?.[block?.typeId];
    if (!treat || player.isSneaking) return false;
    const r = rt(th);
    r.taps ??= new Map();
    const T = now();
    if (T - (r.taps.get(player.id) ?? -100) < 30) return true;
    r.taps.set(player.id, T);
    giveItem(player, new ItemStack(treat, 1));
    ding(player, "random.pop", 1.2);
    tell(player, `§eHere you go: ${TREAT_NAMES[treat] ?? "a treat"}!§r It's your park, so it's free. §7(Sneak and tap to see how the ${def.name} is doing.)`);
    return true;
  },
});

// ------------------------------------------------------------------------------- for the tests
// cafe <id>: the guests at a cafeteria now ([phase, x, y, z (own squares), pose, seat, counter, place in queue]),
// queue lengths, seats taken, and what has been seen there.
addDebugCommand("cafe", (player, words) => {
  const th = thingById(Number(words[0]));
  if (!th) return reply("no such thing");
  const def = defOf(th);
  const r = rt(th);
  const c = r.cafe;
  const riders = [...r.riders].map((g) => {
    const [a, b] = toLocal(th, g.pos);
    return [g.use?.phase, a, Math.round((g.pos.y - th.y) * 100) / 100, b, g.pose, g.use?.seat, g.use?.k,
      c ? c.lines[g.use?.k]?.indexOf(g) : -1];
  });
  reply({ key: def.key, riders, lines: c ? c.lines.map((l) => l.length) : [], seats: c ? c.seats.size : 0,
    seated: seated(th), log: r.log ?? null, eat_pose: EAT_POSE });
});

/** A world point as the thing's own (x, z), to 2 places. */
function toLocal(th, p) {
  const [a, b] = turn(p.x - th.x - 0.5, p.z - th.z - 0.5, (4 - th.f) & 3);
  return [Math.round((a + 0.5) * 100) / 100, Math.round((b + 0.5) * 100) / 100];
}

// cafehungry: make the guests who are walking about (not on anything) hungry -> how many; cafehungry ?: those guests
// that are still in the park, and whether each is still hungry
addDebugCommand("cafehungry", (player, words) => {
  const all = [...allGuests()];
  if (words[0] === "?") return reply(all.filter((g) => marked.has(g.id)).map((g) => [g.id, g.hungry, g.state]));
  let n = 0;
  for (const g of all) {
    if (g.state === "use" || g.state === "leave" || marked.size >= 4) continue;
    g.hungry = true;
    marked.add(g.id);
    n++;
  }
  reply(n);
});
