// The park's numbers on the action bar (dollars, stars, guests) for players who are in the park.
import { system, world } from "@minecraft/server";
import { recentToast, tellAll, title, sound } from "./util.js";
import { THINGS } from "./things_table.js";
import { ADDONS } from "./addons.js";
import { UPGRADES } from "./park_table.js";
import { state, saveState, siteThing } from "./state.js";
import { enterOf } from "./build.js";
import { stars, starShort, mostGuests } from "./park.js";
import { guestCount, mostWinterGuests, anyActive } from "./guests.js";
import { alarm } from "./security.js";
import { WINTER } from "./winter_table.js";
import { own, bucks, flakes, inWinter, lodge } from "./winter.js";

/** Words to show in front of the numbers: a list of functions (brains/supply.js: the rush order). */
export const hudWords = [];
const NEAR = 80; // blocks from the Check-In Station

/** A star the park never had before: big words, and what the shop sells now. */
function newStar(n) {
  const s = state();
  const had = s.best ?? 0;
  if (n <= had) return;
  s.best = n;
  saveState();
  const fresh = THINGS.filter((t) => t.group !== "start" && !t.zone && t.stars > had && t.stars <= n).map((t) => t.name);
  fresh.push(...ADDONS.filter((a) => a.stars > had && a.stars <= n).map((a) => a.name));
  const ups = UPGRADES.filter((u) => u.stars[0] > had && u.stars[0] <= n).length;
  if (ups) fresh.unshift(`${ups} park upgrade${ups > 1 ? "s" : ""}`);
  for (const p of world.getAllPlayers()) {
    title(p, `§e\u2605 ${n} star${n > 1 ? "s" : ""}! \u2605`, fresh.length ? "§fNew things in the shop" : "§fYour park is getting better", 50);
    sound(p, "random.levelup", undefined, { volume: 0.8, pitch: 1.2 });
  }
  tellAll(`§e\u2605 The park has ${n} star${n > 1 ? "s" : ""}!§r` + (fresh.length ? ` New in the shop: §b${fresh.slice(0, 8).join(", ")}${fresh.length > 8 ? " and more" : ""}§r.` : ""));
}

/** The same for the winter park's snowflakes. */
function newFlake(n) {
  const w = own();
  const had = w.best ?? 0;
  if (n <= had) return;
  w.best = n;
  saveState();
  const fresh = THINGS.filter((t) => t.group !== "start" && t.zone === "winter" && t.stars > had && t.stars <= n).map((t) => t.name);
  for (const p of world.getAllPlayers()) {
    title(p, `§b\u2744 ${n} snowflake${n > 1 ? "s" : ""}! \u2744`, n > 1 ? "§fSomething is moving under the snow..." : "§fWinter guests are on their way", 50);
    sound(p, "random.levelup", undefined, { volume: 0.8, pitch: 1.5 });
  }
  tellAll(`§b\u2744 ${WINTER.NAME} has ${n} snowflake${n > 1 ? "s" : ""}!§r` + (fresh.length ? ` New at the Lodge: §b${fresh.join(", ")}§r.` : ""));
}

system.runInterval(() => {
  if (!anyActive()) return;
  const site = siteThing();
  const snow = lodge();
  const c = site?.built ? enterOf(site) : undefined;
  if (c) newStar(stars());
  if (snow?.built) newFlake(flakes());
  const more = hudWords.map((fn) => fn()).join("");
  const text = c && `${alarm()}${more}§a$${state().money}§r  ${starShort(stars())}  §bGuests ${guestCount()}/${mostGuests()}§r`;
  const cold = snow?.built && `${more}§bW$${bucks()}§r  §b\u2744 ${flakes()}§7/${WINTER.FLAKES.length}§r  §fGuests ${guestCount("winter")}/${mostWinterGuests()}§r`;
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== "minecraft:overworld") continue;
    const words = cold && inWinter(p.location) ? cold : c && (p.location.x - c.x) ** 2 + (p.location.z - c.z) ** 2 <= NEAR * NEAR ? text : undefined;
    if (!words || recentToast(p, 30)) continue; // something else is being shown (a kit's hint)
    try {
      p.onScreenDisplay.setActionBar(words);
    } catch {}
  }
}, 20);
