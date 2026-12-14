// The ant's-eye view. Minecraft keeps a shrunk player's eyes up at human height, which makes
// being tiny feel wrong (and looks through the roof in low tunnels). So ants get a camera that
// circles the ant itself, down at ground level. Players choose the view in the Ant Guide.
//
// The camera hangs on an invisible stick behind the ant. The game does not notice when the far end
// of that stick pokes into the ground or a wall (look up a little and the camera is under the
// grass), so this file measures the room behind the ant every tick and SHORTENS the stick when
// something is in the way: the camera slides in towards the ant, and slides back out when there is
// room again. The stick only comes in fixed lengths (one camera preset each): CAMERA_PRESETS.
import { world, system } from "@minecraft/server";
import { CAMERA_PRESETS } from "./camera_table.js";
import { isAnt, tell, later } from "./util.js";
import { onBecome } from "./morph.js";
import { addGuideButton } from "./menu.js";
import { addCommand, addDebug } from "./commands.js";

// ---- things you can tune -------------------------------------------------------------
// view name -> how far behind the ant the camera sits, in blocks (must be one of the lengths in
// CAMERAS, tools/ants/entities.py). "human" = the normal Minecraft view.
const VIEWS = { close: 1.3, ant: 2.2, far: 4.0, human: undefined };
const LABELS = { close: "Close-up ant view", ant: "Ant view", far: "Far ant view", human: "Normal Minecraft view" };
const DEFAULT_VIEW = "ant";
// The camera circles a point this far above/below the player's (human-height) eyes.
// -1.25 puts it just above the ant's back.
const DEFAULT_HEIGHT = -1.25;
export const C = {
  PULL_IN: 1, // 1 = the camera slides in when ground or a wall is in the way; 0 = never (the old way)
  CLEAR: 0.25, // how far the camera stays away from the block behind it (blocks)
  SIDE: 0.2, // the camera also needs this much room to its left and right...
  UP: 0.1, // ...and above and below
  OUT_WAIT: 6, // ticks the camera waits, after sliding in, before it starts to slide back out
  OUT_STEP: 2, // ticks between one step back out and the next (in is always at once)
  OUT_SPARE: 0.15, // extra room it wants before it takes a step out (stops it hopping in and out)
};
// ---------------------------------------------------------------------------------------

const LENGTHS = CAMERA_PRESETS.map((p) => p.radius); // short to long
const PRESET = Object.fromEntries(CAMERA_PRESETS.map((p) => [p.radius, p.id]));
const state = new Map(); // player id -> { radius, wait, room }

export function viewOf(player) {
  const v = player.getDynamicProperty("ants:view");
  return v in VIEWS ? v : DEFAULT_VIEW;
}

function heightOf(player) {
  const h = player.getDynamicProperty("ants:view_height");
  return typeof h === "number" ? h : DEFAULT_HEIGHT;
}

/** The longest camera length that is not longer than `room` (the shortest one if nothing fits). */
function fit(room) {
  let best = LENGTHS[0];
  for (const r of LENGTHS) if (r <= room + 1e-6) best = r;
  return best;
}

function show(player, radius) {
  const preset = PRESET[radius];
  try {
    player.camera.setCamera(preset, { entityOffset: { x: 0, y: heightOf(player), z: 0 }, viewOffset: { x: 0, y: 0 } });
  } catch {
    player.camera.setCamera(preset);
  }
}

export function applyView(player) {
  try {
    const want = isAnt(player) ? VIEWS[viewOf(player)] : undefined;
    if (!want) {
      state.delete(player.id);
      player.camera.clear();
      return;
    }
    // (start where the room allows, so a camera chosen with your back to a wall does not flash through it)
    const room = C.PULL_IN ? roomBehind(player, want) : want;
    const radius = fit(Math.min(want, room));
    state.set(player.id, { radius, wait: C.OUT_WAIT, room });
    show(player, radius);
  } catch (e) {
    console.warn(`[ants] camera failed: ${e}`);
  }
}

export function setView(player, name) {
  if (!(name in VIEWS)) return false;
  player.setDynamicProperty("ants:view", name);
  applyView(player);
  return true;
}

// ---- how much room is there behind the ant? ----------------------------------------------
/** The point the camera circles: just above the ant's back. */
function pivotOf(player) {
  const head = player.getHeadLocation();
  return { x: head.x, y: head.y + heightOf(player), z: head.z };
}

/**
 * How far from `from` along `dir` (a unit vector) the first solid block is; `far` if there is none.
 * A block counts as a whole cube (so a slab is treated as a full block: a little too careful, never too bold).
 */
function reach(dim, from, dir, far) {
  let hit;
  try {
    // (measured in the game: a ray only finds blocks up to about ONE BLOCK SHORT of its maxDistance,
    //  so look a good block further than needed and measure how far the block really is)
    hit = dim.getBlockFromRay(from, dir, { maxDistance: far + 1.25, includePassableBlocks: false, includeLiquidBlocks: false });
  } catch {
    return far; // (outside the world, or land that is not loaded)
  }
  if (!hit) return far;
  const b = hit.block;
  // where the ray enters that block's cube
  let enter = 0;
  for (const k of ["x", "y", "z"]) {
    if (Math.abs(dir[k]) < 1e-6) continue;
    const a = (b[k] - from[k]) / dir[k];
    const c = (b[k] + 1 - from[k]) / dir[k];
    enter = Math.max(enter, Math.min(a, c));
  }
  return Math.min(far, enter);
}

/** How long the camera's stick may be right now: the room behind the ant, less a little clearance. */
function roomBehind(player, want) {
  const dim = player.dimension;
  const pivot = pivotOf(player);
  const v = player.getViewDirection();
  const back = { x: -v.x, y: -v.y, z: -v.z };
  // the camera's own "right" and "up" (so the feelers can go round it)
  const flat = Math.hypot(v.x, v.z);
  const side = flat > 0.01 ? { x: -v.z / flat, y: 0, z: v.x / flat } : { x: 1, y: 0, z: 0 };
  const up = flat > 0.01 ? { x: (-v.x * v.y) / flat, y: flat, z: (-v.z * v.y) / flat } : { x: 0, y: 0, z: 1 };
  const far = want + C.CLEAR;
  let room = reach(dim, pivot, back, far);
  // four more feelers beside the middle one: the camera is not a point, it needs a little room all round
  for (const [dir, off] of [[side, C.SIDE], [side, -C.SIDE], [up, C.UP], [up, -C.UP]]) {
    const way = off > 0 ? dir : { x: -dir.x, y: -dir.y, z: -dir.z };
    const gap = Math.abs(off);
    // (a wall or floor right beside the ant itself: no feeler on that side, or the camera would never leave the ant)
    if (reach(dim, pivot, way, 1) < gap + 0.02) continue;
    const from = { x: pivot.x + way.x * gap, y: pivot.y + way.y * gap, z: pivot.z + way.z * gap };
    room = Math.min(room, reach(dim, from, back, far));
  }
  return Math.max(0, room - C.CLEAR);
}

system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    const st = state.get(player.id);
    if (!st) continue;
    try {
      const want = VIEWS[viewOf(player)];
      if (!want || !isAnt(player)) continue;
      const room = C.PULL_IN ? roomBehind(player, want) : want;
      st.room = room;
      const best = fit(Math.min(want, room));
      if (best < st.radius) {
        // something is in the way: in at once
        st.radius = best;
        st.wait = C.OUT_WAIT;
        show(player, best);
      } else if (best > st.radius) {
        // room again: out one step at a time, and not straight away
        if (st.wait > 0) {
          st.wait--;
          continue;
        }
        const next = LENGTHS[LENGTHS.indexOf(st.radius) + 1];
        if (next !== undefined && next <= want && room >= Math.min(want, next + C.OUT_SPARE)) {
          st.radius = next;
          st.wait = C.OUT_STEP;
          show(player, next);
        }
      }
    } catch {}
  }
}, 1);
world.afterEvents.playerLeave.subscribe((ev) => state.delete(ev.playerId));

onBecome((player) => applyView(player));
world.afterEvents.playerSpawn.subscribe((ev) => later(12, () => applyView(ev.player)));

addGuideButton({
  label: (player) => `Camera: ${LABELS[viewOf(player)]}\n§8tap to change`,
  show: (player) => isAnt(player),
  run: (player) => {
    const names = Object.keys(VIEWS);
    const next = names[(names.indexOf(viewOf(player)) + 1) % names.length];
    setView(player, next);
    tell(player, `§eCamera: ${LABELS[next]}§r` + (next === "human" ? " §7(your eyes float up at human height)" : ""));
  },
});

// /scriptevent ants:cam close|ant|far|human      choose a view
// /scriptevent ants:cam height -1.1              move the camera's centre up or down (blocks from human eye height)
// /scriptevent ants:cam pull off                 the camera no longer slides in when something is behind it ("on" = it does)
// /scriptevent ants:cam set CLEAR 0.4            change a number of the C block above until the game is closed
addCommand("cam", (player, words) => {
  if (words[0] === "height") {
    player.setDynamicProperty("ants:view_height", Number(words[1]));
    applyView(player);
    tell(player, `Ant camera height is now ${heightOf(player)}`);
  } else if (words[0] === "pull") {
    C.PULL_IN = words[1] === "off" ? 0 : 1;
    for (const p of world.getAllPlayers()) applyView(p);
    tell(player, C.PULL_IN ? "The ant camera slides in when something is behind it." : "The ant camera keeps its distance, whatever is behind it.");
  } else if (words[0] === "set") {
    if (words[1] in C && Number.isFinite(Number(words[2]))) C[words[1]] = Number(words[2]);
    tell(player, `Camera numbers: ${JSON.stringify(C)}`);
  } else if (!setView(player, words[0])) {
    tell(player, "Views: close, ant, far, human");
  }
});

addDebug("camera", (player) => {
  const st = state.get(player.id);
  const v = player.getViewDirection();
  const pivot = pivotOf(player);
  const round = (n) => Math.round(n * 1000) / 1000;
  const radius = st?.radius ?? 0;
  return {
    view: viewOf(player),
    want: VIEWS[viewOf(player)] ?? 0,
    radius,
    preset: st ? PRESET[st.radius] : "",
    room: round(st?.room ?? 0),
    pivot: { x: round(pivot.x), y: round(pivot.y), z: round(pivot.z) },
    // where the camera is: the far end of the stick
    at: { x: round(pivot.x - v.x * radius), y: round(pivot.y - v.y * radius), z: round(pivot.z - v.z * radius) },
    lengths: LENGTHS,
  };
});
