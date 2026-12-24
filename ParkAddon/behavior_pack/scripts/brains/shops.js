// The gift shops of tools/park/things/shops.py (brain "shop"), and "exit through the gift shop": a shop built flush onto a
// ride's side, so that everybody who gets off walks out through it.
//
// A guest in a shop: in by the front door (or by the side door, straight from the ride), a look at a shelf or two, a turn
// at the till, and out by the front. What they buy they wear or carry for the rest of the day (park:hat, park:toy:
// tools/park/people.py). A Souvenir Cart has no inside: they buy at its counter.
//   def.SHOP = { rows: the shop's squares ("." = free), front: [x, z] behind the front door, side: [x, z] in the side door,
//                looks: [[x, z, yaw]], tills: [[[x, z] first in the queue, ...]] }
//
// A shop at a ride's exit is a thing of its own: { key: "exit_shop_r" | "exit_shop_l", theme: the ride's key, of: the
// ride's id }. state.js defOf() dresses its table entry in the ride's colours (dressShop, through addons.js).
// Riders get into it through rides.js backToEntrance() -> wayOut: along the free squares of the ride's front rows
// (EXITS[ride].rows) to its side door; guests.js finish() then starts them in the shop at once.
import { system, world, ItemStack } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { OW, rand, randInt, pick, giveItem, heldItem, ding, tell, tellAll, title, sound, turn, particle } from "../util.js";
import { showForm } from "../ui.js";
import { SPECS, THING } from "../things_table.js";
import { registerDresser } from "../addons.js";
import { state, saveState, things, thingById, defOf, addThing, addMoney, spend, money, me, saveMe, $ } from "../state.js";
import { pt, at, yawOf, canPlace, buildThing, isBusy, isLoaded } from "../build.js";
import { markDirty } from "../grid.js";
import { setPose, glide, face, say } from "../people.js";
import { addBrain, rt, backToEntrance, exitHooks } from "../rides.js";
import { hooks, charge, enterThing } from "../guests.js";
import { finishBuild, onPackUp, packUp } from "../kits.js";
import { stars } from "../park.js";
import { flakes, bucks, spendBucks, W } from "../winter.js";
import { pageExtras } from "../desk.js";
import { addDebugCommand, reply } from "../commands.js";
import { GO, SAYS, TOYS, SHOP_TOYS, EXITS, IDS, HATS, CARRY } from "../shops_table.js";

const now = () => system.currentTick;
const TOY = Object.fromEntries(TOYS.map((t) => [t.key, t]));
const isExit = (th) => th.key.startsWith("exit_shop_");

// ------------------------------------------------------------------------------- the colours of a ride's own shop
const dressed = new Map();
const concrete = (c) => `minecraft:${c}_concrete`;
const wool = (c) => `minecraft:${c}_wool`;
/** The table entry of an exit shop in one ride's colours. */
function dressShop(base, ride) {
  const E = EXITS[ride];
  if (!E || !base.ON_SIDE) return base;
  const id = `${base.key}@${ride}`;
  let def = dressed.get(id);
  if (def) return def;
  const kinds = new Map();
  const blocks = base.blocks.map(([s, ...box]) => {
    if (!kinds.has(s)) {
      const q = SPECS[s];
      const more = { a: { id: concrete(E.a) }, aw: { id: wool(E.a) }, b: { id: wool(E.b) }, toy: { id: TOY[E.toy].id }, sign: { text: E.sign } }[q.n];
      kinds.set(s, more ? SPECS.push({ ...q, ...more }) - 1 : s);
    }
    return [kinds.get(s), ...box];
  });
  const mobs = base.mobs.map((m) => (m.toy ? { ...m, props: { "park:kind": E.kind } } : m));
  def = { ...base, id, name: E.name, says: E.says, blocks, mobs, price: E.price, stars: E.stars, ticket: E.ticket, zone: E.zone ?? undefined, theme: ride };
  dressed.set(id, def);
  return def;
}
registerDresser(dressShop);

// ------------------------------------------------------------------------------- finding the way
const ways = new Map();
/** The squares from one to another over the free squares of `rows` (both ends in it), or undefined. */
function wayTo(rows, from, to, id) {
  const k = `${id}:${from}>${to}`;
  if (ways.has(k)) return ways.get(k);
  const w = rows[0].length;
  const free = (x, z) => rows[z]?.[x] === ".";
  const steps = new Map([[to[1] * w + to[0], 0]]);
  const queue = [to];
  for (let i = 0; i < queue.length; i++) {
    const [x, z] = queue[i];
    for (const [a, b] of [[x + 1, z], [x - 1, z], [x, z + 1], [x, z - 1]]) {
      if (a < 0 || a >= w || !free(a, b) || steps.has(b * w + a)) continue;
      steps.set(b * w + a, steps.get(z * w + x) + 1);
      queue.push([a, b]);
    }
  }
  let out;
  let here = from;
  let n = steps.get(from[1] * w + from[0]);
  if (n !== undefined) {
    out = [from];
    while (n > 0) {
      const [x, z] = here;
      here = [[x + 1, z], [x - 1, z], [x, z - 1], [x, z + 1]].find(([a, b]) => a >= 0 && a < w && steps.get(b * w + a) === n - 1);
      out.push(here);
      n--;
    }
    // (only the corners matter)
    out = out.filter((p, i) => i === 0 || i === out.length - 1 || out[i + 1][0] - p[0] !== p[0] - out[i - 1][0] || out[i + 1][1] - p[1] !== p[1] - out[i - 1][1]);
  }
  ways.set(k, out);
  return out;
}
const mid = ([x, z], y = 1) => [x + 0.5, y, z + 0.5];
function local(th, p) {
  const [a, b] = turn(p.x - th.x - 0.5, p.z - th.z - 0.5, (4 - th.f) & 3);
  return [a + 0.5, b + 0.5];
}

// ------------------------------------------------------------------------------- off a ride, into its shop
export const shopOf = (rideId) => things().find((s) => s.of === rideId && isExit(s));
const ROW1 = 1.2; // (guests keep to the front of the second row: behind it a coaster's cars go past)

/** Where a guest who has finished a ride goes: -> undefined: the entrance as ever; false: still on the way;
 *  true: in the side door of the ride's shop */
exitHooks.wayOut = (th, def, g) => {
  const u = g.use;
  if (!u || def.SHOP) return undefined;
  if (u.out === undefined) {
    u.out = null;
    const rideId = Number.parseInt(th.id); // (a lane of the slide tower is "12.sun")
    const shop = shopOf(rideId);
    const E = EXITS[thingById(rideId)?.key];
    if (!shop?.built || !E || isBusy(shop) || shop.broken) return undefined;
    const sdef = defOf(shop);
    if (rt(shop).riders.size + (rt(shop).coming ?? 0) >= sdef.cap || !(g.zone.open?.() ?? true)) return undefined;
    const wide = E.rows[0].length;
    const door = [sdef.ON_SIDE === "r" ? wide - 1 : 0, E.door];
    const [x, z] = local(th, g.pos).map(Math.floor);
    const enter = [def.enter[0], 0];
    const direct = z >= 0 && x >= 0 && z < E.rows.length && wayTo(E.rows, [x, z], door, def.key);
    const path = direct || wayTo(E.rows, enter, door, def.key);
    if (!path) return undefined;
    u.out = { shop: shop.id, i: 0, path: path.map(([a, b]) => [a + 0.5, 1, b === 1 ? ROW1 : b + 0.5]) };
  }
  const o = u.out;
  if (!o) return undefined;
  const shop = thingById(o.shop);
  if (!shop?.built || isBusy(shop)) {
    u.out = null;
    return undefined;
  }
  setPose(g, "walk");
  if (!glide(g, pt(th, ...o.path[o.i]))) return false;
  if (++o.i < o.path.length) return false;
  g.thru = shop.id;
  return true;
};

/** guests.js: a guest is done with a thing. -> true if they went straight into its shop */
hooks.finished = (g) => {
  const id = g.thru;
  g.thru = undefined;
  const shop = id !== undefined ? thingById(id) : undefined;
  if (!shop?.built || isBusy(shop)) return false;
  g.dest = shop.id;
  g.fromRide = true;
  enterThing(g, shop, defOf(shop));
  return true;
};

// ------------------------------------------------------------------------------- in the shop
const setProp = (g, k, v) => {
  try {
    g.e.setProperty(k, v);
  } catch {}
};
function shopRt(th, def) {
  const r = rt(th);
  if (!r.shop) r.shop = { lines: (def.SHOP.tills.length ? def.SHOP.tills : [[]]).map(() => []), looking: new Map(), log: { n: 0, side: 0, looked: 0, bought: 0, none: 0, left: 0, fresh: 0, most: 0, ys: [] } };
  for (const line of r.shop.lines) for (let i = line.length - 1; i >= 0; i--) if (!r.riders.has(line[i])) line.splice(i, 1);
  for (const [g] of r.shop.looking) if (!r.riders.has(g)) r.shop.looking.delete(g);
  return r.shop;
}
function walkTo(def, g, to, phase) {
  const u = g.use;
  const path = wayTo(def.SHOP.rows, u.at, to, `${def.key}`) ?? [to];
  u.path = path.map((p) => mid(p));
  u.i = 0;
  u.at = to;
  u.phase = phase;
}
function along(th, g) {
  const u = g.use;
  setPose(g, "walk");
  if (glide(g, pt(th, ...u.path[u.i]), GO.WALK)) u.i++;
  return u.i >= u.path.length;
}
/** The next shelf to look at: one that fewest guests are standing at. */
function pickLook(def, S, g) {
  const load = (i) => [...S.looking.values()].filter((k) => k === i).length + Math.random() * 0.9 + (g.use.seen?.includes(i) ? 5 : 0);
  const i = def.SHOP.looks.map((_, k) => [load(k), k]).sort((a, b) => a[0] - b[0])[0][1];
  S.looking.set(g, i);
  (g.use.seen ??= []).push(i);
  return i;
}

/** What a guest buys: something they do not have yet. */
function buyThing(th, def, g) {
  const wants = [];
  if (!g.party && !g.hatOn) wants.push("hat", "hat");
  if (!g.carry) wants.push("balloon", "plush", "foam", "bag");
  if (def.theme) wants.push("toy", "toy", "toy");
  const what = wants.length ? pick(wants) : "bag";
  g.bought = (g.bought ?? 0) + 1;
  if (what === "hat") {
    g.hatOn = pick([HATS.shark, HATS.duck]);
    setProp(g, "park:hat", g.hatOn);
  } else if (!g.carry) {
    g.carry = CARRY[what] ?? CARRY.bag;
    setProp(g, "park:toy", g.carry);
  }
  return pick(SAYS[what]).replace("{toy}", TOY[EXITS[def.theme]?.toy]?.name ?? "toy");
}
function sell(th, def, g, S) {
  const u = g.use;
  if (Math.random() < (u.side ? GO.BUYS_EXIT : GO.BUYS)) {
    const fresh = hooks.fresh?.(g, th, def) ?? 1; // (supply.js: new things cost more)
    charge(g, th, def.ticket * fresh);
    u.words = buyThing(th, def, g);
    if (fresh > 1 && Math.random() < 0.5) u.words = pick(SAYS.fresh_gift);
    S.log.bought++;
    if (fresh > 1) S.log.fresh++;
  } else {
    u.words = pick(SAYS.none);
    S.log.none++;
  }
}

addBrain("shop", {
  room: (th, def) => rt(th).riders.size < def.cap,
  start(th, def, g) {
    const S = shopRt(th, def);
    const side = !!g.fromRide && !!def.SHOP.side;
    g.fromRide = false;
    g.pass = side; // (guests.js: walking out through a shop is not one of the things they came to do)
    S.log.n++;
    if (side) S.log.side++;
    S.log.most = Math.max(S.log.most, rt(th).riders.size);
    g.use = { side, seen: [] };
    if (!def.SHOP.rows) {
      // a cart: straight at the counter
      g.use.phase = "order";
      g.use.until = now() + GO.TILL + randInt(10, 30);
      setPose(g, "point");
      face(g, yawOf(th, 0));
      return;
    }
    if (Math.random() < 0.6) say(g, pick(side ? SAYS.exit : SAYS.in));
    g.use.at = side ? def.SHOP.side : def.SHOP.front;
    walkTo(def, g, def.SHOP.looks[pickLook(def, S, g)].slice(0, 2), "toLook");
  },
  step(th, def, g) {
    const u = g.use;
    const S = shopRt(th, def);
    const T = now();
    switch (u.phase) {
      case "toLook":
        if (!along(th, g)) return false;
        setPose(g, Math.random() < 0.3 ? "point" : "look");
        face(g, yawOf(th, def.SHOP.looks[u.seen[u.seen.length - 1]][2]));
        if (Math.random() < 0.35) say(g, pick(SAYS.look), 1.4);
        u.until = T + randInt(...GO.LOOK);
        u.phase = "look";
        S.log.looked++;
        return false;
      case "look": {
        if (T < u.until) return false;
        if (u.seen.length < 2 && Math.random() < GO.SECOND) {
          walkTo(def, g, def.SHOP.looks[pickLook(def, S, g)].slice(0, 2), "toLook");
          return false;
        }
        S.looking.delete(g);
        u.k = S.lines.map((l, i) => [l.length + Math.random() * 0.5, i]).sort((a, b) => a[0] - b[0])[0][1];
        S.lines[u.k].push(g);
        u.phase = "line";
        u.place = -1;
        return false;
      }
      case "line": {
        const till = def.SHOP.tills[u.k];
        const i = Math.max(0, S.lines[u.k].indexOf(g));
        const spot = Math.min(i, till.length - 1);
        if (spot !== u.place) {
          u.place = spot;
          walkTo(def, g, till[spot], "line");
        }
        if (u.i < u.path.length && !along(th, g)) return false;
        face(g, yawOf(th, 0));
        if (i > 0) {
          setPose(g, "stand");
          return false;
        }
        setPose(g, "point");
        if (Math.random() < 0.4) say(g, pick(SAYS.buy), 1.2);
        u.until = T + GO.TILL;
        u.phase = "order";
        return false;
      }
      case "order":
        if (T < u.until) return false;
        sell(th, def, g, S);
        for (const line of S.lines) if (line.includes(g)) line.splice(line.indexOf(g), 1);
        setPose(g, "happy");
        u.until = T + 22;
        u.phase = "happy";
        return false;
      case "happy":
        if (T < u.until) return false;
        if (u.words && Math.random() < 0.75) say(g, u.words);
        if (!def.SHOP.rows) {
          S.log.left++;
          return true;
        }
        walkTo(def, g, def.SHOP.front, "out");
        return false;
      case "out":
        if (!along(th, g)) return false;
        g.enterY = pt(th, 0, 1, 0).y; // (they may have come in through the other door)
        u.phase = "home";
        return false;
      default:
        if (!backToEntrance(th, def, g)) return false;
        S.log.left++;
        return true;
    }
  },
  stop(th, def, g) {
    const S = rt(th).shop;
    if (!S) return;
    S.looking.delete(g);
    for (const line of S.lines) if (line.includes(g)) line.splice(line.indexOf(g), 1);
  },
  cleanup(th) {
    delete rt(th).shop;
  },
  tap(th, def, player, block) {
    if (player.isSneaking) return false;
    const id = block.typeId;
    if (TOY[idOfToy(id)]) return takeToy(th, player, TOY[idOfToy(id)]);
    if (id === IDS.shelf || id === IDS.mugs) return takeToy(th, player, TOY[def.theme ? EXITS[def.theme].toy : pick(def.zone ? ["yeti", "penguin"] : SHOP_TOYS)]);
    if (id === IDS.hats) return take(th, player, pick([IDS.hat_shark, IDS.hat_duck]), "A silly hat! Put it on your head.");
    if (id === IDS.balloons) return take(th, player, IDS.balloon, "A balloon! Hold it and you float down like a feather.");
    return false;
  },
});
const idOfToy = (id) => (id.startsWith("park:toy_") ? id.slice(9) : "");

// ------------------------------------------------------------------------------- what a player takes home
const taken = new Map();
function take(th, player, item, words) {
  if (now() - (taken.get(player.id) ?? -100) < GO.TREAT_REST) return true;
  taken.set(player.id, now());
  giveItem(player, new ItemStack(item, 1));
  ding(player, "random.pop", 1.3);
  tell(player, `§d${words}§r §7It's your park, so it's free. (Sneak and tap to see how the shop is doing.)`);
  return true;
}
function takeToy(th, player, toy) {
  if (now() - (taken.get(player.id) ?? -100) < GO.TREAT_REST) return true;
  const rec = me(player);
  const have = new Set(rec.toys ?? []);
  const first = !have.has(toy.key);
  take(th, player, toy.id, `A ${toy.name}! Put it wherever you like, and tap it.`);
  if (!first) return true;
  have.add(toy.key);
  rec.toys = [...have];
  saveMe(player, rec);
  const n = TOYS.filter((t) => have.has(t.key)).length;
  if (n < TOYS.length) {
    title(player, `§d${toy.name}`, `§fToy ${n} of ${TOYS.length}`, 40);
    return true;
  }
  addMoney(GO.ALL_TOYS);
  title(player, "§d§lALL THE TOYS!", `§fYou found every one of them: ${$(GO.ALL_TOYS)}`, 80);
  sound(player, "random.levelup", undefined, { volume: 1, pitch: 0.8 });
  tellAll(`§d${player.name} has every toy of the park!§r That is worth ${$(GO.ALL_TOYS)}.`);
  return true;
}
// a toy that stands anywhere squeaks when it is tapped (desk.js leaves these taps alone unless the toy is in a shop)
hooks.toyTapped = (player, block) => {
  const toy = TOY[idOfToy(block.typeId)];
  if (!toy) return false;
  const p = { x: block.location.x + 0.5, y: block.location.y + 1, z: block.location.z + 0.5 };
  sound(OW(), "random.pop", p, { volume: 0.8, pitch: rand(1.6, 2) });
  particle(player.dimension, "minecraft:heart_particle", p);
  return true;
};
// the balloon: whoever holds it floats down
system.runInterval(() => {
  for (const p of world.getAllPlayers()) {
    try {
      if (heldItem(p)?.typeId === IDS.balloon && !p.isOnGround) p.addEffect("slow_falling", 25, { amplifier: 0, showParticles: false });
    } catch {}
  }
}, 5);

// ------------------------------------------------------------------------------- buying a shop for a ride's exit
const cost = (E) => (E.zone ? W(E.price) : $(E.price));
/** Where a ride's shop would go: { key, o } for the side with room, or { why }. */
function exitPlace(ride) {
  const E = EXITS[ride.key];
  const w = defOf(ride).size[0];
  let why;
  for (const side of E.sides) {
    const key = `exit_shop_${side}`;
    const def = dressShop(THING[key], ride.key);
    const o = { ...at(ride, side === "r" ? w : -def.size[0], 0, E.door - def.SHOP.side[1]), f: ride.f };
    const res = canPlace(def, o, undefined, ride.id);
    if (res.ok) return { key, o, def };
    why ??= res.why;
  }
  return { why: `The shop needs 7 x 9 free blocks right beside the ${defOf(ride).name}${E.sides.length > 1 ? ", on either side" : ""}. ${why}` };
}
/** Build a gift shop at a ride's exit. -> what to say if it can't be done, or null */
export function buyExit(player, ride, anyStars = false) {
  const E = ride && EXITS[ride.key];
  if (!E || !THING.exit_shop_r) return "That ride can't have a gift shop at its exit.";
  if (shopOf(ride.id)) return "It already has a gift shop.";
  if (!ride.built || isBusy(ride)) return "The builders are still busy with it.";
  if (!isLoaded(ride)) return "It is too far away. Go closer first.";
  if (!anyStars && (E.zone ? flakes() : stars()) < E.stars) return `The ${E.name} needs ${E.stars} ${E.zone ? "snowflakes" : "stars"}.`;
  const place = exitPlace(ride);
  if (place.why) return place.why;
  if (!(E.zone ? spendBucks : spend)(E.price)) return `Not enough. The ${E.name} costs ${cost(E)}§r§c; you have ${E.zone ? W(bucks()) : $(money())}§c.`;
  const { x, y, z, f } = place.o;
  const th = addThing(place.key, x, y, z, f);
  th.theme = ride.key;
  th.of = ride.id;
  saveState();
  markDirty();
  buildThing(th, () => {
    finishBuild(th);
    tellAll(`§d§l${E.name}§r§d is open!§r Everybody who gets off the ${defOf(ride)?.name ?? "ride"} walks out through it.`);
  });
  if (player) {
    title(player, `§d${E.name}!`, "§fThe builders are at work", 50);
    ding(player, "random.levelup", 1.2);
  }
  return null;
}
async function exitPage(player, ride) {
  const E = EXITS[ride.key];
  const name = defOf(ride).name;
  const ask = new MessageFormData()
    .title(E.name)
    .body(`Exit through the gift shop! The builders put a shop right against the ${name}. Everybody who gets off walks out through it, and most of them buy something.\n\nIt sells the §l${TOY[E.toy].name}§r, which no other ride's shop has.\n\nGuests pay ${E.zone ? W(E.ticket) : $(E.ticket)} for a present, twice that for fresh things.\nSize: 7 x 9 blocks beside the ride.\n\nPrice: ${cost(E)}\n${E.zone ? `You have: ${W(bucks())}` : `The park has: ${$(money())}`}`)
    .button1("Build it!")
    .button2("Not now");
  const r = await showForm(player, ask);
  if (!r || r.canceled || r.selection !== 0) return;
  const words = buyExit(player, ride);
  if (words) tell(player, `§c${words}§r`);
}
pageExtras.push((th, def) => {
  if (isExit(th)) {
    const ride = thingById(th.of);
    return { lines: ride ? [`At the exit of the ${defOf(ride)?.name}.`] : ["§7Its ride is gone, but the shop is still open.§r"] };
  }
  const E = EXITS[th.key];
  if (!E || !THING.exit_shop_r) return undefined;
  if (shopOf(th.id)) return { lines: [`§dIts exit goes through the ${E.name}.§r`] };
  const has = E.zone ? flakes() : stars();
  if (has < E.stars) return undefined;
  return { buttons: [{ text: `Exit through a gift shop\n${E.zone ? `§1W$${E.price}` : `§2$${E.price}`}`, icon: `textures/park/items/toy_${E.toy}`, run: exitPage }] };
});
// a ride that is packed up takes its shop along (its price comes back)
onPackUp((player, th) => {
  const shop = !isExit(th) && shopOf(th.id);
  if (shop?.built) packUp(player, shop);
});

/** The rides that could have a shop but do not (for the list on the shop's page). */
export const shopless = () => things().filter((th) => th.built && EXITS[th.key] && !shopOf(th.id));
pageExtras.list = async (player, back) => {
  const list = shopless();
  const form = new ActionFormData().title("Exit through the gift shop").body(list.length ? "Pick a ride. Everybody who gets off it will walk out through its shop." : `These rides can have a gift shop at their exit: ${Object.keys(EXITS).filter((k) => !EXITS[k].zone).map((k) => THING[k]?.name).filter(Boolean).join(", ")}. Build one of them first!`);
  for (const th of list) form.button(`${defOf(th).name}\n${EXITS[th.key].zone ? `§1W$${EXITS[th.key].price}` : `§2$${EXITS[th.key].price}`}`, `textures/park/items/toy_${EXITS[th.key].toy}`);
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const th = list[r.selection];
  return th ? exitPage(player, th) : back();
};

// ------------------------------------------------------------------------------- for the tests
// exitshop <ride id> [any];  shop <id>: what has been seen there and who is in it;  souvenirs: guests with something
addDebugCommand("exitshop", (player, words) => reply(buyExit(player, thingById(Number(words[0])), words[1] === "any")));
addDebugCommand("shop", (player, words) => {
  const th = thingById(Number(words[0]));
  const r = th && rt(th);
  if (!r) return reply(null);
  reply({ log: r.shop?.log ?? null, stock: th.stock ?? {}, cash: th.cash, n: th.n, name: defOf(th).name, now: [...r.riders].map((g) => [g.use?.phase, ...local(th, g.pos).map((v) => Math.round(v * 100) / 100), Math.round((g.pos.y - th.y) * 100) / 100, g.hatOn ?? 0, g.carry ?? 0]) });
});
