// Shiverpop Valley, the winter park (design/winter.md): its money (Winter Bucks), its snowflakes and its snowy square.
// All it remembers is state().winter, made on first use, so parks from before it just go on:
//   bucks, earned   its money;  moods: how happy the last guests were;  served: how many went home
//   founded         the first Lodge was built (the welcome present is given once);  best: the most snowflakes it had
//   closed          the Lodge's desk closed it;  land: { x, z, y, done } the snowy square (winter_land.js);  melt: one being
//                   turned back into grass;  area: where it is kept loaded (land.js)
import { world } from "@minecraft/server";
import { SAME } from "./park_table.js";
import { WINTER, LODGE } from "./winter_table.js";
import { state, saveState, things, defOf } from "./state.js";
import { enterOf } from "./build.js";
import { addDebug } from "./commands.js";

export const own = () => (state().winter ??= { bucks: 0, earned: 0 });
export const W = (n) => `§bW$${n}§r`;
export const bucks = () => own().bucks;
export function addBucks(n) {
  const w = own();
  w.bucks = Math.max(0, Math.round(w.bucks + n));
  if (n > 0) w.earned = (w.earned ?? 0) + Math.round(n);
  saveState();
  return w.bucks;
}
/** Take Winter Bucks if there are enough. Returns true if it was paid. */
export function spendBucks(n) {
  if (bucks() < n) return false;
  own().bucks -= n;
  saveState();
  return true;
}

export const winterOpen = () => !own().closed;
export function noteWinterMood(mood) {
  const w = own();
  w.moods = [...(w.moods ?? []), Math.round(mood)].slice(-12);
  w.served = (w.served ?? 0) + 1;
  saveState();
}
/** How happy the last winter guests were: 0..100, or undefined if nobody has left yet. */
export function winterMood() {
  const m = own().moods ?? [];
  return m.length ? Math.round(m.reduce((a, b) => a + b, 0) / m.length) : undefined;
}

/** The Winter Lodge's record (built or being built), if there is one; and its level's entry. */
export const lodge = () => things().find((th) => LODGE.some((l) => l.key === th.key));
export const lodgeLevel = () => {
  const th = lodge();
  return th && LODGE.find((l) => l.key === th.key);
};

/** The snowy square: { cx, cz, y (the ground), x0, x1, z0, z1 }, or undefined without a Lodge. */
export function winterSquare() {
  const th = lodge();
  const def = th && defOf(th);
  if (!def) return undefined;
  const e = enterOf(th, def);
  return { cx: e.x, cz: e.z, y: th.y, x0: e.x - WINTER.HALF, x1: e.x + WINTER.HALF, z0: e.z - WINTER.HALF, z1: e.z + WINTER.HALF };
}
/** Do two rectangles of squares touch? (b made `gap` bigger all round) */
export const overlap = (a, b, gap = 0) => a.x0 <= b.x1 + gap && a.x1 >= b.x0 - gap && a.z0 <= b.z1 + gap && a.z1 >= b.z0 - gap;
export function inWinter(pos) {
  const q = winterSquare();
  return !!q && pos.x >= q.x0 && pos.x < q.x1 + 1 && pos.z >= q.z0 && pos.z < q.z1 + 1;
}
export const winterPlayers = () => world.getAllPlayers().filter((p) => p.dimension.id === "minecraft:overworld" && inWinter(p.location));

/** Winter points: fun and beauty of the winter things (copies count less, as in the trampoline park). */
export function winterPoints() {
  const seen = {};
  let fun = 0;
  let beauty = 0;
  for (const th of things()) {
    const def = defOf(th);
    if (def?.zone !== "winter" || !th.built) continue;
    const k = SAME[Math.min(seen[def.key] ?? 0, SAME.length - 1)];
    seen[def.key] = (seen[def.key] ?? 0) + 1;
    fun += def.fun * k;
    beauty += def.beauty * k;
  }
  return Math.round(fun + Math.min(beauty, WINTER.BEAUTY_MOST));
}
export function toNextFlake() {
  const p = winterPoints();
  return Math.max(0, (WINTER.FLAKES.find((need) => need > p) ?? p) - p);
}
export const flakeText = (n) => "§b" + "\u2744".repeat(n) + "§8" + "\u2744".repeat(WINTER.FLAKES.length - n) + "§r";
/** 0 to 5 snowflakes. */
export function flakes() {
  const p = winterPoints();
  return WINTER.FLAKES.filter((need) => p >= need).length;
}

addDebug("winter", () => ({ ...own(), points: winterPoints(), flakes: flakes(), lodge: lodge()?.id ?? null, square: winterSquare() ?? null, mood: winterMood() ?? null }));
