// Moving the park's people. A guest (guests.js) is a mob the script moves itself: it has no game brain.
//   g.e     the mob          g.pos, g.yaw    where it is and which way it looks (sent to the game by flush)
//   g.pose  its pose's name (park_table.js POSES)
import { system } from "@minecraft/server";
import { PARK, POSES } from "./park_table.js";

export function setPose(g, name) {
  if (g.pose === name) return;
  g.pose = name;
  try {
    g.e.setProperty("bounce:pose", POSES[name] ?? 0);
  } catch {}
}

/** Words over a guest's head for a little while. */
export function say(g, text, seconds = PARK.SAY) {
  g.sayUntil = system.currentTick + Math.round(seconds * 20);
  g.said = text;
  try {
    g.e.nameTag = text;
  } catch {}
}
export const isSaying = (g) => (g.sayUntil ?? 0) > system.currentTick;
/** Take the words away when their time is up (called every tick). */
export function hush(g) {
  if (g.sayUntil && g.sayUntil <= system.currentTick) {
    g.sayUntil = 0;
    try {
      g.e.nameTag = "";
    } catch {}
  }
}

/** Put a guest somewhere at once. */
export function place(g, pos, yaw) {
  g.pos = { x: pos.x, y: pos.y, z: pos.z };
  if (yaw !== undefined) g.yaw = yaw;
  g.moved = true;
}
export function face(g, yaw) {
  if (g.yaw === yaw) return;
  g.yaw = yaw;
  g.moved = true;
}
/** The yaw that looks from one point to another (0 = +z, 90 = -x). */
export const yawTo = (from, to) => (Math.atan2(-(to.x - from.x), to.z - from.z) * 180) / Math.PI;

/** Move a guest toward a point at `speed` blocks a second, looking where it goes. -> true when it is there */
export function glide(g, to, speed = PARK.GLIDE) {
  const dx = to.x - g.pos.x;
  const dy = to.y - g.pos.y;
  const dz = to.z - g.pos.z;
  const d = Math.sqrt(dx * dx + dy * dy + dz * dz);
  const step = speed / 20;
  if (dx * dx + dz * dz > 0.0004) g.yaw = yawTo(g.pos, to);
  g.moved = true;
  if (d <= step) {
    g.pos = { x: to.x, y: to.y, z: to.z };
    return true;
  }
  const k = step / d;
  g.pos = { x: g.pos.x + dx * k, y: g.pos.y + dy * k, z: g.pos.z + dz * k };
  return false;
}

/** Send a guest's place to the game. -> false if the mob is gone */
export function flush(g) {
  if (!g.moved) return true;
  g.moved = false;
  try {
    g.e.teleport(g.pos, { rotation: { x: 0, y: g.yaw } });
    return true;
  } catch {
    return false;
  }
}
