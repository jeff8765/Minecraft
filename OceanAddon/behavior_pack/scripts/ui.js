// Showing menus (forms) safely: waits a moment and tries again if the player is busy (chat open),
// and never throws (test players can't see forms at all).
import { system } from "@minecraft/server";
import { FormCancelationReason } from "@minecraft/server-ui";

const wait = (ticks) => new Promise((done) => system.runTimeout(done, ticks));

export async function showForm(player, form) {
  for (let i = 0; i < 6; i++) {
    try {
      const r = await form.show(player);
      if (r.canceled && r.cancelationReason === FormCancelationReason.UserBusy) {
        await wait(10);
        continue;
      }
      return r;
    } catch {
      return undefined;
    }
  }
  return undefined;
}

/** The picture for a catch in a menu button. */
const VANILLA_ICONS = {
  "minecraft:cod": "textures/items/fish_raw",
  "minecraft:salmon": "textures/items/fish_salmon_raw",
  "minecraft:tropical_fish": "textures/items/fish_clownfish_raw",
  "minecraft:pufferfish": "textures/items/fish_pufferfish_raw",
};
export const catchIcon = (row) => VANILLA_ICONS[row.item] ?? `textures/ocean/items/${row.key}`;
export const shadowIcon = (row) => (VANILLA_ICONS[row.item] ? "textures/ocean/items/unknown" : `textures/ocean/items/shadow_${row.key}`);

/** Run a block tap in the next tick (before-events can't change the world). */
export function onTap(blockId, fn) {
  return (ev) => {
    if (ev.block.typeId !== blockId) return;
    ev.cancel = true;
    if (!ev.isFirstEvent) return;
    const { player, block } = ev;
    system.run(() => {
      try {
        if (player.isValid && block.isValid && block.typeId === blockId) fn(player, block);
      } catch (e) {
        console.warn(`[ocean] ${blockId}: ${e}`);
      }
    });
  };
}
