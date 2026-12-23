// The Aquarium Café (Aquarium Desk -> Aquarium Upgrades). The family asked: "Let's also add an aquarium cafe upgrade
// where you need to hire a worker if you are going to sell to customers, it's closed without a worker".
//
//   The café      a little room on the land side of the Aquarium (tools/ocean/cafe_plan.py), its sea-side wall the
//                 aquarium's glass. In from the deck through a gap in the railing and along a plank walkway.
//   Its worker    a hired worker (workers.js) sent there - from the worker's own menu, or the café's page on the
//                 Aquarium Desk - stands behind the counter (in an apron) instead of fishing. One at a time: sending a
//                 second one sends the first back to the dock.
//   Open          while the worker is behind the counter: the shutter is up, the board says OPEN, and visitors stop
//                 on their way out, order a treat (Sand Dollars for the shack), and eat it by the tank glass.
//   Closed        with nobody behind the counter: a striped shutter comes down over the counter, the board and the
//                 sign over the door say CLOSED, the odd visitor walks over anyway ("Aw, the café is closed!"), and the
//                 Aquarium Desk says to send a worker. Tapping the counter while it is open: a free treat now and then.
//   Bigger Menu   (another Aquarium upgrade) two more treats that cost more.
//
// Both upgrades are AQ_UPGRADES of the aquarium (bought, built and mended by aquarium.js). Saved: ocean:cafe {sold,
// earned, items, by}; which worker works here is the worker's own record (place "cafe", workers.js).
// Numbers and words: tools/ocean/cafe_gen.py (-> cafe_table.js). Where things are: tools/ocean/cafe_plan.py.
// Notes: design/cafe.md. Cheats/tests: /scriptevent ocean:debug cafe ... (see the end of this file).
import { world, system, ItemStack, BlockPermutation } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { CAFE, MENU, SAYS, HINTS, JOB, SPOT, IDS } from "./cafe_table.js";
import { MODES } from "./workers_table.js";
import { hasAquarium, aqLevel, addAquariumButton, addLike, addVisitorPlan, addVisitorStep, openDesk as openAqDesk } from "./aquarium.js";
import { visitorWalk, visitorLine, visitorPose, visitorSay, visitorNext, visitorMob, planPoint, planCell } from "./aquarium.js";
import { addWorkerPlace, crew, workerMob, workerWalking, workerStatus, setPlace, hireAsk, hirePrice, most } from "./workers.js";
import { addMoney, $ } from "./state.js";
import { shackSite, worldDir, onShackBuilt } from "./shack.js";
import { OW, tell, actionBar, ding, sound, particle, pick, pickWeighted, blockAt, load, save, giveItem } from "./util.js";
import { showForm, onTap } from "./ui.js";
import { addDebug, addDebugCommand, reply } from "./commands.js";

const KEY = "ocean:cafe"; // saved: what was sold
const YAW = { south: 0, west: 90, north: 180, east: -90 };
const SHUTTER = new Set(SPOT.shutter_blocks);
const now = () => system.currentTick;

let saved;
const D = () => {
  if (!saved) {
    saved = { sold: 0, earned: 0, items: {}, by: {}, ...load(KEY, {}) };
    saved.items ??= {};
    saved.by ??= {};
  }
  return saved;
};
const store = () => save(KEY, D());

const fill = (text, map) => Object.entries(map).reduce((t, [k, v]) => t.split(`{${k}}`).join(v), text);
const r2 = (v) => Math.round(v * 100) / 100;
const warned = new Set();
const warnOnce = (text) => {
  if (warned.has(text)) return;
  warned.add(text);
  console.warn(`[ocean] café: ${text}`);
};

// ------------------------------------------------------------------------------- where things are
const yawOf = (look) => YAW[worldDir(shackSite(), look)];
/** The middle of a square of the plan (standing height y). */
const mid = (x, z, y = 1) => planPoint(x + 0.5, y, z + 0.5);
const blockOf = ([x, y, z]) => blockAt(OW(), planCell(x, z, y));
function playersNear(r) {
  const c = mid(SPOT.inside[0], SPOT.inside[1]);
  return world.getAllPlayers().filter((p) => p.dimension.id === "minecraft:overworld" && (p.location.x - c.x) ** 2 + (p.location.z - c.z) ** 2 <= r * r);
}

// ------------------------------------------------------------------------------- bought? open?
/** Has the family bought the café (and is there an aquarium for it)? */
export const cafeBought = () => hasAquarium() && aqLevel("cafe") > 0;
/** The treats on sale now (the Bigger Menu adds more). */
const menu = () => MENU.filter((m) => m.level <= aqLevel("cafe_menu"));
/** The workers whose job is the café (one, normally). */
const staff = () => (cafeBought() ? crew().filter((r) => r.place === IDS.place && r.mode === "work") : []);
function standPoint() {
  const [x, z, look] = SPOT.stand;
  return { ...mid(x, z), yaw: yawOf(look) };
}
/** Is this worker behind the counter right now (not walking there)? */
function behindCounter(rec) {
  if (workerWalking(rec)) return false;
  const e = workerMob(rec);
  if (!e || e.dimension.id !== "minecraft:overworld") return false;
  const s = standPoint();
  return (e.location.x - s.x) ** 2 + (e.location.z - s.z) ** 2 <= 0.5 && Math.abs(e.location.y - s.y) < 0.9;
}
/** The worker serving now, or undefined: the café is open only while somebody stands behind the counter. */
const server = () => staff().find(behindCounter);
export const cafeOpen = () => !!server();
/** Somebody is on the way to open it. */
const coming = () => !server() && staff().length > 0;

// ------------------------------------------------------------------------------- the café as a workplace
addWorkerPlace(IDS.place, {
  name: JOB.name,
  // where they stand (and the pose: the apron, if the worker model has it)
  stand: () => (cafeBought() && shackSite() ? { ...standPoint(), mode: MODES.serve !== undefined ? "serve" : "walk" } : undefined),
  status: (rec, walking) => (walking ? JOB.walking : JOB.status),
  button: (rec) => (!cafeBought() ? null : rec.place === IDS.place ? { label: JOB.back, icon: "textures/blocks/planks_spruce" } : { label: JOB.go, icon: JOB.icon }),
  can: () => (cafeBought() ? null : JOB.none),
  // one worker at a time: whoever was there goes back to fishing
  sent: (rec) => {
    const others = crew().filter((r) => r !== rec && r.place === IDS.place);
    for (const o of others) setPlace(o, "dock");
    look(true);
    const go = fill(JOB.sent, { name: rec.name });
    return others.length ? `${fill(JOB.swap, { old: others.map((o) => o.name).join(" and "), name: rec.name })} ${go}` : go;
  },
});

// ------------------------------------------------------------------------------- the shutter, the board, the signs
let lastKey = "";
let lastLook = 0;
function signText() {
  const s = server();
  if (s) return `§2§lCafe OPEN!§r\n${s.name}\nis serving\ntreats`;
  const c = staff()[0];
  if (c) return `§6§lOpening soon§r\n${c.name}\nis on the way!`;
  return `§4§lCafe CLOSED§r\nSend a worker\n(Aquarium Desk)`;
}
function menuTexts() {
  const list = menu();
  const n = SPOT.menu.length;
  return SPOT.menu.map((_, i) =>
    list
      .filter((_, j) => j % n === i)
      .map((m) => `§l${m.short}§r\n${m.price} Sand Dollars`)
      .join("\n")
  );
}
function setSign(p, text) {
  const b = blockOf(p);
  if (!b?.typeId.endsWith("wall_sign")) return;
  try {
    const s = b.getComponent("minecraft:sign");
    if (s.getText() !== text) s.setText(text);
  } catch {}
}
/** Make the shutter, the board and the signs say what is true now (only when that changes, or every 10 s). */
function look(force = false) {
  if (!cafeBought() || !shackSite()) return false;
  const open = cafeOpen();
  const key = `${open ? "open" : coming() ? "coming" : "closed"}:${server()?.name ?? staff()[0]?.name ?? ""}:${aqLevel("cafe_menu")}`;
  if (!force && key === lastKey && now() - lastLook < 200) return true;
  // (not loaded: nothing to look at)
  if (!blockOf(SPOT.shutter[0]) || !blockOf(SPOT.board)) return false;
  SPOT.shutter.forEach((p, i) => {
    const b = blockOf(p);
    if (!b) return;
    try {
      if (open && SHUTTER.has(b.typeId)) b.setPermutation(BlockPermutation.resolve("minecraft:air"));
      else if (!open && b.isAir) b.setPermutation(BlockPermutation.resolve(SPOT.shutter_blocks[Math.floor(i / 2)]));
    } catch {}
  });
  const board = blockOf(SPOT.board);
  try {
    if (board?.typeId === IDS.board && board.permutation.getState("ocean:open") !== open) board.setPermutation(board.permutation.withState("ocean:open", open));
  } catch {}
  setSign(SPOT.outside, signText());
  menuTexts().forEach((text, i) => setSign(SPOT.menu[i], text));
  lastKey = key;
  lastLook = now();
  return true;
}

// The café built again (bought, mended, a new aquarium): make it say what is true. The deck built again (its railing
// closes the café's gap): open the gap again.
onShackBuilt((names) => {
  if (!cafeBought()) return;
  if (names.includes(SPOT.part)) {
    lastKey = "";
    system.runTimeout(() => look(true), 2);
  } else if (names.includes("base")) {
    const g = blockOf(SPOT.gap);
    try {
      if (g?.typeId.endsWith("fence")) g.setPermutation(BlockPermutation.resolve("minecraft:air"));
    } catch {}
  }
});

// ------------------------------------------------------------------------------- visitors
let force = null; // tests: every new visitor goes to the café ("on"), for one treat ("<treat key>"), or not (null)
addVisitorPlan((v) => {
  try {
    if (!cafeBought()) return [];
    if (force) return [{ k: IDS.step, last: true, item: force === "on" ? undefined : force }];
    const chance = cafeOpen() || coming() ? (v.kid ? CAFE.KID_BUY : CAFE.BUY) : CAFE.CLOSED_LOOK;
    return Math.random() < chance ? [{ k: IDS.step, last: true }] : [];
  } catch (e) {
    warnOnce(`a visitor's plan: ${e}`);
    return [];
  }
});

const taken = new Map(); // place at the counter (index) -> visitor no
const eating = new Map(); // snack spot (index) -> visitor no
const active = new Map(); // visitor no -> {v, step}
const visits = []; // for tests: {no, kid, what, item?, paid?, by?, t}
function logVisit(v, what, extra = {}) {
  visits.push({ no: v.no, kid: v.kid, what, t: now(), ...extra });
  if (visits.length > 60) visits.shift();
}
function claim(map, n, no) {
  for (let i = 0; i < n; i++) {
    if (!map.has(i) || map.get(i) === no) {
      map.set(i, no);
      return i;
    }
  }
  return -1;
}
function free(no) {
  for (const map of [taken, eating]) for (const [i, who] of map) if (who === no) map.delete(i);
  active.delete(no);
}
/** Which treat: a kid's or a grown-up's favourite (or the one a test asks for). */
function chooseTreat(v, want) {
  const list = menu();
  return list.find((m) => m.key === want) ?? pickWeighted(list.map((m) => [m, v.kid ? m.kid : m.adult])) ?? list[0];
}
function sell(v, m, s) {
  addMoney(m.price);
  const d = D();
  d.sold++;
  d.earned += m.price;
  d.items[m.key] = (d.items[m.key] ?? 0) + 1;
  if (s) d.by[s.name] = (d.by[s.name] ?? 0) + 1;
  store();
  for (const p of playersNear(CAFE.NEAR)) actionBar(p, `§a+${m.price} Sand Dollars§r from the Aquarium Café §7(${v.kid ? "a kid" : "a visitor"} bought a ${m.name})`);
  const c = mid(SPOT.counters[1][0], SPOT.counters[1][1], 2);
  sound(OW(), "random.orb", c, { pitch: 1.4, volume: 0.6 });
  particle(OW(), "minecraft:villager_happy", c);
  logVisit(v, "bought", { item: m.key, paid: m.price, by: s?.name ?? null });
}

addVisitorStep(IDS.step, (v, step) => {
  let over = false;
  const still = () => !over && v.steps?.[v.i] === step;
  const done = (what, extra) => {
    if (over) return;
    over = true;
    free(v.no);
    logVisit(v, what, extra);
    if (v.steps?.[v.i] !== step || !visitorMob(v)) return; // (the aquarium sent them on already, or they are gone)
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
        warnOnce(`a visitor: ${e}`);
        done("error");
      }
    };
  const wait = (secs, fn) => system.runTimeout(safe(fn), Math.max(1, Math.round(secs * 20)));
  const walk = (x, z, then) => {
    if (!visitorWalk(v, { floor: "ground", x, z }, safe(then))) done("no way");
  };
  const face = (x, z, look, then) => visitorLine(v, mid(x, z), 0.25, yawOf(look), safe(then));
  const say = (list, map) => visitorSay(v, `§f${fill(pick(list), map ?? {})}`);
  const longest = Math.round(CAFE.STEP_MOST * 20);
  v.until = now() + longest + 40; // (the aquarium's own safety net, a little after ours)
  system.runTimeout(safe(() => done("too long")), longest);
  active.set(v.no, { v, step });

  // closed: walk over, look at the shutter, say so, go on
  const closed = () => {
    const i = claim(taken, SPOT.customers.length, v.no);
    const [x, z, lk] = i >= 0 ? SPOT.customers[i] : [...SPOT.inside, "-x"];
    walk(x, z, () =>
      face(x, z, lk, () => {
        visitorPose(v, "look");
        say(SAYS.closed);
        logVisit(v, "closed");
        wait(CAFE.LOOK, () => done("went on"));
      })
    );
  };
  // open: a place at the counter (or wait a little for one), order, pay, eat by the glass
  const eat = (m) => {
    const i = claim(eating, SPOT.snacks.length, v.no);
    const [x, z, lk] = SPOT.snacks[Math.max(0, i)];
    walk(x, z, () =>
      face(x, z, lk, () => {
        visitorPose(v, "happy");
        say(v.kid ? SAYS.yum_kid : SAYS.yum, { item: m.name });
        const e = visitorMob(v);
        if (e) particle(e.dimension, "minecraft:heart_particle", { x: e.location.x, y: e.location.y + 2.1, z: e.location.z });
        wait(CAFE.EAT, () => done("ate", { item: m.key }));
      })
    );
  };
  const order = (i, tries = 0) => {
    if (!cafeOpen()) {
      if (coming() && tries < CAFE.QUEUE) return wait(1, () => order(i, tries + 1)); // (the worker is nearly there)
      visitorPose(v, "look");
      say(SAYS.closed);
      logVisit(v, "closed");
      return wait(CAFE.LOOK, () => done("went on"));
    }
    const m = chooseTreat(v, step.item);
    visitorPose(v, v.kid ? "happy" : "point");
    say(v.kid ? SAYS.order_kid : SAYS.order, { item: m.name });
    wait(CAFE.ORDER, () => {
      const s = server();
      if (!s) {
        say(SAYS.closed);
        return wait(CAFE.LOOK, () => done("closed while ordering"));
      }
      sell(v, m, s);
      taken.delete(i);
      eat(m);
    });
  };
  const line = (n) => {
    const i = claim(taken, SPOT.customers.length, v.no);
    if (i >= 0) {
      const [x, z, lk] = SPOT.customers[i];
      return walk(x, z, () => face(x, z, lk, () => order(i)));
    }
    if (n >= CAFE.QUEUE) {
      say(SAYS.full);
      return wait(1.5, () => done("too busy"));
    }
    if (n === 0) {
      say(SAYS.wait);
      return walk(SPOT.queue[0], SPOT.queue[1], () => wait(1, () => line(1)));
    }
    wait(1, () => line(n + 1));
  };

  if (!cafeBought()) return done("no cafe");
  logVisit(v, "going");
  if (cafeOpen() || coming()) line(0);
  else closed();
});

// ------------------------------------------------------------------------------- tapping the counter and the board
const lastTreat = new Map(); // player id -> tick of their last free treat
function tapCounter(player) {
  if (!cafeBought()) return tell(player, "§7A café counter (the Aquarium Café is bought at the Aquarium Desk).");
  const s = server();
  if (!s) {
    const c = staff()[0];
    tell(player, c ? `§eThe café opens as soon as §l${c.name}§r§e gets behind the counter.` : `§eThe Aquarium Café is closed.§r ${HINTS.closed}`);
    return "closed";
  }
  const t = lastTreat.get(player.id);
  if (t !== undefined && now() - t < CAFE.TAP_EVERY * 20) {
    tell(player, `§b${s.name}§r: "You just had one! Come back in a little while." §7(${Math.ceil((CAFE.TAP_EVERY * 20 - (now() - t)) / 20)} s)`);
    return "wait";
  }
  lastTreat.set(player.id, now());
  const m = pick(menu());
  giveItem(player, new ItemStack(m.item, 1));
  ding(player, "random.pop", 1.2);
  tell(player, `§b${s.name}§r hands you a §l${m.name}§r: "On the house!"`);
  return m.key;
}
world.beforeEvents.playerInteractWithBlock.subscribe(onTap(IDS.counter, (player) => tapCounter(player)));
world.beforeEvents.playerInteractWithBlock.subscribe(onTap(IDS.board, (player) => openCafe(player)));

// ------------------------------------------------------------------------------- the café's page (Aquarium Desk)
function findRec(who) {
  const list = crew();
  if (who === undefined) return list[0];
  if (/^\d+$/.test(who)) return list[Number(who)];
  const plain = (s) => s.toLowerCase().replace(/[^a-z]/g, "");
  return list.find((r) => r.wid === who) ?? list.find((r) => plain(r.name).startsWith(plain(who)));
}
function send(rec, player) {
  const r = setPlace(rec, IDS.place, player);
  if (!r.ok && player) tell(player, r.why);
  return r;
}
/** The page: {body, buttons: [{label, icon, run}]} (the form shows it; tests read and press it). */
function pageOf(player) {
  const s = server();
  const st = staff();
  const d = D();
  const list = crew();
  const lines = [
    s ? `§2§lOPEN§r - §b${s.name}§r is serving treats.` : st.length ? `§6§lOpening soon§r - §b${st[0].name}§r is on the way.` : "§c§lCLOSED§r - nobody works here yet.",
    "",
    "§lMenu§r",
    ...menu().map((m) => `  ${m.name}: ${$(m.price)}`),
    "",
    `Sold so far: §l${d.sold}§r treats, for ${$(d.earned)}.`,
  ];
  if (!s && !st.length) lines.push("", `§e${list.length ? HINTS.closed : HINTS.no_crew}§r`);
  if (!aqLevel("cafe_menu")) lines.push("", `§7${HINTS.menu}§r`);
  const buttons = [];
  for (const rec of st) buttons.push({ label: `Send ${rec.name} back to the dock\n§8the café closes`, icon: "textures/blocks/planks_spruce", run: () => setPlace(rec, "dock", player) });
  for (const rec of list.filter((r) => !st.includes(r))) {
    buttons.push({ label: `${st.length ? "Swap in" : "Send"} ${rec.name}\n§8now: ${workerStatus(rec, player)}`, icon: JOB.icon, run: () => send(rec, player) });
  }
  if (list.length < most()) {
    buttons.push({
      label: `Hire a worker for the café\n§8${hirePrice()} Sand Dollars + a Fishing Kit`,
      icon: "textures/items/fishing_rod_uncast",
      run: async () => {
        const r = await hireAsk(player);
        const rec = r?.ok ? crew().find((q) => q.wid === r.wid) : undefined;
        if (rec) send(rec, player);
      },
    });
  }
  buttons.push({ label: "Back", icon: undefined, run: () => openAqDesk(player) });
  return { body: lines.join("\n"), buttons };
}
export async function openCafe(player) {
  if (!cafeBought()) return tell(player, "§bAquarium Café§r: buy it at the Aquarium Desk (Aquarium Upgrades) first.");
  const page = pageOf(player);
  const form = new ActionFormData().title(JOB.name).body(page.body);
  for (const b of page.buttons) form.button(b.label, b.icon);
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  await page.buttons[r.selection]?.run();
}

addAquariumButton({
  label: () => {
    if (!cafeBought()) return null;
    const s = server();
    if (s) return `Aquarium Café §2(open)§r\n§8${s.name} is serving treats`;
    const c = staff()[0];
    return c ? `Aquarium Café §6(opening)§r\n§8${c.name} is on the way` : "Aquarium Café §c(closed)§r\n§8send a worker there";
  },
  icon: JOB.icon,
  open: (player) => openCafe(player),
});
// the Aquarium Desk's lines and hints (no points: the café makes money, not stars)
addLike(() => {
  if (!cafeBought()) return { points: 0 };
  const s = server();
  const c = staff()[0];
  const d = D();
  const line = s
    ? `Aquarium Café: §2open§r, ${s.name} is serving (${d.sold} treats sold, ${d.earned} Sand Dollars).`
    : c
      ? `Aquarium Café: §6opening soon§r (${c.name} is on the way).`
      : "Aquarium Café: §cclosed§r - nobody works there.";
  const hints = s || c ? (aqLevel("cafe_menu") ? [] : [HINTS.menu]) : [crew().length ? HINTS.closed : HINTS.no_crew];
  return { points: 0, lines: [line], hints };
});

// ------------------------------------------------------------------------------- every second
system.runInterval(() => {
  try {
    for (const [no, a] of active) if (a.v.steps?.[a.v.i] !== a.step || !visitorMob(a.v)) free(no); // (sent on, or gone)
    look(false);
  } catch (e) {
    warnOnce(`${e}`);
  }
}, Math.max(1, Math.round(CAFE.LOOK_EVERY * 20)));

// ------------------------------------------------------------------------------- tests and cheats
// /scriptevent ocean:debug cafe <what> ...
function where() {
  const w = ([x, y, z]) => planCell(x, z, y);
  const sq = ([x, z]) => planCell(x, z, 1);
  return {
    counters: SPOT.counters.map(sq),
    stand: { ...standPoint() },
    customers: SPOT.customers.map(sq),
    snacks: SPOT.snacks.map(sq),
    inside: sq(SPOT.inside),
    door: sq(SPOT.door),
    queue: sq(SPOT.queue),
    gap: w(SPOT.gap),
    board: w(SPOT.board),
    outside: w(SPOT.outside),
    menu: SPOT.menu.map(w),
    shutter: SPOT.shutter.map(w),
    walkway: [SPOT.walkway[0], SPOT.walkway[1]].map((x) => planCell(x, SPOT.walkway[2], 0)),
  };
}
addDebugCommand("cafe", (player, words) => {
  const [what, a, b] = words;
  if (what === "set") {
    if (a in CAFE) CAFE[a] = Number(b);
    return reply(CAFE);
  }
  if (what === "plan") {
    // plan on | <treat key> | off: every new visitor goes to the café (for that treat), or back to chance
    force = !a || a === "off" ? null : a;
    return reply(force);
  }
  if (!shackSite()) return reply(null);
  if (what === "where") return reply(where());
  if (what === "look") return reply(look(true));
  if (what === "send") {
    const rec = findRec(a);
    return reply(rec ? setPlace(rec, IDS.place, player) : null);
  }
  if (what === "back") {
    const rec = a === undefined ? staff()[0] : findRec(a);
    return reply(rec ? setPlace(rec, "dock", player) : null);
  }
  if (what === "scan") {
    // scan x0 y0 z0 x1 y1 z1 (plan squares): every block in that box, x then y then z, run-length coded
    // -> {ids: [block ids], runs: [[index, count], ...]}   (a block not loaded is "?")
    const [x0, y0, z0, x1, y1, z1] = words.slice(1, 7).map(Number);
    const ids = [], runs = [];
    for (let x = x0; x <= x1; x++)
      for (let y = y0; y <= y1; y++)
        for (let z = z0; z <= z1; z++) {
          let id = "?";
          try {
            id = blockAt(OW(), planCell(x, z, y))?.typeId ?? "?";
          } catch {}
          let i = ids.indexOf(id);
          if (i < 0) i = ids.push(id) - 1;
          const last = runs[runs.length - 1];
          if (last && last[0] === i) last[1]++;
          else runs.push([i, 1]);
        }
    return reply({ ids, runs });
  }
  if (what === "visits") return reply(visits);
  if (what === "page") {
    const p = pageOf(player);
    return reply({ body: p.body, buttons: p.buttons.map((q) => q.label) });
  }
  if (what === "press") {
    // press <label start>: run that button of the café's page (not the forms behind it)
    const q = pageOf(player).buttons.find((x) => x.label.startsWith(words.slice(1).join(" ")));
    if (q) q.run();
    return reply(q ? q.label : null);
  }
  if (what === "tap") return reply(player ? tapCounter(player) : null);
  if (what === "cool") {
    lastTreat.clear();
    return reply(true);
  }
  if (what === "forget") {
    // forget: as if nothing had been sold yet
    saved = { sold: 0, earned: 0, items: {}, by: {} };
    store();
    return reply(true);
  }
  reply(`no such cafe command: ${what}`);
});

addDebug("cafe", () => {
  if (!shackSite()) return { bought: false };
  const s = server();
  return {
    bought: cafeBought(),
    menuLevel: aqLevel("cafe_menu"),
    menu: menu().map((m) => m.key),
    open: !!s,
    coming: coming(),
    server: s?.name ?? null,
    staff: staff().map((rec) => {
      const e = workerMob(rec);
      return { wid: rec.wid, name: rec.name, place: rec.place, walking: workerWalking(rec), at: e ? [e.location.x, e.location.y, e.location.z].map(r2) : null, behind: behindCounter(rec) };
    }),
    saved: D(),
    key: lastKey,
    sign: (() => {
      try {
        return blockOf(SPOT.outside)?.getComponent("minecraft:sign")?.getText() ?? null;
      } catch {
        return null;
      }
    })(),
    taken: [...taken],
    eating: [...eating],
    active: [...active.keys()],
    force,
    visits: visits.slice(-12),
  };
});
