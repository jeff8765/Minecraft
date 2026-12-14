// The Ant Guide book: choose which ant to be, and read about each kind.
import { world } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { SPECIES } from "./species.js";
import { speciesOf } from "./util.js";
import { become } from "./morph.js";

const extraButtons = [];
/** Other files add buttons to the guide's first page: {label, icon?, show?(player), run(player)} (label and icon may be functions of the player). */
export const addGuideButton = (button) => extraButtons.push(button);

function hearts(health) {
  return `${health / 2} hearts`;
}

async function chooseAnt(player) {
  const form = new ActionFormData().title("Which ant will you be?").body("Tap an ant to read about it.");
  for (const sp of SPECIES) form.button(`${sp.name}\n§8${sp.power}`, `textures/ants/items/power_${sp.key}`);
  form.button("Human again");
  const res = await form.show(player);
  if (res.canceled || res.selection === undefined) return;
  if (res.selection >= SPECIES.length) {
    become(player, "human");
    return;
  }
  const sp = SPECIES[res.selection];
  const size = sp.scale < 0.3 ? "tiny" : sp.scale < 0.4 ? "small" : "big (for an ant)";
  const about = new MessageFormData()
    .title(sp.name)
    .body(
      `§l${sp.power}§r\n${sp.powerText}\n\n§lAlways:§r ${sp.passive}\n\n` +
        `Size: ${size}\nHealth: ${hearts(sp.health)}\nBite: ${sp.attack}\n\n§o${sp.fact}§r`,
    )
    .button1("Back")
    .button2(`Be a ${sp.name}!`);
  const answer = await about.show(player);
  if (answer.canceled) return;
  if (answer.selection === 1) become(player, sp.key);
  else chooseAnt(player);
}

export async function openGuide(player) {
  const sp = speciesOf(player);
  const form = new ActionFormData()
    .title("Ant Guide")
    .body(sp ? `You are a §l${sp.name}§r.\nPower: ${sp.power}` : "You are a human. Pick an ant to become!");
  const actions = [];
  form.button("Choose my ant", "textures/ants/items/guide");
  actions.push(chooseAnt);
  for (const b of extraButtons) {
    if (b.show && !b.show(player)) continue;
    form.button(typeof b.label === "function" ? b.label(player) : b.label, typeof b.icon === "function" ? b.icon(player) : b.icon);
    actions.push(b.run);
  }
  form.button("How to play");
  actions.push(howToPlay);
  const res = await form.show(player);
  if (res.canceled || res.selection === undefined) return;
  actions[res.selection]?.(player);
}

async function howToPlay(player) {
  const form = new ActionFormData()
    .title("How to be an ant")
    .body(
      "§l1.§r Open this guide and choose an ant.\n\n" +
        "§l2.§r You get a §lpower item§r. Hold it and use it to do your ant's special trick.\n\n" +
        "§l3.§r Walk into a wall to §lclimb§r it. Falling never hurts an ant.\n\n" +
        "§l4.§r You are tiny! You fit through one-block holes, and grass is a jungle.\n\n" +
        "§l5.§r Ants of your own kind are friends. Other wild ants will fight you.",
    )
    .button("OK");
  await form.show(player);
}

world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== "ants:guide") return;
  openGuide(ev.source).catch((e) => console.warn(`[ants] guide failed: ${e}`));
});
