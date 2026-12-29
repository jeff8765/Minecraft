# The Cafeteria (Water Park)

One food place with three levels. You buy the **Cafeteria** in the shop (Food page). On its page, "Make it better"
turns it into the **Big Cafeteria** and then the **Food Court**. Each level is built round the same entrance square.

| level | key | price | ticket | fun | beauty | guests at once (= seats) | size | counters | helpers | tables |
|---|---|---|---|---|---|---|---|---|---|---|
| Cafeteria | `cafeteria1` | $300 | $4 | 8 | 0 | 4 | 7 x 7 | pizza, fries, soda | 1 | 2 |
| Big Cafeteria | `cafeteria2` | +$1200 | $6 | 12 | 0 | 8 | 11 x 9 | pizza, burgers, fries, soda | 2 | 4 |
| Food Court | `cafeteria3` | +$2500 | $8 | 18 | 4 | 16 | 15 x 13 | pizza, burgers, sundaes, fries, soda | 3 | 8 |

All three have `food=True`, so a hungry guest is fed there. The numbers are in `LEVELS` at the top of
`tools/park/things/cafeteria.py`. The Food Court has 8 tables, which makes 16 seats. The brief asked for "seven or
more tables, cap 14", and cap is always the number of seats.

## The add-ons (all other food and drink)
Asked for by the son: no separate food stands, everything is an add-on of the Cafeteria. `ADDONS` in `things/cafeteria.py`: Lemonade Bar,
Ice Cream Bar, Hot Dog Stand (hot dogs only), Popcorn Bar, Snack Shack (chips and cotton candy), Dessert Bar, Smoothie Bar, Donut Bar.
Each is a wing 3 or 4 wide on the left or the right ("l", "r") with its own counters and a giant treat on the roof.

* A cafeteria in the park keeps `th.adds = [["hot_dogs", "r"], ...]`. `state.js` `defOf(th)` gives the plan of the level WITH its wings:
  `addons.js` does the same sums as Python's `compose()` (the test compares the two). Each wing adds 1 to the ticket (before `PAY`) and its fun.
* Buying: `desk.js` (`buyAddon`, the shop's Food page and the Cafeteria's page). It picks the side with room; the cafeteria is rebuilt with
  the wing (`rebuildAs`). A better level keeps the wings. Packing up gives the add-ons' dollars back.
* `REV`: a cafeteria built from an older plan (before fries and soda) is rebuilt by itself when the park wakes up (`kits.js`).
* The old stands are group "start" with `retired=`: not sold, existing ones keep working, packing one up gives dollars instead of a kit.
* Debug: `addon <id> <key> [any]` (any: whatever the stars), `oldplan <id>` (pretend it is from an older plan). Test: part `d`.

## What each level looks like
- **Cafeteria**: a yellow-and-white checked floor and an orange-and-white striped roof on two white pillars. White
  walls at the back. A quartz serving counter holds a pizza counter in the middle, a lantern stands at each end, and a
  "CAFE / Hot pizza!" sign hangs on the back wall. Two tables with red-and-white checked cloths have an oak chair in
  front and behind each.
- **Big Cafeteria**: a light-blue-and-white tiled floor. Side walls have a strip of glass windows, and the back wall
  is cyan with a white stripe. A light-blue striped roof covers it all. A longer counter holds pizza and burgers, with
  "PIZZA" and "BURGERS" signs and a helper behind each. Four tables have birch chairs, with lanterns hanging over the
  tables. There is a flowering azalea by the door.
- **Food Court**: an open court with a cyan border. Three food stalls stand side by side at the back, each in its own
  colour with its own striped awning and sign: red PIZZA, yellow BURGERS, pink SUNDAES. Eight tables have acacia
  chairs, each under a sun umbrella (fence pole, wool canopy in red, yellow, light blue or lime). Flowering azaleas
  stand between the stalls, at the sides and at the front corner.
- The `park:ride_sign` is always at the front-left corner (0, 1, 0).
- Pictures: `ParkAddon/design/cafeteria_preview.png` (`python tools/preview_park_cafeteria.py`). Each level is shown
  whole and with the roof off (seats, queue spots and helpers marked), with its kit picture. The last row shows the
  block models and the treats.

## How guests use it (brain "cafeteria", `scripts/brains/cafeteria.js`)
1. A guest is given a free seat as it comes in. cap = seats, so there is always one.
2. It walks in along the free front row (z 0) to the counter with the shortest queue. Then it walks up that
   counter's column and waits its turn (pose "look", facing the counter).
3. At the front it orders (pose "point", `order` ticks). The core took the ticket when the go started.
4. It walks along the row in front of the counters to its table's aisle (`seats[i].aisle`), down the aisle, and onto
   the chair.
5. It sits and eats for `time` seconds (pose "munch", the core's seated eating pose; plain "sit" if a core lacks it),
   with a little look round now and then. Then it says "Yum!" and stands up happy.
6. It walks back out along the aisle and the front row to the entrance.

Walking lines are kept free in every plan: the front row, each counter's column, the row in front of the counters
and an aisle beside every table.

**The player:** tapping a counter gives that counter's treat for free: a **Slice of Pizza** (food 4), a **Burger**
(food 6) or an **Ice Cream Sundae** (food 3). They are all edible, even when not hungry. Sneak and tap to see the
page, where "Make it better" is. Tapping a table opens the page too.

## Files
- `tools/park/things/cafeteria.py`: the three levels, kit pictures and prices (`LEVELS`).
- `tools/park/cafeteria_models.py`: the Pizza, Burger and Sundae Counter blocks, the Café Table, and the three treat
  items. It uses a few painters from `pools_models.py`.
- `ParkAddon/behavior_pack/scripts/brains/cafeteria.js`: the guests' brain and the treats.
- `tools/test_park_cafeteria.py` (parts a / b / c / all) and `tools/preview_park_cafeteria.py`.

## Test commands
- `cafe <id>`: the guests there now, as [phase, x, y, z in its own squares, pose, seat, counter, place in queue].
  Also the queue lengths, seats taken, the pose used for eating, and a log (n, queued, ordered, sat, yum, back,
  fed, most seated at once, seats used).
- `cafehungry`: make up to 4 guests who are walking about hungry. `cafehungry ?`: are they still hungry?
- The core's `upgrade <id>` makes a thing one level better.

## Not seen in the real game (only on the test server)
- How the counter and table models, the treat icons and the munch pose look on screen. The models were only drawn
  in the preview.
- Whether the umbrellas and roofs leave enough headroom to look right with real guests.
- The "Make it better" page and button. The tests use the `upgrade` debug command.

## Something in the way (2026-12-28)

Asked for by the family: a cafeteria is hard to make bigger once the park stands round it. `build.js` `makeRoom()` finds which of the park's things
have to go (it asks `canPlace` again and again, each time without the thing that was in the way); the page lists them (`desk.js` `roomFacts`) and its button
becomes "Pack up and build!". The things go back into their kits, then the building is made better. Nothing is packed up if the dollars are not
enough, or if something is in the way that is not ours (a player's own blocks, the Check-In Station). It works for every building with levels and for
the add-ons (the side where the least is in the way). Tests: `tools/test_bounce.py --part room`; debug `room <id>`, `upgrade <id> clear`, `addon <id> <key> any clear`.
