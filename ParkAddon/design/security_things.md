# Safety things (module `security`)

The family asked for criminals who try to break in, defences that stop them, an X-ray machine that catches sneaks
with swords, axes and stink bombs, and an upgradable main entrance. This module is the CONTENT: the things, their
plans, Rex the guard dog, kit pictures, shop words. What they DO (robbers, catching, sneaks, the X-ray, guests coming
in through the gate) is the core's `scripts/security.js`.

Files: `tools/park/things/security.py` (the things), `tools/park/security_models.py` (the dog and four blocks),
`tools/test_park_security.py` (test), `tools/preview_park_security.py` -> `security_preview.png` (pictures).

## The things

All have brain `none`. The fields in CAPITALS are read by `security.js`.

| Key | Name | Page | Price | Stars | Size | High | Beauty | Fields |
|---|---|---|---|---|---|---|---|---|
| `guard_dog` | Guard Dog | safety | $150 | 0 | 3 x 3 | 4 | 1 | GUARD radius 8, rest 15, mob 0 |
| `guard_post` | Security Guard | safety | $500 | 1 | 3 x 3 | 5 | 1 | GUARD radius 14, rest 10, mob 0 |
| `watch_tower` | Watch Tower | safety | $1200 | 3 | 3 x 3 | 9 | 2 | GUARD radius 24, rest 8, mob 0 |
| `xray` | X-ray Machine | safety | $1500 | 3 | 5 x 3 | 5 | 1 | XRAY light (2.5, 4.5, 1.5); ONLY "xray" |
| `gate1` | Park Gate | safety | $200 | 0 | 7 x 2 | 6 | 4 | GATE level 1, more 1.1; ONLY "gate"; up gate2 $800 |
| `gate2` | Grand Gate | start | (up $800) | | 11 x 3 | 8 | 9 | GATE level 2, more 1.2; ONLY "gate"; up gate3 $2200 |
| `gate3` | Royal Gate | start | (up $2200) | | 15 x 3 | 10 | 15 | GATE level 3, more 1.35; ONLY "gate"; GUARD radius 12, rest 10, mob 0 |

* **Guard Dog**: a kennel with a red roof and a REX sign, a fenced yard open at the front, a red bowl with a bone.
  Rex (`park:guard_dog`) sits in front of his door.
* **Security Guard**: a blue and white booth with a window, a SECURITY sign, a flat roof with a lantern; a guard
  (`park:staff`, `GUARD_LOOK`) in front of it.
* **Watch Tower**: four legs and a middle post with a ladder, a platform at y 4 with a railing, the guard standing on
  it (y 5), a searchlight at the front corner, a red and white roof, a yellow flag.
* **X-ray Machine**: a belt across the middle row through a grey scanner, the screen (`park:xray_screen`, a green
  X-ray picture of a bag) on the front, the red lamp (`park:xray_lamp`) on top, a barrel at the front left, the
  guard at the front right (mobs[0]). XRAY.light is the middle of the lamp block.
* **The gates.** Guests walk through the middle (`walk`: gate1 x 3, gate2 x 5, gate3 x 6..8) from the
  front row to the back; the entrance square is the default (w // 2, -1), the square behind the opening
  (w // 2, d) is outside the plan. The Park Gate is wooden (two log posts, a WATER PARK board, flags, short fences);
  the Grand Gate has quartz pillars, a blue and white arch, lanterns, iron-bar turnstiles beside the way in, fences
  and flower boxes; the Royal Gate has two quartz towers with flags and glowing windows, an arch in the park's
  colours, a fountain bowl each side (fountain particles) and a guard in front of each tower (the first catches).

## Rex, the guard dog (`park:guard_dog`)

Family `park_dog`, `mob`; no gravity, no collision, can't be hurt or pushed, persistent (the park's script-moved
mob recipe, `waterpark_gen._mob`). Int property `park:pose`: 0 sitting (tail wagging, a look round every few seconds,
panting), 1 running (a gallop, ears flapping back), 2 barking (standing, head up, the mouth opening once every 0.6 s).
An animation controller switches on the property. Name: "Guard Dog". Pictures: `security_preview.png`.

## Two things learned

* Every gate level keeps all its blocks inside its own footprint (no `over`). The core's `canPlace` for an upgrade
  only ignores the OLD level's blocks inside its footprint, so an old level's sign hanging over the entrance or the
  back counts as "Something is in the way" and the upgrade is refused (seen in the test).
* Grass under a solid block turns to dirt, and packing up only puts the ground back under a thing whose plan has a
  floor (a box at y 0). Every safety thing has a paved floor so the grass comes back.

## Tested (`python tools/test_park_security.py`, 2026-12-20: 227/227)

The table carries the fields as given and every kit has its picture; every thing is built as planned at four turns;
its mobs are there once, where the plan says, facing out of the front, guards in uniform, Rex sitting; Rex's three
poses can be set, he can't be hurt; each gate level has a guest-sized way through at every turn; a second gate and
a second X-ray Machine are refused; gate1 -> gate2 -> gate3 at all four turns costs its price, keeps the entrance
square and turn, leaves nothing of the old level, has two guards (not doubled), no level after 3; a restart keeps
everything and doubles no mob; packing up leaves no block or mob, puts the grass back and gives the kit (the Royal
Gate's for the gate); no content-log errors.

## Not seen in the real game yet

* Rex's model, skin and the three animations (pictures only), and how the blend between poses looks.
* The four little blocks (bowl, X-ray screen, red lamp, searchlight), the kit icons, the wall signs' words.
* Whether the guard on the Watch Tower is easy to see from the ground, and the gates' looks at full size.
