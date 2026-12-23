# The Aquarium Café

The family asked (2026-12-18): *"Let's also add an aquarium cafe upgrade where you need to hire a worker if you are
going to sell to customers, it's closed without a worker"*.

## In play

- **Buying it.** Aquarium Desk -> Aquarium Upgrades -> **Aquarium Café** (1300 Sand Dollars). The builders put up a
  little white café with a pink-and-white striped roof on the land side of the aquarium, between the aquarium and the
  Lighthouse. Its sea-side wall is the aquarium's own glass: you eat your treat looking into the Big Blue Tank.
  You get there from the deck: through a new gap in the railing by the aquarium's corner, along a plank walkway,
  through the café's doorway.
- **Closed without a worker.** With nobody behind the counter the café is closed, and you can see it:
  a striped shutter is down over the counter, the board inside says **CLOSED**, and the sign over the door says
  "Cafe CLOSED - Send a worker (Aquarium Desk)". Now and then a visitor walks over anyway, looks at the shutter and
  says "Aw, the café is closed!". The Aquarium Desk shows "Aquarium Café (closed) - send a worker there" and a hint.
- **Sending a worker.** Any hired worker can work there instead of fishing:
  - the worker's own menu (tap them): **Work at the Aquarium Café** / **Come back to the dock**;
  - the café's page (Aquarium Desk -> Aquarium Café, or tap the OPEN/CLOSED board): **Send <name>**,
    **Send <name> back to the dock**, **Swap in <name>**, and **Hire a worker for the café** (hires the next worker
    - a Fishing Kit and the usual price - and sends them straight there).
  One worker at a time: sending a second one sends the first back to fishing. The worker walks over, ties on an apron
  (a serving pose, no rod) and stands behind the counter. While they walk there the sign says "Opening soon".
- **Open.** While the worker is behind the counter the shutter is up and the board says **OPEN**. Visitors stop on
  their way out (after the Gift Shop, before going home), wait their turn at the counter (three places), order a
  treat ("One Sea Ice Cream, please!"), pay, and eat it by the tank glass ("Mmm! Yummy Sea Ice Cream!"). Every sale
  puts Sand Dollars in the shack's jar, and players nearby see "+6 Sand Dollars from the Aquarium Café".
- **Tapping the counter** while it is open: the worker hands you a treat, on the house (one a minute). The treats are
  real food (the lemonade is drunk).
- **Bigger Menu** (600, needs the café): two more treats that cost more (Jellyfish Jelly, Octopus Pancake).
- Nothing can be lost: sending the worker back just closes the café; what was sold stays sold. Sending them back
  again opens it again.

## Numbers (tools/ocean/cafe_gen.py)

| | |
|---|---|
| Aquarium Café | 1300 |
| Bigger Menu | 600 (needs the café) |
| Treats | Fish Cookie 5, Sea Ice Cream 6, Sea-Foam Lemonade 7; Bigger Menu: Jellyfish Jelly 10, Octopus Pancake 12 |
| Who stops while open | 75 % of grown-ups, 90 % of kids |
| Who looks while closed | 35 % |
| Free treat from the counter | one a minute per player |

A visitor who buys spends about 6 (8 with the Bigger Menu), so the café adds about 4-6 Sand Dollars a visitor: with a
5-star aquarium (a visitor every 20-30 s) that is roughly 500-800 an hour while somebody is near, about a fifth more
than the visitors themselves pay. A steady extra, about what the Gift Shop adds, and it costs a worker's fishing.

## How it is made

- **Where:** `tools/ocean/cafe_plan.py` (the part `aq_cafe`, LOOSE, plus `SPOTS`). Room x -22..-17, z 6..12;
  walkway z 12, x -16..-10; railing gap (-9, 1, 12). `cafe_plan.check()` (run by the build) proves the café touches no
  other part of the plan at all (not even another part's air, so mending something else never wipes it), whatever
  floors, rides and building upgrades a world has; that you can walk from the deck to every place visitors and the
  worker use; that the counter is between the worker and the customers; that the snack spots look into tank glass.
- **Buying, building, mending:** the café and the Bigger Menu are entries of `aquarium_gen.AQ_UPGRADES` (appended from
  `cafe_gen.UPGRADES`), so aquarium.js buys them, builds `aq_cafe`, rebuilds it when the aquarium is mended, and the
  shack's full rebuild includes it (partsWanted). Old worlds that already have the aquarium and its floors just buy it.
- **The worker:** `workers.js addWorkerPlace("cafe", ...)` - a job place saved in the worker's record
  (`rec.place = "cafe"`). While at work there the worker stands on the café's spot in mode `serve` (workers_gen.py:
  an apron, both hands on the counter, no rod) and catches nothing. The worker's menu and status come from the place.
- **Open = a worker standing behind the counter right now** (not just sent: walking there doesn't count).
- **Visitors:** `aquarium.js addVisitorPlan` adds a `cafe` step with `last: true` (after the Gift Shop, before home);
  `addVisitorStep("cafe")` walks them, queues them, sells, and always ends with `visitorNext` (a safety timeout of
  `CAFE.STEP_MOST` seconds, and the aquarium's own).
- **Looks:** every second `cafe.js look()` compares what is true (open / opening / closed, the worker, the menu) with
  what it last showed, and only then changes the shutter (pink/white wool at y 2..3 over the counter), the board
  (`ocean:cafe_sign`, state `ocean:open`, the Restaurant Sign's shape) and the signs (over the door, the three menu
  boards).
- **Saved:** `ocean:cafe` {sold, earned, items, by}. Which worker works there is in `ocean:workers`.

## Tests

`python tools/test_ocean_cafe.py server_animals 19470 [--real]` - see the file's header for the list.

The site in the family's world (checked on a copy, 2026-12-18): open water under the whole café and its walkway,
nothing above it; buying it there changed no block round it (the Lighthouse platform, the deck, the aquarium's side),
only the café's own squares. `/scriptevent ocean:debug cafe scan x0 y0 z0 x1 y1 z1` lists the blocks of a plan box.
