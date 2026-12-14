# Ant Colony: Santa's Workshop (design)

The son's words (2026-11-23): "a new structure called Santa's workshop. He makes toys and food for
stockings. If you get caught, you might have to battle him!"

The lead filled in everything past those three sentences. Names, looks and numbers are guesses for the
son to change. Built on top of the Rich Guy's Mansion (scripts/mansion.js): same "no world generation,
hash-grid spot, script builds the plan" approach, same "caught, never beaten" kindness.

## 1. The idea in kid words

Somewhere out in the world, in a patch of magic snow, stands **Santa's Workshop**: a red-and-white
wooden house with candy-cane posts by the door, a big smoking chimney and fairy lights along the roof.
Inside, **elves** hammer toys at their benches and bake treats in the kitchen. Santa puts the toys and
treats into the **stockings** that hang over the great fireplace.

You can sneak in and take things out of the stockings and off the toy shelves... but that is NAUGHTY.
If an elf **sees** you take something, it shouts "SANTAAA!" and rings its bell. When Santa catches you:

- **Nice** (you took nothing): "Ho ho ho! A nice little ant!" He gives you a present and you can go.
- **Naughty** (you took something): "HO HO... NO! Somebody has been NAUGHTY!" **You have to battle him!**

That is the "might": only naughty ants have to fight.

## 2. The building (plan made in Python, like mansion_gen.py)

About 35 wide x 27 deep, two floors and a pointed attic roof. Smaller than the mansion: it should be
quick to explore and the whole fight should happen in one big room.

- Outside: a ring of snow (snow blocks + snow layers, a few spruce trees with lights) around the house
  even in a warm biome ("Santa's magic snow"). Red walls (red terracotta or red concrete), white trim
  (white wool / snow / quartz), spruce frame, a snowy roof, candy-cane posts (red and white blocks one
  on top of the other) by the door, a big brick chimney. A sleigh made of blocks (red, gold trim) by the
  side of the house.
- Ground floor:
  - **Toy Workshop** (the biggest room, the battle room): elf workbenches, a moving "conveyor" line of
    carpet, **toy shelves** (block `ants:toy_shelf`, one per toy kind, shows the toy).
  - **Kitchen / Bakery**: smokers and furnaces, a cookie table, a gingerbread house on the table.
  - **Stocking Hall**: the great fireplace with a long mantle and a row of **stockings**
    (block `ants:stocking`, states: full or empty, colour) and a big decorated tree with presents under it.
  - **Wrapping Room**: stacks of presents (block `ants:present`, a few colours).
- Upstairs: **Santa's Office** (big red chair, the **Naughty & Nice List** on a lectern, a map of the
  world), the elves' bunk room, a storeroom with chests.
- Lanterns everywhere (no dark corners, like the mansion).

## 3. Who lives there

| Who | What they do |
| --- | --- |
| **Elves** (`ants:elf`): small, green coat, red-and-white striped hat with a bell, pointy ears | Work at their bench (stand still, hammer animation). They WATCH. They never hurt anybody, ever. 6 of them. |
| **Santa** (`ants:santa`): big, red suit, white beard and fur trim, black belt + gold buckle, a sack | Walks between the workshop, the stocking hall and his office. Boss with a health bar while fighting. |

## 4. Stockings, toys and treats ("he makes toys and food for stockings")

Every game morning (and when the workshop is built) Santa fills every empty stocking with ONE thing,
picked from TOYS + TREATS. The toy shelves are full when built and refill each morning too.

- **Toys** (new items, `ants:toy_<key>`): Toy Soldier, Teddy Bear, Toy Train, Yo-Yo, Spinning Top,
  Rubber Duck. What they are for: tap your queen holding a toy and it goes in the colony's **toy box**
  ("The baby ants love it!"): Ant Points, a bit more the first time for each kind. (So toys matter
  without needing a new system.)
- **Treats** (new food items through the usual food hooks, `addFoodValues()` etc.): Candy Cane,
  Gingerbread Ant, Christmas Cookie, Chocolate Coin, Peppermint, and **Hot Cocoa** as a drink row in
  drinks.py if that fits cleanly. Villagers may drop them in December? NO - keep it simple, they only
  come from the workshop.

## 5. Naughty, nice and getting caught

- Taking a thing from a stocking or a toy shelf, or opening one of the workshop's chests = **naughty**.
  Each player has a naughty count (`ants:naughty`); it goes back to 0 when they win the battle, after
  they are sent home (section 6), or after one game day without being naughty again.
- **Elves see** you within 10 blocks if they have a clear line (ray) to you; **sneaking** halves that.
  An elf only reports what it SEES: being naughty where no elf can see you is fine... until Santa
  himself sees you (he sees 14 blocks, also halved when sneaking) while your naughty count is above 0.
- An elf that sees a naughty ant: "SANTAAA! A naughty ant!" + bell sound, and Santa walks over.
- **Santa catches you** when he is within 3 blocks of you (or 6 after an elf called him):
  - naughty 0: present (one random toy + one treat), once per player per game day. After that just
    "Ho ho ho! Merry Christmas!"
  - naughty > 0: **THE BATTLE** starts (title "Santa is VERY cross!", boss bar).
- Players in Creative are never caught.

## 6. The battle

Santa has 150 health. Three moves (numbers in an S block at the top of scripts/santa.js, like M in mansion.js):

1. **Belly Bump**: melee, knocks you back (like the Golden Cane push), 3 damage.
2. **Snowball Storm**: throws a fan of snowballs at anyone 4-14 blocks away; each snowball 1 damage and a little push.
3. **Lump of Coal**: a big coal lump lobbed at you; a ring of snowflake particles shows where it lands a
   second before (like the Rich Guy's coin bag), 4 damage in the ring.
4. At half health: "ELVES! Help me!" - the elves throw **only** soft snowballs (push, NO damage) for 15 s.

- **Caught, not beaten** (like the mansion): Santa brings you down to 2 hearts -> you are put outside the
  front door in a snowbank, healed to 5 hearts, everything you took from the workshop is taken back
  (count the workshop items in your inventory against what you took), and you get a **Lump of Coal** item
  (it is just a funny, worthless item: "You were naughty!"). Naughty goes back to 0. Nothing else is lost.
- **Beat Santa**: he does not die. At 1 health he laughs "HO HO HO! What a strong little ant! You win!",
  drops a **Big Gift Sack** (opens into several toys + treats + Ant Points), jumps in his sleigh and
  flies off (particles, he vanishes). He is back the next game morning. Everybody who hurt him and is
  within 40 blocks gets the win.
- Your colony ants help like in the mansion (Santa counts as a monster to them only while the battle is on).

## 7. Prizes for winning

- **1st win: the Santa Hat** for your ant (a red hat with a white bobble, like the mansion's Top Hat:
  `ants:hat`-style player property + a bone on every ant model; use it to put it on/take it off).
- **1st win also: a Christmas Stocking for your nest** (block `ants:nest_stocking`, given as an item):
  hang it in your nest and Santa fills it with one toy or treat every game morning. (Every win after the
  first: a Big Gift Sack only.)
- Ant Points rows in shop.py: `santa_won` (EARN), `santa` (FIRSTS), `toy_given` (EARN), `toy_kind` (FIRSTS,
  per kind if the shop supports it, else one row).

## 8. Rarity and commands

- Hash grid like the mansion, but more common: CELL 448, CHANCE 0.8, built when a player comes within 64.
- `ants:santa here|find|win|on|off|remove`, `ants:debug santaset KEY n`, `/scriptevent ants:santa morning`
  (fill the stockings now), and a guide-book button with the rules.
- OFF in every test world through the test pack's `spawn()` (like the mansion).

## 9. Tests (tools/test_ant_santa.py + test_ant_santa_wild.py)

Build at a known spot; elf sees a naughty ant (yes) / a sneaking ant behind a wall (no); nice catch gives
a present once a day; naughty catch starts the battle; the three moves hit; elves' snowballs do no damage;
caught at 2 hearts -> outside, healed, stolen things gone, coal given; beaten -> sack, hat, nest stocking,
wins/points; morning refill; nest stocking fills; toy to queen pays points. The wild test finds and builds
workshops in a normal world.

Not seen in the real game (expect this list in the report): the models, the hat, the block pictures,
the sleigh, what the battle feels like for a real player.
