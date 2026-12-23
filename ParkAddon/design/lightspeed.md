# The Lightspeed Water Coaster

`lightspeed`, $16000, 15 stars, ticket 12 (before PAY), fun 38, 37 x 19, 484 ticks a ride (24 seconds), top 22 blocks a second.

* `tools/park/things/lightspeed.py`: the line, the neon blocks (`park:neon_*`), the boat's rocket bits, numbers. Ride maths and track
  models: `coasters_models.py`. No lift: `LAUNCH_AT` in the physics starts the hard push at the end of the tunnel.
* `scripts/brains/lightspeed.js`: the 3-2-1 countdown, sparks and sounds. The coasters' brain does everything else and calls
  `tripHooks.<key>(v, players)` every tick of a trip.
* The biggest step in one tick is 1.1 blocks: much more would look jumpy.
* Test: `python tools/test_park_lightspeed.py`. Picture: `python tools/preview_park_lightspeed.py`.

Not seen in the real game: how smooth 22 blocks a second looks to a rider, the sparks, the sounds.
