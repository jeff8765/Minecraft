# The Fish Restaurant

The idea (in the son's words): *"A fish restaurant with some mini games to make food, and customers that come to
eat. For a fish sandwich you can use a masher to flatten the fish, use a shredder to peel the fish by dragging the
mouse in a certain way. Then a spatula to flip the fish, then add bread."*

## How to play
1. **Buy it at the Shack Desk**: *Fish Restaurant*, 400 Sand Dollars. It is built next to the shack: an open deck
   under a red-and-white awning, off the deck's sea-side corner (walk round the cabin to the back of the deck and
   through the gap in the railing). Four tables with two chairs each, and along the far edge the kitchen.
2. **Take the tools**: tap the **Kitchen Rack**. You get the Fish Masher, the Fish Shredder, the Spatula and the
   Soup Ladle (free; tap again if you lose one).
3. **Flip the sign to OPEN** (the Restaurant Sign by the way in). Customers walk in from the land, sit down and
   order: you see what they want and three hearts over their head. The hearts are their patience.
4. **Cook it** (see below), then **tap the customer** with their dish in your bag. They eat, pay, and go.
5. Flip the sign to CLOSED when you have had enough; it also closes by itself when nobody is near.

Any fish or sea creature you caught can be cooked. A fish that sells for more makes a dish that pays more.

### The three dishes
| Dish | How | Pays |
| --- | --- | --- |
| **Fish Sandwich** | Cutting Board: mash, peel. Fish Grill: flip, take off. Sandwich Board: add the bread. | 15 + 2 x the fish's price |
| **Grilled Fish** | Cutting Board: peel (don't mash). Fish Grill: flip, take off. | 8 + 1.5 x the fish's price |
| **Fish Soup** | Cutting Board: peel (don't mash). Soup Pot: stir. | 10 + 1.5 x the fish's price |

### The cooking games
- **Cutting Board - put a fish on it.** Tap the board holding a fish; or tap it with anything else and choose one
  from the menu (cheapest first).
- **Mash (Fish Masher).** A meter swings left and right at the bottom of the screen. Tap the fish when the white
  bar is in the **green**: SPLAT, a lot flatter. Yellow: a bit flatter. Red: a little. Three to five hits make it
  flat as a pancake.
- **Peel (Fish Shredder) - "dragging the mouse".** Tap the fish. A green sparkle shows one end of the fish: put
  your crosshair there, then **drag it across the fish** to the other end. One strip of skin comes off. The next
  stroke goes back the other way, the third like the first. If the crosshair slips off the board half-way, that
  stroke starts again.
  A mashed and peeled fish is a **Fish Patty**; a fish peeled without mashing is a **Peeled Fish**.
- **Grill (Spatula).** Tap the Fish Grill: the patty (or the peeled fish) goes on. A bar fills up; when it says
  **FLIP IT NOW**, tap with the Spatula - it jumps and turns over, golden. When the other side is done: **TAKE IT
  OFF NOW**, tap again. Too early is not allowed ("not yet"); a little early is all right; too late and it burns.
  Burnt food is still food - it just gets fewer stars.
- **Bread (Sandwich Board).** Tap it: the bottom bun and the patty are on the plate, and the top bun slides from
  side to side above. Tap again to drop it - best right over the middle.
- **Stir (Soup Ladle).** Tap the Soup Pot holding the ladle: the peeled fish goes in. Now move your crosshair
  **round and round the pot**, four times. Quicker is better.

### Stars and pay
Every step gives a score. Their average makes **one, two or three stars**, shown on the dish in your bag.
- three stars pay a quarter more, one star a fifth less;
- every heart the customer still has adds a tip of 10%;
- a customer with no hearts left gets up and goes. Nothing else happens - and you keep the dish for the next one.

Three-star customers cheer; one-star customers grumble (and still pay).

## Why it works the way it does
- **Scripts can't see the mouse** - no clicks held down, no pointer. They CAN see where a player looks. So
  "dragging" is the crosshair moving over the top of a block: every tick the script works out where the line from
  your eyes hits the board (`lookPoint`), and follows that. It works with a mouse, a controller or a finger.
- **The food on a station is a little mob** (`ocean:kitchen_food`) that the script puts on the block and dresses up
  (how flat, how many strips peeled, how cooked, where the bun is). The blocks themselves never change.
- **A dish remembers how it was made**: the item carries the fish's name and the score of every step. That is why
  food items don't stack.
- **Customers are moved by the script**, like the hired workers: a path over the shack's own floor from where the
  bridge meets the land, round the cabin, into the restaurant, to the square beside their chair.
- **Nothing about a meal is saved.** After the world is closed and opened again the kitchen is empty, the customers
  are gone and the sign says CLOSED. What the restaurant has earned is remembered.
- The restaurant is built where the plan says even if something is in the way there (it was added after worlds
  already had a shack, so the place is not checked when the shack's site is chosen). On the family's world the
  place is open water.

## Numbers you might want to change
All in `tools/ocean/restaurant_gen.py` (then `python tools/make_ocean.py` and deploy):

| What | Where | Now |
| --- | --- | --- |
| The price | `tools/ocean/upgrades.py` `restaurant` | 200 |
| Customers at once | `R["MOST"]` | 3 (there are 8 chairs) |
| Time between customers | `R["EVERY"]` | 20 to 40 s |
| Patience | `R["PATIENCE"]` | 200 s (a heart every 67 s) |
| What dishes pay, how often they are ordered | `DISHES` (`base`, `times`, `weight`) | see the table above; 5 : 3 : 3 |
| Stars | `R["STARS"]`, `R["STAR_PAY"]` | under 0.55 one star, under 0.8 two; x0.8, x1, x1.25 |
| Tip | `R["TIP"]` | 10% a heart |
| Mashing meter | `R["MASH_SWING"]`, `MASH_GREEN`, `MASH_OK`, `MASH_STEP` | 1.6 s there and back; green is the middle 28% |
| Peeling | `R["PEEL_STRIPS"]`, `PEEL_ENDS`, `PEEL_SLIP` | 3 strokes; a slip costs 0.2 |
| Grilling | `R["COOK"]`, `R["WINDOW"]` | 6 s a side, then 5 s before it burns |
| The bun | `R["BUN_SWING"]` | 1.8 s there and back |
| Stirring | `R["STIR_TURNS"]`, `STIR_FAST`, `STIR_SLOW` | 4 turns; 8 s or less is perfect |
| What customers say | `SAYS` | |
| The building | `tools/ocean/shack.py` `RESTAURANT`, `SEATS`, `STATIONS` | |
| How things look | `tools/ocean/restaurant_models.py` | |

## Tested (`tools/test_ocean_restaurant.py`)
Last run: **74/74 passed** (about 4.5 minutes, server `server_villages`): a simulated player cooks every dish and
serves customers on a test sea. What it checks:
- **The upgrade**: nothing without it; it costs what the table says; every station, the sign, the chairs, tables,
  awning and the gap in the railing are where the plan says, the stations' fronts toward the cook.
- **Kitchen Rack**: four tools, once.
- **Cutting Board**: a fish from your hand (one is used); you see it on the board in its own colour; hits outside
  the green flatten a little, hits in the green a lot, never flatter than flat; no peeling while half mashed; the
  script sees where the cook looks; a stroke starts at the end of the fish, a slip starts it again, three strokes
  there-back-there peel it; mashed + peeled = Fish Patty, only peeled = Peeled Fish; the menu when your hand holds
  no fish; breaking the board takes the fish with it.
- **Fish Grill**: takes the patty before a peeled fish; flipping at once and tapping without the Spatula are
  refused; flip (it turns golden), take off; left too long it burns and still comes off as food.
- **Sandwich Board**: the bun floats, a tap drops it, the sandwich is in your bag; nothing without a patty.
- **Soup Pot**: needs the ladle and a peeled fish; looking at the middle is not stirring; the crosshair going
  round the pot is; four turns make the soup.
- **Customers**: the sign by a real tap (OPEN, CLOSED); a customer appears where the bridge meets the land, walks
  in, sits on a chair facing the table and orders with three hearts; a real tap with the dish in your bag serves
  it; the pay is the table's formula (fish price, stars, tip) and lands in the money jar; they eat (you see the
  dish), cheer, walk out and are gone; waiting costs hearts and tip; a burnt dish has fewer points; no patience
  left: they leave without paying and can't be served; no dish / the wrong dish in your hand; by the clock they
  come up to `MOST`, each to their own chair; closing sends the waiting ones away; with nobody near it closes by
  itself; stray customers and food are swept away; `/reload` leaves a closed, empty restaurant and keeps the
  earnings.
- No content-log errors or warnings from our packs.

### On a copy of the family's real world (`tools/ocean_real_copy.py`, 2026-12-06)
The upgrade was bought on a copy: the restaurant was built on open water beside the deck (the kitchen at x -7,
z -122 to -130), three customers walked in from the land (15 seconds), sat down and ordered, and walked out again
when it closed. The four hired workers kept fishing. No errors.

## NOT tested (look at these in the real game)
- **How the cooking feels with a real mouse**: whether the peeling stroke is comfortable from where you stand,
  whether the green part of the mashing meter is the right size, whether stirring is fun. (`R` has a number for
  each.) A simulated player's line of sight starts a little lower than where it aims from; a real player's
  crosshair should be exact, because the script follows the block the game itself says you look at.
- **How everything looks**: the stations, the fish getting flatter and losing its skin, the flip, the bun, the
  soup turning, the twelve customers (two are kids on booster cushions), how they sit on the stairs, the food in
  front of them, the sign's letters.
- **The words on the screen**: the meter and the bars are on the action bar (above the hotbar); the dish names
  and stars on the items.
- **Tapping a customer** in the real game sends one more event than a simulated player does; both ways lead to
  the same code, and only one of them is used per tap.
- The sounds (squish, sizzle, pop, bell).

## Cheats (for grown-ups; cheats must be on)
`/scriptevent ocean:debug restaurant ...`
- `open` / `close` - the sign
- `guest [sandwich|grilled|soup]` - a customer walks in now
- `set MOST 6` (any number from the table above; lists as `set EVERY 5,10`)
- `/scriptevent ocean:debug buy restaurant` - buy the upgrade with the shack's money

## Ideas for later
- More dishes: sushi (roll it by dragging), fish and chips (a fryer), a seafood platter.
- Hire a cook, or a waiter who carries the plates.
- Special customers: a food critic who pays double for three stars, a pirate who pays in treasure.
- Customers who ask for one kind of fish ("a Tuna Sandwich, please").
