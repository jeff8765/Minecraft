// No drowned in this world: they're too hard to fight when all you're holding is a fishing rod.
// The pack's spawn rule (tools/ocean/dive_gen.py writes spawn_rules/drowned.json) stops them spawning in the sea;
// this file takes away any that turn up another way (a zombie that sinks and turns into one, a spawn egg, an old
// one in a saved world) with a little puff of bubbles.
//
// Cheat (and tests):  /scriptevent ocean:drowned on    let drowned be (the normal game)
//                     /scriptevent ocean:drowned off   take them away again (the default)
import { world, system } from "@minecraft/server";
import { state, saveState } from "./state.js";
import { particle } from "./util.js";
import { addCommand, addDebug, reply } from "./commands.js";

const DROWNED = "minecraft:drowned";
const allowed = () => state().drowned === true;
let removed = 0;

function takeAway(entity) {
  if (allowed()) return;
  // (on the next tick: removing an entity inside its own spawn event is not allowed)
  system.run(() => {
    try {
      if (!entity.isValid || entity.typeId !== DROWNED) return;
      particle(entity.dimension, "minecraft:bubble_column_up_particle", entity.location);
      entity.remove();
      removed++;
    } catch {}
  });
}

world.afterEvents.entitySpawn.subscribe((ev) => {
  if (ev.entity?.typeId === DROWNED) takeAway(ev.entity);
});
world.afterEvents.entityLoad.subscribe((ev) => {
  if (ev.entity?.typeId === DROWNED) takeAway(ev.entity);
});

addCommand("drowned", (player, words) => {
  const s = state();
  s.drowned = words[0] === "on";
  saveState();
  if (!s.drowned) {
    for (const id of ["overworld", "nether", "the_end"]) {
      try {
        for (const e of world.getDimension(id).getEntities({ type: DROWNED })) takeAway(e);
      } catch {}
    }
  }
  reply({ drowned: s.drowned });
});

addDebug("drowned", () => ({ allowed: allowed(), removed }));
