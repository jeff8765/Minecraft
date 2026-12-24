// The winter park's newer food places (tools/park/things/winter_food.py). Guests are served by winter_town's brain "snack"; here is
// what is special for players:
//   Toasty's Marshmallow Fire   tap the fire: a marshmallow goes in and slowly changes colour (words above the hotbar). Tap again to
//                               pull it out: too early it is squishy, in time GOLDEN, too late crispy and black. All three can be eaten.
//   Gingerbread Bakery          a man, a star and a heart in turn (the plain "snack" way)
//   Dragon Noodle Igloo         a menu of three bowls; after the DRAGON one you breathe pretend fire for a while
import { world, system } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { OW, actionBar, ding, sound, particle, tellAll } from "../util.js";
import { showForm } from "../ui.js";
import { pt } from "../build.js";
import { addDebug, addDebugCommand, reply } from "../commands.js";
import { TASTE, foodMenus, serve } from "./winter_town.js";
import { thingById, defOf } from "../state.js";
import { FOOD } from "../winter_food_table.js";

const T = FOOD.TOAST;
const now = () => system.currentTick;
const playerOf = (id) => world.getAllPlayers().find((p) => p.id === id);

// ------------------------------------------------------------------------------- the toasting game
const toasting = new Map(); // player id -> { t0, names, at, golden: told that it is golden }
const inARow = new Map(); // player id -> golden ones in a row
const doneness = (t) => (t < T.GOLD ? 0 : t < T.BURN ? 1 : 2);

/** Out of the fire with it. -> 0 squishy, 1 golden, 2 black */
function pullOut(player, g) {
  toasting.delete(player.id);
  const n = doneness((now() - g.t0) / 20);
  serve(player, FOOD.MARSH[n], g.names);
  if (n === 1) {
    const row = (inARow.get(player.id) ?? 0) + 1;
    inARow.set(player.id, row);
    ding(player, "random.levelup", 1.4);
    actionBar(player, row > 1 ? `§6§lGOLDEN!§r §e${row} in a row!` : "§6§lGOLDEN! Perfect!");
    if (row === 5) tellAll(`§6${player.name} toasted five golden marshmallows in a row!§r Toasty is very impressed.`);
  } else {
    inARow.delete(player.id);
    if (n === 2) sound(OW(), "random.fizz", g.at, { volume: 0.7, pitch: 1.2 });
    actionBar(player, n ? "§8§lPOOF!§r §7Black and crispy. Try again!" : "§fStill squishy. Leave it in a bit longer next time!");
  }
  return n;
}
foodMenus.toast = (player, th, def) => {
  const g = toasting.get(player.id);
  if (g) return pullOut(player, g);
  toasting.set(player.id, { t0: now(), names: def.names, at: pt(th, def.size[0] / 2, 2, 4.5), golden: false });
  ding(player, "fire.ignite", 1.2);
  actionBar(player, "§fYour marshmallow is in the fire. Tap again when it is §6GOLDEN§f!");
  return -1;
};
function toast() {
  for (const [id, g] of toasting) {
    const p = playerOf(id);
    const t = (now() - g.t0) / 20;
    if (!p) toasting.delete(id);
    else if (t >= T.OUT) pullOut(p, g);
    else {
      const k = Math.min(10, Math.floor((t / T.BURN) * 10));
      const [c, words] = [["§f", t < T.GOLD / 2 ? "white..." : "getting warm..."], ["§6§l", "GOLDEN! TAP NOW!"], ["§8", "uh-oh, smoke!"]][doneness(t)];
      actionBar(p, `${c}${"█".repeat(k)}§r§7${"░".repeat(10 - k)} ${c}${words}`);
      if (!g.golden && doneness(t) === 1) {
        g.golden = true;
        ding(p, "note.chime", 1.6);
      }
      if (doneness(t) === 2) particle(OW(), "minecraft:basic_smoke_particle", g.at);
    }
  }
}

// ------------------------------------------------------------------------------- the noodles
const fiery = new Map(); // player id -> until when they breathe fire
foodMenus.noodles = async (player, th, def) => {
  const form = new ActionFormData().title(def.name).body("Puff takes a deep breath. How hot do you want them?")
    .button("Snowy noodles\n§8cool and slippery", "textures/park/items/noodles_mild")
    .button("Toasty noodles\n§8nice and warm", "textures/park/items/noodles_warm")
    .button("§4DRAGON noodles\n§8are you sure?", "textures/park/items/noodles_dragon");
  const r = await showForm(player, form);
  if (r && !r.canceled && player.isValid) serve(player, FOOD.NOODLES[r.selection], def.names);
};
/** Breath of (pretend) fire: a few flames out in front of the mouth. They hurt nobody and burn nothing. */
function breatheFire(p) {
  const d = p.getViewDirection();
  const h = p.getHeadLocation();
  for (let i = 0; i < 4; i++) {
    const far = 0.7 + i * 0.45;
    particle(p.dimension, "minecraft:basic_flame_particle", { x: h.x + d.x * far, y: h.y - 0.15 + d.y * far, z: h.z + d.z * far });
  }
}

Object.assign(TASTE, {
  [FOOD.MARSH[0]]: "§fSquish! It sticks to your teeth.",
  [FOOD.MARSH[1]]: "§6Crisp outside, gooey inside. The best one ever!",
  [FOOD.MARSH[2]]: "§8Crunch! You have a black moustache now.",
  [FOOD.COOKIES[0]]: "§6\"Not my legs!\" squeaked the gingerbread man.",
  [FOOD.COOKIES[1]]: "§eYou ate a star. Make a wish!",
  [FOOD.COOKIES[2]]: "§dSweet! Ginger blows you a kiss.",
  [FOOD.NOODLES[0]]: "§bSluuurp! Like eating a snowflake.",
  [FOOD.NOODLES[1]]: "§eSluuurp! Warm right down to your toes.",
  [FOOD.NOODLES[2]]: "§c§lHOT HOT HOT!§r §6You breathe fire!",
});
world.afterEvents.itemCompleteUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== FOOD.NOODLES[2]) return;
  fiery.set(ev.source.id, now() + FOOD.FIERY * 20);
  sound(OW(), "mob.enderdragon.growl", ev.source.location, { volume: 0.4, pitch: 1.8 });
});

let beat = 0;
system.runInterval(() => {
  beat++;
  if (toasting.size) toast();
  for (const [id, until] of fiery) {
    const p = playerOf(id);
    if (!p || now() > until) fiery.delete(id);
    else if (beat % 3 === 0) breatheFire(p);
  }
}, 2);

addDebug("winterfood", () => ({ toasting: [...toasting.values()].map((g) => (now() - g.t0) / 20), fiery: fiery.size, row: [...inARow.values()] }));
// noodles <0..2>: a bowl for the tester;  toast <id>: a tap on that place's fire (puts one in, or pulls it out)
addDebugCommand("noodles", (player, words) => {
  serve(player, FOOD.NOODLES[Number(words[0]) || 0], FOOD.NAMES);
  reply(1);
});
addDebugCommand("toast", (player, words) => {
  const th = thingById(Number(words[0]));
  reply(th ? foodMenus.toast(player, th, defOf(th)) : null);
});
