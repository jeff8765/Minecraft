// The Tool Stand in the shack: tap it to take your tools, for free.
//   Fishing Rod - always (the Better Rod upgrade makes the stand's rods better: Lure + Luck of the Sea)
//   Fishing Net - after the Fishing Net upgrade
//   Crab Traps  - after the Crab Traps upgrade (3 / 6 / 10 of them out at once)
//   Harpoon     - after the Harpoon upgrade;  Diving Gear (helmet, wetsuit, flippers) - after the Diving Gear upgrade
//   Seed Box    - after the Sea Garden upgrade: free cuttings of sea plants (farm.js)
//   Catch Book  - if you lost yours
import { world, ItemStack, EnchantmentTypes } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { upgradeLevel } from "./state.js";
import { trapsPlaced, TRAPS_ALLOWED, NET_NAMES } from "./gear.js";
import { giveMissingGear, HARPOON_NAMES } from "./dive.js";
import { openSeedBox } from "./farm.js";
import { tell, actionBar, ding, giveItem, countItem } from "./util.js";
import { showForm, onTap } from "./ui.js";
import { addDebugCommand, reply } from "./commands.js";

const NUMERALS = ["", " I", " II", " III"];

/** A rod from the stand for a Better Rod level (0-3). */
export function makeRod(level) {
  const rod = new ItemStack("minecraft:fishing_rod", 1);
  rod.nameTag = `§bShack Rod${NUMERALS[level] ?? ""}`;
  if (level > 0) {
    try {
      const ench = rod.getComponent("minecraft:enchantable");
      ench.addEnchantment({ type: EnchantmentTypes.get("lure"), level });
      ench.addEnchantment({ type: EnchantmentTypes.get("luck_of_the_sea"), level });
    } catch (e) {
      console.warn(`[ocean] rod enchant: ${e}`);
    }
  }
  return rod;
}

function lureOf(item) {
  try {
    return item.getComponent("minecraft:enchantable")?.getEnchantment("lure")?.level ?? 0;
  } catch {
    return 0;
  }
}

/** Take one tool from the stand: "rod", "net", "traps" or "book". Returns what to say. */
export function takeTool(player, what) {
  const bag = player.getComponent("minecraft:inventory").container;
  if (what === "rod") {
    const level = upgradeLevel("rod");
    for (let i = 0; i < bag.size; i++) {
      const it = bag.getItem(i);
      if (it?.typeId !== "minecraft:fishing_rod") continue;
      if (lureOf(it) >= level) return "§7You already have a fishing rod.";
      bag.setItem(i, makeRod(level)); // an old rod: swap it for the better one
      return `§bYour rod is now a ${makeRod(level).nameTag}§b!`;
    }
    giveItem(player, makeRod(level));
    return `§bYou took a fishing rod.§r Cast it into the sea and reel in when the bobber dips!`;
  }
  if (what === "net") {
    if (!upgradeLevel("net")) return "§7Buy the Fishing Net upgrade at the Shack Desk first.";
    if (countItem(player, "ocean:fishing_net")) return "§7You already have a Fishing Net.";
    giveItem(player, new ItemStack("ocean:fishing_net", 1));
    return "§bYou took the Fishing Net.§r Look at the water and use it to throw it in!";
  }
  if (what === "traps") {
    const allowed = TRAPS_ALLOWED[upgradeLevel("traps")] ?? 0;
    if (!allowed) return "§7Buy the Crab Traps upgrade at the Shack Desk first.";
    const room = allowed - trapsPlaced() - countItem(player, "ocean:crab_trap");
    if (room <= 0) return `§7You already have all ${allowed} of your crab traps (pick one up to move it).`;
    giveItem(player, new ItemStack("ocean:crab_trap", room));
    return `§bYou took ${room} crab trap${room > 1 ? "s" : ""}.§r Put them in the sea, then come back later and tap them.`;
  }
  if (what === "harpoon") {
    if (!upgradeLevel("harpoon")) return "§7Buy the Harpoon upgrade at the Shack Desk first.";
    if (countItem(player, "ocean:harpoon")) return "§7You already have a Harpoon.";
    giveItem(player, new ItemStack("ocean:harpoon", 1));
    return "§bYou took the Harpoon.§r Use it to shoot - even underwater! Hit a tuna, shark or sardine school to catch it.";
  }
  if (what === "dive") {
    if (!upgradeLevel("dive")) return "§7Buy the Diving Gear upgrade at the Shack Desk first.";
    const given = giveMissingGear(player);
    if (!given.length) return "§7You already have all the Diving Gear.";
    return `§bYou took: ${given.join(", ")}.§r Put them on and dive in!`;
  }
  if (what === "book") {
    if (countItem(player, "ocean:catch_book")) return "§7You already have your Catch Book.";
    giveItem(player, new ItemStack("ocean:catch_book", 1));
    return "§bHere is a new Catch Book.";
  }
  return "";
}

async function openStand(player) {
  const level = upgradeLevel("rod");
  const rows = [
    ["rod", `Fishing Rod${level ? ` (Lure ${level}, Luck ${level})` : ""}`, "textures/items/fishing_rod_uncast"],
    ["net", upgradeLevel("net") ? NET_NAMES[upgradeLevel("net")] ?? "Fishing Net" : "§8Fishing Net (upgrade needed)", "textures/ocean/items/fishing_net"],
    ["traps", upgradeLevel("traps") ? `Crab Traps (up to ${TRAPS_ALLOWED[upgradeLevel("traps")]})` : "§8Crab Traps (upgrade needed)", "textures/ocean/items/crab_trap"],
    ["harpoon", upgradeLevel("harpoon") ? HARPOON_NAMES[upgradeLevel("harpoon")] ?? "Harpoon" : "§8Harpoon (upgrade needed)", "textures/ocean/items/harpoon"],
    ["dive", upgradeLevel("dive") ? "Diving Gear" : "§8Diving Gear (upgrade needed)", "textures/ocean/items/diving_helmet"],
    ["garden", upgradeLevel("garden") ? "Sea Garden Seed Box" : "§8Sea Garden Seed Box (upgrade needed)", "textures/ocean/items/seed_box"],
    ["book", "Catch Book", "textures/ocean/items/catch_book"],
  ];
  const form = new ActionFormData().title("Tool Stand").body("Take what you need - the tools are free! Buy better ones at the §lShack Desk§r.");
  for (const [, label, icon] of rows) form.button(label, icon);
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  if (rows[r.selection][0] === "garden") return openSeedBox(player);
  const say = takeTool(player, rows[r.selection][0]);
  if (say) {
    tell(player, say);
    if (!say.startsWith("§7")) ding(player, "random.pop", 0.9);
  }
}

world.beforeEvents.playerInteractWithBlock.subscribe(onTap("ocean:tool_stand", (player) => openStand(player)));

addDebugCommand("take", (player, words) => reply(takeTool(player, words[0] ?? "rod")));
