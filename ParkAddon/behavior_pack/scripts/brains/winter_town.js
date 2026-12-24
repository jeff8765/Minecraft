// The winter town (tools/park/things/winter_town.py, design/winter_town.md): Mittens in his bed beside the Lodge, the food
// places, and what the decorations do. The snow and the things that happen in the valley: winter_magic.js.
import { system, world, ItemStack, MolangVariableMap } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { OW, tell, tellAll, actionBar, ding, sound, particle, rand, randInt, pick, flat2, giveItem, countItem, turn } from "../util.js";
import { things, defOf } from "../state.js";
import { pt, yawOf, isBusy, thingAt } from "../build.js";
import { addBrain, rt, entrancePoint, backToEntrance, cheer, mobNamed } from "../rides.js";
import { setPose, say, isSaying, place, face, glide, yawTo } from "../people.js";
import { winterGuests, hasGuest } from "../guests.js";
import { showForm } from "../ui.js";
import { addDebug, addDebugCommand, reply } from "../commands.js";
import { lodge, flakes, own } from "../winter.js";
import { saveState } from "../state.js";
import { TOWN } from "../winter_town_table.js";

const P = TOWN.P;
const now = () => system.currentTick;
const valid = (e) => {
  try {
    return !!e?.isValid;
  } catch {
    return false;
  }
};
const vars = (o) => {
  const m = new MolangVariableMap();
  for (const [k, v] of Object.entries(o)) m.setFloat(`variable.${k}`, v);
  return m;
};
/** A particle with numbers of its own (v.dx, v.dz: the way it blows; v.r, v.g, v.b: its colour). */
export function blow(id, pos, numbers) {
  try {
    OW().spawnParticle(id, pos, numbers ? vars(numbers) : undefined);
  } catch {}
}
const setProp = (e, k, v) => {
  try {
    if (e.getProperty(k) !== v) e.setProperty(k, v);
  } catch {}
};
const players = () => world.getAllPlayers().filter((p) => valid(p) && p.dimension.id === "minecraft:overworld");
/** The nearest player to a place, if one is within r blocks. */
function nearest(pos, r) {
  let best;
  let d = r * r;
  for (const p of players()) {
    const q = flat2(p.location, pos);
    if (q < d && Math.abs(p.location.y - pos.y) < 12) {
      d = q;
      best = p;
    }
  }
  return best;
}

// =============================================================================== guests who stop and look
const canBorrow = (g) => ["go", "pick", "wait", "leave"].includes(g.state) && !g.party && !g.sneak;
/** Take a guest out of what they are doing for `ticks`: onTick(g, ticks so far) moves them. Then they go on as before.
 *  -> false if they are busy with something (on a ride, paying...) */
export function borrow(g, ticks, onTick, then) {
  if (!canBorrow(g)) return false;
  const was = g.state === "wait" ? "go" : g.state;
  const t0 = now();
  g.state = "act";
  g.act = () => {
    const t = now() - t0;
    if (t < ticks) return onTick(g, t);
    then?.(g);
    if (g.state === "act") g.state = was;
    setPose(g, "stand");
  };
  return true;
}

// =============================================================================== Mittens
// He lives in the Lodge's plan (def.mittens). One mob, moved by this script; its property park:stage says how awake he is
// (0 a snoring hill ... 5 he gives rides), park:do what he is doing just now.
const SPOT = ["sleep", "sleep", "sit", "beside", "beside", "beside"];
const DO = { idle: 0, bow: 1, walk: 2, sneeze: 3, giggle: 4 };
const LONG = { bow: 48, sneeze: 44, giggle: 30 };
const SPEED = 1.7; // blocks a second on his stroll
const LINES = [
  ["Zzzzz... hoooonk... zzzz...", "Zzz... five more winters, Mummy...", "Zzz... who put a hill on me...", "Hooonk... no, YOU'RE a snowball... zzz..."],
  ["One eye is awake. The other one says good night.", "Psst! Is it spring yet?", "Did somebody say cocoa?", "I am not a hill. Pardon me."],
  ["Oh! Good morning! Have you seen my other mitten?", "Hello, tiny warm person!", "A hundred years of sleep and my foot is still asleep!", "Pardon my snoring. Was it very loud?"],
  ["This dance is called the Wobbly Snowflake!", "Left foot, right foot, whoops, both feet!", "Dancing keeps my nose blue!", "Would you kindly wiggle with me?"],
  ["How do you do? I am Mittens. Charmed!", "After you. No, after YOU. I insist!", "Your park is most splendid, thank you ever so much!", "May I offer you a snowball? It is fresh."],
];
const RIDE = { on: "All aboard Mittens! Hold on to my fluff, please.", done: "Here we are! Thank you for riding on Mittens.", taken: "One at a time, please. I am so sorry!", off: "Mind your step, please!" };
const WAKE = ["", "A big blue nose twitched... Mittens has opened an eye!", "Mittens sits up in bed and waves at everybody!", "Mittens is out of bed, and he is dancing!", "Mittens bows. \"How do you do?\" You can talk to him now!", "Mittens is wide awake! Tap him for a ride on his shoulders!"];

let forced; // (tests) the stage Mittens must be on
let strollFn; // see setStroll
/** Longer walks: fn() -> [{ x, y, z }, ...] world points for the next ride (or undefined: once round the Lodge's own yard).
 *  He walks there from beside his bed, and the last point should bring him back near it. */
export const setStroll = (fn) => (strollFn = fn);
export const mittensStage = () => forced ?? (lodge()?.built ? flakes() : 0);
const mi = { e: undefined, th: 0, stage: -1, do: 0, until: 0, pos: undefined, yaw: 0, said: 0, look: 0, next: 0, ride: undefined, rides: 0 };

function speak(text, seconds = 4) {
  if (!valid(mi.e)) return;
  mi.said = now() + seconds * 20;
  try {
    mi.e.nameTag = `§f${text}`;
  } catch {}
}
function act(name) {
  if (!valid(mi.e) || mi.ride) return false;
  mi.do = DO[name];
  mi.until = now() + LONG[name];
  setProp(mi.e, "park:do", mi.do);
  return true;
}
function squeak(id = "mob.polarbear_baby.idle", pitch = 1.5, volume = 0.7) {
  sound(OW(), id, mi.pos, { pitch, volume });
}
const nose = () => {
  const up = [1.0, 1.4, 2.6, 3.0, 3.0, 3.0][mi.stage] ?? 1;
  const a = (mi.yaw * Math.PI) / 180;
  return { x: mi.pos.x - Math.sin(a) * 1.4, y: mi.pos.y + up, z: mi.pos.z + Math.cos(a) * 1.4 };
};
/** Aah... TCHOO! Snowflakes fly. -> false if he is not there or is carrying somebody. then() is called at the TCHOO. */
export function sneeze(then) {
  if (!valid(mi.e) || mi.ride || !act("sneeze")) return false;
  speak("Aah... aaah...", 1.2);
  squeak("mob.panda.presneeze", 0.6, 1.5);
  system.runTimeout(() => {
    if (valid(mi.e) && mi.pos) {
      const a = (mi.yaw * Math.PI) / 180;
      for (let i = 0; i < 4; i++) blow(P.flake, nose(), { dx: -Math.sin(a), dz: Math.cos(a) });
      blow(P.puff, nose());
      squeak("mob.panda.sneeze", 0.5, 2);
      speak("TCHOOOO! Oh, pardon me!", 4);
    }
    then?.();
  }, 24);
  return true;
}

function endRide(back) {
  const r = mi.ride;
  if (!r?.player) return;
  const p = r.player;
  r.player = undefined;
  try {
    mi.e.getComponent("minecraft:rideable").ejectRider(p);
  } catch {}
  if (!valid(p)) return;
  try {
    p.addEffect("slow_falling", 60, { amplifier: 0, showParticles: false });
  } catch {}
  if (back) {
    // (the move a tick after getting off: a move in the same tick does not stick)
    system.run(() => {
      try {
        p.teleport(back);
      } catch {}
    });
  }
}
/** Up on his shoulders, once round. */
export function rideMittens(player) {
  const th = lodge();
  const def = th && defOf(th);
  if (!def?.mittens || !valid(mi.e) || mi.stage < 5) return false;
  if (mi.ride?.player) {
    speak(RIDE.taken);
    return false;
  }
  let sat = false;
  try {
    sat = mi.e.getComponent("minecraft:rideable").addRider(player);
  } catch {}
  if (!sat) return false;
  if (!mi.ride) {
    const yard = def.mittens.stroll.map((p) => pt(th, ...p));
    let pts;
    try {
      pts = strollFn?.();
    } catch (e) {
      console.warn(`[park] Mittens' stroll: ${e}`);
    }
    mi.ride = { pts: [...(pts?.length ? pts : yard), pt(th, ...def.mittens.beside)], i: 0 };
  }
  mi.ride.player = player;
  mi.ride.t0 = now();
  mi.rides++;
  mi.until = 0;
  mi.do = DO.walk;
  setProp(mi.e, "park:do", DO.walk);
  speak(RIDE.on);
  squeak();
  actionBar(player, "§bWheee! §7Sneak to get off");
  return true;
}
function strollStep(th, def) {
  const r = mi.ride;
  if (r.player && now() - r.t0 > 5) {
    let on = false;
    try {
      on = mi.e.getComponent("minecraft:rideable").getRiders().some((q) => q.id === r.player.id);
    } catch {}
    if (!on) {
      speak(RIDE.off);
      endRide(undefined);
    }
  }
  const to = r.pts[r.i];
  const dx = to.x - mi.pos.x;
  const dz = to.z - mi.pos.z;
  const d = Math.hypot(dx, dz);
  const step = SPEED / 20;
  if (d <= step) {
    mi.pos = { ...to };
    r.i++;
    if (r.i >= r.pts.length) {
      if (r.player) {
        speak(RIDE.done);
        const p = def.mittens.admire[2];
        endRide(pt(th, ...p));
      }
      mi.ride = undefined;
      mi.do = 0;
      setProp(mi.e, "park:do", 0);
      mi.want = yawOf(th, 180);
      return;
    }
  } else {
    const k = step / d;
    // (a slope: his height goes along with the way)
    mi.pos = { x: mi.pos.x + dx * k, y: mi.pos.y + (to.y - mi.pos.y) * k, z: mi.pos.z + dz * k };
    mi.want = yawTo(mi.pos, to);
  }
  if (now() % 16 === 0) sound(OW(), "step.snow", mi.pos, { volume: 0.7, pitch: 0.6 });
}
function turnTo(yaw, most) {
  const d = ((yaw - mi.yaw + 540) % 360) - 180;
  if (Math.abs(d) < 0.5) return false;
  mi.yaw = ((mi.yaw + Math.max(-most, Math.min(most, d)) + 540) % 360) - 180;
  return true;
}

function mittensTick(T) {
  const th = lodge();
  const def = th && defOf(th);
  if (!th?.built || !def?.mittens || isBusy(th)) {
    if (mi.ride) endRide(undefined);
    Object.assign(mi, { e: undefined, ride: undefined, stage: -1, pos: undefined });
    return;
  }
  if (!valid(mi.e) || mi.th !== th.id) {
    if (T % 10) return;
    if (mi.ride) endRide(undefined);
    const e = mobNamed(th, "0");
    if (!e) return;
    Object.assign(mi, { e, th: th.id, stage: -1, do: 0, until: 0, ride: undefined, said: 1, next: T + 60 });
  }
  if (mi.stage < 0 || T % 20 === 0) {
    const s = Math.max(0, Math.min(5, mittensStage()));
    if (s !== mi.stage) {
      if (s < 5 && mi.ride) {
        endRide(undefined);
        mi.ride = undefined;
      }
      const up = mi.stage >= 0 && s > mi.stage;
      mi.stage = s;
      setProp(mi.e, "park:stage", s);
      setProp(mi.e, "park:do", 0);
      mi.until = 0;
      if (!mi.ride) {
        mi.pos = pt(th, ...def.mittens[SPOT[s]]);
        mi.yaw = mi.want = yawOf(th, 180);
        mi.moved = true;
      }
      const w = own();
      if (up || s > (w.woke ?? 0)) blow(P.puff, nose());
      if (s > (w.woke ?? 0) && forced === undefined) {
        w.woke = s;
        saveState();
        system.runTimeout(() => {
          tellAll(`§b\u2744 ${WAKE[s]}`);
          squeak("mob.polarbear_baby.idle", 1.4, 2);
        }, 70);
      }
    }
    setProp(mi.e, "park:stage", s);
  }
  if (mi.until && T >= mi.until) {
    mi.until = mi.do = 0;
    setProp(mi.e, "park:do", 0);
  }
  if (mi.said && T >= mi.said) {
    mi.said = 0;
    try {
      mi.e.nameTag = mi.stage ? "§b§lMittens" : "§7Zzz...";
    } catch {}
  }
  if (mi.ride) strollStep(th, def);
  else if (mi.stage >= 2 && T % 10 === 0) {
    // he looks at whoever is near (in bed only a little to the side)
    const p = nearest(mi.pos, 9);
    const front = yawOf(th, 180);
    let y = p ? yawTo(mi.pos, p.location) : front;
    if (mi.stage < 4) y = front + Math.max(-35, Math.min(35, ((y - front + 540) % 360) - 180));
    mi.want = y;
  }
  if (turnTo(mi.want ?? mi.yaw, 5) || mi.ride || mi.moved) {
    mi.moved = false;
    try {
      mi.e.teleport(mi.pos, { rotation: { x: 0, y: mi.yaw } });
    } catch {}
  }
  if (mi.stage === 0 && !mi.until) {
    if (T % 56 === 0) particle(OW(), P.zzz, { ...nose(), y: mi.pos.y + 1.7 });
    if (T % 112 === 0) sound(OW(), "mob.cat.purr", mi.pos, { volume: 0.9, pitch: 0.45 });
  }
  if (mi.ride || T < mi.next || mi.stage < 1) return;
  // now and then something to say, a bow, a little tune to dance to
  mi.next = T + randInt(400, 800);
  const p = nearest(mi.pos, 12);
  if (!p || mi.said) return;
  if (mi.stage >= 4) act("bow");
  if (mi.stage === 3) [0, 4, 7, 12, 7, 4, 0].forEach((n, i) => system.runTimeout(() => mi.pos && sound(OW(), "note.xylophone", mi.pos, { pitch: 0.8 * 2 ** (n / 12), volume: 0.5 }), i * 5));
  speak(pick(LINES[Math.min(4, mi.stage)]));
  squeak();
}

let lastTap = 0;
function tapMittens(player) {
  if (!valid(mi.e) || mi.ride?.player?.id === player.id || now() - lastTap < 8) return;
  lastTap = now();
  if (mi.stage >= 5 && !player.isSneaking && !player.getComponent("minecraft:riding")) {
    rideMittens(player);
    return;
  }
  const text = pick(LINES[Math.min(4, Math.max(0, mi.stage))]);
  speak(text);
  tell(player, `§b§lMittens:§r ${text}`);
  if (mi.stage >= 4) act("bow");
  else act("giggle");
  if (mi.stage === 0) sound(OW(), "mob.cat.purr", mi.pos, { volume: 1.2, pitch: 0.5 });
  else squeak();
}
/** A snowball hit him: he likes it. */
export function snowMittens() {
  if (mi.ride || mi.stage < 1) return;
  act("giggle");
  speak(pick(["Hee hee! That tickles!", "Ooh, a present! How kind!", "Straight on the nose! Well done!"]));
  squeak("mob.polarbear_baby.idle", 1.7);
}
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  if (ev.target?.typeId !== TOWN.MITTENS) return;
  ev.cancel = true; // (this script sits people on his shoulders, not the game)
  const player = ev.player;
  system.run(() => valid(player) && tapMittens(player));
});
world.afterEvents.entityHitEntity.subscribe((ev) => {
  if (ev.hitEntity?.typeId === TOWN.MITTENS && ev.damagingEntity?.typeId === "minecraft:player") tapMittens(ev.damagingEntity);
});

// ---- guests: some stop on their way and look at him; those right at the Lodge's door come closer
const seenHim = new WeakMap();
const visited = new WeakMap(); // (who was asked at the door already: passing by at a distance does not count)
function admire(all) {
  const th = lodge();
  const def = th && defOf(th);
  if (!valid(mi.e) || !mi.pos || !def?.mittens) return;
  const door = entrancePoint(th, def);
  for (const g of winterGuests()) {
    if (!canBorrow(g)) continue; // (somebody still paying at the door has not had their look yet)
    const atDoor = flat2(g.pos, door) < 1.2 && !mi.ride && now() - (visited.get(g) ?? -9999) >= 1200;
    if (!atDoor && (!all || now() - (seenHim.get(g) ?? -9999) < 1200 || flat2(g.pos, mi.pos) > 15 ** 2)) continue;
    seenHim.set(g, now());
    if (atDoor) visited.set(g, now());
    if (Math.random() < 0.35) continue;
    const spot = atDoor ? pick(def.mittens.admire) : undefined;
    const words = () => !isSaying(g) && Math.random() < 0.7 && say(g, pick(["That hill is snoring!", "Is that a nose?", "He's got ONE mitten!", "Look at his little teeth!", "He's so FLUFFY!", "Hello, Mittens!"].slice(mi.stage < 1 ? 0 : 2, mi.stage < 1 ? 3 : 6)));
    if (!spot) {
      borrow(g, randInt(60, 100), (g, t) => {
        if (t % 10) return;
        face(g, yawTo(g.pos, mi.pos ?? g.pos));
        setPose(g, t < 30 ? "look" : t < 50 ? "point" : "happy");
        if (t === 20) words();
      });
      continue;
    }
    const home = { ...g.pos };
    const to = pt(th, ...spot);
    const walk = Math.ceil((Math.sqrt(flat2(home, to)) / 2.6) * 20) + 4;
    const stay = randInt(80, 130);
    borrow(g, 2 * walk + stay, (g, t) => {
      if (t < walk || t >= walk + stay) {
        setPose(g, "walk");
        glide(g, t < walk ? to : home, 2.6);
      } else if ((t - walk) % 10 === 0) {
        face(g, yawTo(g.pos, mi.pos ?? g.pos));
        setPose(g, t - walk < 40 ? "look" : mi.stage >= 2 ? "happy" : "point");
        if (t - walk === 20) words();
      }
    }, (g) => place(g, home));
  }
}

// ---- the Lodge's own taps: the pile of snowballs (its desk belongs to desk.js)
addBrain("lodge", {
  room: () => false,
  start() {},
  step: (th, def, g) => backToEntrance(th, def, g),
  tap(th, def, player, block) {
    if (block?.typeId !== TOWN.PILE) return false;
    if (countItem(player, "minecraft:snowball") >= 8) {
      actionBar(player, "§bYou have plenty of snowballs. Go and throw some!");
      return true;
    }
    giveItem(player, new ItemStack("minecraft:snowball", 8));
    ding(player, "random.pop", 0.8);
    actionBar(player, "§b8 snowballs! §fGuests giggle when you hit them, and throw one back.");
    return true;
  },
  cleanup() {
    if (mi.ride) endRide(undefined);
    Object.assign(mi, { e: undefined, ride: undefined, stage: -1, pos: undefined });
  },
});

// =============================================================================== the food places (brain "snack")
// A guest walks in, orders at the counter, takes the treat to a place of their own and eats it. Paths: def.nodes, def.links.
const ORDER = {
  cocoa: ["Cocoa, please!", "Extra marshmallows!", "The tiny snowman one!", "Rainbow cream!"],
  cone: ["The blue one!", "Red and yellow and blue!", "Is it really snow?", "Two scoops, Scoops!"],
  pancake: ["Pancakes, Grandma!", "Look out, it's coming down!", "The one from your head!", "Five, please!"],
};
const YUM = {
  cocoa: ["I've got a cocoa moustache!", "Hot hot hot! Yum!", "My snowman is swimming!"],
  cone: ["Brain freeze!", "My tongue is blue!", "Crunchy snow!"],
  pancake: ["Mmmm, floppy!", "It tastes of hat!", "Syrup on my nose!"],
};
const COOK = { cocoa: ["Mind the cream, it's deep!", "One mug, very warm!"], cone: ["Scoop! There you go!", "Fresh from my pile!"], pancake: ["Oops! On my head again!", "Higher! Higher!", "Now where did it go?"] };
/** The words of a food place: its own (def.words), or the ones above. */
const wordsOf = (def, kind) => def.words?.[kind] ?? { order: ORDER, yum: YUM, cook: COOK }[kind][def.lines];
/** What a tap on the counter does at places with a menu or a game of their own: { [def.menu]: (player, th, def) }. */
export const foodMenus = { cocoa: (player) => void cocoaMenu(player) };
function route(def, a, b) {
  const from = new Map([[a, -1]]);
  const q = [a];
  while (q.length && !from.has(b)) {
    const n = q.shift();
    for (const [x, y] of def.links) for (const [u, v] of [[x, y], [y, x]]) if (u === n && !from.has(v)) from.set(v, n), q.push(v);
  }
  const out = [];
  for (let n = b; n !== -1 && n !== undefined; n = from.get(n)) out.unshift(n);
  return out;
}
const snRt = (th) => (rt(th).sn ??= { orders: new Map(), eats: new Map(), said: 0 });
const freeOf = (map, n, g) => {
  const f = [...Array(n).keys()].filter((i) => !map.has(i) || map.get(i) === g || !hasGuest(map.get(i)));
  return f.length ? pick(f) : -1;
};
function cookSays(th, def, list) {
  const s = snRt(th);
  const cook = mobNamed(th, "0");
  if (!cook || now() < s.said) return;
  s.said = now() + 200;
  try {
    cook.nameTag = pick(list);
    system.runTimeout(() => valid(cook) && (cook.nameTag = ""), 60);
  } catch {}
}
addBrain("snack", {
  room: (th, def, g) => rt(th).riders.size < def.cap && freeOf(snRt(th).eats, def.eats.length, g) >= 0,
  start(th, def, g) {
    const s = snRt(th);
    const eat = Math.max(0, freeOf(s.eats, def.eats.length, g));
    s.eats.set(eat, g);
    g.use = { phase: "in", eat, at: 0, way: [0, 1] };
  },
  step(th, def, g) {
    const u = g.use;
    const s = snRt(th);
    const T = now();
    if (u.way.length) {
      setPose(g, "walk");
      if (glide(g, pt(th, ...def.nodes[u.way[0]]))) u.at = u.way.shift();
      return false;
    }
    switch (u.phase) {
      case "in": {
        const o = freeOf(s.orders, def.orders.length, g);
        if (o < 0) {
          setPose(g, "stand");
          face(g, yawOf(th, 0));
          return false;
        }
        s.orders.set(o, g);
        u.order = o;
        u.way = route(def, u.at, def.orders[o]);
        u.phase = "order";
        return false;
      }
      case "order":
        setPose(g, "point");
        face(g, yawOf(th, 0));
        if (!isSaying(g) && Math.random() < 0.6) say(g, pick(wordsOf(def, "order")));
        u.until = T + randInt(40, 70);
        u.phase = "served";
        return false;
      case "served":
        if (T < u.until) return false;
        s.orders.delete(u.order);
        if (Math.random() < 0.4) cookSays(th, def, wordsOf(def, "cook"));
        sound(OW(), "random.pop", g.pos, { volume: 0.4, pitch: 1.3 });
        u.way = route(def, u.at, def.eats[u.eat].n);
        u.phase = "sit";
        return false;
      case "sit": {
        const e = def.eats[u.eat];
        if (e.sit) place(g, pt(th, ...e.sit));
        face(g, yawOf(th, e.yaw ?? 180));
        setPose(g, e.sit ? "munch" : "eat");
        u.until = T + Math.round(rand(def.time[0], def.time[1]) * 20);
        u.phase = "eat";
        return false;
      }
      case "eat":
        if (def.lines === "cone" && u.eat === 0 && T % 14 === 0) particle(OW(), P.shine, { x: g.pos.x, y: g.pos.y + (g.kid ? 1.2 : 1.7), z: g.pos.z }); // (this one had a blue cone)
        if (T < u.until) return false;
        if (!isSaying(g) && Math.random() < 0.5) say(g, pick(wordsOf(def, "yum")));
        else cheer(def, g);
        if (def.eats[u.eat].sit) place(g, pt(th, ...def.nodes[u.at]));
        u.way = route(def, u.at, 0);
        u.phase = "out";
        return false;
    }
    s.eats.delete(u.eat);
    return backToEntrance(th, def, g);
  },
  stop(th, def, g) {
    const s = snRt(th);
    for (const m of [s.orders, s.eats]) for (const [k, who] of m) if (who === g) m.delete(k);
  },
  tap(th, def, player, block) {
    if (block?.typeId !== def.counter || player.isSneaking) return false;
    if (now() - (lastTreat.get(player.id) ?? -100) < 30) return true;
    lastTreat.set(player.id, now());
    if (foodMenus[def.menu]) foodMenus[def.menu](player, th, def);
    else if (def.treats.length > 1) {
      const n = (coneOf.get(player.id) ?? 0) % def.treats.length;
      coneOf.set(player.id, n + 1);
      serve(player, def.treats[n], def.names);
    } else serve(player, def.treats[0], def.names);
    cookSays(th, def, wordsOf(def, "cook"));
    return true;
  },
});
const lastTreat = new Map();
const coneOf = new Map();
export function serve(player, id, names = TOWN.NAMES) {
  giveItem(player, new ItemStack(id, 1));
  ding(player, "random.pop", 1.2);
  actionBar(player, id === TOWN.CONES[2] ? "§bThe blue one! §fEat it and breathe out..." : `§fHere you go: ${names[id]}!`);
}
async function cocoaMenu(player) {
  const form = new ActionFormData().title("Cocoa Cabin").body("One mug of hot cocoa, coming up. What goes on top?")
    .button("Marshmallows\n§8soft and squishy", "textures/park/items/cocoa_marshmallow")
    .button("Rainbow cream\n§8all the colours", "textures/park/items/cocoa_rainbow")
    .button("A tiny snowman\n§8he can swim", "textures/park/items/cocoa_snowman");
  const r = await showForm(player, form);
  if (r && !r.canceled && valid(player)) serve(player, TOWN.COCOA[r.selection]);
}

/** Players whose breath sparkles (after a blue cone): id -> until when. */
export const sparkling = new Map();
/** What it tastes like (other files add their own treats). */
export const TASTE = {
  [TOWN.COCOA[0]]: "§fMmmm! You have a cocoa moustache now.", [TOWN.COCOA[1]]: "§dYou can taste every colour!", [TOWN.COCOA[2]]: "§fThe tiny snowman waved before he melted. He'll be back.",
  [TOWN.CONES[0]]: "§cBrrr! Strawberry snow!", [TOWN.CONES[1]]: "§eBrrr! Lemon snow!", [TOWN.CONES[2]]: "§bYour breath sparkles! Look!", [TOWN.PANCAKES]: "§6Floppy and warm. And a little bit of hat.",
};
world.afterEvents.itemCompleteUse.subscribe((ev) => {
  const id = ev.itemStack?.typeId;
  if (!TASTE[id]) return;
  actionBar(ev.source, TASTE[id]);
  if (id === TOWN.CONES[2]) {
    sparkling.set(ev.source.id, now() + 1800);
    ding(ev.source, "note.chime", 1.6);
  }
});

// =============================================================================== the decorations
// ---- the Singing Pine: Jingle Bells (the old song's chorus): [note, beats]
const NOTE = { C: -4, D: -2, E: 0, F: 1, G: 3 };
const SONG = "E1 E1 E2 E1 E1 E2 E1 G1 C1.5 D.5 E4 F1 F1 F1.5 F.5 F1 E1 E1 E.5 E.5 E1 D1 D1 E1 D2 G2".split(" ").map((s) => [NOTE[s[0]], Number(s.slice(1))]);
const BEAT = 6;
const singing = new Map(); // thing id -> until when
let songs = 0;
export function sing(th) {
  if ((singing.get(th.id) ?? 0) > now()) return false;
  const p = pt(th, 3.5, 3, 3.5);
  const lights = mobNamed(th, "0");
  let t = 4;
  for (const [n, beats] of SONG) {
    const at = t;
    system.runTimeout(() => {
      if (!th.built) return;
      sound(OW(), "note.bell", p, { pitch: 2 ** (n / 12), volume: 1.4 });
      const [r, g, b] = pick([[1, 0.3, 0.3], [1, 0.85, 0.3], [0.4, 1, 0.5], [0.4, 0.7, 1], [1, 0.5, 0.9]]);
      blow(P.glow, pt(th, rand(1.5, 5.5), rand(3, 8), rand(0.4, 1.6)), { r, g, b });
    }, Math.round(at));
    t += beats * BEAT;
  }
  songs++;
  singing.set(th.id, now() + t + 30);
  if (valid(lights)) setProp(lights, "park:lit", 1);
  system.runTimeout(() => valid(lights) && setProp(lights, "park:lit", 0), Math.round(t + 24));
  for (const g of winterGuests()) if (flat2(g.pos, p) < 64) borrow(g, 80, (g, k) => (k ? 0 : (setPose(g, "happy"), face(g, yawTo(g.pos, p)), Math.random() < 0.5 && say(g, "Jingle all the way!"))));
  return true;
}
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const id = ev.block.typeId;
  if (id !== "minecraft:spruce_leaves" && id !== "minecraft:spruce_log" && id !== "minecraft:snow" && !id.endsWith("_wool")) return;
  const th = thingAt(ev.block.location);
  if (!th || defOf(th)?.key !== "singing_pine") return;
  ev.cancel = true;
  if (!ev.isFirstEvent || !th.built) return;
  const player = ev.player;
  system.run(() => valid(player) && !sing(th) && actionBar(player, "§aIt is still singing!"));
});

// ---- puffs, drifting snow and the dragon's sneeze (def.town)
let sneezes = 0;
let puffs = 0;
function townEffects(T) {
  for (const th of things()) {
    if (!th.built || isBusy(th)) continue;
    const def = defOf(th);
    if (!def?.town) continue;
    for (const f of def.town) {
      if ((T + th.id * 7) % f.every) continue;
      const p = pt(th, ...f.at);
      if (!nearest(p, 48)) continue;
      const [dx, dz] = f.dir ? turn(f.dir[0], f.dir[1], th.f) : [0, 0];
      if (f.k === "puff") {
        puffs++;
        blow(f.id, p, f.dir ? { dx, dz } : f.rgb ? { r: f.rgb[0], g: f.rgb[1], b: f.rgb[2] } : undefined);
        if (f.sound && ((T + th.id * 7) / f.every) % f.sound[3] === 0) sound(OW(), f.sound[0], p, { volume: f.sound[1], pitch: f.sound[2] });
      } else {
        sound(OW(), "mob.panda.presneeze", p, { volume: 1, pitch: 0.7 });
        system.runTimeout(() => {
          if (!th.built) return;
          sneezes++;
          for (let i = 0; i < 3; i++) blow(f.id, p, { dx, dz });
          sound(OW(), "mob.panda.sneeze", p, { volume: 1.2, pitch: 0.65 });
          const g = winterGuests().find((g) => flat2(g.pos, p) < 100 && !isSaying(g));
          if (g) say(g, pick(["Bless you!", "Gesundheit!", "He needs a hanky!"]));
        }, 22);
      }
    }
  }
}

system.runInterval(() => {
  if (!things().length) return;
  const T = now();
  try {
    mittensTick(T);
  } catch (e) {
    console.warn(`[park] Mittens: ${e}`);
  }
  townEffects(T);
  if (T % 5 === 2) admire(T % 20 === 7);
}, 1);

// ------------------------------------------------------------------------------- tests
addDebug("mittens", () => ({ stage: mi.stage, do: mi.do, pos: mi.pos ?? null, yaw: Math.round(mi.yaw), riding: !!mi.ride?.player, walking: !!mi.ride, rides: mi.rides, songs, sneezes, puffs, forced: forced ?? null, sparkling: sparkling.size }));
addDebugCommand("stage", (player, words) => {
  forced = words[0] === undefined || words[0] === "off" ? undefined : Number(words[0]);
  reply(mittensStage());
});
addDebugCommand("mittens", (player, words) => {
  lastTap = 0;
  reply(words[0] === "ride" ? rideMittens(player) : words[0] === "sneeze" ? sneeze() : (tapMittens(player), mi.e?.nameTag ?? null));
});
addDebugCommand("cocoa", (player, words) => reply(serve(player, TOWN.COCOA[Number(words[0]) || 0]) ?? 1));
