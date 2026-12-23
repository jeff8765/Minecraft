// The Deep Sea Coaster (tools/park/things/deepsea.py): a coaster like the others (brains/coasters.js plays it through
// its table) that goes through a glass tank full of water. This file adds what is special down there: riders can
// breathe, the submarines leave bubbles, and a player who got off inside the tank (its walls are too high to climb) is
// brought back to the platform after a few seconds.
import { system, world } from "@minecraft/server";
import { OW, particle, sound, title, tell, pick, turn } from "../util.js";
import { things, defOf } from "../state.js";
import { pt, yawOf } from "../build.js";
import { say } from "../people.js";
import { COASTERS } from "../coasters_table.js";
import { SEA, SEA_SAYS, SEA_SOUNDS, TANK } from "../deepsea_table.js";
import { tripHooks } from "./coasters.js";

COASTERS.deep_sea = SEA;

const OUT_AFTER = 6; // half seconds a player may swim about in the tank
const play = (where, [id, pitch, volume]) => sound(OW(), id, where, { pitch, volume });
function breathe(p) {
  try {
    p.addEffect("water_breathing", 200, { amplifier: 0, showParticles: false });
  } catch {}
}

/** Every tick of a ride: v = the coaster's state (v.k: the tick, v.cars, v.seats), players = the ones sitting in it. */
tripHooks.deep_sea = (v, players) => {
  const [first, last] = [SEA.sea[0][0], SEA.sea[SEA.cars - 1][1]];
  if (v.k < first - 30 || v.k > last) return;
  if (v.k % 40 === 0 || v.k === first - 30) for (const p of players) breathe(p);
  if (v.k === first - 30) for (const p of players) title(p, SEA_SAYS.dive, "", 24);
  if (v.k === first) play(v.cars[0].location, SEA_SOUNDS.dive);
  for (const [i, car] of v.cars.entries()) {
    const [a, b] = SEA.sea[i];
    if (v.k < a || v.k > b) continue;
    const c = car.location;
    if ((v.k + i) % 3 === 0) particle(OW(), "minecraft:basic_bubble_particle", { x: c.x, y: c.y + 0.3, z: c.z });
    if ((v.k + i * 15) % 60 === 0) {
      play(c, SEA_SOUNDS.bubble);
      const g = v.seats[i * SEA.per_car];
      if (g && Math.random() < 0.6) say(g, pick(SEA_SAYS.cheer));
    }
  }
};

// a player swimming in the tank: air to breathe, and after a few seconds back to the platform
const swims = new Map(); // player id -> half seconds in the tank
system.runInterval(() => {
  const tanks = things().filter((th) => th.key === "deep_sea" && th.built);
  if (!tanks.length) return;
  for (const p of world.getAllPlayers()) {
    let inside;
    try {
      if (p.dimension.id === "minecraft:overworld" && !p.getComponent("minecraft:riding")?.entityRidingOn) {
        inside = tanks.find((th) => {
          const [x, z] = turn(p.location.x - th.x - 0.5, p.location.z - th.z - 0.5, (4 - th.f) & 3);
          const y = p.location.y - th.y;
          return x + 0.5 > TANK[0] && x + 0.5 < TANK[1] && z + 0.5 > TANK[2] && z + 0.5 < TANK[3] && y > 0.5 && y < TANK[4];
        });
      }
      if (!inside) {
        swims.delete(p.id);
        continue;
      }
      breathe(p);
      const n = (swims.get(p.id) ?? 0) + 1;
      swims.set(p.id, n);
      // (somebody in creative mode may be building or looking at the fish: they can fly out)
      if (n < OUT_AFTER || p.getGameMode() === "Creative" || p.getGameMode() === "Spectator") continue;
      swims.delete(p.id);
      p.teleport(pt(inside, ...COASTERS[defOf(inside).key].platform), { rotation: { x: 0, y: yawOf(inside, 180) } });
      tell(p, SEA_SAYS.out);
    } catch {}
  }
}, 10);
