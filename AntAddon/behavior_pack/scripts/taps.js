// "A player tapped this mob" (right-click / the touch button), for mobs that have the
// ants:tapped interaction (see tap() in tools/ants/entities.py).
//
//   onTap("ants:queen", (player, queen) => { ... });
//
// The game tells script WHO tapped in one event and THAT the tap worked in another, so this
// file joins the two. (Test players only send the second one; then it's the nearest player.)
import { world, system } from "@minecraft/server";

const handlers = {};
const recent = new Map(); // mob id -> { player, tick }

export function onTap(typeId, fn) {
  (handlers[typeId] ??= []).push(fn);
}

world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  if (handlers[ev.target?.typeId]) recent.set(ev.target.id, { player: ev.player, tick: system.currentTick });
});

world.afterEvents.dataDrivenEntityTrigger.subscribe(
  (ev) => {
    const mob = ev.entity;
    const list = handlers[mob?.typeId];
    if (!list) return;
    const seen = recent.get(mob.id);
    recent.delete(mob.id);
    let player = seen && system.currentTick - seen.tick <= 2 ? seen.player : undefined;
    if (!player) {
      player = mob.dimension.getPlayers({ location: mob.location, maxDistance: 8, closest: 1 })[0];
    }
    if (!player) return;
    system.run(() => {
      for (const fn of list) {
        try {
          if (mob.isValid && player.isValid) fn(player, mob);
        } catch (e) {
          console.warn(`[ants] tap on ${mob.typeId} failed: ${e}`);
        }
      }
    });
  },
  { eventTypes: ["ants:tapped"] },
);
