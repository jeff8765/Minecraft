# More warm food

Three more food places for Shiverpop Valley ([winter.md](winter.md)), asked for on 2026-12-23 ("add more rides and food stands to the winter park").
Pictures: `winter_food_mobs.png`, `winter_food_plans.png`, `winter_food_icons.png` (`python tools/preview_park_winter_food.py`).
Test: `tools/test_park_winter_food.py` (the plain part is `test_park_winter_town.py`'s).

| key | name | size | W$ | snowflakes | ticket | fun | cook |
|---|---|---|---|---|---|---|---|
| marshmallows | Toasty's Marshmallow Fire | 9 x 9 | 180 | 1 | 3 | 6 | Toasty, a marshmallow with a scarf |
| gingerbread | Gingerbread Bakery | 11 x 11 | 600 | 2 | 5 | 9 | Ginger, a gingerbread woman |
| noodles | Dragon Noodle Igloo | 11 x 11 | 1800 | 4 | 8 | 16 | Puff, a little ice dragon who blows fire under the pot |

- Module `winter_food` needs `winter_town`: guests are served by its brain "snack". A place may bring its own words (`words`) and treat names
  (`names`); `foodMenus[def.menu]` in `brains/winter_town.js` is what a tap on the counter does (`brains/winter_food.js` adds "toast" and "noodles").
- **Toasting** (`TOAST` in `things/winter_food.py`): tap the fire, the bar above the hotbar goes white, GOLDEN (3.5 to 6 s, a chime), black.
  Tap again to pull it out. Left alone, Toasty pulls it out black after 8.5 s. Golden ones in a row are counted; five are told to everybody.
- **Gingerbread**: a man, a star, a heart in turn.
- **Noodles**: a menu of three; after the DRAGON bowl a player breathes pretend fire for 30 s (`FIERY`): particles only, it hurts and burns nothing.
- Everything a player takes is free, as at the other food places. The fires are `park:toast_fire`, blocks that only glow.

Not seen in the real game yet: the cooks moving, the bar while toasting on a tablet, the fire breath, the sounds.
