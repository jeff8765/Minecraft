# Shiverpop Valley: the winter park

A second, separate little park beside the water park, with its own land, guests, shop and money. The story: *a giant yeti called Mittens has
slept under the snow for a hundred years, and every winter ride you build wakes him up a little more.* Kind and silly; nothing scary, nothing
that can wreck the park or lose a lot of money.

## The rules
- **How you get it:** the kit **Winter Lodge** ($2500, 4 stars, one per world), on the water park desk's page "Winter park". It goes on a place of
  its own within 160 blocks of the Check-In Desk. The builders flatten a square of 89 x 89 round it and cover it with snow. The first
  Tumble Tube Hill kit and W$100 are free.
- **Winter Bucks (W$)**: winter guests pay them, winter things cost them. No exchange with dollars either way (a big water park would buy out winter
  at once). Robbers of the water park never take them.
- **Snowflakes** (0 to 5) are winter's stars: 1, 20, 50, 80, 115 winter points (fun + beauty, copies count less). Winter things never count for the
  water park's 20 stars. A thing's `stars` field is the snowflakes it needs. Each snowflake also brings the water park 3% more guests.
- Winter things only go inside the snowy square, all others only outside it.
- Winter guests come by themselves (own walk map, own number of guests): the water park loses nobody.

## The numbers (W$; ticket as given, `PAY` does not count)

| key | name | group | price | snowflakes | ticket | fun | beauty | module |
|---|---|---|---|---|---|---|---|---|
| tube_hill | Tumble Tube Hill | rides | 60 | 0 | 2 | 5 | | winter_hills |
| ski_slalom | Ski Lift & Slalom | rides | 1200 | 3 | 7 | 18 | | winter_hills |
| avalanche | Avalanche Express | rides | 6000 | 5 | 15 | 36 | | winter_hills |
| snowman_yard | Build-a-Snowman Yard | rides | 120 | 1 | 3 | 8 | | winter_play |
| curling | Human Curling | rides | 250 | 1 | 4 | 11 | | winter_play |
| snow_globe | Shake-Me Snow Globe | rides | 500 | 2 | 5 | 13 | | winter_play |
| yeti_toss | Yeti Toss | rides | 2500 | 4 | 10 | 24 | | winter_play |
| ice_fishing | Penguin Fishing Holes | rides | 40 | 0 | 2 | 5 | | winter_ice |
| disco_rink | Penguin Disco Rink | rides | 160 | 1 | 3 | 9 | | winter_ice |
| husky_sled | Husky Sled Dash | rides | 800 | 2 | 6 | 15 | | winter_sky |
| snow_flyer | Snowflake Flyer | rides | 1800 | 3 | 8 | 20 | | winter_sky |
| cocoa_cabin | Cocoa Cabin | food | 80 | 0 | 2 | 4 | | winter_town |
| snow_cone | Snow Cone Yeti | food | 350 | 2 | 4 | 7 | | winter_town |
| pancakes | Grandma Penguin's Pancakes (name max 26 letters) | food | 1000 | 3 | 6 | 12 | | winter_town |
| marshmallows | Toasty's Marshmallow Fire | food | 180 | 1 | 3 | 6 | | winter_food |
| gingerbread | Gingerbread Bakery | food | 600 | 2 | 5 | 9 | | winter_food |
| noodles | Dragon Noodle Igloo | food | 1800 | 4 | 8 | 16 | | winter_food |
| singing_pine | Singing Pine | decor | 10 | 0 | | | 2 | winter_town |
| penguin_sign | Penguin Signpost | decor | 20 | 0 | | | 3 | winter_town |
| campfire | Pretend Campfire (guests rest) | decor | 40 | 0 | | | 4 | winter_town |
| snow_cannon | Snow Cannon | decor | 150 | 1 | | | 5 | winter_town |
| ice_dragon | Ice Dragon Statue | decor | 400 | 2 | | | 8 | winter_town |
| aurora_arch | Aurora Arch | decor | 1500 | 4 | | | 14 | winter_town |
| lodge1/2/3 | Winter Lodge / Ski Lodge / Grand Ice Lodge | start | 0 / W$400 / W$2000 (`up`) | | entry 3 / 6 / 10 | | | winter_town |

## Who makes what
- **core** (`tools/park/winter_gen.py` -> `scripts/winter_table.js`, `scripts/winter.js`, and the zone in state / park / grid / guests / build / land / kits /
  desk / hud): money, snowflakes, the square and its snow, guests and their looks, the Lodge's desk page.
- **winter_hills**, **winter_play**, **winter_town**: `tools/park/things/<module>.py`, `tools/park/<module>_models.py`,
  `scripts/brains/<module>.js`, `tools/test_park_<module>.py`, `tools/preview_park_<module>.py`, `ParkAddon/design/<module>.md`.
  winter_town also has the Lodge's three buildings, Mittens, and `scripts/brains/winter_magic.js` (what happens in the valley).

## For whoever writes a module
- `thing(..., zone="winter")`. No other change is needed: on a private copy (`python tools/make_park.py --things starter,<what you need>,winter_x --addon
  _work/park_winter_x`) a winter thing behaves like any other thing until the core knows the zone, so every ride can be made and tested now.
- `scripts/winter.js` (works already): `bucks() addBucks(n) spendBucks(n) W(n)` (W(5) = the words "W$5"), `flakes()` (0..5), `lodge()` (the Lodge's thing),
  `winterSquare()`, `inWinter(pos)`, `winterPlayers()`. Winter guests: `[...allGuests()].filter((g) => inWinter(g.pos))` (guests.js).
  Without a Lodge in the world there is no winter square: `inWinter` is false.
- Never put "$" in a winter text without the W in front.
- Snow is `minecraft:snow` (the full block). No thin snow layers and no plain ice (they melt near lamps): `packed_ice` or `blue_ice`. What moves or
  comes and goes (an avalanche, snow on people, snowballs) is a mob or a particle, never a placed block.
- Ice is slippery for players: no `packed_ice` or `blue_ice` where a player has to stand or walk with care.
- A player always gets off with sneak; one who gets off up high gets Slow Falling. Steering is by looking (left, right, up, down).
- All four turns of a thing must work (`pt`, `at`, `yawOf`). Nothing leaves the thing's own box or changes a block outside it.
- Reading order: `design/water_park.md`, `tools/park/plan.py`, then the module nearest to yours.
