// Steering by looking: the player turns their view left or right (or up and down) and the ride follows. Used by the
// winter rides (brains/winter_hills.js) and Human Curling; any brain may use it. No thing and no table belongs to it.
//
//   side(player, heading)            how far they look to the side of a world yaw, in degrees: - = left, + = right (-180..180)
//   steer(player, heading, opts)     the same as a number -1 (hard left) .. 0 (straight) .. 1 (hard right)
//   lift(player, opts)               -1 (looking down) .. 0 .. 1 (looking up)
//   choose(player, heading, dead)    "left", "right" or "" (straight on)
//   steerBar(value, left, right)     words for the action bar: a little pointer that moves with the player's look
//   new Choice(player, heading)      a question "left or right?": .read() -> "left", "right" or "" so far, .value -1..1 for steerBar
//   new Steer(opts)                  remembers one player's steering and smooths it: .read(player, heading) -> -1..1
//   sideways(yaw)                    { x, z }: one step to the RIGHT of somebody who looks along a world yaw
//   ahead(yaw)                       { x, z }: one step forward along a world yaw
//
// heading: the WORLD yaw that counts as "straight on", e.g. yawOf(th, 90) for a slope that goes down toward the thing's -x.
// opts: { dead: degrees that still count as straight (6), full: degrees for hard over (40) }
//
// What works well (tried on Tumble Tube Hill):
//   * Never turn the mob a player sits on while they steer: their view may turn with it, and then "left" is suddenly
//     somewhere else. Keep its yaw fixed along `heading` and turn its MODEL's bones instead (a property).
//   * Show steerBar now and then (every 4 ticks is plenty): then even a small child sees that looking does something.
const wrap = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const DEG = Math.PI / 180;

function rotationOf(player) {
  try {
    return player.getRotation();
  } catch {
    return undefined;
  }
}

export function side(player, heading) {
  const r = rotationOf(player);
  return r ? wrap(r.y - heading) : 0;
}

const curve = (deg, { dead = 6, full = 40 } = {}) => {
  const d = Math.abs(deg);
  return d <= dead ? 0 : Math.sign(deg) * clamp((d - dead) / (full - dead), 0, 1);
};

export function steer(player, heading, opts) {
  const s = side(player, heading);
  // (looking right behind you is no steering at all)
  return Math.abs(s) > 150 ? 0 : curve(s, opts);
}

export function lift(player, opts) {
  const r = rotationOf(player);
  return r ? curve(-r.x, opts) : 0;
}

export function choose(player, heading, dead = 10) {
  const s = side(player, heading);
  return s < -dead ? "left" : s > dead ? "right" : "";
}

const DOTS = 11;
/** "◄ ─ ─ ● ─ ─ ►": left and right may be words ("§bIce Cave"). */
export function steerBar(value, left = "", right = "") {
  const at = Math.round(((clamp(value, -1, 1) + 1) / 2) * (DOTS - 1));
  let line = "";
  for (let i = 0; i < DOTS; i++) line += i === at ? "§e§l●§r§7" : "-";
  const l = value < -0.05 ? "§e◄§7" : "◄";
  const r = value > 0.05 ? "§e►§r" : "►§r";
  return `${left ? `${left} ` : ""}§7${l}${line}${r}${right ? ` ${right}` : ""}`;
}

export class Steer {
  constructor(opts = {}) {
    this.opts = opts;
    this.ease = opts.ease ?? 0.35; // how fast it follows the look (1 = at once)
    this.value = 0;
  }
  read(player, heading) {
    this.value += (steer(player, heading, this.opts) - this.value) * this.ease;
    if (Math.abs(this.value) < 0.01) this.value = 0;
    return this.value;
  }
}

export const ahead = (yaw) => ({ x: -Math.sin(yaw * DEG), z: Math.cos(yaw * DEG) });
export const sideways = (yaw) => ({ x: -Math.cos(yaw * DEG), z: -Math.sin(yaw * DEG) });

/** "Left or right?" for somebody who may be looking anywhere when the question comes (a train that has just been round a
 * bend): turning the view well to one side counts, and without that, where it points beside the way ahead. */
export class Choice {
  constructor(player, heading, dead = 12) {
    this.player = player;
    this.heading = heading;
    this.dead = dead;
    this.first = side(player, heading);
    this.value = 0;
  }
  read() {
    const s = side(this.player, this.heading);
    const moved = wrap(s - this.first);
    const by = Math.abs(moved) > 2 * this.dead ? moved : Math.abs(s) > 120 ? 0 : s;
    this.value = clamp(by / 45, -1, 1);
    return by < -this.dead ? "left" : by > this.dead ? "right" : "";
  }
}
