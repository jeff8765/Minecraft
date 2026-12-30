// What some tubes do besides looking nice (rooms.py, TUBES): `zoom` = whoever is inside is that many times as fast, `notes` = every step plays a
// note, `fx` = every step makes a little particle. (`wash`: hamsters.js) They work for hamsters and for players.
import { system, world } from "@minecraft/server";
import { OW, sound, particle } from "./util.js";
import { TUBE, awake, tubeHere } from "./build.js";
import { addDebugCommand, reply } from "./commands.js";

const TUNE = [1, 1.122, 1.26, 1.498, 1.682]; // (these five sound nice in any order)
export const played = { notes: 0, fx: 0 }; // (for the tests)

/** Somebody is at `pos` in a tube of this kind. who: remembers the last step. */
export function passing(who, pos, key, loud = 0.35) {
  const kind = TUBE[key];
  if (!kind.notes && !kind.fx) return;
  const [x, y, z] = [Math.floor(pos.x), Math.floor(pos.y * 2), Math.floor(pos.z)];
  const at = `${x} ${y} ${z}`;
  if (who.tubeStep === at) return;
  who.tubeStep = at;
  if (kind.notes) sound(OW(), "note.harp", pos, { volume: loud, pitch: TUNE[Math.abs(x + y + z) % TUNE.length] }), played.notes++;
  if (kind.fx) particle(OW(), kind.fx, { x: pos.x, y: pos.y + 0.9, z: pos.z }), played.fx++;
}

const steps = new Map(); // player id -> { tubeStep }
system.runInterval(() => {
  if (!awake()) return;
  for (const p of world.getAllPlayers()) {
    try {
      const t = p.dimension.id === "minecraft:overworld" && tubeHere(p.location);
      if (!t) {
        steps.delete(p.id);
        continue;
      }
      if (!steps.has(p.id)) steps.set(p.id, {});
      passing(steps.get(p.id), p.location, t.kind, 0.7);
      const zoom = TUBE[t.kind].zoom;
      if (zoom) p.addEffect("speed", 15, { amplifier: Math.round(zoom * 2) - 1, showParticles: false }); // (20 percent a level)
    } catch {}
  }
}, 3);

addDebugCommand("tubehere", (player, w) => reply(tubeHere({ x: Number(w[0]), y: Number(w[1]), z: Number(w[2]) })?.kind ?? null));
addDebugCommand("played", () => reply(played));
