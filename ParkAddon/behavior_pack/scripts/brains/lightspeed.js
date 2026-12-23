// The Lightspeed Water Coaster (tools/park/things/lightspeed.py): it is a coaster like the others (brains/coasters.js
// plays it through its table); this file adds what makes it special: the countdown in front of the tunnel of light, the
// launch, and the sparks the train leaves behind while it is at lightspeed.
import { OW, particle, sound, title, actionBar, pick } from "../util.js";
import { say } from "../people.js";
import { COASTERS } from "../coasters_table.js";
import { LIGHT, LIGHT_SAYS, LIGHT_SOUNDS } from "../lightspeed_table.js";
import { tripHooks } from "./coasters.js";

COASTERS.lightspeed = LIGHT;

const STEP = 20; // ticks between 3, 2 and 1
const TRAIL = 34; // ticks of sparks after the launch
const play = (where, [id, pitch, volume]) => sound(OW(), id, where, { pitch, volume });

/** Every tick of a ride: v = the coaster's state (v.k: the tick, v.cars, v.seats), players = the ones sitting in it. */
tripHooks.lightspeed = (v, players) => {
  const t = v.k - LIGHT.drop; // ticks since the launch
  if (t < -3 * STEP - 6 || t > TRAIL) return;
  const lead = v.cars[0].location;
  if (t === -3 * STEP - 6) for (const p of players) actionBar(p, LIGHT_SAYS.ready);
  if (t < 0) {
    const n = 3 + t / STEP; // 0, 1, 2
    if (Number.isInteger(n) && n >= 0) {
      for (const p of players) title(p, LIGHT_SAYS.count[n], "", 12);
      play(lead, [LIGHT_SOUNDS.tick[0], LIGHT_SOUNDS.tick[1] + n * 0.25, LIGHT_SOUNDS.tick[2]]);
    }
    return;
  }
  if (t === 0) {
    for (const p of players) title(p, LIGHT_SAYS.go, "", 16);
    play(lead, LIGHT_SOUNDS.launch);
    play(lead, LIGHT_SOUNDS.boom);
    for (const g of v.seats) if (g) say(g, pick(LIGHT_SAYS.cheer));
  }
  for (const [i, car] of v.cars.entries()) {
    const c = car.location;
    particle(OW(), "minecraft:endrod", { x: c.x, y: c.y + 0.3, z: c.z });
    if ((t + i) % 2 === 0) particle(OW(), "minecraft:blue_flame_particle", { x: c.x, y: c.y + 0.15, z: c.z });
  }
};
