// Chat commands for grown-ups and testing (cheats must be on):
//   /scriptevent ants:become bullet        turn yourself into that ant ("human" to turn back)
//   /scriptevent ants:power                use your ant's power right now (no item, no cooldown)
//   /scriptevent ants:guide                open the Ant Guide without the book
// From the server console add a player name at the end:  scriptevent ants:become weaver Steve
import { world, system } from "@minecraft/server";
import { become } from "./morph.js";
import { usePower } from "./abilities.js";
import { openGuide } from "./menu.js";
import { speciesOf, tell } from "./util.js";

const handlers = {};
/** Other files add their own: addCommand("colony", (player, words) => ...). */
export const addCommand = (name, fn) => {
  if (handlers[name]) console.warn(`[ants] two commands are called "${name}"`);
  handlers[name] = fn;
};

addCommand("become", (player, words) => {
  if (!become(player, words[0] ?? "human")) tell(player, `§cNo ant called "${words[0]}".`);
});
addCommand("power", (player) => {
  const sp = speciesOf(player);
  if (sp) usePower(player, sp.key);
});
addCommand("guide", (player) => openGuide(player).catch(() => {}));

// ---- for tests: /scriptevent ants:debug dump [player]  prints everything the scripts know about
// a player as one JSON line on the server console. Other files add their part with addDebug.
const debugParts = {};
/** addDebug("colony", (player) => ({...}))  - the object shows up under that name in the dump. */
export const addDebug = (name, fn) => (debugParts[name] = fn);
const debugCommands = {};
/** addDebugCommand("fast", (player, words) => ...)  ->  /scriptevent ants:debug fast ... */
export const addDebugCommand = (name, fn) => {
  // (two files with the same name: the later one would quietly replace the first, as "rset" once did)
  if (debugCommands[name]) console.warn(`[ants] two debug commands are called "${name}"`);
  debugCommands[name] = fn;
};

addCommand("debug", (player, words) => {
  if (words[0] !== "dump") {
    debugCommands[words[0]]?.(player, words.slice(1));
    return;
  }
  const out = { name: player.name, type: speciesOf(player)?.key ?? "human" };
  for (const [name, fn] of Object.entries(debugParts)) {
    try {
      out[name] = fn(player);
    } catch (e) {
      out[name] = `ERROR ${e}`;
    }
  }
  // (letters like § and ★ don't survive the server console, so they are written as \uXXXX)
  console.warn("@@= " + JSON.stringify(out).replace(/[\u0080-\uffff]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0")));
  console.warn("@@END");
});

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (!ev.id.startsWith("ants:")) return;
  const fn = handlers[ev.id.slice(5)];
  if (!fn) return;
  const words = ev.message.trim().split(/\s+/).filter(Boolean);
  let player = ev.sourceEntity?.typeId === "minecraft:player" ? ev.sourceEntity : undefined;
  if (!player && words.length) {
    // console / command block: the last word may name the player
    const named = world.getAllPlayers().find((p) => p.name === words[words.length - 1]);
    if (named) {
      player = named;
      words.pop();
    }
  }
  player ??= world.getAllPlayers()[0];
  if (!player) return;
  try {
    fn(player, words);
  } catch (e) {
    console.warn(`[ants] command ${ev.id} failed: ${e}`);
  }
});
