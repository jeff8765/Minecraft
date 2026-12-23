# The winter town

The Lodge with Mittens' bed, three food places, six decorations, and the things that happen in Shiverpop Valley. Numbers: `design/winter.md`.
Pictures: `winter_town_mittens.png`, `_face`, `_mobs`, `_blocks`, `_aurora`, `_icons`, `_plans` (all drawn by `tools/preview_park_winter_town.py`).

| file | what |
|---|---|
| `tools/park/things/winter_town.py` | the plans, the paths of the food places, Mittens' places and stroll (`mittens`), effects (`town`) |
| `tools/park/winter_town_models.py` | mobs (`MOBS`), block models, particles `park:town_*`, kit and treat pictures |
| `scripts/brains/winter_town.js` | Mittens, brain "lodge" (snowball pile), brain "snack" (food), the Singing Pine, effects |
| `scripts/brains/winter_magic.js` | snow and breath, snowball fights, the Snowman Who Isn't, the Runaway Snowball |
| `tools/test_park_winter_town.py` | parts `lodge things mittens fight snowman ball` |

## The Lodge and Mittens
- lodge1 15 x 13, lodge2 19 x 15, lodge3 23 x 17, same entrance square. On the left the house with the desk (`park:lodge_desk`), a penguin clerk, a
  fireplace of `park:pretend_fire` (glows, does not burn) and the snowball pile; on the right Mittens' bed in a heap of snow.
- Mittens is one mob, `park:mittens`, moved by the script. `park:stage` = snowflakes: 0 snoring hill, 1 one eye open, 2 sits up and waves, 3 dances
  beside his bed, 4 bows and chats, 5 carries a player. `park:do` = 0 nothing, 1 bow, 2 walk, 3 sneeze, 4 giggle.
- The ride: once round `mittens.stroll`; the plan is refused if anything stands within 1.15 blocks of that walk (`stroll_check`). For longer walks:
  `setStroll(() => [world points])`.
- Guests who pass look at him; from the entrance square some walk in to him (`mittens.admire`).

## Food
Brain "snack": a guest walks in, orders at one of two counter spots (`orders`), takes the treat to a place of their own (`eats`, some on log seats). Four to
six at once. Cocoa Cabin opens a menu with three toppings; the Snow Cone bar gives red, yellow, blue in turn (after a blue one your breath sparkles
for 90 seconds); Grandma Penguin's pancake always lands on her head.

## The magic (numbers in `K`, winter_magic.js)
Only while a player is on the snowy square. One big thing at a time. No block is ever changed, nothing hurts.
- **Snow**: particles round each player, not under a roof. **Breath** from players and a few guests near them.
- **Snowballs**: a hit guest giggles, wears snow on the head for 35 s (`park:hat` 3 of the guests) and throws one back. W$1 a hit, 20 a day.
- **The Snowman Who Isn't** (every 200 to 340 s, from the first snowflake, if there are W$10): walks to the Lodge only while no player looks within 60 degrees and
  44 blocks. Snowball or tap: W$15. If he gets there he takes a tenth, at most W$50, and runs; catch him and it comes back. If the game is
  closed meanwhile it comes back too (`state().winter.held`).
- **The Runaway Snowball** (every 260 to 420 s): Mittens sneezes, a horn, and a snowball 3.8 blocks big rolls from guest to guest (at most 8, at most 34 s), then
  POOF, W$5 each. It rolls only where the walk map has a free square on every side (`makeRoom`), so between buildings, never over them.

## Trying things
`/scriptevent park:debug ...`: `stage 0`..`stage 5` / `stage off`, `mittens` (tap him), `mittens ride`, `mittens sneeze`, `snowman [steps]`, `snowball`, `cocoa 0..2`,
`magicpause` / `magicpause off` (nothing / everything comes by itself).
