// Where the Endstone Mountains are. WRITTEN BY tools/make_mountains.py - change the numbers there, not here.
// The End is cut into big squares; each square may have one mountain range near its middle.
// This is the same sum the world generator uses (behavior_pack/feature_rules/end_mountain_rule.json),
// so the End Finder knows where the mountains are without having to search for them.
const CELL = 320, SHIFT = 72;
const mod = (n, m) => ((n % m) + m) % m;

// The middle of the mountain range in big square (ci, cj), or undefined if that square has none.
export function mountainInCell(ci, cj) {
  const a = mod(ci, 512), b = mod(cj, 512);
  const h1 = (a * 193 + b * 389 + 94) % 509;
  const h2 = (h1 * h1 + a * 53 + b * 29) % 499;
  const h3 = (h2 * h2 + h1 * 11 + 5) % 487;
  const h4 = (h3 * h3 + h2 * 3 + 7) % 479;
  if (h3 >= 365) return undefined;
  const lng = (h2 % 81) - 40, sht = (h4 % 17) - 8;
  const x = ci * CELL + SHIFT + CELL / 2 + (h1 % 2 ? lng : sht);
  const z = cj * CELL + SHIFT + CELL / 2 + (h1 % 2 ? sht : lng);
  if (Math.abs(x) <= 760 && Math.abs(z) <= 760) return undefined; // not near the dragon island
  return { x, z };
}

// The middles of the mountain ranges around (x, z), nearest first.
export function mountainsNear(x, z, squares = 3) {
  const ci = Math.floor((x - SHIFT) / CELL), cj = Math.floor((z - SHIFT) / CELL);
  const found = [];
  for (let i = ci - squares; i <= ci + squares; i++)
    for (let j = cj - squares; j <= cj + squares; j++) {
      const m = mountainInCell(i, j);
      if (m) found.push(m);
    }
  return found.sort((p, q) => Math.hypot(p.x - x, p.z - z) - Math.hypot(q.x - x, q.z - z));
}
