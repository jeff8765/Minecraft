// Chat commands for grown-ups and testing (cheats must be on):
//   /scriptevent park:money 500            give the park 500 dollars
//   /scriptevent park:kit sprinkler        give yourself a kit
//   /scriptevent park:guide                open the Park Guide
// From the server console add a player name at the end:  scriptevent park:money 500 Steve
import { world, system } from "@minecraft/server";

const handlers = {};
/** Other files add their own: addCommand("kit", (player, words) => ...). */
export const addCommand = (name, fn) => {
  if (handlers[name]) console.warn(`[park] two commands are called "${name}"`);
  handlers[name] = fn;
};

// ---- for tests: /scriptevent park:debug dump [player]  prints everything the scripts know as one JSON line
// on the server console. Other files add their part with addDebug.
const debugParts = {};
/** addDebug("things", (player) => ({...}))  - the object shows up under that name in the dump. */
export const addDebug = (name, fn) => (debugParts[name] = fn);
const debugCommands = {};
/** addDebugCommand("fast", (player, words) => ...)  ->  /scriptevent park:debug fast ... */
export const addDebugCommand = (name, fn) => {
  if (debugCommands[name]) console.warn(`[park] two debug commands are called "${name}"`);
  debugCommands[name] = fn;
};

/** Print a value for a test (the console mangles non-ASCII letters, so they are written as \uXXXX). */
export function reply(value) {
  console.warn("@@= " + JSON.stringify(value ?? null).replace(/[\u0080-￿]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0")));
  console.warn("@@END");
}

addCommand("debug", (player, words) => {
  if (words[0] !== "dump") {
    const fn = debugCommands[words[0]];
    if (!fn) console.warn(`[park] no debug command "${words[0]}"`);
    else fn(player, words.slice(1));
    return;
  }
  const out = { name: player?.name ?? null };
  for (const [name, fn] of Object.entries(debugParts)) {
    try {
      out[name] = fn(player);
    } catch (e) {
      out[name] = `ERROR ${e}`;
    }
  }
  reply(out);
});

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (!ev.id.startsWith("park:")) return;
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
  try {
    fn(player, words);
  } catch (e) {
    console.warn(`[park] command ${ev.id} failed: ${e}`);
  }
});
