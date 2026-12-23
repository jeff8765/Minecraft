// The hotel (plans and numbers: tools/park/things/hotel.py; notes: ParkAddon/design/hotel.md), brain "hotel", all three levels.
//
// A GUEST checks in at the desk, floats up the bubble lift, sleeps in a bed ("Zzz..."), wakes up wanting GO.MORE_GOES more
// things to do, perhaps has a swim on the roof (the best hotel), and floats down the other lift.
// A PLAYER has a suite with a real bed and door; rings the bell; orders room service on the duck telephone (Quackers brings
// it); tidies messy beds for a tip; and has pillow fights (guests throw back). Nothing here hurts anybody.
//
//   def.HOTEL = { slabs: y of the storeys' floors, beds: [{ at: the foot's square, colour, way: points from the door to the bed,
//     door: x of the room's door, back }], extras: the suite's beds and door, suite, desks, desk_z, duck, up, down, lanes, pool }
//   H = rt(th).hotel = { beds: Map bed number -> its guest, lines: the queues at the desk, mess: Map bed number -> the tick
//     Quackers makes it, swim: Map pool spot -> guest, duck: { e, pos, yaw, job, path }, log: what has been seen (tests) }
// A bed's blocks show how it is ("" tidy, "_messy", "_full"), so a mess is still there after the game was closed.
import { system, world, ItemStack, BlockPermutation } from "@minecraft/server";
import { OW, pick, rand, randInt, blockAt, turn, giveItem, ding, sound, particle, tell, actionBar, title } from "../util.js";
import { POSES } from "../park_table.js";
import { GO, SAYS, IDS, TREATS, DUCK_POSES, SLEEP } from "../hotel_table.js";
import { things, thingById, defOf, addMoney, $ } from "../state.js";
import { at, pt, yawOf, worldDir, isBusy } from "../build.js";
import { setPose, say, isSaying, glide, face, place, flush } from "../people.js";
import { addBrain, rt, spawnMob, mobNamed, backToEntrance, entrancePoint } from "../rides.js";
import { allGuests } from "../guests.js";
import { addDebugCommand, reply } from "../commands.js";

const now = () => system.currentTick;
const valid = (e) => !!e?.isValid;
const NEAR = 48; // the duck and the bubbles rest when no player is this near

function hotel(th) {
  return (rt(th).hotel ??= {
    beds: new Map(), lines: [[], [], []], mess: new Map(), swim: new Map(), duck: undefined, order: 0, rings: [], seen: false, looked: false,
    log: { n: 0, desk: 0, slept: 0, woke: 0, swam: 0, back: 0, stopped: 0, tidied: 0, maid: 0, served: 0, rings: 0, most: 0, rested: [], times: [], at: [] },
  });
}
/** A world point in the thing's own squares: [x, y, z]. */
function own(th, p) {
  const [a, b] = turn(p.x - th.x - 0.5, p.z - th.z - 0.5, (4 - th.f) & 3);
  return [a + 0.5, p.y - th.y, b + 0.5];
}
/** The middle of a hotel's ground floor, and the players near it. */
const playersNear = (th, def, far) => {
  const c = pt(th, def.size[0] / 2, 1, def.size[1] / 2);
  return world.getAllPlayers().filter((p) => p.dimension.id === "minecraft:overworld" && (p.location.x - c.x) ** 2 + (p.location.z - c.z) ** 2 < far * far);
};

// ------------------------------------------------------------------------------- the beds
const BED = /^park:hotel_bed_(head|foot)_[a-z]+?(_messy|_full)?$/;
const bedId = (part, colour, how) => `park:hotel_bed_${part}_${colour}${how}`;
/** Make a guest bed look tidy (""), "_messy" or "_full" (only where a bed of ours still stands). */
function setBed(th, b, how) {
  const [x, y, z] = b.at;
  const dir = worldDir(th, "-z");
  for (const [part, dz] of [["foot", 0], ["head", 1]]) {
    const block = blockAt(OW(), at(th, x, y, z + dz));
    if (block && BED.test(block.typeId)) block.setPermutation(BlockPermutation.resolve(bedId(part, b.colour, how), { "minecraft:cardinal_direction": dir }));
  }
}
/** Which guest bed has a block at p? -> its number, or -1 */
const bedAt = (th, h, p) =>
  h.beds.findIndex((b) => [0, 1].some((n) => {
    const q = at(th, b.at[0], b.at[1], b.at[2] + n);
    return q.x === p.x && q.y === p.y && q.z === p.z;
  }));
function leaveMess(th, H, i) {
  H.mess.set(i, now() + randInt(...GO.MAID) * 20);
}
/** (after the game was closed: beds that were messy still are; the ones guests lay in are made) */
function lookAtBeds(th, h, H) {
  h.beds.forEach((b, i) => {
    const how = BED.exec(blockAt(OW(), at(th, ...b.at))?.typeId ?? "")?.[2];
    if (how === "_messy") leaveMess(th, H, i);
    else if (how === "_full" && !H.beds.has(i)) setBed(th, b, "");
  });
}

// ------------------------------------------------------------------------------- the suite's real beds and door
// (they need block states a plan cannot give, so they are put there by this script; own direction "+z" = the bed's head)
const BED_DIR = { south: 0, west: 1, north: 2, east: 3 };
const SUITE = /^minecraft:(bed|cherry_door)$/;
function parts(th, x) {
  const [a, b, c] = x.at;
  if (x.k === "bed") {
    const direction = BED_DIR[worldDir(th, "+z")];
    return [0, 1].map((n) => ({ at: at(th, a, b, c + n), perm: () => BlockPermutation.resolve("minecraft:bed", { direction, head_piece_bit: !!n }) }));
  }
  const dir = worldDir(th, "-x"); // (a door's direction is a quarter turn round from the way through it)
  return [0, 1].map((n) => ({ at: at(th, a, b + n, c), perm: () => BlockPermutation.resolve("minecraft:cherry_door", { "minecraft:cardinal_direction": dir, upper_block_bit: !!n }) }));
}
function putExtras(th, h) {
  for (const x of h.extras) {
    const ps = parts(th, x);
    const have = ps.map((p) => blockAt(OW(), p.at));
    if (have.some((b) => !b) || have.every((b) => SUITE.test(b.typeId))) continue;
    ps.forEach((p, i) => have[i].setPermutation(BlockPermutation.resolve("minecraft:air")));
    ps.forEach((p, i) => have[i].setPermutation(p.perm()));
  }
}
function takeExtras(th, h) {
  for (const x of h.extras) for (const p of parts(th, x)) {
    const b = blockAt(OW(), p.at);
    if (b && SUITE.test(b.typeId)) b.setPermutation(BlockPermutation.resolve("minecraft:air"));
  }
}
function suiteDoor(th, h, open) {
  const x = h.extras.find((e) => e.k === "door");
  const b = blockAt(OW(), at(th, ...x.at));
  if (b?.typeId !== "minecraft:cherry_door" || b.permutation.getState("open_bit") === open) return;
  b.setPermutation(b.permutation.withState("open_bit", open));
  sound(OW(), open ? "random.door_open" : "random.door_close", b.location, { volume: 0.6 });
}
// players whose own bed was in a hotel that is being built taller: it moves up with the suite
const movers = new Map(); // thing id -> [player ids]
const spawnIn = (th, def, player) => {
  try {
    const p = player.getSpawnPoint();
    if (p?.dimension.id !== "minecraft:overworld") return false;
    const [x, , z] = own(th, { x: p.x + 0.5, y: p.y, z: p.z + 0.5 });
    return x > 0 && x < def.size[0] && z > 0 && z < def.size[1];
  } catch {
    return false;
  }
};

// ------------------------------------------------------------------------------- the staff
/** The receptionist says something (and is glad for a moment). */
function reception(th, text, ticks = 45) {
  const e = mobNamed(th, "0");
  if (!valid(e)) return;
  const H = hotel(th);
  const until = (H.talk = now() + ticks);
  try {
    e.setProperty("park:pose", POSES.happy);
    e.nameTag = text;
    system.runTimeout(() => {
      if (!valid(e) || H.talk !== until) return;
      e.setProperty("park:pose", POSES.stand);
      e.nameTag = "";
    }, ticks);
  } catch {}
}

function duckPose(d, name) {
  if (d.pose === name) return;
  d.pose = name;
  try {
    d.e.setProperty("park:pose", DUCK_POSES[name]);
  } catch {}
}
function duckSays(d, text, ticks = 50) {
  try {
    d.e.nameTag = text;
    d.quiet = now() + ticks;
  } catch {}
}
const tray = (d, on) => {
  try {
    d.e.setProperty("park:tray", on ? 1 : 0);
  } catch {}
};
const quack = (d) => sound(OW(), "mob.chicken.say", d.pos, { volume: 0.8, pitch: 0.7 });
/** From the lobby up to a storey's corridor, and back again (own points). */
const wayUp = (h, y, z = 8.7) => [[h.up[0], 1, z], [h.up[0], 1, h.up[1]], [h.up[0], y, h.up[1]], [h.up[0], y, h.lanes[0]]];
const wayDown = (h, y, z = 8.7) => [[h.down[0], y, h.lanes[1]], [h.down[0], y, h.down[1]], [h.down[0], 1, h.down[1]], [h.down[0], 1, z]];
const toBed = (h, b) => [[b.door, b.at[1], h.lanes[0]], ...b.way.map(([x, z]) => [x, b.at[1], z])];
const fromBed = (h, b) => [[b.way[0][0], b.at[1], b.way[0][1]], [b.door, b.at[1], h.lanes[1]]];

function sendDuck(th, h, H, job) {
  const d = H.duck;
  d.job = job;
  d.phase = "go";
  if (job.kind === "serve") {
    const s = h.suite;
    d.path = [...wayUp(h, s.y), [s.door + 0.5, s.y, h.lanes[0]], [s.door + 0.5, s.y, 6.3], [s.door + 0.5, s.y, 4.8], [12.8, s.y, 4.8]];
    tray(d, true);
  } else {
    const b = h.beds[job.bed];
    d.path = [...wayUp(h, b.at[1]), ...toBed(h, b)];
  }
}
function homeDuck(th, h, H) {
  const d = H.duck;
  const y = d.pos.y - th.y;
  const [x, , z] = own(th, d.pos);
  d.path = [];
  if (y > 2) {
    if (d.job?.kind === "serve") d.path.push([h.suite.door + 0.5, h.suite.y, 4.8], [h.suite.door + 0.5, h.suite.y, 6.3], [h.suite.door + 0.5, h.suite.y, h.lanes[1]]);
    else if (d.job) d.path.push(...fromBed(h, h.beds[d.job.bed]));
    else d.path.push([x, y, z]);
    d.path.push(...wayDown(h, d.job ? (d.job.kind === "serve" ? h.suite.y : h.beds[d.job.bed].at[1]) : y));
  }
  d.path.push(h.duck);
  d.phase = "home";
}
/** One tick of Quackers with something to do. */
function stepDuck(th, h, H) {
  const d = H.duck;
  const T = now();
  if (d.quiet && T >= d.quiet) {
    d.quiet = 0;
    try {
      d.e.nameTag = "";
    } catch {}
  }
  if (!d.phase) return;
  if (d.path.length) {
    duckPose(d, "roll");
    const to = d.path[0];
    if (d.job?.kind === "serve" && to[2] === 6.3 && to[1] > 2) suiteDoor(th, h, true);
    const [, y] = own(th, d.pos);
    const there = glide(d, pt(th, ...to), Math.abs(to[1] - y) > 0.3 ? GO.LIFT + 1 : GO.DUCK);
    if (there) {
      d.path.shift();
      if (d.phase === "home" && to[2] === h.lanes[1] && d.job?.kind === "serve") suiteDoor(th, h, false);
    }
    if (there && !d.path.length) {
      if (d.phase === "home") {
        d.phase = "";
        d.job = undefined;
        tray(d, false);
        face(d, yawOf(th, 180));
        duckPose(d, "idle");
      } else {
        d.phase = "do";
        d.t = T + 30;
        duckPose(d, "quack");
        quack(d);
        if (d.job.kind === "serve") {
          face(d, yawOf(th, 0));
          duckSays(d, pick(SAYS.serve), 60);
        } else duckSays(d, pick(SAYS.maid), 50);
      }
    }
    flush(d);
    return;
  }
  flush(d);
  if (T < d.t) return;
  if (d.job.kind === "serve") {
    serve(th, h, H, d.job);
    tray(d, false);
  } else if (H.mess.has(d.job.bed) && !H.beds.has(d.job.bed)) {
    makeBed(th, h, H, d.job.bed);
    H.log.maid++;
  }
  homeDuck(th, h, H);
}
function serve(th, h, H, job) {
  const p = world.getAllPlayers().find((q) => q.id === job.who);
  const at0 = H.duck.pos;
  H.log.served++;
  H.order = now() + GO.ORDER_REST;
  const close = p && p.dimension.id === "minecraft:overworld" && Math.hypot(p.location.x - at0.x, p.location.y - at0.y, p.location.z - at0.z) < 12;
  if (close) {
    giveItem(p, new ItemStack(job.treat, 1));
    ding(p, "random.pop", 1.2);
    tell(p, `§eQuackers:§r Room service! Here is ${TREATS[job.treat]}. §7Quack!`);
  } else {
    OW().spawnItem(new ItemStack(job.treat, 1), pt(th, 11.5, h.suite.y + 0.3, 4.5));
    if (p) tell(p, `§eQuackers:§r Nobody here? I'll leave ${TREATS[job.treat]} on your rug. §7Quack.`);
  }
  particle(OW(), "minecraft:heart_particle", { x: at0.x, y: at0.y + 1.4, z: at0.z });
}
function makeBed(th, h, H, i) {
  H.mess.delete(i);
  setBed(th, h.beds[i], "");
  const p = pt(th, h.beds[i].at[0] + 0.5, h.beds[i].at[1] + 0.9, h.beds[i].at[2] + 1);
  sound(OW(), "dig.cloth", p, { volume: 0.9, pitch: 1.2 });
  particle(OW(), IDS.feather, p);
}

// ------------------------------------------------------------------------------- guests
const w3 = (g) => g.wob.x * 0.8;
/** Send a guest along points in the thing's own squares. */
const send = (u, phase, path) => {
  u.phase = phase;
  u.path = path;
};
/** One tick along the way. -> true when there is no way left */
function onward(th, g, u) {
  if (!u.path.length) return true;
  const to = u.path[0];
  const lift = Math.abs(to[1] - (g.pos.y - th.y)) > 0.3;
  setPose(g, lift ? "happy" : "walk");
  if (glide(g, pt(th, ...to), lift ? GO.LIFT : GO.WALK)) u.path.shift();
  return !u.path.length;
}
// Lying down: the core's own pose "sleep" (people.py), or, while it has none, this animation played over standing still.
const LIE = "animation.park.hotel_guest.sleep";
const HAS_POSE = POSES.sleep !== undefined;
function lie(g, first) {
  if (HAS_POSE) return setPose(g, "sleep");
  if (first) setPose(g, "stand");
  try {
    g.e.playAnimation(LIE, { controller: "park_sleep", blendOutTime: 0, stopExpression: "q.property('park:pose') != 0" });
  } catch {}
}
function getUp(g) {
  if (!HAS_POSE)
    try {
      g.e.playAnimation("animation.park.guest.stand", { controller: "park_sleep", blendOutTime: 0, stopExpression: "1" });
    } catch {}
  setPose(g, "happy");
}
const sleepers = (th) => [...rt(th).riders].filter((g) => g.use?.phase === "sleep");

function freeBed(h, H) {
  const free = h.beds.map((_, i) => i).filter((i) => !H.beds.has(i));
  const tidy = free.filter((i) => !H.mess.has(i));
  return pick(tidy.length ? tidy : free);
}
/** A guest is out of bed (rested, or taken away in the middle of the night). */
function outOfBed(th, h, H, i, neat = false) {
  H.beds.delete(i);
  const mess = !neat && Math.random() < GO.MESSY;
  setBed(th, h.beds[i], mess ? "_messy" : "");
  if (mess) leaveMess(th, H, i);
  else H.mess.delete(i);
}

addBrain("hotel", {
  room(th, def) {
    return rt(th).riders.size < def.cap && hotel(th).beds.size < def.HOTEL.beds.length;
  },
  start(th, def, g) {
    const h = def.HOTEL;
    const H = hotel(th);
    const bed = freeBed(h, H);
    H.beds.set(bed, g);
    let k = 0;
    H.lines.forEach((l, i) => (k = l.length < H.lines[k].length ? i : k));
    H.lines[k].push(g);
    g.use = { bed, k, t0: now() };
    send(g.use, "in", [[8.5, 1, 0.5], [8.5, 1, 3.3]]);
    H.log.n++;
    H.log.most = Math.max(H.log.most, rt(th).riders.size);
  },
  step(th, def, g) {
    const u = g.use;
    const h = def.HOTEL;
    const H = hotel(th);
    const T = now();
    const b = h.beds[u.bed];
    switch (u.phase) {
      case "in":
        if (onward(th, g, u)) u.phase = "line";
        return false;
      case "line": {
        const i = Math.max(0, H.lines[u.k].indexOf(g));
        if (!glide(g, pt(th, h.desks[u.k], 1, Math.max(3.3, h.desk_z - i)), GO.WALK)) {
          setPose(g, "walk");
          return false;
        }
        face(g, yawOf(th, 0));
        setPose(g, i ? "look" : "point");
        if (i) return false;
        u.phase = "desk";
        u.until = T + GO.DESK;
        if (Math.random() < 0.6) say(g, pick(SAYS.in));
        return false;
      }
      case "desk":
        if (T < u.until) return false;
        H.lines[u.k] = H.lines[u.k].filter((x) => x !== g);
        H.log.desk++;
        if (Math.random() < 0.5) reception(th, pick(SAYS.welcome).replace("{name}", def.name));
        send(u, "up", [...wayUp(h, b.at[1], h.desk_z), ...toBed(h, b)].map((p, i) => (i && i < 3 ? [p[0] + w3(g), p[1], p[2]] : p)));
        return false;
      case "up":
        if (!onward(th, g, u)) return false;
        {
          const size = g.kid ? SLEEP.kid : 1;
          const [x, y, z] = b.at;
          H.mess.delete(u.bed);
          setBed(th, b, "_full");
          place(g, pt(th, x + 0.5, y + SLEEP.mattress + SLEEP.back * size, z + SLEEP.end - SLEEP.head * size), yawOf(th, 180));
          lie(g, true);
          u.phase = "sleep";
          u.until = T + Math.round(rand(def.time[0], def.time[1]) * 20 * (SLOW.sleep || 1));
          u.snore = Math.random() < GO.SNORE;
          u.talk = T + randInt(10, 40);
          H.log.slept++;
          if (H.log.at.length < 40) H.log.at.push([u.bed, ...own(th, g.pos).map((v) => Math.round(v * 100) / 100)]);
        }
        return false;
      case "sleep":
        if (!HAS_POSE && (T - u.until) % 100 === 0) lie(g);
        if (T >= u.talk) {
          u.talk = T + randInt(60, 110);
          say(g, `§b${pick(u.snore ? SAYS.snore : SAYS.sleep)}`, 2.4);
          if (u.snore) {
            sound(OW(), "mob.pig.say", g.pos, { volume: 0.25, pitch: 0.45 });
            const other = pick(sleepers(th).filter((o) => o !== g && Math.abs(o.pos.y - g.pos.y) < 1));
            if (other && Math.random() < 0.5) say(other, pick(SAYS.shh), 2);
          }
        }
        if (T < u.until) return false;
        outOfBed(th, h, H, u.bed);
        u.slept = true;
        getUp(g);
        place(g, pt(th, b.way[1][0], b.at[1], b.way[1][1]), yawOf(th, 180));
        say(g, pick(SAYS.wake));
        // rested: they want more of the park than before (once for each visit)
        if (!g.nap) {
          g.nap = true;
          g.goes += GO.MORE_GOES;
          if (H.log.rested.length < 40) H.log.rested.push([g.id, g.goes]);
        }
        H.log.woke++;
        u.phase = "wake";
        u.until = T + 26;
        return false;
      case "wake":
        if (T < u.until) return false;
        if (h.pool && H.swim.size < h.pool.spots.length && Math.random() < GO.SWIM) {
          const p = h.pool;
          u.spot = pick(p.spots.map((_, i) => i).filter((i) => !H.swim.has(i)));
          H.swim.set(u.spot, g);
          const [ux, uz] = h.up;
          const y = b.at[1];
          send(u, "toPool", [...fromBed(h, b), [ux, y, h.lanes[1]], [ux, y, uz], [ux, p.deck, uz], [ux, p.deck, p.edge[1]], [p.edge[0], p.deck, p.edge[1]], [p.spots[u.spot][0], p.swim, p.spots[u.spot][1]]]);
        } else send(u, "down", [...fromBed(h, b), ...wayDown(h, b.at[1], 4.6), [9.3, 1, 4.6], [8.5, 1, 2.6]]);
        return false;
      case "toPool":
        if (!onward(th, g, u)) return false;
        setPose(g, g.kid ? "splash" : "swim");
        say(g, pick(SAYS.pool));
        particle(OW(), "park:splash", g.pos);
        H.log.swam++;
        u.phase = "swim";
        u.until = T + randInt(GO.SWIM_TIME[0] * 20, GO.SWIM_TIME[1] * 20);
        u.turn = T + 40;
        return false;
      case "swim":
        if (T >= u.turn) {
          u.turn = T + randInt(30, 60);
          face(g, rand(-180, 180));
          if (g.kid) particle(OW(), "park:splash", g.pos);
        }
        if (T < u.until) return false;
        H.swim.delete(u.spot);
        {
          const p = h.pool;
          const [dx, dz] = h.down;
          send(u, "down", [[13.6, p.deck, p.edge[1]], [dx, p.deck, p.edge[1]], [dx, p.deck, dz], [dx, 1, dz], [dx, 1, 4.6], [9.3, 1, 4.6], [8.5, 1, 2.6]]);
        }
        return false;
      case "down":
        if (u.path.length && !onward(th, g, u)) return false;
        if (!backToEntrance(th, def, g)) return false;
        H.log.back++;
        if (H.log.times.length < 60) H.log.times.push(Math.round((T - u.t0) / 2) / 10);
        if (Math.random() < 0.4) say(g, pick(SAYS.bye));
        return true;
    }
    return true;
  },
  stop(th, def, g) {
    const H = rt(th).hotel;
    if (!H) return;
    H.lines = H.lines.map((l) => l.filter((x) => x !== g));
    for (const [i, who] of H.swim) if (who === g) H.swim.delete(i);
    for (const [i, who] of [...H.beds]) {
      if (who !== g) continue;
      if (g.use?.phase === "sleep") {
        outOfBed(th, def.HOTEL, H, i, true);
        getUp(g);
        H.log.stopped++;
      }
      H.beds.delete(i);
    }
  },
  tick(th, def, T) {
    const H = hotel(th);
    const h = def.HOTEL;
    if ((T + th.id) % 20 === 0) H.near = playersNear(th, def, NEAR).length > 0;
    const d = H.duck;
    if (d && valid(d.e) && (d.phase || d.quiet)) stepDuck(th, h, H);
    if (!H.near || (T + th.id) % 8) return;
    // bubbles, one storey of both lifts at a time
    const n = h.slabs.length + (h.pool ? 1 : 0);
    const y = (h.slabs[Math.floor((T + th.id) / 8) % n] ?? h.roof) + 1.2;
    particle(OW(), IDS.bubble, pt(th, 2, y, 12.5));
    particle(OW(), IDS.bubble, pt(th, 15, y, 12.5));
  },
  setup(th, def) {
    const h = def.HOTEL;
    const H = hotel(th);
    putExtras(th, h);
    if (!H.looked) {
      H.looked = true;
      lookAtBeds(th, h, H);
      suiteDoor(th, h, false);
      const s = h.suite;
      for (const id of movers.get(th.id) ?? []) {
        const p = world.getAllPlayers().find((q) => q.id === id);
        if (!p) continue;
        try {
          p.setSpawnPoint({ dimension: OW(), ...at(th, 13, s.y, 4) });
          tell(p, "§bYour bed moved up with the hotel!§r You still wake up in your suite.");
        } catch {}
      }
      movers.delete(th.id);
    }
    if (!valid(H.duck?.e)) {
      const e = mobNamed(th, "duck") ?? spawnMob(th, IDS.duck, "duck", h.duck, 180);
      H.duck = { e, pos: pt(th, ...h.duck), yaw: yawOf(th, 180), moved: true, phase: "", path: [], pose: "" };
      tray(H.duck, false);
      duckPose(H.duck, "idle");
      e.nameTag = "";
      flush(H.duck);
    }
    // a bed that has been a mess for a while: Quackers makes it (you see him do it if you are near)
    for (const [i, t] of H.mess) {
      if (now() < t || H.beds.has(i)) continue;
      if (!H.near) {
        makeBed(th, h, H, i);
        H.log.maid++;
      } else if (!H.duck.phase) {
        sendDuck(th, h, H, { kind: "maid", bed: i });
        break;
      }
    }
  },
  cleanup(th, def) {
    const who = world.getAllPlayers().filter((p) => spawnIn(th, def, p)).map((p) => p.id);
    if (who.length) movers.set(th.id, who);
    takeExtras(th, def.HOTEL);
    delete rt(th).hotel;
  },
  tap(th, def, player, block) {
    if (player.isSneaking) return false;
    const h = def.HOTEL;
    const H = hotel(th);
    const T = now();
    H.taps ??= new Map();
    const often = T - (H.taps.get(player.id) ?? -100) < 5;
    H.taps.set(player.id, T);
    switch (block.typeId) {
      case IDS.bell:
        if (!often) ring(th, H);
        return true;
      case IDS.keys:
        tell(player, `§eRoom keys:§r ${h.beds.length - H.beds.size} of ${h.beds.length} beds are free, ${sleepers(th).length} guest${sleepers(th).length === 1 ? " is" : "s are"} asleep${H.mess.size ? `, ${H.mess.size} bed${H.mess.size > 1 ? "s" : ""} to tidy` : ""}.`);
        ding(player, "note.hat", 1.6);
        return true;
      case IDS.phone:
        if (!often) order(th, h, H, player);
        return true;
      case IDS.pillows:
        if (!often) givePillow(player);
        return true;
      case IDS.lamp:
        ding(player, "random.click", 1.2);
        return true;
      case IDS.luggage:
        if (!often) tell(player, "§7Two suitcases and a beach ball. Somebody is on holiday!");
        return true;
    }
    if (!BED.test(block.typeId)) return false;
    if (often) return true;
    const i = bedAt(th, h, block.location);
    if (i < 0) return true;
    const g = H.beds.get(i);
    if (g?.use?.phase === "sleep") poke(g);
    else if (H.mess.has(i)) tidy(th, def, H, i, player);
    else tell(player, "§7This bed is nice and tidy. Your own bed is in your suite, on the top floor.");
    return true;
  },
});

// ------------------------------------------------------------------------------- things for the player to do
function ring(th, H) {
  const T = now();
  const e = mobNamed(th, "0");
  const def = defOf(th);
  sound(OW(), "note.bell", pt(th, 8.5, 2, 9.5), { volume: 1, pitch: 1.7 });
  H.log.rings++;
  H.rings = [...H.rings.filter((t) => T - t < 80), T];
  if (H.rings.length >= 4) {
    H.rings = [];
    reception(th, pick(SAYS.bell_many), 60);
    const d = H.duck;
    if (valid(d?.e) && !d.phase) {
      duckPose(d, "quack");
      quack(d);
      duckSays(d, "Quack! QUACK!", 40);
      system.runTimeout(() => valid(d.e) && !d.phase && duckPose(d, "idle"), 40);
    }
  } else if (valid(e)) reception(th, pick(SAYS.bell).replace("{name}", def.name));
}

/** Bed number i is made by a player: a tip, and a bonus for every so many. */
function tidy(th, def, H, i, player) {
  makeBed(th, def.HOTEL, H, i);
  H.log.tidied++;
  th.tidied = (th.tidied ?? 0) + 1;
  const bonus = th.tidied % GO.TIDY_EVERY === 0;
  const pays = GO.TIDY + (bonus ? GO.TIDY_BONUS : 0);
  th.cash = (th.cash ?? 0) + pays;
  addMoney(pays);
  ding(player, "random.orb", 1.4);
  if (bonus) {
    title(player, "§eStar housekeeper!", `§f${th.tidied} beds made: +$${pays}`, 40);
    ding(player, "random.levelup", 1.3);
  } else {
    const left = GO.TIDY_EVERY - (th.tidied % GO.TIDY_EVERY);
    actionBar(player, `§aThank you! +$${pays}§r  §7${left} more bed${left > 1 ? "s" : ""} for a bonus`);
  }
}

function order(th, h, H, player) {
  const d = H.duck;
  ding(player, "note.bit", 1.6);
  if (d?.job?.kind === "serve") return tell(player, "§eQuackers:§r Quack! I'm coming, I'm coming!");
  if (!valid(d?.e) || d.phase) return tell(player, "§eQuackers:§r Quack! I'm making a bed. Call again in a moment.");
  if (now() < H.order) return tell(player, "§eQuackers:§r Still washing the plates. Call again in a moment. Quack!");
  tell(player, `§eQuackers:§r ${pick(SAYS.order)}`);
  sendDuck(th, h, H, { kind: "serve", who: player.id, treat: pick(Object.keys(TREATS)) });
}

function poke(g) {
  say(g, `§b${pick(SAYS.poke)}`, 2);
  sound(OW(), "mob.pig.say", g.pos, { volume: 0.3, pitch: 0.6 });
  if (g.use) g.use.talk = now() + 60;
}

// ---- pillows. A shot = { by: a player's or a guest's id, guest: is it a guest's }
const shots = new Map();
const lastThrow = new Map(); // player id -> tick
const hits = new Map(); // player id -> guests they have hit
let backs = 0;
function givePillow(player) {
  const c = player.getComponent("minecraft:inventory").container;
  for (let i = 0; i < c.size; i++) if (c.getItem(i)?.typeId === IDS.pillow) return tell(player, "§7You have a pillow already. Throw it: it always comes back to you.");
  giveItem(player, new ItemStack(IDS.pillow, 1));
  ding(player, "random.pop", 1.1);
  tell(player, "§ePillow fight!§r Hold the pillow and use it to throw. Guests throw back! It hurts nobody.");
}
function shoot(from, v, by, guest) {
  let e;
  try {
    e = OW().spawnEntity(IDS.shot, from);
    shots.set(e.id, { by, guest, t: now() });
    e.getComponent("minecraft:projectile").shoot(v, { uncertainty: 0 });
  } catch (err) {
    console.warn(`[park] pillow: ${err}`);
    return undefined;
  }
  sound(OW(), "random.bow", from, { volume: 0.4, pitch: 0.6 });
  return e;
}
world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== IDS.pillow) return;
  const p = ev.source;
  if (p.dimension.id !== "minecraft:overworld" || now() - (lastThrow.get(p.id) ?? -100) < 7) return;
  lastThrow.set(p.id, now());
  const d = p.getViewDirection();
  const h = p.getHeadLocation();
  shoot({ x: h.x + d.x * 0.7, y: h.y + d.y * 0.7 - 0.15, z: h.z + d.z * 0.7 }, { x: d.x * GO.PILLOW, y: d.y * GO.PILLOW + 0.04, z: d.z * GO.PILLOW }, p.id, false);
});
function poof(pos) {
  particle(OW(), IDS.feather, pos);
  sound(OW(), "dig.cloth", pos, { volume: 1, pitch: 0.8 });
}
/** A guest throws a pillow at a player. */
function throwBack(g, player) {
  if (!valid(player) || !valid(g.e) || player.dimension.id !== "minecraft:overworld") return;
  const a = { x: g.pos.x, y: g.pos.y + (g.kid ? 1 : 1.4), z: g.pos.z };
  const b = player.getHeadLocation();
  const flat = Math.hypot(b.x - a.x, b.z - a.z);
  if (flat > 14 || flat < 0.9) return;
  const v = 0.8;
  const t = flat / v;
  const k = 0.8 / flat; // (it starts in front of the guest's hands, not inside them)
  if (g.use?.phase !== "sleep") say(g, pick(SAYS.throw), 1.6);
  shoot({ x: a.x + (b.x - a.x) * k, y: a.y, z: a.z + (b.z - a.z) * k }, { x: ((b.x - a.x) / flat) * v, y: (b.y - 0.3 - a.y) / t + 0.0175 * t, z: ((b.z - a.z) / flat) * v }, g.id, true);
  backs++;
}
world.afterEvents.projectileHitEntity.subscribe((ev) => {
  let s, e;
  try {
    s = shots.get(ev.projectile.id);
    if (!s) return;
    shots.delete(ev.projectile.id);
    e = ev.getEntityHit()?.entity;
  } catch {}
  if (!s) return;
  poof(ev.location);
  if (!valid(e)) return;
  if (e.typeId === "minecraft:player") {
    actionBar(e, pick(["§fPoof! A pillow in the face!", "§fFeathers everywhere!", "§fPoof! Throw one back!"]));
    return;
  }
  const g = [...allGuests()].find((x) => x.id === e.id);
  if (g && !s.guest) hitGuest(g, s);
});
/** A player's pillow hit a guest. */
function hitGuest(g, s) {
  const player = world.getAllPlayers().find((p) => p.id === s.by);
  if (g.use?.phase === "sleep") poke(g);
  else say(g, pick(SAYS.hit), 1.8);
  if (!g.poofed) g.mood += 4;
  g.poofed = true;
  if (!player) return;
  hits.set(player.id, (hits.get(player.id) ?? 0) + 1);
  actionBar(player, `§ePillow hits: ${hits.get(player.id)}`);
  if (Math.random() < GO.BACK) system.runTimeout(() => throwBack(g, player), randInt(12, 24));
}
/** Who sleeps in the bed this block is a part of? (a sleeper's own body is only at the foot of the bed, as the game sees it) */
function sleeperIn(block) {
  if (!block || !BED.test(block.typeId)) return undefined;
  const p = block.location;
  for (const th of things()) {
    const h = th.built && !isBusy(th) && defOf(th)?.HOTEL;
    if (!h) continue;
    const i = bedAt(th, h, p);
    if (i >= 0) return sleepers(th).find((g) => g.use.bed === i);
  }
  return undefined;
}
world.afterEvents.projectileHitBlock.subscribe((ev) => {
  let s, g;
  try {
    s = shots.get(ev.projectile.id);
    if (!s) return;
    shots.delete(ev.projectile.id);
    if (!s.guest) g = sleeperIn(ev.getBlockHit()?.block);
  } catch {}
  if (!s) return;
  poof(ev.location);
  if (g) hitGuest(g, s);
});

// ------------------------------------------------------------------------------- players in the house
// Every 4 ticks for players in or right beside a hotel: the lifts, nobody is walled in while the builders work, nobody is
// hurt falling off a balcony. (Not in the brain's tick: it must work in a park that is closed, too.)
const spills = new Map(); // thing id -> { from, to: corners of its box, until }
const SPILL = /^minecraft:(bed|cherry_door|flower_pot|lantern|\w+_sign|\w+_carpet)$|^park:hotel_/;
const riding = new Map(); // player id -> "up" | "down"
const lifts = new Map(); // player id -> how fast the lift carries them now
const told = new Set();
const slowly = (p, ticks) => p.addEffect("slow_falling", ticks, { showParticles: false });
function stopLift(p) {
  if (!riding.delete(p.id)) return;
  lifts.delete(p.id);
  p.removeEffect("levitation");
  slowly(p, 20);
}
system.runInterval(() => {
  const list = things().filter((th) => defOf(th)?.HOTEL);
  if (!list.length && !spills.size) return;
  if (now() % 100 < 4) for (const [id, s] of shots) if (now() - s.t > 200) shots.delete(id);
  // things that fell off a wall or a floor while the builders took it away
  for (const th of list) if (!th.built || isBusy(th)) spills.set(th.id, { from: at(th, 0, 0, 0), to: at(th, defOf(th).size[0] - 1, defOf(th).high, defOf(th).size[1] - 1), until: now() + 80 });
  if (spills.size && now() % 20 < 4) for (const [id, s] of spills) {
    sweep(s);
    if (now() > s.until) spills.delete(id);
  }
  for (const p of world.getAllPlayers()) {
    let lift;
    if (p.dimension.id === "minecraft:overworld") for (const th of list) {
      const def = defOf(th);
      if (Math.abs(p.location.x - th.x) > 24 || Math.abs(p.location.z - th.z) > 24) continue;
      try {
        lift ??= inHouse(p, th, def);
      } catch (e) {
        console.warn(`[park] hotel player: ${e}`);
      }
    }
    if (!lift) stopLift(p);
  }
}, 4);
/** One player near one hotel. -> "up" | "down" while they are in a lift */
function inHouse(p, th, def) {
  const h = def.HOTEL;
  const [x, y, z] = own(th, p.location);
  const [w, d] = def.size;
  if (y < -1 || y > def.high + 6 || x < -4 || x > w + 4 || z < -4 || z > d + 4) return undefined;
  const inside = x > 0 && x < w && z > 0 && z < d && y < def.high + 1;
  if (!th.built || isBusy(th)) {
    if (inside) {
      const e = entrancePoint(th, def);
      p.removeEffect("levitation");
      p.teleport({ x: e.x, y: e.y, z: e.z }, { rotation: { x: 0, y: yawOf(th, 0) } });
      tell(p, "§eThe builders are at work in here!§r Wait outside for a moment.");
    }
    return undefined;
  }
  if (p.isFlying) return undefined;
  if (inside && z > 10.8 && z < 14 && y > 0.5) {
    if (x > 0.8 && x < 3.2) {
      const top = (h.pool ? h.pool.deck : h.slabs[h.slabs.length - 1] + 1) + 0.5;
      if (riding.get(p.id) !== "up") {
        riding.set(p.id, "up");
        ding(p, "random.fizz", 1.6, 0.4);
        if (!told.has(p.id)) actionBar(p, "§bBubble lift!§f Walk out at the floor you want. Sneak to sink down.");
        told.add(p.id);
      }
      if (p.isSneaking || y > top) {
        p.removeEffect("levitation");
        slowly(p, 12);
        lifts.delete(p.id);
      } else {
        // slowly past every floor, so there is time to walk out
        const stops = h.pool ? [...h.slabs.map((s) => s + 1), h.pool.deck] : h.slabs.map((s) => s + 1);
        const n = stops.findIndex((s) => y > s - 0.6 && y < s + 1.1);
        const how = n > 0 ? GO.PAST : GO.UP;
        if (lifts.get(p.id) !== how) p.removeEffect("levitation"); // (the game keeps the stronger one)
        lifts.set(p.id, how);
        p.addEffect("levitation", 12, { amplifier: how, showParticles: false });
        if (n > 0) actionBar(p, `§b${stops[n] === h.suite.y ? `Floor ${n}: YOUR SUITE` : stops[n] === h.pool?.deck ? "The rooftop pool" : `Floor ${n}`}§f  - walk out here`);
      }
      return "up";
    }
    if (x > 13.8 && x < 16.2) {
      if (riding.get(p.id) !== "down") {
        riding.set(p.id, "down");
        p.removeEffect("levitation");
        ding(p, "random.fizz", 1.1, 0.4);
      }
      slowly(p, 20);
      return "down";
    }
  }
  if (y > 2 && !p.isOnGround && p.getVelocity().y < -0.4) slowly(p, 40);
  return undefined;
}
function sweep({ from: a, to: b }) {
  try {
    const location = { x: Math.min(a.x, b.x) - 1, y: a.y, z: Math.min(a.z, b.z) - 1 };
    const volume = { x: Math.abs(a.x - b.x) + 3, y: b.y - a.y + 1, z: Math.abs(a.z - b.z) + 3 };
    for (const e of OW().getEntities({ type: "minecraft:item", location, volume })) if (SPILL.test(e.getComponent("minecraft:item")?.itemStack?.typeId ?? "")) e.remove();
  } catch {}
}

// ------------------------------------------------------------------------------- tests
const SLOW = { sleep: 1 };
const r2 = (v) => Math.round(v * 100) / 100;
// hotel <id>: who is where ([phase, x, y, z (own), pose, bed]), beds taken, messy beds, the duck, what has been seen
addDebugCommand("hotel", (player, words) => {
  const th = thingById(Number(words[0]));
  if (!th || !defOf(th)?.HOTEL) return reply("no such hotel");
  const H = hotel(th);
  const d = H.duck;
  reply({
    key: th.key, n: rt(th).riders.size, riders: [...rt(th).riders].slice(0, 8).map((g) => [g.use?.phase, ...own(th, g.pos).map(r2), g.pose, g.use?.bed]),
    beds: H.beds.size, mess: [...H.mess.keys()], swim: H.swim.size, duck: d ? [d.phase, ...own(th, d.pos).map(r2), d.job?.kind ?? "", valid(d.e) ? 1 : 0] : null,
    log: { ...H.log, rested: H.log.rested.length, times: H.log.times.length, at: H.log.at.length }, tidied: th.tidied ?? 0, pose: HAS_POSE, shots: shots.size, backs,
  });
});
// hotellog <id> <rested | times | at>: one of the lists;  hotelset <name> <number>: change a number (sleep = how many times as long)
addDebugCommand("hotellog", (player, words) => reply(hotel(thingById(Number(words[0]))).log[words[1]]));
addDebugCommand("hotelset", (player, words) => {
  const o = words[0] === "sleep" ? SLOW : GO;
  o[words[0]] = words.length > 2 ? words.slice(1).map(Number) : Number(words[1]);
  reply(o[words[0]]);
});
// hotelmess <id> <bed>: that bed is a mess now;  hotelmaid <id>: Quackers thinks all messy beds are due
addDebugCommand("hotelmess", (player, words) => {
  const th = thingById(Number(words[0]));
  const H = hotel(th);
  const i = Number(words[1]);
  if (H.beds.has(i)) return reply("taken");
  setBed(th, defOf(th).HOTEL.beds[i], "_messy");
  leaveMess(th, H, i);
  reply(i);
});
addDebugCommand("hotelmaid", (player, words) => {
  const H = hotel(thingById(Number(words[0])));
  for (const i of H.mess.keys()) H.mess.set(i, 0);
  reply(H.mess.size);
});
// goesof <mob id>: how many things that guest still wants to do, and which ones they have done
addDebugCommand("goesof", (player, words) => {
  const g = [...allGuests()].find((x) => x.id === words[0]);
  reply(g ? [g.goes, g.done, g.state, g.paid] : null);
});
