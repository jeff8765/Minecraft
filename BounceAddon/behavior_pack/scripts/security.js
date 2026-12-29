// Robbers, sneaks and the park's defenses.
//
// ROBBERS (bounce:robber, moved by this script like the guests) turn up some way off and sneak toward the Check-In
// Desk. One who gets there takes half the park's dollars and runs back the way he came. He can be caught at any
// time: by a player (tap or hit him), or by a defense - a built thing whose table entry has
//     GUARD: { radius, rest, mob }    it catches a robber who comes within `radius` blocks of its guard, then
//                                     rests `rest` seconds; mob = which of the thing's `mobs` does the catching
// (the Guard Dog, the Security Guard, the Watch Tower, the top Main Gate: tools/park/things/security.py).
// A caught robber gives back what he took.
// KINDS (SAFE.ROB_KINDS): plain robbers; Fast Legs (quicker); the Stealer (takes three quarters); the Sneaky Robber
// (invisible five seconds out of every seven; guards don't spot him then either). Now and then the Robber Gang comes:
// two of each kind. Thunder Legs goes twice as fast as Fast Legs; he only comes to a park that has bought the Taser (the
// first one a few seconds after it is bought). The Muscle Robber (slow) and the Robber King (as fast as Thunder Legs, also only where there
// is a Taser) take ALL the dollars.
// THE TASER (SAFE.TASER): an item bought once for the whole park at the Check-In Desk; using it catches the robber you
// are looking at from some way off.
//
// SNEAKS (from SAFE.SNEAK_STARS stars) are crooks who walk in with the guests in a long coat, hiding a sword, an
// axe or a stink bomb. A park with an X-ray Machine (a thing with XRAY) catches every one at the Check-In Station.
// Without it the sneak hangs about for a while (tap him to catch him), then:
//     sword   robs the Check-In Desk like a robber      axe   breaks a ride (closed until it is mended)
//     stink   a stink bomb: guests near it run home, and no new guest comes for a while
//
// A robber: { e, pos, yaw, pose, cell, next, wob  (as people.js and guests.js walk() want them),
//             state: "in" | "grab" | "run" | "caught",  home: the square he came from,  loot: dollars he carries,
//             hunter: id of the thing whose guard is after him,  kind: of SAFE.ROB_KINDS,  part: the share of the
//             desk he carries,  look: how he is dressed,  unseen: nobody can see him just now,  born: the tick he came }
import { system, world, ItemStack } from "@minecraft/server";
import { OW, pick, rand, tell, tellAll, title, sound, ding, particle, flat2, giveItem, countItem } from "./util.js";
import { SAFE, IDS, POSES, SAYS, ROBBER_LOOKS, KIND_LOOK, UNSEEN_LOOK, SNEAK_LOOKS } from "./park_table.js";
import { HATS } from "./party_table.js";
import { upAmount } from "./upgrades.js";
import { state, saveState, things, thingById, defOf, siteThing, addMoney, spend, money, $ } from "./state.js";
import { enterOf, isBusy, pt, yawOf } from "./build.js";
import { fieldTo, cellAtSteps, standAt, onMap, gridReady, FAR } from "./grid.js";
import { setPose, say, hush, glide, flush, face } from "./people.js";
import { mobNamed, rt, brainOf } from "./rides.js";
import { stars } from "./park.js";
import { hooks, walk, allGuests, goHome, drop, parkActive, evictFrom, T } from "./guests.js";
import { addDebug, addDebugCommand, reply } from "./commands.js";

const robbers = new Map(); // mob id -> robber
let nextRaid = 0; // tick of the next raid (0 = not set yet)
// The last robbing: when, how many dollars were in the desk before it, and what share of them is gone. A raid costs
// half in all, however many get through (three quarters with a Stealer among them).
const robbed = { tick: -1e9, before: 0, share: 0 };
let stinkUntil = 0;
let stinkAt; // where the last stink bomb went off
let forced; // tests: the next guest is a sneak with this

const safe = () => (state().safe ??= { raids: 0, caught: 0, chased: 0, robbed: 0, lost: 0, sneaks: 0, snuck: 0 });
const ITEM_NAME = { sword: "a sword", axe: "an axe", stink: "a stink bomb" };
const kindOf = (r) => SAFE.ROB_KINDS[r.kind] ?? SAFE.ROB_KINDS.robber;
const CALLED = { muscle: "a Muscle Robber", king: "the Robber King" };
const called = (kind, n = 1) => CALLED[kind] ? (n > 1 ? `${n} ${SAFE.ROB_KINDS[kind].name}s` : CALLED[kind]) : (n > 1 ? { robber: `${n} robbers`, fast: `${n} Fast Legs`, sneaky: `${n} Sneaky Robbers`, stealer: `${n} Stealers`, thunder: `${n} Thunder Legs` }[kind] : { robber: "a robber", fast: "Fast Legs", sneaky: "a Sneaky Robber", stealer: "a Stealer", thunder: "Thunder Legs" }[kind]);
const cap = (text) => text[0].toUpperCase() + text.slice(1);
const nearPlayers = (pos, r) => world.getAllPlayers().filter((p) => p.dimension.id === "minecraft:overworld" && flat2(p.location, pos) <= r * r);

/** Things that catch robbers: built, with GUARD. */
const guards = () => things().filter((th) => th.built && !isBusy(th) && defOf(th)?.GUARD);
const xrayThing = () => things().find((th) => th.built && !isBusy(th) && defOf(th)?.XRAY);
/** A guard of this kind at o = { x, y, z, f } (a thing, or a place for one): how far is its post from the
 *  Check-In Desk's entrance, and does it reach it?  -> { far, ok } or undefined (no Check-In Station) */
export function guardReach(o, def) {
  const site = siteThing();
  if (!site || !def?.GUARD) return undefined;
  const post = pt(o, ...def.mobs[def.GUARD.mob].at);
  const e = enterOf(site);
  const far = Math.sqrt(flat2(post, { x: e.x + 0.5, z: e.z + 0.5 }));
  return { far: Math.round(far), ok: far <= def.GUARD.radius - 1 };
}
const deskGuarded = () => guards().some((th) => guardReach(th, defOf(th))?.ok);
/** Is a robber about? (for the action bar) */
export const alarm = () => (robbers.size ? "§c§l! Robber !§r " : "");
/** A line for the desk about the park's safety, or "". */
export function safetyTip() {
  const broken = things().find((th) => th.broken && defOf(th));
  if (broken) return `§cThe ${defOf(broken).name} is broken! Tap its sign and choose Mend.`;
  const s = safe();
  if (s.snuck > 0 && !xrayThing() && stars() >= SAFE.SNEAK_STARS) return "§eSneaks get in with hidden things! An X-ray Machine catches them all.";
  if (s.robbed > 0 && !guards().length) return "§eRobbers took your dollars! A Guard Dog or a guard stops them (shop: Gate and safety).";
  if (s.robbed > 0 && !deskGuarded()) return "§eNo guard is close enough to the Check-In Desk. Pack one up and build it right next to the desk.";
  return "";
}

// ------------------------------------------------------------------------------- robbers
function poof(pos) {
  const dim = OW();
  particle(dim, "minecraft:large_explosion", { x: pos.x, y: pos.y + 1, z: pos.z });
  sound(dim, "random.pop", pos, { volume: 0.8, pitch: 0.8 });
}

function spawnRobber(pos, cell, home, look, loot = 0, kind = "robber") {
  let e;
  try {
    e = OW().spawnEntity(IDS.robber, pos);
    e.setProperty("bounce:look", look);
    if (kind === "king") e.setProperty("bounce:hat", HATS.crown);
  } catch {
    return undefined;
  }
  const r = {
    e, id: e.id, pos: { ...pos }, yaw: 0, pose: "", cell, next: -1, home, loot, state: loot ? "run" : "in", stuck: 0, moved: true,
    wob: { x: rand(-0.2, 0.2), z: rand(-0.2, 0.2) }, t: 0, kind, look, part: 0, unseen: false, born: system.currentTick,
  };
  robbers.set(r.id, r);
  setPose(r, "walk");
  return r;
}

/** The kinds of robbers this park gets (some only come once the park has bought something). */
const kindsHere = () => Object.entries(SAFE.ROB_KINDS).filter(([, k]) => !k.needs || safe()[k.needs]);
/** Which robbers come next: plain ones, and the special kinds a park with this many stars gets. */
function pickKinds(n, st) {
  const pool = kindsHere().filter(([, k]) => k.stars <= st);
  const out = [];
  while (out.length < n) {
    const left = pool.filter(([key, k]) => !k.one || !out.includes(key));
    let x = Math.random() * left.reduce((sum, [, k]) => sum + k.w, 0);
    out.push((left.find(([, k]) => (x -= k.w) < 0) ?? left[0])[0]);
  }
  return out;
}
/** The Robber Gang: two of each kind this park knows (but there is only one king). */
const gang = () => kindsHere().filter(([, k]) => k.stars <= Math.max(stars(), SAFE.GANG_STARS)).flatMap(([key, k]) => Array(k.one ? 1 : SAFE.GANG_EACH).fill(key));

/** Robbers of these kinds set off for the desk. -> how many */
function raid(kinds, isGang = false) {
  const site = siteThing();
  if (!site?.built || !gridReady()) return 0;
  const e = enterOf(site);
  const F = fieldTo(e.x, e.z);
  if (!F) return 0;
  const come = {};
  let made = 0;
  for (const kind of kinds) {
    const c = cellAtSteps(F, SAFE.ROB_FROM[0], SAFE.ROB_FROM[1]);
    if (c < 0 || F[c] < 6) continue;
    if (!spawnRobber(standAt(c), c, c, KIND_LOOK[kind] ?? pick(ROBBER_LOOKS), 0, kind)) continue;
    come[kind] = (come[kind] ?? 0) + 1;
    made++;
  }
  if (!made) return 0;
  const s = safe();
  const first = s.raids === 0;
  s.raids++;
  const names = Object.entries(come).map(([kind, n]) => called(kind, n));
  const who = names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0];
  const many = made > 1;
  if (isGang) tellAll(`§4§lTHE ROBBER GANG!§r§c ${cap(who)} are coming for the Check-In Desk! §fTap them all!`);
  else if (come.king) tellAll(`§6§lTHE ROBBER KING!§r§6 ${many ? `${cap(who)} are` : "He is"} racing to the Check-In Desk, and he wants ALL your dollars! §fZap him with your Taser!`);
  else if (!many && come.muscle) tellAll("§c§lSTOMP! STOMP! STOMP!§r§c A Muscle Robber is coming for ALL your dollars! §fHe is slow: tap him to catch him!");
  else if (!many && come.thunder) tellAll("§e§lCRACK! BOOM!§r§e Thunder Legs is racing to the Check-In Desk! §fZap him with your Taser!");
  else tellAll(`§c§lRobbers!§r§c ${cap(who)} ${many ? "are" : "is"} sneaking up on the Check-In Desk. §fTap ${many ? "them to catch them" : "him to catch him"}!`);
  if (first) tellAll("§7A robber who gets to the desk takes half your dollars. Guard Dogs and guards catch robbers too: look in the shop under Gate and safety.");
  // (the first time a kind turns up: what is special about him)
  s.met ??= [];
  for (const kind of Object.keys(come)) {
    const tip = SAFE.ROB_KINDS[kind].tip;
    if (!tip || s.met.includes(kind)) continue;
    s.met = [...s.met, kind];
    tellAll(`§7${tip}`);
  }
  saveState();
  for (const p of nearPlayers(e, 80)) {
    if (come.king && !isGang) title(p, "§6The Robber King!", "§fZap him or lose everything", 60);
    else if (!many && come.muscle) title(p, "§cMuscle Robber!", "§fHe wants ALL your dollars", 50);
    else if (!many && come.thunder) title(p, "§eThunder Legs!", "§fZap him with your Taser", 50);
    else title(p, isGang ? "§4Robber Gang!" : "§cRobbers!", many ? "§fTap them to catch them" : "§fTap him to catch him", 50);
    ding(p, "block.bell.hit", isGang ? 0.8 : 1.2);
    if (come.king) sound(p, "raid.horn", undefined, { volume: 6, pitch: 1.2 });
    if (come.thunder || come.king) sound(p, "ambient.weather.thunder", undefined, { volume: 0.5, pitch: 1.3 });
  }
  return made;
}

/** Can anybody see him? (a Sneaky Robber comes and goes; a guard who has spotted him scares him into sight) */
function showOrHide(r) {
  const [gone, every] = kindOf(r).unseen ?? [0, 1];
  const t = ((system.currentTick - r.born) / 20) % every;
  // (in sight first, so that everybody sees somebody is there)
  const unseen = gone > 0 && r.state !== "caught" && r.hunter === undefined && t >= every - gone;
  if (unseen !== r.unseen) {
    r.unseen = unseen;
    try {
      r.e.setProperty("bounce:look", unseen ? UNSEEN_LOOK : r.look);
      if (unseen) r.e.nameTag = "";
    } catch {}
    particle(OW(), "minecraft:large_explosion", { x: r.pos.x, y: r.pos.y + 1, z: r.pos.z });
    sound(OW(), "random.fizz", r.pos, { volume: 0.4, pitch: unseen ? 1.8 : 1.2 });
  }
  // his feet still kick up dust
  if (unseen && system.currentTick % 16 === 0) particle(OW(), "minecraft:basic_smoke_particle", { x: r.pos.x, y: r.pos.y + 0.15, z: r.pos.z });
}

/** A robber is caught. by: a player, a guarding thing, or nothing (words only). */
function caught(r, by) {
  if (r.state === "caught") return;
  const s = safe();
  s.caught++;
  let back = "";
  if (r.loot) {
    state().money += r.loot;
    back = ` You have your ${$(r.loot)} back!`;
    r.loot = 0;
    robbed.share -= r.part;
    r.part = 0;
    if (robbed.share < 0.01) robbed.tick = -1e9;
  }
  r.state = "caught";
  showOrHide(r);
  r.t = system.currentTick + 36;
  r.next = -1;
  setPose(r, "sad");
  say(r, `§7${pick(SAYS.robber_caught)}`, 2);
  sound(OW(), "random.levelup", r.pos, { volume: 0.7, pitch: 1.4 });
  if (by?.typeId === "minecraft:player") {
    const reward = kindOf(r).reward ?? SAFE.REWARD;
    addMoney(reward);
    tellAll(`§a§lCaught!§r§a ${by.name} caught ${called(r.kind)}.${back} §2+$${reward}`);
  } else if (by) tellAll(`§aThe ${defOf(by)?.name ?? "guard"} caught ${called(r.kind)}!${back}`);
  saveState();
}

function gotAway(r) {
  const hunter = r.hunter === undefined ? undefined : thingById(r.hunter);
  if (!r.loot && hunter && defOf(hunter)) {
    // he ran from a guard with empty hands: as good as caught
    const s = safe();
    s.chased = (s.chased ?? 0) + 1;
    saveState();
    tellAll(`§aThe ${defOf(hunter).name} chased ${called(r.kind)} away!`);
  }
  if (r.loot) {
    const s = safe();
    s.robbed++;
    s.lost += r.loot;
    saveState();
    const tip = !guards().length
      ? " §7A Guard Dog or a guard would have stopped him (shop: Gate and safety)."
      : !deskGuarded()
        ? " §7Your guards are too far from the Check-In Desk: build one right next to it."
        : "";
    tellAll(`§c${r.kind === "robber" ? "The robber" : cap(called(r.kind)).replace("A ", "The ")} got away with ${$(r.loot)}§c.${tip}`);
  }
  remove(r);
}

function remove(r) {
  robbers.delete(r.id);
  try {
    r.e.remove();
  } catch {}
}

/** The dollars are gone from the desk: the robber (or a sneak with a sword) has them now.
 *  share: how much of what was there he takes. -> { loot, part: the share he really got } */
function takeLoot(share = SAFE.ROB_SHARE) {
  share *= 1 - upAmount("safe"); // (the Steel Safe)
  const s = state();
  // (a desk that was robbed a moment ago: he gets only what his share is bigger than the share that is gone already)
  if (system.currentTick - robbed.tick >= SAFE.ROB_ONCE * 20) Object.assign(robbed, { before: s.money, share: 0 });
  const part = share - robbed.share;
  if (part < 0.01) return { loot: 0, part: 0 };
  const loot = Math.max(0, Math.min(s.money, Math.floor(robbed.before * part)));
  if (!loot) return { loot: 0, part: 0 };
  s.money -= loot;
  robbed.share = share;
  robbed.tick = system.currentTick;
  saveState();
  return { loot, part };
}
const shareWords = (part) => (upAmount("safe") ? `${Math.round(part * 100)}% of your dollars (the rest was in the Steel Safe)` : robbed.share >= 0.99 ? (part >= 0.99 ? "§lALL your dollars§r§c" : "everything that was left") : part >= 0.74 ? "three quarters of your dollars" : part >= 0.49 ? "half your dollars" : "even more of your dollars");

/** One tick of walking. (Thunder Legs takes several steps a tick, each as big as Fast Legs' one: exactly so many times as fast) */
function stride(r, F, speed) {
  let res = "going";
  for (let i = kindOf(r).steps ?? 1; i > 0 && res === "going"; i--) res = walk(r, F, speed);
  if ((kindOf(r).steps ?? 1) > 1 && system.currentTick % 3 === 0) particle(OW(), "minecraft:endrod", { x: r.pos.x, y: r.pos.y + 0.2, z: r.pos.z });
  return res;
}

function stepRobber(r) {
  const now = system.currentTick;
  const site = siteThing();
  const kind = kindOf(r);
  if (kind.unseen) showOrHide(r);
  switch (r.state) {
    case "in": {
      if (!site?.built) return gotAway(r);
      const e = enterOf(site);
      const F = fieldTo(e.x, e.z);
      const res = F ? stride(r, F, kind.walk ?? SAFE.ROB_WALK) : "stuck";
      if (res === "there") {
        r.state = "grab";
        r.t = now + Math.round(SAFE.ROB_GRAB * 20);
        setPose(r, "point");
        face(r, yawOf(site, 0));
        say(r, `§c${pick(SAYS.robber)}`, SAFE.ROB_GRAB);
      } else if (res === "stuck" && ++r.stuck > 60) remove(r);
      if (now % 30 === 0 && !r.unseen) {
        particle(OW(), "minecraft:villager_angry", { x: r.pos.x, y: r.pos.y + 2.2, z: r.pos.z });
        for (const g of allGuests()) {
          if (!g.eeked && flat2(g.pos, r.pos) < 25 && Math.random() < 0.5) {
            g.eeked = true;
            say(g, pick(SAYS.eek));
          }
        }
      }
      return;
    }
    case "grab": {
      if (now < r.t) return;
      Object.assign(r, takeLoot(kind.share));
      r.state = "run";
      r.next = -1;
      if (r.loot > 0) {
        tellAll(`§c§lOh no!§r§c ${cap(called(r.kind))} took ${$(r.loot)}§c from the Check-In Desk: ${shareWords(r.part)}! §fCatch him before he gets away!`);
        for (const p of nearPlayers(r.pos, 80)) {
          title(p, `§c-$${r.loot}`, "§fCatch the robber!", 50);
          ding(p, "mob.villager.no", 0.8);
        }
      } else say(r, "§7Nothing left?!", 2);
      return;
    }
    case "run": {
      if (now < (r.freeze ?? 0)) {
        // spotted by a guard: a moment of fright
        setPose(r, "sad");
        return;
      }
      const p = standAt(r.home);
      const F = onMap(r.home) ? fieldTo(Math.floor(p.x), Math.floor(p.z)) : undefined;
      const res = F ? stride(r, F, r.hunter === undefined ? (kind.run ?? SAFE.ROB_RUN) : (kind.scared ?? SAFE.ROB_SCARED)) : "stuck";
      if (res === "there" || (res === "stuck" && ++r.stuck > 30)) gotAway(r);
      else if (r.loot && now % 12 === 0 && !r.unseen) particle(OW(), "minecraft:villager_angry", { x: r.pos.x, y: r.pos.y + 2.2, z: r.pos.z });
      return;
    }
    case "caught":
      if (now >= r.t) {
        poof(r.pos);
        remove(r);
      }
      return;
  }
}

// ------------------------------------------------------------------------------- guards and dogs
const isDog = (e) => e.typeId !== IDS.staff;
function mobPose(e, what) {
  try {
    if (isDog(e)) e.setProperty("bounce:pose", what === "run" ? 1 : what === "bark" ? 2 : 0);
    else e.setProperty("bounce:pose", what === "run" ? POSES.walk : what === "bark" ? POSES.point : POSES.stand);
  } catch {}
}
const homeOf = (th, def) => pt(th, ...def.mobs[def.GUARD.mob].at);

/** Look for robbers near the guards; a guard with nothing to do goes after one. */
function watch() {
  const now = system.currentTick;
  for (const th of guards()) {
    const def = defOf(th);
    const run = rt(th);
    if (run.chase || (run.restUntil ?? 0) > now) continue;
    const home = homeOf(th, def);
    const r2 = def.GUARD.radius ** 2;
    const r = [...robbers.values()].find((x) => x.state !== "caught" && x.hunter === undefined && !x.unseen && flat2(x.pos, home) <= r2);
    if (!r) continue;
    const e = mobNamed(th, def.GUARD.mob);
    if (!e) continue;
    r.hunter = th.id;
    r.freeze = kindOf(r).bold ? 0 : now + 20;
    // a guard up on a tower does not run: he spots the robber and that is that
    const high = home.y - th.y >= 3;
    run.chase = { r, e, pos: { ...home }, yaw: 0, moved: true, high, t: now + 24, back: false };
    mobPose(e, high ? "bark" : "run");
    sound(OW(), isDog(e) ? "mob.wolf.bark" : "note.flute", home, { volume: 1, pitch: isDog(e) ? 1 : 2 });
    if (r.state === "in" || r.state === "grab") {
      r.state = "run";
      r.next = -1;
      say(r, `§7${pick(SAYS.robber_runs)}`, 1.5);
    }
  }
}

/** Move the guards that are after somebody (every tick). */
function chase() {
  const now = system.currentTick;
  for (const th of things()) {
    const run = rt(th);
    const c = run.chase;
    if (!c) continue;
    const def = defOf(th);
    if (!def?.GUARD || !th.built || !c.e.isValid) {
      run.chase = undefined;
      if (c.r) c.r.hunter = undefined;
      continue;
    }
    const home = homeOf(th, def);
    const live = robbers.has(c.r.id) && c.r.state !== "caught";
    if (c.high) {
      if (live && now % 4 === 0) {
        // the searchlight: a line of sparks from the tower to the robber
        const k = ((now / 4) % 6) / 6;
        particle(OW(), "minecraft:endrod", { x: home.x + (c.r.pos.x - home.x) * k, y: home.y + 1 + (c.r.pos.y - home.y) * k, z: home.z + (c.r.pos.z - home.z) * k });
      }
      if (now >= c.t) {
        if (live) caught(c.r, th);
        mobPose(c.e, "sit");
        run.chase = undefined;
        run.restUntil = now + def.GUARD.rest * 20;
      }
      continue;
    }
    if (!c.back) {
      if (!live) c.back = true;
      else if (glide(c, c.r.pos, SAFE.CHASE) || flat2(c.pos, c.r.pos) < 1.4) {
        caught(c.r, th);
        c.back = true;
        c.t = now + 30;
        mobPose(c.e, "bark");
        if (isDog(c.e)) sound(OW(), "mob.wolf.bark", c.pos, { volume: 1, pitch: 1.1 });
      } else if (isDog(c.e) && now % 14 === 0) sound(OW(), "mob.wolf.bark", c.pos, { volume: 0.8, pitch: 1.2 });
    } else if (now >= (c.t ?? 0)) {
      mobPose(c.e, "run");
      if (glide(c, home, SAFE.CHASE * 0.7)) {
        c.yaw = yawOf(th, def.mobs[def.GUARD.mob].yaw ?? 0);
        c.moved = true;
        mobPose(c.e, "sit");
        run.chase = undefined;
        run.restUntil = now + def.GUARD.rest * 20;
      }
    }
    flush(c);
  }
}

/** A guard that is not after anybody belongs at its post (after the game was closed in the middle of a chase). */
function sendHome() {
  for (const th of guards()) {
    if (rt(th).chase) continue;
    const def = defOf(th);
    const e = mobNamed(th, def.GUARD.mob);
    if (!e) continue;
    const home = homeOf(th, def);
    if (flat2(e.location, home) > 0.3) {
      try {
        e.teleport(home, { rotation: { x: 0, y: yawOf(th, def.mobs[def.GUARD.mob].yaw ?? 0) } });
        mobPose(e, "sit");
      } catch {}
    }
  }
}

// ------------------------------------------------------------------------------- sneaks
hooks.plan = () => {
  if (forced) {
    const item = forced;
    forced = undefined;
    return { look: pick(SNEAK_LOOKS), sneak: { item } };
  }
  if (safe().off || stars() < SAFE.SNEAK_STARS || state().money < SAFE.ROB_MONEY || Math.random() >= SAFE.SNEAK_CHANCE) return undefined;
  for (const g of allGuests()) if (g.sneak) return undefined;
  return { look: pick(SNEAK_LOOKS), sneak: { item: pick(SAFE.SNEAK_ITEMS) } };
};

hooks.checkedIn = (g) => {
  if (!g.sneak) return false;
  const s = safe();
  s.sneaks++;
  const x = xrayThing();
  if (x) {
    // BEEP BEEP: the machine sees what is in the coat
    const def = defOf(x);
    const lamp = pt(x, ...def.XRAY.light);
    const dim = OW();
    for (let i = 0; i < 6; i++) {
      system.runTimeout(() => {
        particle(dim, "minecraft:villager_angry", lamp);
        particle(dim, "minecraft:basic_flame_particle", lamp);
        sound(dim, "note.pling", lamp, { volume: 1, pitch: i % 2 ? 1.6 : 2 });
      }, i * 5);
    }
    addMoney(SAFE.XRAY_REWARD);
    tellAll(`§a§lBEEP BEEP!§r§a The X-ray Machine found §l${ITEM_NAME[g.sneak.item]}§r§a in a guest's coat. The guard sent him away. §2+$${SAFE.XRAY_REWARD}`);
    say(g, "§7Rats!", 2);
    g.sneak = undefined;
    g.mood = 50;
    g.want = "";
    g.state = "leave";
    g.next = -1;
    g.hurry = SAFE.ROB_RUN;
    saveState();
    return true;
  }
  saveState();
  g.state = "act";
  g.act = sneakAct;
  g.sneak.phase = "pick";
  return true;
};

/** A place for a sneak to hang about (and for the axe: something to break): a ride or food stand guests use. */
function sneakTarget(g) {
  const list = things().filter((th) => {
    const def = defOf(th);
    if (!def || !th.built || th.broken || isBusy(th) || !brainOf(def) || def.brain === "checkin" || def.brain === "rest" || def.PARKING || def.zone === "winter") return false;
    const e = enterOf(th, def);
    const F = fieldTo(e.x, e.z);
    return !!F && onMap(g.cell) && F[g.cell] !== FAR;
  });
  return list.length ? pick(list) : undefined;
}

function sneakAct(g) {
  const now = system.currentTick;
  const sn = g.sneak;
  const site = siteThing();
  switch (sn.phase) {
    case "pick": {
      const th = sneakTarget(g);
      sn.target = th?.id;
      sn.phase = th ? "go" : "look";
      sn.t = now + Math.round(rand(...SAFE.SNEAK_LOOK) * 20);
      g.next = -1;
      g.stuck = 0;
      return;
    }
    case "go": {
      const th = thingById(sn.target);
      const e = th && enterOf(th);
      const F = e && fieldTo(e.x, e.z);
      const res = F ? walk(g, F) : "stuck";
      if (res === "there" || (res === "stuck" && ++g.stuck > 40) || now >= sn.t + 200) {
        sn.phase = "look";
        setPose(g, "look");
        if (th) face(g, yawOf(th, 0));
      }
      return;
    }
    case "look":
      if (now % 70 === 0 && Math.random() < 0.5) say(g, `§7${pick(SAYS.sneak)}`, 2);
      if (now >= sn.t) sn.phase = sn.item === "sword" ? "desk" : "do";
      return;
    case "desk": {
      // the sword: back to the Check-In Desk, and off with the dollars
      const e = site && enterOf(site);
      const F = e && fieldTo(e.x, e.z);
      const res = F ? walk(g, F) : "stuck";
      if (res !== "there" && !(res === "stuck" && ++g.stuck > 60)) return;
      const { loot, part } = res === "there" ? takeLoot() : { loot: 0, part: 0 };
      safe().snuck++;
      const r = loot > 0 && spawnRobber(g.pos, g.cell, g.home, g.look, loot);
      if (r) {
        r.part = part;
        say(r, "§cHa! A sword!", 2);
        tellAll(`§c§lOh no!§r§c A sneak pulled out a sword and took ${$(loot)}§c: ${shareWords(part)}! §fCatch him before he gets away!` + (xrayThing() ? "" : " §7(An X-ray Machine would have caught him at the Check-In Station.)"));
        for (const p of nearPlayers(g.pos, 80)) {
          title(p, `§c-$${loot}`, "§fCatch the sneak!", 50);
          ding(p, "mob.villager.no", 0.8);
        }
      }
      drop(g);
      return;
    }
    case "do": {
      const dim = OW();
      safe().snuck++;
      if (sn.item === "axe") {
        const th = thingById(sn.target);
        const def = th && defOf(th);
        if (th && def && th.built) {
          th.broken = true;
          evictFrom(th);
          for (let i = 0; i < 3; i++) system.runTimeout(() => sound(dim, "dig.wood", g.pos, { volume: 1, pitch: 0.7 }), i * 6);
          particle(dim, "minecraft:large_explosion", { x: g.pos.x, y: g.pos.y + 1, z: g.pos.z });
          say(g, "§cCHOP! CHOP!", 2);
          tellAll(`§c§lCRACK!§r§c A sneak broke the ${def.name} with an axe! §fTap its sign and choose Mend to open it again.` + (xrayThing() ? "" : " §7(An X-ray Machine would have caught him.)"));
        }
      } else {
        stinkUntil = now + SAFE.STINK * 20;
        stinkAt = { ...g.pos };
        sound(dim, "random.fizz", g.pos, { volume: 1, pitch: 0.6 });
        say(g, "§2Hee hee! STINK BOMB!", 2);
        tellAll("§2§lPHEW! A stink bomb!§r§2 Guests near it are running home holding their noses." + (xrayThing() ? "" : " §7(An X-ray Machine would have caught the sneak.)"));
        for (const o of [...allGuests()]) {
          if (o === g || flat2(o.pos, g.pos) > SAFE.STINK_NEAR ** 2) continue;
          o.mood += SAFE.STINK_MOOD;
          say(o, `§2${pick(SAYS.stink)}`, 2.5);
          if (o.state === "pick" || o.state === "go" || o.state === "wait") {
            goHome(o);
            o.hurry = SAFE.ROB_RUN;
          } else o.goes = 0;
        }
      }
      saveState();
      sn.done = true;
      g.mood = 50;
      g.want = "";
      g.state = "leave";
      g.next = -1;
      g.hurry = SAFE.ROB_RUN;
      return;
    }
  }
}

// a player taps a sneak: caught!
hooks.tapped = (g, player) => {
  if (!g.sneak) return false;
  const what = ITEM_NAME[g.sneak.item];
  safe().caught++;
  addMoney(SAFE.REWARD);
  tellAll(g.sneak.done ? `§a${player.name} caught the sneak as he ran off. §2+$${SAFE.REWARD}` : `§a§lCaught!§r§a ${player.name} caught a sneak with §l${what}§r§a in his coat. §2+$${SAFE.REWARD}`);
  sound(OW(), "random.levelup", g.pos, { volume: 0.7, pitch: 1.4 });
  poof(g.pos);
  drop(g);
  return true;
};

hooks.mayCome = () => (system.currentTick < stinkUntil ? "The park still stinks! Guests will come back in a minute." : "");

// ------------------------------------------------------------------------------- catching a robber yourself
function playerCatches(entity, player) {
  const r = entity && robbers.get(entity.id);
  if (r && player?.typeId === "minecraft:player") caught(r, player);
}
world.afterEvents.playerInteractWithEntity.subscribe((ev) => playerCatches(ev.target, ev.player));
world.afterEvents.entityHitEntity.subscribe((ev) => playerCatches(ev.hitEntity, ev.damagingEntity));

// ------------------------------------------------------------------------------- the Taser
export const hasTaser = () => !!safe().taser;
let thunderAt = 0; // tick the first Thunder Legs comes (0 = not set)

/** Buy the park's Taser, or get another one for free once the park has it. -> what to say if it can't be done, or null */
export function buyTaser(player) {
  const T1 = SAFE.TASER;
  const s = safe();
  if (s.taser) {
    if (player && countItem(player, IDS.taser)) return "You have a Taser already.";
  } else {
    if (stars() < T1.stars) return `The Taser needs a park with ${T1.stars} stars.`;
    if (!spend(T1.price)) return `Not enough dollars. The Taser costs ${$(T1.price)}§c; the park has ${$(money())}§c.`;
    s.taser = true;
    s.thunder = true; // he is on his way
    thunderAt = 0;
    saveState();
  }
  if (player) {
    giveItem(player, new ItemStack(IDS.taser, 1));
    ding(player, "random.levelup", 1.2);
    tell(player, `§aYou have a Taser!§r Hold it, look at a robber up to ${T1.reach} blocks away and use it. BZZZT!`);
    if (s.thunder) tell(player, "§e...Did you hear thunder?");
  }
  return null;
}

/** How well does the player aim at this place? -> how far away it is along the line they look along, or undefined (not at it) */
function aimedAt(eye, d, pos, [wide, more]) {
  const v = { x: pos.x - eye.x, y: pos.y + 1 - eye.y, z: pos.z - eye.z };
  const along = v.x * d.x + v.y * d.y + v.z * d.z;
  if (along < 0 || along > SAFE.TASER.reach) return undefined;
  const off = Math.sqrt(Math.max(0, v.x * v.x + v.y * v.y + v.z * v.z - along * along));
  return off <= wide + more * along ? along : undefined;
}

const lastZap = new Map(); // player id -> tick
/** Zap: the robber (or the sneak) the player looks at is caught. -> what was hit */
function zap(player) {
  const now = system.currentTick;
  if (player.dimension.id !== "minecraft:overworld" || now - (lastZap.get(player.id) ?? -1e9) < SAFE.TASER.rest * 20 - 1) return "rest";
  lastZap.set(player.id, now);
  try {
    player.startItemCooldown("bounce_taser", Math.round(SAFE.TASER.rest * 20));
  } catch {}
  const eye = player.getHeadLocation();
  const d = player.getViewDirection();
  let best;
  for (const r of robbers.values()) {
    if (r.state === "caught" || r.unseen) continue;
    const far = aimedAt(eye, d, r.pos, SAFE.TASER.wide);
    if (far !== undefined && (!best || far < best.far)) best = { r, far };
  }
  // (a sneak has to be looked at straight: the Taser does not give him away)
  if (!best) for (const g of allGuests()) if (g.sneak && aimedAt(eye, d, g.pos, [0.6, 0.02]) !== undefined) best = { g, far: 0 };
  const at = best ? (best.r ?? best.g).pos : undefined;
  const end = at ? { x: at.x, y: at.y + 1, z: at.z } : { x: eye.x + d.x * 8, y: eye.y + d.y * 8, z: eye.z + d.z * 8 };
  // a crackling line from the Taser to him
  const from = { x: eye.x + d.x * 0.6, y: eye.y + d.y * 0.6 - 0.25, z: eye.z + d.z * 0.6 };
  const n = Math.max(4, Math.round(Math.sqrt(flat2(from, end)) * 2));
  for (let i = 0; i <= n; i++) {
    const k = i / n;
    const j = i && i < n ? 0.16 : 0;
    particle(OW(), "minecraft:endrod", { x: from.x + (end.x - from.x) * k + rand(-j, j), y: from.y + (end.y - from.y) * k + rand(-j, j), z: from.z + (end.z - from.z) * k + rand(-j, j) });
  }
  sound(OW(), "random.fizz", from, { volume: 0.7, pitch: 2 });
  if (!best) return "miss";
  sound(OW(), "firework.twinkle", end, { volume: 1, pitch: 1.6 });
  if (best.g) return hooks.tapped(best.g, player) ? "sneak" : "miss";
  const { r } = best;
  caught(r, player);
  say(r, "§eBZZZT! Hee hee, that tickles!", 2);
  return r.kind;
}
world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId === IDS.taser) zap(ev.source);
});

/** The first Thunder Legs turns up soon after the Taser is bought (every second). */
function firstThunder() {
  const now = system.currentTick;
  if (!safe().thunder || safe().off || !gridReady()) return;
  if (!thunderAt) thunderAt = now + SAFE.TASER.thunder * 20;
  if (now < thunderAt || robbers.size || !raid(["thunder"])) return;
  safe().thunder = false;
  thunderAt = 0;
  // (the next raid leaves him some room)
  if (nextRaid) nextRaid = Math.max(nextRaid, now + 1200);
  saveState();
}

// ------------------------------------------------------------------------------- the clock
system.runInterval(() => {
  if (!parkActive()) return;
  for (const r of [...robbers.values()]) {
    if (!r.e.isValid) {
      robbers.delete(r.id);
      continue;
    }
    try {
      stepRobber(r);
    } catch (e) {
      console.warn(`[bounce] robber: ${e}`);
      remove(r);
      continue;
    }
    hush(r);
    if (robbers.has(r.id) && !flush(r)) robbers.delete(r.id);
  }
  if (robbers.size && system.currentTick % 5 === 0) watch();
  chase();
  if (stinkAt && system.currentTick < stinkUntil && system.currentTick % 6 === 0) {
    const dim = OW();
    const p = { x: stinkAt.x + rand(-2.5, 2.5), y: stinkAt.y + rand(0.2, 2), z: stinkAt.z + rand(-2.5, 2.5) };
    particle(dim, "minecraft:villager_happy", p);
    if (system.currentTick % 18 === 0) particle(dim, "minecraft:campfire_smoke_particle", p);
  }
}, 1);

let second = 0;
let wasActive = false;
system.runInterval(() => {
  const now = system.currentTick;
  if (!parkActive()) {
    if (wasActive) {
      // nobody is near: the robbers slink off (and leave behind what they took)
      for (const r of [...robbers.values()]) {
        if (r.loot) state().money += r.loot;
        remove(r);
      }
      for (const th of things()) rt(th).chase = undefined;
      nextRaid = 0;
      thunderAt = 0;
      stinkUntil = 0;
      saveState();
    }
    wasActive = false;
    return;
  }
  wasActive = true;
  second++;
  if (second % 5 === 0) {
    sendHome();
    try {
      for (const e of OW().getEntities({ type: IDS.robber })) if (!robbers.has(e.id)) e.remove();
    } catch {}
  }
  // a broken ride smokes
  if (second % 2 === 0) {
    for (const th of things()) {
      if (!th.broken || !th.built) continue;
      const e = enterOf(th);
      particle(OW(), "minecraft:campfire_smoke_particle", { x: e.x + 0.5, y: e.y + 1.5, z: e.z + 0.5 });
    }
  }
  firstThunder();
  // the next raid
  const st = stars();
  if (safe().off || st < SAFE.ROB_STARS || state().money < SAFE.ROB_MONEY || !gridReady()) return;
  if (!nextRaid) nextRaid = now + Math.round(((safe().raids ? rand(...SAFE.ROB_EVERY) * 0.6 : SAFE.ROB_FIRST) * 20) / T.rate);
  if (now < nextRaid || robbers.size) return;
  if (st >= SAFE.GANG_STARS && Math.random() < SAFE.GANG_CHANCE) raid(gang(), true);
  else raid(pickKinds(SAFE.ROB_MOST[Math.min(st, SAFE.ROB_MOST.length) - 1], st));
  nextRaid = now + Math.round((rand(...SAFE.ROB_EVERY) * 20) / T.rate);
}, 20);

// ------------------------------------------------------------------------------- tests
addDebug("safe", () => ({
  ...safe(),
  robbers: [...robbers.values()].map((r) => [r.state, Math.round(r.pos.x * 10) / 10, Math.round(r.pos.y * 10) / 10, Math.round(r.pos.z * 10) / 10, r.loot, r.hunter ?? -1, r.kind, r.unseen]),
  guards: guards().map((th) => [th.id, rt(th).chase ? (rt(th).chase.back ? "back" : "chase") : (rt(th).restUntil ?? 0) > system.currentTick ? "rest" : "ready"]),
  nextRaid: nextRaid ? nextRaid - system.currentTick : -1,
  stink: Math.max(0, stinkUntil - system.currentTick),
  xray: xrayThing()?.id ?? -1,
  broken: things().filter((th) => th.broken).map((th) => th.id),
  sneaking: [...allGuests()].filter((g) => g.sneak).map((g) => [g.state, g.sneak.item, g.sneak.phase ?? "", g.sneak.target ?? -1]),
}));
// raid [n]: robbers now;  raid fast stealer thunder ...: one of each of these kinds;  raid gang: the Robber Gang;  raid off: no robbers and no sneaks come by themselves in this world (tests of other
// things; it is saved with the world);  raid on: they come again
addDebugCommand("raid", (player, words) => {
  if (words[0] === "off" || words[0] === "on") {
    safe().off = words[0] === "off";
    nextRaid = 0;
    saveState();
    return reply(words[0]);
  }
  if (words[0] === "gang") return reply(raid(gang(), true));
  const kinds = words.filter((w) => SAFE.ROB_KINDS[w]);
  reply(raid(kinds.length ? kinds : Array(/^\d+$/.test(words[0] ?? "") ? Number(words[0]) : 1).fill("robber")));
});
// reach <id>: does this guard reach the Check-In Desk?
addDebugCommand("reach", (player, words) => {
  const th = thingById(Number(words[0]));
  reply(th ? guardReach(th, defOf(th)) ?? null : null);
});
// sneak <sword|axe|stink>: the next guest is a sneak with that
addDebugCommand("sneak", (player, words) => {
  forced = SAFE.SNEAK_ITEMS.includes(words[0]) ? words[0] : "stink";
  reply(forced);
});
// catch <n>: the tester catches the n-th robber (as a tap would)
addDebugCommand("catch", (player, words) => {
  const r = [...robbers.values()][Number(words[0]) || 0];
  if (r && player) caught(r, player);
  reply(!!r);
});
// taser: buy the Taser (or get a new one);  zap: the tester zaps what they look at
addDebugCommand("taser", (player) => reply(buyTaser(player)));
addDebugCommand("zap", (player) => reply(player ? zap(player) : null));
// catchsneak: the tester taps the sneak
addDebugCommand("catchsneak", (player) => {
  const g = [...allGuests()].find((x) => x.sneak);
  reply(!!(g && player && hooks.tapped(g, player)));
});
// sneakgo: the sneak stops hanging about and does it now
addDebugCommand("sneakgo", () => {
  const g = [...allGuests()].find((x) => x.sneak && x.state === "act");
  if (g) g.sneak.t = 0;
  reply(!!g);
});
