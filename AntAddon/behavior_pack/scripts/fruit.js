// Fruit: strawberries, blueberries, lemons, cranberries, clementines, apricots, guavas, mangoes,
// bananas, honeydews and watermelons.
//
// Every fruit grows on its own plant. TAP a plant that has fruit on it to pick it; the fruit grows
// back after a while. Eat the fruit, carry it home to the food pile, or hold it and tap grass or
// dirt to plant a new one. Gatherer ants pick ripe fruit as well. A few wild plants sprout near
// every nest, and more grow out in the world.
//
// The table of fruit (names, what each is worth, where it grows wild) is tools/ants/fruit.py.
import { world, system, BlockPermutation, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { FRUITS, SOIL, GROW_CHECK } from "./fruit_table.js";
import { actionBar, tell, sound, particle, effect } from "./util.js";
import { addFoodValues, nestRecord, queenOf } from "./colony.js";
import { onColonyTick, addForage } from "./jobs.js";
import { addVillagerDrops } from "./village.js";
import { addGuideButton } from "./menu.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";

// ---- things you can tune ----------------------------------------------------------------
export const F = {
  REGROW: 240, // seconds (about) until a picked plant has fruit again
  ANT_PICKS: 5, // food a gatherer ant brings home from a plant with fruit on it (the fruit then has to grow back)
  ANT_NIBBLES: 1, // ...and from a plant with no fruit: it just chews a leaf
  FIRST_SPROUT: 60, // colony seconds until the first wild fruit plant comes up near a nest
  SPROUT_EVERY: 420, // ...and between the next ones
  SPROUT_MAX: 4, // most wild plants that sprout near one nest (plants you plant yourself do not count)
  SPROUT_NEAR: 4, // how close to the nest door a wild plant may come up (blocks)...
  SPROUT_FAR: 10, // ...and how far (gatherer ants look about 10 blocks from the door)
  SOUR_SECONDS: 6, // how long a lemon makes you zoom
  VILLAGER_DROPS: 2, // how often a villager's dropped food is each kind of fruit (apples and cookies are 10; 0 = never)
};
// ---------------------------------------------------------------------------------------

const BY_PLANT = Object.fromEntries(FRUITS.map((f) => [f.plant, f]));
const BY_ITEM = Object.fromEntries(FRUITS.map((f) => [f.item, f]));
const BY_KEY = Object.fromEntries(FRUITS.map((f) => [f.key, f]));

addFoodValues(Object.fromEntries(FRUITS.map((f) => [f.item, f.food])));
if (F.VILLAGER_DROPS > 0) addVillagerDrops(Object.fromEntries(FRUITS.map((f) => [f.item, F.VILLAGER_DROPS]))); // (scripts/village.js)

// ---- small helpers ----------------------------------------------------------------------
const json = (text, fallback) => {
  try {
    return typeof text === "string" ? JSON.parse(text) : fallback;
  } catch {
    return fallback;
  }
};
function blockAt(dim, p) {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined;
  }
}
const isRipe = (block) => block.permutation.getState("ants:ripe") === 1;
const setRipe = (block, ripe) => block.setPermutation(block.permutation.withState("ants:ripe", ripe ? 1 : 0));
const between = ([low, high]) => low + Math.floor(Math.random() * (high - low + 1));
function give(player, typeId, amount) {
  const left = player.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(typeId, amount));
  if (left) player.dimension.spawnItem(left, player.location);
}

// ---- growing back -------------------------------------------------------------------------
// (every plant without fruit asks "is it time?" every GROW_CHECK seconds or so)
system.beforeEvents.startup.subscribe((ev) => {
  ev.blockComponentRegistry.registerCustomComponent("ants:fruit_plant", {
    onTick: ({ block }) => {
      try {
        if (!isRipe(block) && Math.random() < GROW_CHECK / Math.max(GROW_CHECK, F.REGROW)) setRipe(block, true);
      } catch {}
    },
  });
});

// ---- picking ---------------------------------------------------------------------------------
function pick(player, block, fruit) {
  if (!isRipe(block)) {
    actionBar(player, `§7No ${fruit.many} on this one yet. They are growing back.`);
    return 0;
  }
  const n = between(fruit.pick);
  setRipe(block, false);
  give(player, fruit.item, n);
  sound(player, "block.sweet_berry_bush.pick", { pitch: 1.1 });
  const what = n === 1 ? `${/^[aeiou]/i.test(fruit.name) ? "an" : "a"} ${fruit.name.toLowerCase()}` : `${n} ${fruit.many}`;
  const it = n === 1 ? "it" : "them";
  actionBar(player, `§aYou picked ${what}!§r Eat ${it}, or carry ${it} home to the food pile.`);
  return n;
}

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const fruit = BY_PLANT[ev.block.typeId];
  if (!fruit) return;
  ev.cancel = true; // (so what you hold is not eaten or planted on top)
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  system.run(() => {
    try {
      if (player.isValid && block.isValid && BY_PLANT[block.typeId]) pick(player, block, fruit);
    } catch (e) {
      console.warn(`[ants] picking ${fruit.key} failed: ${e}`);
    }
  });
});

// gatherer ants: a plant with fruit is the best find there is
for (const fruit of FRUITS) {
  addForage(fruit.plant, {
    points: (block) => (isRipe(block) ? F.ANT_PICKS : F.ANT_NIBBLES),
    take: (block) => {
      if (isRipe(block)) setRipe(block, false);
    },
  });
}

// a lemon is SOUR
world.afterEvents.itemCompleteUse.subscribe((ev) => {
  const fruit = BY_ITEM[ev.itemStack?.typeId];
  if (!fruit?.sour) return;
  effect(ev.source, "speed", F.SOUR_SECONDS * 20, 1);
  actionBar(ev.source, "§eSOUR!§r Your legs go zoom!");
});

// ---- wild plants that sprout near a nest ----------------------------------------------------------
const spotsOf = (queen) => json(queen.getDynamicProperty("ants:fruit_spots"), []).filter((p) => blockAt(queen.dimension, p)?.typeId in BY_PLANT);

/** One more wild fruit plant near this colony's nest door. Returns where ({x, y, z, key}) or undefined. */
function sprout(queen, owner, wanted, force = false) {
  const nest = nestRecord(queen);
  if (!nest) return undefined;
  const dim = queen.dimension;
  const spots = spotsOf(queen);
  let made;
  if (force || spots.length < F.SPROUT_MAX) {
    // a kind this nest does not have yet, if there is one
    const have = new Set(spots.map((p) => blockAt(dim, p)?.typeId));
    const missing = FRUITS.filter((f) => !have.has(f.plant));
    const pool = missing.length ? missing : FRUITS;
    const fruit = BY_KEY[wanted] ?? pool[Math.floor(Math.random() * pool.length)];
    for (let tries = 0; tries < 12 && !made; tries++) {
      const a = Math.random() * Math.PI * 2;
      const r = F.SPROUT_NEAR + Math.random() * (F.SPROUT_FAR - F.SPROUT_NEAR);
      const x = Math.floor(nest.exit.x + 0.5 + Math.cos(a) * r);
      const z = Math.floor(nest.exit.z + 0.5 + Math.sin(a) * r);
      for (let y = nest.exit.y + 2; y >= nest.exit.y - 2 && !made; y--) {
        const here = blockAt(dim, { x, y, z });
        if (!here?.isAir || !blockAt(dim, { x, y: y + 1, z })?.isAir) continue;
        if (!SOIL.includes(blockAt(dim, { x, y: y - 1, z })?.typeId)) continue;
        try {
          here.setPermutation(BlockPermutation.resolve(fruit.plant, { "ants:ripe": 1 }));
          made = { x, y, z, key: fruit.key };
        } catch {}
      }
    }
    if (made) {
      spots.push({ x: made.x, y: made.y, z: made.z });
      particle(dim, "minecraft:crop_growth_emitter", { x: made.x + 0.5, y: made.y + 0.5, z: made.z + 0.5 });
      if (owner) actionBar(owner, `§aA wild ${BY_KEY[made.key].plantName} came up near your nest!§r Tap it to pick the fruit.`);
    }
  }
  queen.setDynamicProperty("ants:fruit_spots", JSON.stringify(spots));
  return made;
}

onColonyTick((queen, dt, ants, owner) => {
  let t = (queen.getDynamicProperty("ants:fruit_t") ?? F.FIRST_SPROUT) - dt;
  if (t <= 0) {
    t = F.SPROUT_EVERY;
    sprout(queen, owner);
  }
  queen.setDynamicProperty("ants:fruit_t", t);
});

// ---- the Ant Guide page ---------------------------------------------------------------------------
async function fruitPage(player) {
  const count = (f) => (f.pick[0] === f.pick[1] ? `${f.pick[0]}` : `${f.pick[0]} to ${f.pick[1]}`);
  const lines = FRUITS.map((f) => `§l${f.name}§r (${f.plantName}): ${f.food} food each, ${count(f)} on a plant${f.sour ? ". Sour!" : ""}`);
  const form = new ActionFormData()
    .title("Fruit")
    .body(
      [
        `${FRUITS.length} kinds of fruit grow on plants. Wild ones come up near your nest, and more grow out in the world.`,
        "",
        "§lPick:§r tap a plant that has fruit on it. The fruit grows back in a few minutes.",
        "§lEat§r it, or carry it home: hold it and tap the food pile or the queen.",
        "§lPlant:§r hold a fruit and tap grass or dirt.",
        "Gatherer ants pick ripe fruit too.",
        "",
        ...lines,
      ].join("\n"),
    )
    .button("OK");
  await form.show(player);
}

addGuideButton({
  label: "Fruit",
  icon: "textures/ants/items/strawberry",
  run: (player) => fruitPage(player).catch((e) => console.warn(`[ants] fruit page failed: ${e}`)),
});

// ---- commands ---------------------------------------------------------------------------------------
// /scriptevent ants:fruit sprout [kind]   a wild plant near your nest, now (any number of them)
// /scriptevent ants:fruit ripe            every fruit plant within 16 blocks of you gets its fruit
// /scriptevent ants:fruit give            one of each fruit
addCommand("fruit", (player, words) => {
  const [what, arg] = words;
  if (what === "sprout") {
    const queen = queenOf(player);
    if (!queen) tell(player, "Your queen is not near.");
    else if (!sprout(queen, player, arg, true)) tell(player, "§eNo room for a plant near the nest door (it needs grass or dirt).");
  } else if (what === "ripe") {
    const at = player.location;
    let n = 0;
    for (let x = -16; x <= 16; x++) {
      for (let y = -4; y <= 4; y++) {
        for (let z = -16; z <= 16; z++) {
          const block = blockAt(player.dimension, { x: Math.floor(at.x) + x, y: Math.floor(at.y) + y, z: Math.floor(at.z) + z });
          if (block && block.typeId in BY_PLANT && !isRipe(block)) {
            setRipe(block, true);
            n++;
          }
        }
      }
    }
    tell(player, `Fruit grew on ${n} plants.`);
  } else if (what === "give") {
    for (const f of FRUITS) give(player, f.item, 1);
  } else {
    tell(player, "fruit: sprout [kind] | ripe | give");
  }
});

// for tests: /scriptevent ants:debug fset REGROW 20
addDebugCommand("fset", (player, words) => {
  const [name, raw] = words;
  if (name in F && Number.isFinite(Number(raw))) F[name] = Number(raw);
});
addDebug("fruit", (player) => {
  const queen = queenOf(player);
  if (!queen) return { loaded: false };
  const dim = queen.dimension;
  return {
    timer: queen.getDynamicProperty("ants:fruit_t") ?? F.FIRST_SPROUT,
    spots: spotsOf(queen).map((p) => {
      const block = blockAt(dim, p);
      return { x: p.x, y: p.y, z: p.z, key: BY_PLANT[block.typeId].key, ripe: isRipe(block) };
    }),
    F,
  };
});
