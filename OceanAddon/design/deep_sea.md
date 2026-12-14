# The deep sea

The ask (2026-12-07): *"Can you make it so all sea creatures can be caught by a harpoon and make the ocean much
deeper?"* (The harpoon half is in `diving.md`, "Batch 4".)

## What it became
The add-on **digs the sea floor down around the players**, a bit at a time, as they explore
(`scripts/deepsea.js`). Past the shallows every block of depth becomes about 3.5 blocks:

| The sea was | It becomes |
| --- | --- |
| 5 blocks deep or less (beaches, the shallows) | left exactly as it is |
| 10 deep | about 22 deep |
| 14 deep (an ordinary ocean) | about 36 deep |
| 18 deep | about 50 deep |
| 30 deep (a deep ocean) | about 82 deep (floor near y -20) |

The new floor keeps its old top (gravel, sand, dirt, clay...), its seagrass and kelp are planted again on it (kelp up
to 14 tall), and the two blocks under it are filled with stone / deepslate so the sea doesn't pour into caves.
Nothing is ever dug below y -30.

**It works in the world you already have** - that is why it is done by script and not by changing how new land is
made (that would only change places nobody has been to yet, and the shape of the game's oceans can't be changed by
an add-on anyway).

## What is never touched
- **Land, beaches and shallow water** (5 deep or less).
- **Water that isn't in an ocean biome**: rivers, river mouths, swamps, a beach's own water.
- **Anything that isn't plain sea floor**: something a player built, a shipwreck, an ocean ruin, a monument, coral, a
  wild sea garden, a boat port... Such a column stays, and the floor **slopes away** from it (3.5 blocks down for
  every block away), so a build stands on its own little hill instead of in a pit. "Plain sea floor" is the list
  `NATURAL` in the script (stone, gravel, sand, dirt, clay, ores...). Ice, snow and sea pickles are looked through.
- **The Fishing Shack**: the whole box around the shack, its bridge and its yard, plus 8 blocks, stays as it is, and
  the floor slopes away from the box. (The shack's stilts only reach 48 blocks down - it must not end up over an
  abyss.)

## How it goes about it
- Every chunk (16 x 16) within 5 chunks of a player is looked at, **nearest first**. A chunk is dug when it and the
  8 chunks around it are loaded: the new depth is worked out from the depth averaged over 5 x 5 blocks (so bumps
  stay small) across chunk borders, so there are no steps where two chunks meet.
- A chunk is **dug once** and remembered: one bit per chunk in world properties `ocean:sea_done:<rx>,<rz>` (one
  property for 32 x 32 chunks). A chunk that was being dug when the game stopped (or when the players sailed off) is
  remembered with how far it got (`ocean:sea_jobs`) and goes on from there - **no column is ever dug twice**.
- The chunk being dug is **measured again just before** (and its neighbours if their measurement is older than 10 s,
  or at once if a player put a block there), so the floor under something just built never goes.
- **It is slow on purpose.** The game needs about 40 millionths of a second for every block of water it puts in, and
  there is no cheaper way (tried: one fill per column, one fill for a list of places, a box fill, flowing water,
  structures of water, structures of "waterlogged air" - all about the same; only air and rock are quick). So the
  work is cut into small batches with a budget of **10 ms a tick** (`TICK_MS`; a tick is 50 ms): about 2300 blocks
  of water a second. A chunk of ordinary ocean (3500 blocks) takes a second or two, a chunk of deep ocean (13000)
  about 6 seconds. Measured on a test server: 20 ticks a second all the while, no tick over 20 ms.
  **So the sea gets deeper around you while you are there** - sail fast and the floor behind you is still the old
  one for a while; stay, or come back, and it is deep. From a boat you don't see any of it: the surface is the same.
- **Wild sea gardens come first**: before a chunk or any chunk next to it is dug, the chunk is offered to
  `scripts/wildgarden.js` (`onSeaChunk`, see `farm.md`), which may build a garden on the old sea floor. A garden is
  not plain sea floor, so it stays - on a hill, with the deep sea all round. (Afterwards would be too late: the new
  floor is steep or far too deep for a garden.) Moss and coarse dirt are not "plain sea floor" for that reason: the
  garden's beds and paths are made of them.

## Choices I made (ask the son if he'd like them different)
- **How deep**: `FACTOR` 2.5 extra blocks per block of depth past `SHALLOW` 5, at most `MOST` 52 extra, never below
  `BOTTOM` y -30. All in `DS` at the top of the script.
- **Near the shack it stays shallow** (see above), so the shack, its ladders, the crab traps and the kids' sea garden
  stay as they are. The deep starts a few blocks past the yard.
- **It can be switched off**: `/scriptevent ocean:deepsea off` (and `on`). What is already dug stays dug - **digging
  can't be undone**, so keep a copy of the world if you'd like to be able to go back. With the digging off the wild
  sea gardens still grow (each loaded sea chunk near a player is offered once; they are then simply on the sea floor).
- The first time some sea is dug everybody is told: "The sea is getting deeper!"
- Deep down it is dark; the Diving Helmet's night vision is what makes it fun. Creatures marked "deep" swim 10+
  blocks under the surface, as before - there is just far more room for them now. Crabs, shells and starfish are
  put on the sea floor when the game spawns them (they would take minutes to sink); if that floor is too far below
  every player, that spawn is dropped. **To find crabs with the harpoon, dive to the floor or look in the shallows.**

## Commands
- `/scriptevent ocean:deepsea on | off | status`
- tests: `/scriptevent ocean:debug deepsea chunk <cx> <cz>` (dig one chunk now), `column <x> <z>`, `kinds <cx> <cz>`,
  `plan <cx> <cz> [row0 row1]`, `part <cx> <cz> <n>` (dig only n batches), `settled <cx> <cz>`, `set <NAME> <n>`;
  the `deepsea` part of the dump (on, stats, queue, batch, partDug, box, DS).

## Tests
`python tools/test_ocean_deepsea.py` (a real, throw-away ocean world on `server_mountain`; about 8 minutes, 59
checks, 67 with `--real`): nothing
happens while switched off; a chunk left partly dug goes on after a restart without digging a column twice; switched
on, the 5 x 5 chunks round a player are dug by themselves at 20 ticks a second; land, shallows and non-ocean water
untouched; open sea about FACTOR deeper per block; smooth floor with its old top, rock under it, water over it, no
running water, no new air pockets; a post of planks in the sea still stands and the floor slopes away from it; a
wild sea garden built first is exactly as it was and stands on a hill; done chunks stay done; further out, gardens
the world builds by itself are whole and on hills.
`--real` also loads a copy of the newest real world and checks that every block of the shack is still there and the
floor in its box is unchanged while the sea beyond it gets deeper. (2026-12-07, the real world: nothing changed at
1472 measured places in the box; 32 blocks out the sea went from 54 to 88 deep; one garden grew by itself.)

All the other test suites run with the digging **off** (`OceanServer(deepsea=False)`, the default): their flat test
world is all ocean, and they count on its floor.

## Things only the real game can show
- How it feels on your computer while it digs (the budget is small, but your world has more going on than a test
  server), and how it looks from under water when a chunk's floor drops in front of you.
- Old ocean ruins, shipwrecks and monuments standing on their little hills.
- Whether 36 / 80 blocks is "much deeper" enough - `FACTOR` and `MOST` are one line each.
