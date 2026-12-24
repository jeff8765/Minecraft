// The tube slides (tools/park/things/tubes.py): nine things, thirteen tubes.
//
// Each tube is a LANE: a pretend thing of its own (same place and turn, id "<the thing's id>.<lane>") that the "slide" brain of
// brains/slides.js plays like any other slide (the Giant Slide Tower does the same). This brain shares the guests out over the
// lanes. The Racing Tubes also race: a player who starts gets rivals in the other tubes, guests who are just going down or a
// rubber ring in every empty one.
import { system } from "@minecraft/server";
import { THING } from "../things_table.js";
import { SL, SLIDES, IDS, TUBE_COLOURS } from "../slides_table.js";
import { PARTICLES } from "../park_table.js";
import { OW, actionBar, ding, particle, rand } from "../util.js";
import { addBrain, brainOf, rt, forget, spawnMob, mobsOf } from "../rides.js";
import { addDebugCommand, reply } from "../commands.js";
import { thingById } from "../state.js";
import { pt, yawOf } from "../build.js";
import { TUBE, LANES } from "../tubes_table.js";

SL.TUBE_CLIMB = TUBE.CLIMB;
const RACE = "racing_tubes";
const now = () => system.currentTick;
const slide = () => brainOf({ brain: "slide" });
const kill = (e) => {
  try {
    if (e?.isValid) e.remove();
  } catch {}
};

/** The thing's lanes: { main: { th, def }, ... } */
function lanesOf(th, def) {
  const r = rt(th);
  if (!r.lanes) {
    r.lanes = {};
    for (const lane of Object.keys(LANES[def.key])) {
      const key = `${def.key}_${lane}`;
      THING[key] ??= { ...def, key, brain: "slide", mobs: [], GROUP: "lane" };
      SLIDES[key] ??= LANES[def.key][lane];
      if (def.key === RACE) {
        SLIDES[key].onStart = (lth, ldef, m) => startRace(lth, lane, m);
        SLIDES[key].onLand = (lth, ldef, m) => landed(lth, m);
      }
      r.lanes[lane] = { th: { ...th, id: `${th.id}.${lane}`, key }, def: THING[key] };
    }
  }
  return r.lanes;
}

// ================================================================================== races
// rt(th).races: the races going on now, each { player's id: m, lane, rivals: [{ lane, i, v, e? (a ring), g? (a guest), done }], place }
const mainThing = (lth) => thingById(Number(String(lth.id).split(".")[0]));
function startRace(lth, lane, m) {
  const th = mainThing(lth);
  const def = th && THING[th.key];
  if (!def) return;
  const r = rt(th);
  const all = lanesOf(th, def);
  const race = { m, lane, rivals: [], place: 1 };
  for (const other of Object.keys(all)) {
    if (other === lane) continue;
    const o = rt(all[other].th);
    // somebody is just going down there: that is a rival (guests here, players have their own race)
    const g = [...(o.riders ?? [])].find((q) => q.use?.phase === "slide" && q.use.i < TUBE.RACE);
    if (g || (o.slide?.rides.size ?? 0) > 0 || now() - (o.slide?.last ?? -999) < SL.GAP) {
      if (g) race.rivals.push({ lane: other, g });
      continue;
    }
    const path = SLIDES[`${RACE}_${other}`].track;
    try {
      const e = spawnMob(th, IDS.tube, `race_${other}`, path[0], 180, { "park:colour": Math.floor(Math.random() * TUBE_COLOURS) });
      race.rivals.push({ lane: other, e, i: 0, v: rand(0.98, 1.2) });
      if (o.slide) o.slide.last = now(); // (nobody starts right on top of it)
    } catch {}
  }
  (r.races ??= []).push(race);
}
function stepRaces(th) {
  const r = rt(th);
  if (!r.races?.length) return;
  for (const race of r.races) {
    for (const q of race.rivals) {
      if (q.done) continue;
      const S = SLIDES[`${RACE}_${q.lane}`];
      if (q.g) q.done = q.g.use?.phase !== "slide" || q.g.use.i >= S.hit;
      else {
        q.i += q.v;
        const p = S.track[Math.min(S.track.length - 1, Math.floor(q.i))];
        const at = pt(th, p[0], p[1] + 0.1, p[2]);
        try {
          q.e.teleport(at, { rotation: { x: 0, y: yawOf(th, 180) } });
        } catch {}
        if (q.i >= S.hit) {
          q.done = true;
          particle(OW(), PARTICLES.splash, { x: at.x, y: at.y + 0.4, z: at.z });
          system.runTimeout(() => kill(q.e), 30);
        }
      }
      if (q.done && !race.over) race.place++;
    }
    const S = SLIDES[`${RACE}_${race.lane}`];
    if (!race.over && race.m.i >= S.hit) race.over = true; // (splash: that is the finish)
    if (race.m.log.ok === false) race.over = true; // (got off on the way)
  }
  r.races = r.races.filter((x) => !(x.over && x.rivals.every((q) => q.done) && x.m.log.ok !== null));
}
/** The player is in the pool: how did they do? -> have we told them? */
function landed(lth, m) {
  const race = (rt(mainThing(lth)).races ?? []).find((x) => x.m === m);
  if (!race || !race.rivals.length) return false;
  last = { place: race.place, rivals: race.rivals.map((q) => (q.g ? "guest" : "ring")) };
  actionBar(m.player, race.place === 1 ? "§e§lFIRST! §r§aYou win the race!" : race.place === 2 ? "§bSecond! §fSo close! Look DOWN to go faster." : "§dThird! §fLook DOWN to go faster.");
  if (race.place === 1) {
    ding(m.player, "random.levelup", 1.3, 0.8);
    try {
      particle(OW(), "minecraft:totem_particle", { x: m.player.location.x, y: m.player.location.y + 1.6, z: m.player.location.z });
    } catch {}
  }
  return true;
}
let last = null; // (for tests) how the last race ended

// ================================================================================== the brain
addBrain("tubes", {
  start(th, def, g) {
    const all = lanesOf(th, def);
    const load = (n) => rt(all[n].th).riders.size + Math.random() * 0.9;
    const lane = Object.keys(all).map((n) => [load(n), n]).sort((a, b) => a[0] - b[0])[0][1];
    g.lane = lane;
    const L = all[lane];
    slide().start(L.th, L.def, g);
    rt(L.th).riders.add(g);
  },
  step(th, def, g) {
    const L = lanesOf(th, def)[g.lane];
    return L ? slide().step(L.th, L.def, g) : true;
  },
  stop(th, def, g) {
    const L = lanesOf(th, def)[g.lane];
    if (!L) return;
    slide().stop(L.th, L.def, g);
    rt(L.th).riders.delete(g);
    g.lane = undefined;
  },
  tick(th, def) {
    for (const L of Object.values(lanesOf(th, def))) slide().tick(L.th, L.def);
    if (def.key === RACE) stepRaces(th);
  },
  setup(th, def) {
    for (const L of Object.values(lanesOf(th, def))) slide().setup(L.th, L.def);
    if (def.key === RACE && !rt(th).races?.length) for (const e of mobsOf(th, IDS.tube)) kill(e); // (rings left over from before a restart)
  },
  cleanup(th, def) {
    for (const race of rt(th).races ?? []) for (const q of race.rivals) kill(q.e);
    rt(th).races = undefined;
    for (const L of Object.values(lanesOf(th, def))) {
      slide().cleanup(L.th, L.def);
      slide().setup(L.th, L.def); // (seats nobody sits in)
      forget(L.th);
    }
    rt(th).lanes = undefined;
  },
});

// tubes <thing id>: how many goes each lane has had, who is on it now, the races and how the last one ended
addDebugCommand("tubes", (player, words) => {
  const th = thingById(Number(words[0]));
  const def = th && THING[th.key];
  if (def?.brain !== "tubes") return reply(null);
  reply({ lanes: Object.fromEntries(Object.entries(lanesOf(th, def)).map(([n, L]) => [n, { done: rt(L.th).done ?? 0, now: rt(L.th).riders.size, rides: rt(L.th).slide?.rides.size ?? 0 }])),
          races: rt(th).races?.length ?? 0, last });
});
