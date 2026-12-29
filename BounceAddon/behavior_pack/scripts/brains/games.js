// The rides that need more than bouncing (their tables: tools/bounce/things.py):
//   "dodgeball"  two teams hop on their own half and throw balls at each other. Players take balls from the rack
//                and throw them; a thrown ball bonks any guest it meets, anywhere in the park.
//   "blob"       somebody sits on the far end of the air cushion; Big Bob jumps off his tower onto the other end.
//   "roos"       kangaroos hop round a ring while anybody rides. They always stop where they started.
import { system, world, ItemStack } from "@minecraft/server";
import { OW, pick, rand, actionBar, giveItem, takeItem, ding, playersNow } from "../util.js";
import { SAYS, IDS } from "../park_table.js";
import { pt, yawOf } from "../build.js";
import { addBrain, rt, backToEntrance, mobNamed, spawnMob } from "../rides.js";
import { setPose, say, glide, place, face, yawTo } from "../people.js";
import { allGuests } from "../guests.js";
import { addDebugCommand, reply } from "../commands.js";
import { B_IDS, BOB_LOOK } from "../bounce_table.js";
import { W, snd, puff, stat, local, runLegs, flyPlayer, throwBall, hurlBall } from "./bounce.js";

const now = () => system.currentTick;
const shout = (g, key, chance = 0.7) => {
  if (Math.random() < chance) say(g, pick(SAYS[key]));
};

// =============================================================================== Dodgeball
const seats = (th) => (rt(th).team ??= new Map()); // "side,spot" -> guest
const openSpot = (th, def) => {
  const t = seats(th);
  const n = [0, 1].map((s) => def.SIDES[s].filter((_, i) => t.has(`${s},${i}`)).length);
  const s = n[0] <= n[1] ? 0 : 1; // (the side with fewer people)
  const i = def.SIDES[s].findIndex((_, k) => !t.has(`${s},${k}`));
  return i < 0 ? undefined : [s, i];
};
/** A guest was hit by a ball. */
function bonk(g) {
  g.bonk = now() + 22;
  setPose(g, "seat");
  shout(g, "hit", 1);
  snd("bonk", g.pos);
  puff("sparkle", { x: g.pos.x, y: g.pos.y + 1, z: g.pos.z });
}
addBrain("dodgeball", {
  room: (th, def) => rt(th).riders.size < def.cap && !!openSpot(th, def),
  start(th, def, g) {
    const [s, i] = openSpot(th, def) ?? [0, 0];
    seats(th).set(`${s},${i}`, g);
    const spot = def.SIDES[s][i];
    // (the far team walks round along the edge, not through the game)
    const way = s ? [[def.DOOR[0], 1, 0.5], [0.8, 1, 0.8], [0.8, 1, 9], spot] : [def.DOOR, spot];
    g.use = { s, i, spot, way, k: 0, phase: "in", t: 0, until: 0, throwAt: 0 };
  },
  step(th, def, g) {
    const u = g.use;
    if (u.phase === "in" || u.phase === "out") {
      setPose(g, "walk");
      if (!glide(g, W(th, u.way[u.k]), 2.8)) return false;
      if (++u.k < u.way.length) return false;
      if (u.phase === "in") {
        u.phase = "play";
        u.until = now() + Math.round(rand(def.time[0], def.time[1]) * 20);
        u.throwAt = now() + Math.round(rand(30, 70));
      } else u.phase = "home";
      return false;
    }
    if (u.phase === "home") {
      if (!backToEntrance(th, def, g)) return false;
      stat(th, "done");
      return true;
    }
    const down = (g.bonk ?? 0) > now();
    const f = (u.t % 14) / 14;
    const y = u.spot[1] + (down ? 0 : 4 * 0.7 * f * (1 - f));
    u.t = down ? 0 : u.t + 1;
    place(g, W(th, [u.spot[0], y, u.spot[2]]), yawOf(th, u.s ? 180 : 0));
    if (down) return false;
    const throwing = now() - (u.threw ?? -99) < 12;
    setPose(g, throwing ? "throw" : (u.dodge ?? 0) > now() ? "star" : "jump");
    if (now() >= u.throwAt) {
      u.throwAt = now() + Math.round(rand(45, 90));
      const others = [...seats(th)].filter(([k, o]) => k[0] !== String(u.s) && o.use?.phase === "play").map(([, o]) => o);
      const to = others.length ? pick(others) : undefined;
      const aim = to ? { ...to.pos, y: to.pos.y + 1 } : W(th, [rand(2, 9), 1.2, u.s ? 3 : 13]);
      u.threw = now();
      snd("throw", g.pos, 0.6);
      stat(th, "throws");
      shout(g, "throw", 0.25);
      if (to) face(g, yawTo(g.pos, to.pos));
      throwBall({ x: g.pos.x, y: g.pos.y + 1.6, z: g.pos.z }, aim, 13, 0.9, u.s ? 2 : 1, () => {
        if (!to?.use || to.use.phase !== "play") return;
        if (Math.random() < 0.45) {
          bonk(to);
          stat(th, "hits");
        } else {
          to.use.dodge = now() + 14;
          shout(to, "dodge", 0.3);
        }
      });
    }
    if (now() >= u.until) {
      u.phase = "out";
      u.k = 0;
      u.way = u.s ? [[0.8, 1, 9], [0.8, 1, 0.8], [def.DOOR[0], 1, 0.5]] : [def.DOOR];
      for (const [k, o] of seats(th)) if (o === g) seats(th).delete(k);
    }
    return false;
  },
  stop(th, def, g) {
    for (const [k, o] of seats(th)) if (o === g) seats(th).delete(k);
  },
  tap(th, def, player, block) {
    if (block?.typeId !== B_IDS.RACK) return false;
    if (now() - (rackAt.get(player.id) ?? -100) < 15) return true;
    rackAt.set(player.id, now());
    giveItem(player, new ItemStack(B_IDS.DODGEBALL, 8));
    ding(player, "random.pop", 1.1);
    actionBar(player, "§cEight dodgeballs!§r Use one to throw it. Bonk!");
    return true;
  },
});
const rackAt = new Map();
const threwAt = new Map();
/** A player throws a ball. */
function playerThrow(player) {
  if (now() - (threwAt.get(player.id) ?? -100) < 6) return;
  threwAt.set(player.id, now());
  if (!takeItem(player, B_IDS.DODGEBALL, 1)) return;
  const from = player.getHeadLocation();
  const way = player.getViewDirection();
  snd("throw", from);
  hurlBall({ x: from.x + way.x * 0.6, y: from.y - 0.1, z: from.z + way.z * 0.6 }, way, 1.15, 0, (at) => {
    for (const g of allGuests()) {
      if (!g.pos || (g.pos.x - at.x) ** 2 + (g.pos.z - at.z) ** 2 > 0.8 || at.y < g.pos.y - 0.2 || at.y > g.pos.y + 2.1) continue;
      bonk(g);
      actionBar(player, `§e${pick(["BONK!", "Got one!", "Bullseye!"])}§r`);
      bonks.set(player.id, (bonks.get(player.id) ?? 0) + 1);
      return true;
    }
    return false;
  });
}
const bonks = new Map();
world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId === B_IDS.DODGEBALL) playerThrow(ev.source);
});
// (a bonked guest who is only walking about: back on their feet by the next step, since walking sets their pose)

// =============================================================================== the Big Blob
const blobRt = (th) => (rt(th).blob ??= { phase: "idle", t: 0, bob: undefined, i: 0, guest: undefined });
/** The player who stands on the far end, if any. */
function sitter(th, B) {
  for (const { p, l } of playersNow()) {
    const q = local(th, l);
    if (q.x >= B.end[0] && q.x <= B.end[2] && q.z >= B.end[1] && q.z <= B.end[3] && q.y > 1.8 && q.y < 3.6 && !p.isSneaking) return p;
  }
  return undefined;
}
addBrain("blob", {
  room: (th, def) => rt(th).riders.size < def.cap && !blobRt(th).guest,
  start(th, def, g) {
    blobRt(th).guest = g;
    g.use = { phase: "up", k: 0, i: 0, t: 0 };
  },
  step(th, def, g) {
    const u = g.use;
    const B = def.BLOB;
    if (u.phase === "up") {
      setPose(g, "walk");
      if (!glide(g, W(th, B.up[u.k]), 2.6)) return false;
      if (++u.k < B.up.length) return false;
      u.phase = "sit";
      setPose(g, "seat");
      face(g, yawOf(th, 0));
      shout(g, "blob", 0.9);
      return false;
    }
    if (u.phase === "sit") return false; // (until Bob lands)
    if (u.phase === "fly") {
      if (runLegs(th, def, g, u, B.fly.slice(1))) u.phase = "home";
      return false;
    }
    if (!backToEntrance(th, def, g)) return false;
    stat(th, "done");
    return true;
  },
  stop(th, def, g) {
    if (blobRt(th).guest === g) blobRt(th).guest = undefined;
  },
  setup(th, def) {
    if (!mobNamed(th, "bob")) spawnMob(th, IDS.staff, "bob", def.BLOB.bob, 0, { "bounce:look": BOB_LOOK });
  },
  tick(th, def) {
    const b = blobRt(th);
    const B = def.BLOB;
    if (!b.bob?.e?.isValid) {
      if (now() % 20 !== 0) return;
      const e = mobNamed(th, "bob");
      if (!e) return;
      // (his number in the list of looks moves when the Trampoline Park gets a new one: a Bob from an older park would wear somebody else's clothes)
      e.setProperty("bounce:look", BOB_LOOK);
      b.bob = { e, pos: W(th, B.bob), yaw: yawOf(th, 0), pose: "" };
      b.phase = "idle";
    }
    const bob = b.bob;
    const guest = b.guest?.use?.phase === "sit" ? b.guest : undefined;
    if (b.phase === "idle") {
      if (!guest && !sitter(th, B)) {
        b.t = 0;
        return;
      }
      if (b.t++ === 0) {
        setPose(bob, "happy");
        say(bob, pick(["Ready?", "Here I come!", "Hold on to your socks!"]), 2);
      }
      if (b.t < 45) return;
      b.phase = "jump";
      b.u = { i: 0, t: 0 };
      say(bob, "CANNONBALL!", 1.6);
    }
    const was = b.u.i;
    const done = runLegs(th, def, bob, b.u, B.jump);
    if (was === 0 && b.u.i === 1) {
      // he lands: whoever sits on the other end takes off
      const at = W(th, B.hit);
      snd("boing", at, 1.6);
      puff("sparkle", W(th, B.seat));
      const g = b.guest?.use?.phase === "sit" ? b.guest : undefined;
      if (g) {
        g.use.phase = "fly";
        g.use.i = 0;
        g.use.t = 0;
        b.guest = undefined;
        shout(g, "ride", 1);
        stat(th, "flown");
      }
      const p = sitter(th, B);
      if (p) {
        const to = W(th, B.land);
        flyPlayer(p, to, B.high, () => {
          puff("poof", { x: to.x, y: to.y + 1.6, z: to.z });
          snd("foam", to);
          actionBar(p, "§bPOOF! Right into the foam!§r");
          stat(th, "poofs");
        });
        actionBar(p, "§b§lWHEEEEEEE!§r");
        stat(th, "myflights");
      }
    }
    try {
      bob.e.teleport(bob.pos, { rotation: { x: 0, y: bob.yaw } });
    } catch {}
    if (!done) return;
    b.phase = "idle";
    b.t = 0;
    bob.yaw = yawOf(th, 0);
    setPose(bob, "stand");
    try {
      bob.e.nameTag = "";
      bob.e.teleport(W(th, B.bob), { rotation: { x: 0, y: bob.yaw } });
    } catch {}
  },
});

// =============================================================================== Kangaroo Hop
const rooRt = (th) => (rt(th).roo ??= { angle: 0, phase: "idle", t: 0, e: [], on: [], pos: [] });
function rooPlace(th, R, angle, i, T) {
  const a = ((angle + (360 / R.n) * i - 90 + 180 / R.n) * Math.PI) / 180;
  const f = ((T + i * 4) % R.each) / R.each;
  const x = R.mid[0] + R.r * Math.cos(a), z = R.mid[1] + R.r * Math.sin(a);
  const yaw = yawOf(th, (Math.atan2(Math.sin(a), Math.cos(a)) * 180) / Math.PI); // (along the ring: the way it turns)
  return { ...pt(th, x, 1 + (T < 0 ? 0 : 4 * R.hop * f * (1 - f)), z), yaw };
}
const ridersOf = (e) => {
  try {
    return (e?.getComponent("minecraft:rideable")?.getRiders() ?? []).filter((p) => p.typeId === "minecraft:player");
  } catch {
    return [];
  }
};
const freeRoo = (th, def) => [...Array(def.ROOS.n).keys()].filter((i) => !rooRt(th).on[i] && !ridersOf(rooRt(th).e[i]).length);
addBrain("roos", {
  room: (th, def) => rt(th).riders.size < def.cap && rooRt(th).phase !== "run" && freeRoo(th, def).length > 0,
  start(th, def, g) {
    const r = rooRt(th);
    const i = pick(freeRoo(th, def)) ?? 0;
    r.on[i] = g;
    g.use = { i, phase: "gate" };
  },
  step(th, def, g) {
    const u = g.use;
    const r = rooRt(th);
    const R = def.ROOS;
    const p = r.pos[u.i] ?? rooPlace(th, R, r.angle, u.i, -1);
    if (u.phase === "gate" || u.phase === "to") {
      setPose(g, "walk");
      if (!glide(g, u.phase === "gate" ? W(th, R.gate) : { x: p.x, y: th.y + 1, z: p.z }, 2.6)) return false;
      u.phase = u.phase === "gate" ? "to" : "on";
      if (u.phase === "on") shout(g, "roo", 0.8);
      return false;
    }
    if (u.phase === "on") {
      setPose(g, "ride");
      place(g, { x: p.x, y: p.y + R.sit, z: p.z }, p.yaw);
      if (r.phase !== "done") return false;
      r.on[u.i] = undefined;
      u.phase = "off";
      place(g, { x: p.x, y: th.y + 1, z: p.z });
      return false;
    }
    setPose(g, "walk");
    if (u.phase === "off") {
      if (glide(g, W(th, R.gate), 2.6)) u.phase = "home";
      return false;
    }
    if (!backToEntrance(th, def, g)) return false;
    stat(th, "done");
    return true;
  },
  stop(th, def, g) {
    const r = rooRt(th);
    r.on = r.on.map((o) => (o === g ? undefined : o));
  },
  setup(th, def) {
    const r = rooRt(th);
    for (let i = 0; i < def.ROOS.n; i++) {
      if (r.e[i]?.isValid) continue;
      r.e[i] = mobNamed(th, `roo${i}`) ?? spawnMob(th, B_IDS.ROO, `roo${i}`, [def.ROOS.mid[0], 1, def.ROOS.mid[1] - def.ROOS.r]);
      r.fresh = true;
    }
  },
  cleanup(th) {
    for (const e of rooRt(th).e) for (const p of ridersOf(e)) e.getComponent("minecraft:rideable").ejectRider(p);
  },
  tick(th, def) {
    const r = rooRt(th);
    const R = def.ROOS;
    if (r.e.length < R.n) return;
    const sat = r.on.filter((g) => g?.use?.phase === "on").length + r.e.filter((e) => ridersOf(e).length).length;
    const coming = r.on.some((g) => g && g.use?.phase !== "on");
    if (r.phase === "idle" || r.phase === "done") {
      if (r.phase === "done" && ++r.t > 30) {
        // everybody has had time to climb off (a player may stay on for another go)
        r.phase = "idle";
        r.t = 0;
      }
      if (r.phase === "idle") {
        r.t = sat ? r.t + 1 : 0;
        if (sat && ((r.t > R.wait && !coming) || r.t > R.wait * 3 || sat >= R.n)) {
          for (const [i, g] of r.on.entries()) if (g && g.use?.phase !== "on") {
            place(g, { ...r.pos[i], y: r.pos[i].y + R.sit });
            g.use.phase = "on";
          }
          r.phase = "run";
          r.t = 0;
          r.gone = 0;
          for (const e of r.e) e.setProperty("bounce:hop", true);
        }
      }
      if (r.pos.length === R.n && !r.fresh) return;
      r.fresh = false;
    }
    const run = r.phase === "run";
    if (run) {
      r.t++;
      const whole = 360 * R.rounds;
      const v = (R.speed / 20) * Math.min(1, r.t / 30, Math.max(0.12, (whole - r.gone) / 25));
      r.gone = Math.min(whole, r.gone + v);
      r.angle = r.gone % 360;
      if (r.t % R.each === 0) snd("boing", W(th, [R.mid[0], 1, R.mid[1]]), 0.35);
      if (r.gone >= whole || !sat) {
        r.phase = "done";
        r.t = 0;
        r.angle = 0;
        stat(th, "rounds", R.rounds);
        for (const e of r.e) if (e.isValid) e.setProperty("bounce:hop", false);
      }
    }
    for (let i = 0; i < R.n; i++) {
      const p = rooPlace(th, R, r.angle, i, r.phase === "run" ? r.t : -1);
      r.pos[i] = p;
      try {
        r.e[i].teleport({ x: p.x, y: p.y, z: p.z }, { rotation: { x: 0, y: p.yaw } });
      } catch {}
    }
  },
});

// tests: throw = the player throws a ball      bonks = how many guests they hit
addDebugCommand("throw", (player) => {
  playerThrow(player);
  reply(true);
});
addDebugCommand("bonks", (player) => reply(bonks.get(player.id) ?? 0));
