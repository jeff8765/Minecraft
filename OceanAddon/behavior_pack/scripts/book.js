// The Catch Book: every fish and sea creature, the ones you have found and the ones still out there
// (shown as shadows, with a hint about where to look). Use the book item, or the button at the Shack Desk.
import { world } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { CATCHES, RARITY, SECRET } from "./catch_table.js";
import { state, me, showBoard, $ } from "./state.js";
import { shackSite, spot } from "./shack.js";
import { fmtSize } from "./catch.js";
import { tell } from "./util.js";
import { showForm, catchIcon, shadowIcon } from "./ui.js";
import { SWIMMERS, VANILLA_CATCH } from "./dive_table.js";
import { FRIENDS } from "./friends_table.js";
import { gardenPage, gardenFound } from "./farm.js";
import { addDebugCommand, reply } from "./commands.js";

const TOOL = { rod: "Fishing Rod", net: "Fishing Net", trap: "Crab Trap", harpoon: "Harpoon" };
const WHERE = {
  sea: "in the sea",
  deep: "in deep water",
  night: "at night",
  boat: "only from the Old Boat",
};
const PAGES = [
  ["rod", "Fishing Rod catches", "textures/items/fishing_rod_uncast"],
  ["net", "Fishing Net catches", "textures/ocean/items/fishing_net"],
  ["trap", "Crab Trap catches", "textures/ocean/items/crab_trap"],
  ["harpoon", "Harpoon catches", "textures/ocean/items/harpoon"],
];

// (the Harpoon catches whatever it hits, and every creature lives in the sea: its page has them all)
const onPage = (row, tool) => tool === "harpoon" || row.how.includes(tool);

const LIVES = { sea: "in the sea", deep: "deep down", night: "at night" };
const GAME_MOBS = new Set(Object.values(VANILLA_CATCH)); // cod, salmon...: the game's own creatures
const FRIEND_LIVES = {
  shore: "on beaches and rocks by any sea, and swimming there",
  shallow: "in shallow sea water, in any kind of sea",
  coast: "flying over beaches and the sea - and round your shack",
};

/** Where and how to find a creature, in words. (The harpoon catches a creature wherever it is: every one of them
 * swims, crawls or drifts somewhere in the sea.) */
export function hint(row) {
  const tools = row.how.filter((t) => t !== "harpoon");
  const where = row.where.length ? row.where.map((w) => WHERE[w]).join(", ") : "in any water";
  const parts = tools.length ? [`${tools.map((t) => TOOL[t]).join(" or ")}, ${where}`] : [];
  const sw = SWIMMERS.find((s) => s.key === row.key);
  if (sw) parts.push(`the Harpoon: it ${sw.crawler ? "lives on the sea floor" : "swims"} ${sw.lives.split("+").map((w) => LIVES[w]).join(", ")}`);
  else if (GAME_MOBS.has(row.key)) parts.push("the Harpoon: it swims wherever the game's own fish swim");
  return parts.join("; or ");
}

/** What the Catch Book shows for one creature: its button (label, icon) and its page (title, text).
 * Not caught yet: a shadow and a hint - except the Secret tier, which shows nothing at all until caught. */
export function bookEntry(row, rec) {
  const n = rec.kinds[row.key] ?? 0;
  const r = RARITY[row.rarity];
  if (n) {
    return {
      label: `${r.colour}${row.name}§r  x${n}\n§8${r.name}`,
      icon: catchIcon(row),
      title: row.name,
      text:
        `${r.colour}§l${row.name}§r  (${r.colour}${r.name}§r)\n\n` +
        `You caught: §l${n}§r\nYour biggest: §l${fmtSize(rec.best[row.key] ?? 0)}§r\nSells for: ${$(row.price)}\nFound with: ${hint(row)}\n\n§o${row.fact}§r`,
    };
  }
  if (row.rarity === SECRET) {
    return {
      label: `§8???\n${r.colour}${r.name}`,
      icon: "textures/ocean/items/unknown",
      title: "???",
      text: `§l???§r  (${r.colour}${r.name}§r)\n\nThis one is a secret! Nobody knows what it is or where it hides.\n\nKeep fishing in every kind of place...`,
    };
  }
  return {
    label: `§8???\n§8${r.name}`,
    icon: shadowIcon(row),
    title: "???",
    text: `§l???§r  (${r.colour}${r.name}§r)\n\nYou haven't caught this one yet!\n\nHint: try a ${hint(row)}.`,
  };
}

/** "Common 3/20  Uncommon 1/18 ..." - how many of each rarity you have found, a few to a line. */
function rarityCounts(rec) {
  const parts = [];
  for (const [tier, r] of Object.entries(RARITY)) {
    const all = CATCHES.filter((c) => c.rarity === Number(tier));
    if (all.length) parts.push(`${r.colour}${r.name}§r ${all.filter((c) => rec.kinds[c.key]).length}/${all.length}`);
  }
  const lines = [];
  for (let i = 0; i < parts.length; i += 4) lines.push(parts.slice(i, i + 4).join("  "));
  return lines.join("\n");
}

export async function openBook(player) {
  const rec = me(player);
  const found = CATCHES.filter((c) => rec.kinds[c.key]).length;
  const s = state();
  const form = new ActionFormData()
    .title(`${player.name}'s Catch Book`)
    .body(
      `Fish and sea creatures caught: §l${rec.caught}§r\n` +
        `Kinds found: §l${found}§r of ${CATCHES.length}\n` +
        `${rarityCounts(rec)}\n` +
        `The shack's money jar: ${$(s.money)}\n` +
        `Caught by everyone at the shack: §l${s.total ?? 0}§r${s.crew ? ` (workers: ${s.crew})` : ""}`
    );
  for (const [tool, label, icon] of PAGES) {
    const all = CATCHES.filter((c) => onPage(c, tool));
    form.button(`${label}\n§8${all.filter((c) => rec.kinds[c.key]).length} of ${all.length} found`, icon);
  }
  const friends = rec.friends ?? {};
  form.button(`Sea Friends\n§8${FRIENDS.filter((f) => friends[f.key]).length} of ${FRIENDS.length} made`, "textures/ocean/friends/seal");
  const [grown, plants] = gardenFound(player);
  form.button(`Sea Garden\n§8${grown} of ${plants} grown`, "textures/ocean/items/sea_grapes");
  form.button("How to play", "textures/items/book_normal");
  form.button("Where is my shack?", "textures/items/compass_item");
  form.button(state().board ? "Hide the scoreboard" : "Show the scoreboard", "textures/ui/icon_recipe_item");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  if (r.selection < PAGES.length) return listPage(player, PAGES[r.selection][0]);
  if (r.selection === PAGES.length) return friendsPage(player);
  if (r.selection === PAGES.length + 1) return gardenPage(player, openBook);
  const pick = r.selection - PAGES.length - 2;
  if (pick === 0) return helpPage(player);
  if (pick === 1) return whereIsShack(player);
  showBoard(!state().board);
}

async function listPage(player, tool) {
  const rec = me(player);
  const rows = CATCHES.filter((c) => onPage(c, tool)).sort((a, b) => a.rarity - b.rarity);
  const form = new ActionFormData().title(PAGES.find((p) => p[0] === tool)[1]).body("Tap one to read about it.");
  for (const row of rows) {
    const e = bookEntry(row, rec);
    form.button(e.label, e.icon);
  }
  form.button("Back");
  const a = await showForm(player, form);
  if (!a || a.canceled || a.selection === undefined) return;
  if (a.selection >= rows.length) return openBook(player);
  await detailPage(player, rows[a.selection]);
  return listPage(player, tool);
}

async function detailPage(player, row) {
  const e = bookEntry(row, me(player));
  await showForm(player, new ActionFormData().title(e.title).body(e.text).button("Back"));
}

async function friendsPage(player) {
  const made = me(player).friends ?? {};
  const form = new ActionFormData()
    .title("Sea Friends")
    .body("Seals, sea lions, dugongs and seagulls can't be caught - but you can make friends with them! Tap one while holding something it likes to eat.");
  for (const f of FRIENDS) {
    const n = made[f.key] ?? 0;
    form.button(n ? `§d${f.name}§r\n§8fed ${n} time${n === 1 ? "" : "s"}` : "§8???\n§8not a friend yet",
      `textures/ocean/friends/${n ? "" : "shadow_"}${f.key}`);
  }
  form.button("Back");
  const a = await showForm(player, form);
  if (!a || a.canceled || a.selection === undefined) return;
  if (a.selection >= FRIENDS.length) return openBook(player);
  const f = FRIENDS[a.selection];
  const n = made[f.key] ?? 0;
  const text = n
    ? `§d§l${f.name}§r\n\nYou fed it: §l${n}§r time${n === 1 ? "" : "s"}\nIt eats: ${f.eats}\nFind it ${FRIEND_LIVES[f.lives]}.\n\n§o${f.fact}§r`
    : `§l???§r\n\nYou haven't made this friend yet!\n\nHint: look ${FRIEND_LIVES[f.lives]}, and bring some ${f.eats}.`;
  await showForm(player, new ActionFormData().title(n ? f.name : "???").body(text).button("Back"));
  return friendsPage(player);
}

async function helpPage(player) {
  const text = [
    "§lCatch as many fish and sea creatures as you can!§r",
    "",
    "§bTool Stand§r: take a fishing rod (free). Cast it into the sea; when the bobber gets pulled under (you'll see §e! ! !§r), reel it in.",
    "§bFish Crate§r: sell your catch for Sand Dollars. Tap it holding a fish to sell that stack.",
    "§bShack Desk§r: spend Sand Dollars on upgrades - a Fishing Net, Crab Traps, a Harpoon, Diving Gear, better rods, a Market Stall and a Lighthouse, and lots more - and hire workers to fish for you (each new worker needs a Fishing Kit from the desk).",
    "§bWorkers§r: tap one to talk. §lChange tool§r gives them a Harpoon or a Crab Trap instead of the rod (the shack needs that upgrade). With the §lCrew Boat§r upgrade, §lGo out on the Crew Boat§r sends them rowing out to sea, where the big ones bite.",
    "§bFish Restaurant§r (a Shack Desk upgrade): take the tools from the Kitchen Rack, flip the sign to OPEN, and cook what your customers order. Mash with the Masher (tap in the green), peel with the Shredder (drag your crosshair across the fish), flip on the grill with the Spatula, add the bread - or stir a soup with the Ladle. Tap a customer to serve them.",
    "§bAquarium§r (a Shack Desk upgrade): hold a fish or sea creature you caught and tap a tank's glass to put it in (tap with an empty hand to take one out). Visitors come to look and kids go down the slide - the Aquarium Desk shows how many stars they give it and how to get more. More stars, more Sand Dollars!",
    "§bFishing Net§r: look at the water and use it. Small sea creatures get scooped up.",
    "§bCrab Traps§r: put them IN the sea, come back later, tap to empty them. Crabs, clams, oysters - and maybe a clam with a pearl!",
    "§bDiving Gear§r: the helmet lets you breathe and see underwater, the flippers make you swim fast, the wetsuit keeps you safe from bumps.",
    "§bHarpoon§r: EVERY fish and sea creature in your Catch Book lives somewhere in the sea - fish swim, jellyfish drift, crabs, clams and starfish sit on the sea floor. Use the harpoon to shoot it - even underwater - and the creature you hit is your catch! The rarest ones hardly ever show themselves, so keep your eyes open.",
    "§bBoss Battles§r (Shack Desk): three sea bosses wait for a brave fisher - Big Pinch the giant crab, then Old Gnasher the giant shark, then the Kraken! Buy a boss's call at the desk, use it in the right kind of water, and fight with your Harpoon. Watch what the boss is about to do and get out of the way; when it is tired your hits count double. A boss can't really hurt you - lose your hearts and you are just tossed out of the fight - and near a boss everybody can breathe under water.",
    "§bThe deep sea§r: past the shallows the sea floor drops far, far down - 40 blocks, 80 in a deep ocean. It is dark down there: wear the Diving Helmet. (The sea gets deeper around you as you explore; near your shack it stays shallow.)",
    "§bMore upgrades§r (Shack Desk): a §lBig Net§r and a §lGiant Net§r, a §lQuick§r and a §lMaster Harpoon§r, §lDouble Hooks§r (two catches at once), a §lChum Bucket§r (rare creatures swim up close to you - follow the sparkles!), a §lTreasure Magnet§r (treasure comes up with your catches) and §lCrew Training§r (your workers catch faster). If you had a net or a harpoon already, take it as it is - it gets better by itself.",
    "§bSea Friends§r: seals, sea lions, dugongs and seagulls can't be caught - tap one holding fish (dugongs: seagrass) to make friends!",
    "§bSea Garden§r (a Shack Desk upgrade): take cuttings from the Seed Box at the Tool Stand, swim down and tap the sea floor to plant them. They grow in a few minutes; tap a ripe one to pick it (it grows back) and sell the crop at the Fish Crate.",
    "§bWild sea gardens§r: out in the sea, where the water isn't too deep, old garden plots with a glowing lantern lie on the sea floor - sea plants already grow there. Anybody may pick the ripe ones (no upgrade needed) and they grow back! The Sea Garden page says where the nearest one is.",
    "§bOld Boat Port§r: craft one from 5 planks and 2 fence gates (gate, gap, gate / 3 planks / plank, gap, plank). Put it at the water's edge for a little dock and an old boat that seats four. Some creatures only bite out at sea in the Old Boat!",
    "",
    "Every kind of sea - warm, cold, even frozen - has every fish and sea creature, so you can fill your whole Catch Book from your own shack. What matters is HOW you fish: deep water, the night and the Old Boat all hide special ones. Your Catch Book has a hint for every creature you haven't found yet.",
    "The first of each kind you catch pays a bonus, and so do big totals (10, 25, 50, 100...).",
    "",
    "Above Legendary there are five super-rare tiers: §cMythical§r, §bCosmic§r, §5Secret§r, §eCelestial§r and §4§lGodly§r. Each one hides somewhere special - deep water, the night, the Old Boat - and when somebody catches one, everybody hears about it! Secret ones don't even show in the Catch Book until you catch one.",
  ].join("\n");
  await showForm(player, new ActionFormData().title("How to play").body(text).button("Back"));
  return openBook(player);
}

function whereIsShack(player) {
  const site = shackSite();
  if (!site) return tell(player, "§7You don't have a shack yet. Use the Fishing Shack Kit at the edge of the sea!");
  const home = spot("arrive");
  const dx = home.x - player.location.x,
    dz = home.z - player.location.z;
  const dist = Math.round(Math.hypot(dx, dz));
  if (dist < 12) return tell(player, "§bYou're at your shack!");
  const ang = (Math.atan2(dz, dx) * 180) / Math.PI; // 0 = east, 90 = south
  const names = ["east", "south-east", "south", "south-west", "west", "north-west", "north", "north-east"];
  const way = names[Math.round(((ang + 360) % 360) / 45) % 8];
  tell(player, `§bYour Fishing Shack§r is §l${dist} blocks ${way}§r of you, at ${Math.floor(home.x)}, ${Math.floor(home.z)}.`);
}

world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId === "ocean:catch_book") openBook(ev.source);
});

// debug book <key>: what the Catch Book shows the player for one creature (for tests)
addDebugCommand("book", (player, words) => {
  const row = CATCHES.find((c) => c.key === words[0]);
  reply(row ? bookEntry(row, me(player)) : null);
});
