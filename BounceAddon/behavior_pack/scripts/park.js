// The park as a whole: its points and stars, the Check-In Station's level, how happy guests have been.
import { PARK, CHECKIN, STARS, SAME, BEAUTY_MOST } from "./park_table.js";
import { state, things, defOf, siteThing, saveState } from "./state.js";
import { upAmount } from "./upgrades.js";
import { addDebug } from "./commands.js";

/** The park's points: { fun, beauty, total }. A second copy of a thing counts for less (SAME). */
export function points() {
  const seen = {};
  let fun = 0;
  let beauty = 0;
  for (const th of things()) {
    const def = defOf(th);
    if (!def || !th.built || def.brain === "checkin" || def.zone === "winter") continue; // (winter things: winter.js)
    const k = SAME[Math.min(seen[def.key] ?? 0, SAME.length - 1)];
    seen[def.key] = (seen[def.key] ?? 0) + 1;
    fun += def.fun * k;
    beauty += def.beauty * k;
  }
  beauty = Math.min(beauty, BEAUTY_MOST);
  return { fun: Math.round(fun), beauty: Math.round(beauty), total: Math.round(fun + beauty) };
}

/** 0 to 20 stars. */
export function stars() {
  const p = points().total;
  let n = 0;
  for (const need of STARS) if (p >= need) n++;
  return n;
}
export const starText = (n) => "§e" + "\u2605".repeat(n) + "§8" + "\u2606".repeat(STARS.length - n) + "§r";
/** The same in few letters, for the words above the hotbar. */
export const starShort = (n) => `§e\u2605 ${n}§7/${STARS.length}§r`;
/** Points still needed for the next star (0 at twenty stars). */
export function toNextStar() {
  const p = points().total;
  const need = STARS.find((s) => s > p);
  return need === undefined ? 0 : need - p;
}

/** The Check-In Station's level entry ({ key, fee, most, price }), its number (0-based) and the next one. */
export function checkin() {
  const site = siteThing();
  const i = site ? CHECKIN.findIndex((c) => c.key === site.key) : -1;
  return { i, now: CHECKIN[i], next: CHECKIN[i + 1] };
}

/** How many guests may be in the park at once. */
export function mostGuests() {
  const s = stars();
  const c = checkin().now;
  return s && c ? Math.round(Math.min(PARK.MOST[s - 1], c.most) * gateMore()) + parkingRoom() + upAmount("room") : 0;
}

/** The park's parking lot (a thing with PARKING), if it has one; and how many more guests fit because of it. */
export const parkingLot = () => things().find((th) => th.built && defOf(th)?.PARKING);
export const parkingRoom = () => {
  const th = parkingLot();
  return th ? defOf(th).PARKING.room : 0;
};

/** How many more guests come, and fit, because of the park's Main Gate (a thing with GATE; 1 = no gate). */
export function gateMore() {
  for (const th of things()) {
    const def = defOf(th);
    if (def?.GATE && th.built) return def.GATE.more;
  }
  return 1;
}

/** How happy the last guests were when they left: 0..100, or undefined if nobody has left yet. */
export function happiness() {
  const m = state().moods ?? [];
  return m.length ? Math.round(m.reduce((a, b) => a + b, 0) / m.length) : undefined;
}
export function noteMood(mood) {
  const s = state();
  s.moods = [...(s.moods ?? []), Math.round(mood)].slice(-12);
  s.served = (s.served ?? 0) + 1;
  saveState();
}
export function happyWord(h) {
  return h === undefined ? "nobody has left yet" : h >= 80 ? "§aVery happy" : h >= 60 ? "§2Happy" : h >= 40 ? "§6So-so" : "§cGrumpy";
}

addDebug("park", () => ({ points: points(), stars: stars(), most: mostGuests(), happy: happiness() ?? null, checkin: checkin().i }));
