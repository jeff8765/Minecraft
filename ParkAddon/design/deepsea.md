# The Deep Sea Coaster

`deep_sea`, $19000, 17 stars, ticket 13 (before PAY), fun 40, 38 x 21, 645 ticks a ride (32 seconds), 15 of them under water.

* `tools/park/things/deepsea.py`: the line, the tank, what lies in the sea, the submarine's bits, the fish's loops, numbers.
* The tank stands ON the ground (water at y 1 to 8), so it works on a flat world's thin ground too. `check()` stops the build if a water
  square is open at a side or below, if a boat or a rider's head would hit a block, or if the ride is under water for less than 8 seconds.
* Under water the ride maths have `SEA` (drag) and `CURRENT` (never slower than this), tag "sea" in `PIECES`.
* `scripts/brains/deepsea.js`: water breathing for riders, bubbles, "DIVE! DIVE!". A player who gets off inside the tank is brought back to the
  platform after three seconds (the glass is too high to climb); not in creative mode.
* The fish are the Undersea Tunnel's (`friends`, moved by `brains/more.js`).
* Test: `python tools/test_park_lightspeed.py --deep`. Picture: `python tools/preview_park_lightspeed.py --deep` (glass and water left out).

Not seen in the real game: the look from inside the water (fog, the track through glass), the bubbles, the sounds.
