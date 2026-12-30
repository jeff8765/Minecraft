# Hamster Habitat: a Minecraft Bedrock add-on

Build a hamster habitat out of rooms and tubes and take care of the hamsters who live in it. **Every five seconds you earn dollars**:
the more rooms and tubes you have (and the happier your hamsters are), the more you get. Watch out for **robbers** who want to steal a hamster!

It is its own add-on, next to the Water Park and the Trampoline Park, with its own dollars.

## How to try it
1. Run `.\tools\deploy_hamster.ps1` (copies the packs into Minecraft).
2. In Minecraft: Create New World -> Behavior Packs -> activate **Hamster Habitat (Behavior)** (the resource pack comes along
   automatically). In a **brand-new world** the builders first make you a big flat field.
   Turn **cheats on** if you want the commands below.
3. Hold the **Hamster Habitat Kit** and tap the ground: the front door goes there. Your first hamster moves in!
4. After changing anything, run deploy again and re-open the world.

## Building
- **Tap a green + hatch** in a wall to build a **tube**. Then **tap the + at the end of the tube** to build a **room**.
- The hatch in the roof goes **UP**: a ladder tube to the next floor. Eight floors, up to 300 rooms.
- A tube from a wall can go **straight**, or be a **spiral** that winds **UP** or **DOWN** to the room one floor higher or lower next door.
  Run down it, or up! It costs and earns twice what a straight tube does.
- If there is a room on the other side already, the tube joins the two.
- Nothing goes in front of the front door, and the builders never build over something a player made.
- The habitat can't be broken by accident. *Mend my habitat* (Handbook) puts every block back, for free.

| Room | Price | Every 5 s | Needs rooms and tubes |
| --- | --- | --- | --- |
| Snack Kitchen (3 big bowls) | $60 | +$3 |  |
| Bath Room (dirty hamsters wash here by themselves) | $90 | +$4 |  |
| Sleepy Burrow (beds for six) | $120 | +$5 | 2 |
| Wheel Room (+$3 for every hamster that runs) | $180 | +$7 | 3 |
| Story Corner | $220 | +$8 | 4 |
| Ball Pit | $280 | +$10 | 5 |
| Candy Shop | $340 | +$11 | 6 |
| Veggie Garden (grows free vegetables and fruit) | $400 | +$13 | 7 |
| Art Studio | $480 | +$15 | 8 |
| Nut Tree House (grows free nuts) | $550 | +$17 | 9 |
| Music Room | $650 | +$19 | 10 |
| Playground | $750 | +$22 | 11 |
| Snow Cabin | $850 | +$25 | 12 |
| Cheese Cellar (makes free cheese) | $1000 | +$28 | 13 |
| Jungle Room | $1250 | +$33 | 15 |
| Disco Den | $1500 | +$39 | 16 |
| Arcade | $1800 | +$46 | 18 |
| Movie Theater | $2200 | +$54 | 19 |
| Pirate Ship | $2700 | +$63 | 21 |
| Splash Pool (gets hamsters clean, too) | $3200 | +$74 | 22 |
| Under the Sea (gets hamsters clean, too) | $4000 | +$88 | 24 |
| Hamster Castle | $4800 | +$105 | 25 |
| Volcano Cave | $6000 | +$128 | 27 |
| Space Station (they float!) | $7500 | +$155 | 28 |
| Hamster Gym (+$3 for every hamster that runs) | $9500 | +$190 | 29 |
| Golden Palace (beds for four) | $12000 | +$235 | 30 |
| Cloud Nine (they float! Beds for four) | $18000 | +$340 | 34 |
| Cheese Moon (they float! Beds for four, free cheese) | $25000 | +$460 | 38 |

A second room of the same kind costs one and a half times as much. Tubes: Clear $25 (+$1), Candy Cane $100 (+$3), Glow $250 (+$6),
Rainbow $600 (+$13), Golden $1500 (+$30).

## Taking care of hamsters
- **Feed them**: hold food and tap a hamster, or tap a **bowl** to put food in it. They eat from the bowls by themselves.
- **24 foods in four groups**: vegetables, fruits, nuts and seeds, and six kinds of cheese. Something from **all four groups** makes a
  healthy meal (+$40). Minecraft's own carrots, apples and so on work as well.
- Every hamster has **one favorite food**. Its page gives a hint. Find it: hearts, and a tip!
- **Bath**: they get dirty. In the Bath Room and the pool they wash by themselves; or use the **Bubble Sponge**.
- **Stroke** them with an empty hand. **Sneak and tap** for a hamster's page: how it feels, a bath, a new name.
- 13 kinds, from the Golden Hamster ($40) to the Solid Gold Hamster ($8000). Every room has beds for two, the Sleepy Burrow for six and the Golden Palace for four; 100 hamsters at most.
- A **happy** hamster (fed, clean, not bored) makes the whole habitat earn more. A hungry one is only sad: hamsters never die.

## Robbers
Every four to seven minutes a robber walks up to the front door, goes in through the tubes, puts a hamster on his head and runs.
**Bonk him** until he gives up: he drops the hamster, and you get a reward. If he gets away, the **Hamster Rescue** finds the hamster
after a while and you can bring it home for some dollars. Nobody ever steals your only hamster.
A bigger habitat gets Fast Legs, the (invisible!) Sneaky Robber, the Muscle Robber and the Robber King.

| Safety | Price | What it does |
| --- | --- | --- |
| Squeaky Alarm | $80 | Tells you early that a robber is coming |
| Squeaky Hammer | $100 | Hits twice as hard as your hand |
| Honey Mat | $60 | Robbers stick to it for 4 seconds |
| Toy Hamster | $90 | Put it in a room: a robber steals it instead of a real one |
| Security Camera | $220 | Shows where robbers are, and sees Sneaky Robbers |
| Seed Blaster | $350 | Shoots seeds from far away |
| Seed Cannon | $500 | Shoots robbers all by itself |
| Strong / Super / Mega Lock | $250 / $900 / $2500 | They need 8 / 15 / 25 seconds to open the door |
| Sir Nibbles, Ninja Nutmeg | $600 / $1800 | Guard hamsters who bonk robbers at the door |

**Call a robber** in the Handbook lets you choose who comes, or a surprise gang of three (six robbers at once at most). It works at any
time, even with robbers switched off. One who is too strong for your habitat's size pays only $25.

Too scary? *Mend and settings* in the Handbook switches robbers off.

## Commands (cheats on)
| Command | What it does |
| --- | --- |
| `/scriptevent hamster:money 5000` | More dollars |
| `/scriptevent hamster:robber king fast` | Robbers now (robber, fast, sneaky, muscle, king) |
| `/scriptevent hamster:kit` / `hamster:handbook` | A new kit / Handbook |
| `/scriptevent hamster:menu` | Opens the menu |

## Changing things
Everything is made by `python tools/make_hamster.py`; don't edit the packs by hand. Then run deploy again.
- `tools/hamster/rules.py`: prices, pay, hunger, robbers, hamsters, safety, names and what everybody says.
- `tools/hamster/rooms.py`: the rooms (11 x 11 blocks) and tubes. `foods.py`: the food. `mobs.py`: hamsters, robbers, wheels. `parts.py`: blocks, items and icons.
- `tools/hamster/scripts/`: the game itself. `util.js`, `ui.js`, `commands.js` and `land.js` come from the Water Park.
- Pictures: `python tools/preview_hamster.py` -> `HamsterAddon/design/`. How fast does the money come in? `python tools/money_hamster.py`.
- Tests: `python tools/test_hamster_all.py` (all, two servers at a time), or some: `python tools/test_hamster_all.py care robbers`.
