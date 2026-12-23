// The Giant Slide Tower (tools/park/things/tower.py): one tower, four slides.
//
// Each slide is a LANE: a pretend thing of its own (same place and turn as the tower, id "<tower's id>.<lane>") that the
// "slide" brain of brains/slides.js plays like any other slide: guests queue, climb, slide, splash and walk home; a player
// who steps onto a lane's start rides it. This brain only shares the guests out over the lanes.
import { THING } from "../things_table.js";
import { SL, SLIDES } from "../slides_table.js";
import { addBrain, brainOf, rt, forget } from "../rides.js";
import { addDebugCommand, reply } from "../commands.js";
import { thingById } from "../state.js";
import { TOWER, LANES } from "../tower_table.js";

SL.TOWER_CLIMB = TOWER.CLIMB;
const NAMES = Object.keys(LANES);
const keyOf = (def, lane) => `${def.key}_${lane}`;

/** The tower's lanes: { sun: { th, def }, ... } */
function lanesOf(th, def) {
  const r = rt(th);
  if (!r.lanes) {
    r.lanes = {};
    for (const lane of NAMES) {
      const key = keyOf(def, lane);
      THING[key] ??= { ...def, key, brain: "slide", mobs: [], GROUP: "lane" };
      SLIDES[key] ??= LANES[lane];
      r.lanes[lane] = { th: { ...th, id: `${th.id}.${lane}`, key }, def: THING[key] };
    }
  }
  return r.lanes;
}
const slide = () => brainOf({ brain: "slide" });

addBrain("tower", {
  start(th, def, g) {
    const all = lanesOf(th, def);
    // the lane with the fewest guests (any of them if they are equal)
    const load = (n) => rt(all[n].th).riders.size + Math.random() * 0.9;
    const lane = NAMES.map((n) => [load(n), n]).sort((a, b) => a[0] - b[0])[0][1];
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
  },
  setup(th, def) {
    for (const L of Object.values(lanesOf(th, def))) slide().setup(L.th, L.def);
  },
  cleanup(th, def) {
    for (const L of Object.values(lanesOf(th, def))) {
      slide().cleanup(L.th, L.def);
      slide().setup(L.th, L.def); // (seats nobody sits in)
      forget(L.th);
    }
    rt(th).lanes = undefined;
  },
});

// tower <thing id>: how many goes each lane has had, and who is on it now
addDebugCommand("tower", (player, words) => {
  const th = thingById(Number(words[0]));
  const def = th && THING[th.key];
  if (def?.brain !== "tower") return reply(null);
  reply(Object.fromEntries(Object.entries(lanesOf(th, def)).map(([n, L]) => [n, { done: rt(L.th).done ?? 0, now: rt(L.th).riders.size, rides: rt(L.th).slide?.rides.size ?? 0 }])));
});
