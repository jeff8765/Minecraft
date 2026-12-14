// Beds that work in The End.
// Normally a bed explodes in The End. Here, using one instead:
//   - stops the explosion,
//   - fades the screen to black like falling asleep, and skips the night,
//   - makes this bed your respawn point: when you die, you come back next to it
//     (as long as the bed is still there).
import { world, system } from "@minecraft/server";
import { standNear } from "./sites.js";

const BED_KEY = "endx:end_bed"; // player property: JSON {bed: {x,y,z}, spot: {x,y,z}}

const isEnd = (dim) => dim.id === "minecraft:the_end";

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (ev.block.typeId !== "minecraft:bed" || !isEnd(ev.block.dimension)) return;
  if (ev.player.isSneaking && ev.itemStack) return; // sneaking with an item = placing a block against the bed
  ev.cancel = true; // no explosion
  if (!ev.isFirstEvent) return;
  const player = ev.player;
  const bed = ev.block.location;
  system.run(() => sleepInEndBed(player, bed));
});

function sleepInEndBed(player, bed) {
  const end = player.dimension;
  const spot = standNear(end, bed, 2, false) ?? { x: bed.x + 0.5, y: bed.y + 1, z: bed.z + 0.5 };
  player.setDynamicProperty(BED_KEY, JSON.stringify({ bed, spot }));
  try {
    player.camera.fade({
      fadeTime: { fadeInTime: 0.6, holdTime: 1.2, fadeOutTime: 1.0 },
      fadeColor: { red: 0.05, green: 0.0, blue: 0.1 },
    });
  } catch {
    // older game versions without camera fades: just skip the effect
  }
  const time = world.getTimeOfDay();
  const night = time >= 12542 && time <= 23459;
  system.runTimeout(() => {
    if (night) world.setTimeOfDay(0);
    player.sendMessage(
      night
        ? "§dYou sleep soundly in The End. §fIt's morning, and this bed is now your respawn point."
        : "§dYour respawn point is set to this bed in The End."
    );
  }, 25);
}

// Came back to life: if your respawn bed is in The End, go there.
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (ev.initialSpawn) return;
  const player = ev.player;
  let saved;
  try {
    saved = JSON.parse(player.getDynamicProperty(BED_KEY) ?? "null");
  } catch {}
  if (!saved) return;
  const normalSpawn = { dim: player.dimension, loc: player.location };
  const end = world.getDimension("the_end");
  system.run(() => {
    try {
      player.teleport(saved.spot, { dimension: end });
      player.addEffect("slow_falling", 100, { showParticles: false });
    } catch {
      return;
    }
    // Once The End has loaded around you, make sure the bed is still there.
    system.runTimeout(() => {
      let block;
      try {
        block = end.getBlock(saved.bed);
      } catch {}
      if (block === undefined) return; // still loading; give the benefit of the doubt
      if (block.typeId !== "minecraft:bed") {
        player.setDynamicProperty(BED_KEY, undefined);
        player.sendMessage("§7Your bed in The End was missing, so you're back at your normal spawn.");
        try {
          player.teleport(normalSpawn.loc, { dimension: normalSpawn.dim });
        } catch {}
      }
    }, 40);
  });
});

// Sleeping in an Overworld bed makes that your respawn point again.
world.afterEvents.playerInteractWithBlock.subscribe((ev) => {
  if (ev.block.typeId === "minecraft:bed" && ev.block.dimension.id === "minecraft:overworld") {
    ev.player.setDynamicProperty(BED_KEY, undefined);
  }
});
