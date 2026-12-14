"""THE table of every fish and sea creature you can catch. Change a row, run `python tools/make_ocean.py`, deploy.

Each row:
    key       short name (the item is ocean:<key>, unless `item` names a game item such as minecraft:cod)
    name      what the game calls it
    rarity    1 common, 2 uncommon, 3 rare, 4 epic, 5 legendary (rarer = less often, worth more), and the five
              super-rare tiers above them: 6 mythical, 7 cosmic, 8 secret (the Catch Book hides its name, picture and
              hint until you catch one), 9 celestial, 10 godly
    how       which tools bring it up by chance: "rod" (fishing rod), "net" (fishing net), "trap" (crab trap),
              "harpoon" (the big game a WORKER with a harpoon brings up when nothing swims near them).
              The player's Harpoon is different: it catches whatever it hits, and EVERY creature in this table
              swims, crawls or drifts in the sea as a creature you can see (dive_gen.py) - so it catches them all
    boost     (optional) how many times more often than others of its rarity it turns up (default 1)
    where     what the place must be like for the rod, net and trap (all must be true; a creature the harpoon
              hits always counts - where it swims is in dive_gen.SWIMMERS "lives"):
                  "sea"    salt water: ocean, beach or mangrove biomes (rivers and ponds only give cod and salmon)
                  "deep"   at least 8 blocks of water under the bobber / trap
                  "warm"   warm, lukewarm or mangrove water          "cold"   cold or frozen water
                  "night"  only at night                             "boat"   only from the Old Boat
    size      (smallest, biggest) in cm - every catch gets a size, and the Catch Book keeps your biggest
    price     Sand Dollars when you sell one at the Fish Crate
    food      how much it fills you up if you eat it raw (0 = you can't eat it)
    art       which picture to draw (tools/ocean/fish_art.py) and its colours
    fact      a true fact about the real animal, shown in the Catch Book
"""

RARITY = {
    1: {"name": "Common", "colour": "§f", "weight": 100},
    2: {"name": "Uncommon", "colour": "§a", "weight": 60},
    # 2026-12-09, asked for after playing: "make legendaries more common", then "the uncommons", then "everything
    # somewhat more common, especially epics". Before: 100 / 34 / 10 / 3 / 0.7, then 0.4 / 0.25 / 0.15 / 0.09 / 0.05.
    # 2026-12-11 "make all the tiers more common, Legendary especially": was 50 / 15 / 7 / 2.5, 0.6 / 0.4 / 0.25 /
    # 0.15 / 0.08.
    3: {"name": "Rare", "colour": "§9", "weight": 25},
    4: {"name": "Epic", "colour": "§d", "weight": 12},
    5: {"name": "Legendary", "colour": "§6", "weight": 8},
    # the super-rare tiers (2026-12-06, the son's idea). Rare AND hard to find: each lives in one special place.
    6: {"name": "Mythical", "colour": "§c", "weight": 1.2},
    7: {"name": "Cosmic", "colour": "§b", "weight": 0.8},
    8: {"name": "Secret", "colour": "§5", "weight": 0.5},
    9: {"name": "Celestial", "colour": "§e", "weight": 0.3},
    10: {"name": "Godly", "colour": "§4§l", "weight": 0.18},
}
SECRET = 8   # this tier is hidden in the Catch Book until caught

CATCHES = [
    # ---------------------------------------------------------------- fishing rod
    dict(key="cod", item="minecraft:cod", name="Cod", rarity=1, how=["rod"], where=[], size=(20, 60), price=2,
         fact="Cod can live for 25 years and grow as big as a kid."),
    dict(key="salmon", item="minecraft:salmon", name="Salmon", rarity=1, how=["rod"], where=[], size=(40, 90), price=3,
         fact="Salmon swim all the way back up the river where they hatched to lay their eggs."),
    dict(key="sardine", name="Sardine", rarity=1, how=["rod", "net"], where=["sea"], size=(10, 20), price=2, food=1,
         art=("fish", dict(body="7b98b0", belly="dfe8ee", fin="5d7a90", length=9, height=3, stripe="3f5f80")),
         fact="Sardines are small, silvery fish full of oil - that's why people pack them tight in tins."),
    dict(key="anchovy", name="Anchovy", rarity=1, how=["rod", "net", "harpoon"], boost=2, where=["sea"], size=(8, 20), price=2, food=1,
         art=("fish", dict(body="5f8a86", belly="e6eeec", fin="46706c", length=8, height=3, stripe="c8dce0")),
         fact="Anchovies are tiny, but whales, seabirds, big fish - and people, on pizza - all eat them."),
    dict(key="mackerel", name="Mackerel", rarity=1, how=["rod"], where=["sea"], size=(25, 45), price=3, food=2,
         art=("fish", dict(body="2f7d6d", belly="e6efe8", fin="25544a", length=11, height=4, bars="183b36", tail="fork")),
         fact="A mackerel never stops swimming - it needs to move to breathe."),
    dict(key="tropical_fish", item="minecraft:tropical_fish", name="Tropical Fish", rarity=2, how=["rod", "net"],
         where=["sea", "warm"], size=(5, 20), price=5,
         fact="Tropical fish come in thousands of colours so they can find their own kind on the reef."),
    dict(key="pufferfish", item="minecraft:pufferfish", name="Pufferfish", rarity=2, how=["rod"], where=["sea"],
         size=(10, 40), price=5,
         fact="A pufferfish gulps water to blow up like a spiky ball when it is scared."),
    dict(key="arctic_char", name="Arctic Char", rarity=2, how=["rod"], where=["cold"], size=(30, 70), price=7, food=2,
         art=("fish", dict(body="51606e", belly="e9895a", fin="d9603a", length=11, height=4, spots="f0c4a0")),
         fact="Arctic char live further north than any other freshwater fish."),
    dict(key="yellowfin_tuna", name="Yellowfin Tuna", rarity=2, how=["rod", "harpoon"], boost=5, where=["sea", "warm"], size=(60, 200), price=12,
         food=3,
         art=("fish", dict(body="1f2f5c", belly="dfe3ea", fin="f2cf2a", length=13, height=5, tail="lunate", stripe="f0c832")),
         fact="Yellowfin tuna have bright yellow fins and can dive deeper than a kilometre to hunt squid."),
    dict(key="bluefin_tuna", name="Bluefin Tuna", rarity=3, how=["rod", "harpoon"], boost=5, where=["sea", "deep"], size=(100, 300), price=24,
         food=3,
         art=("fish", dict(body="243c6e", belly="cdd6e2", fin="3a8df2", length=13, height=6, tail="lunate", stripe="8aa2c8")),
         fact="Bluefin tuna can swim as fast as a car on a town street - over 60 km an hour - and cross a whole ocean."),
    dict(key="butterflyfish", name="Butterflyfish", rarity=2, how=["rod", "net", "harpoon"], boost=5, where=["sea", "warm"], size=(10, 20),
         price=8,
         art=("butterflyfish", dict(body="f5d23a", face="f4f1e6", band="1e1e1e", fin="e8a92a")),
         fact="A butterflyfish has a fake eye-spot near its tail, so hunters chase the wrong end!"),
    dict(key="bumblebee_goby", name="Bumblebee Goby", rarity=2, how=["rod", "net", "harpoon"], where=["sea", "warm"], size=(2, 4),
         price=7,
         art=("goby", dict(body="f6cf2a", band="1c1c1c", fin="e0b020")),
         fact="The bumblebee goby is smaller than your thumb, with yellow and black stripes just like a bee."),
    dict(key="angelfish", name="Angelfish", rarity=2, how=["rod", "net"], where=["sea", "warm"], size=(15, 30), price=8, food=1,
         art=("angelfish", dict(body="f2c53d", bars="2b6fd6", fin="f08c2a")),
         fact="Angelfish are so flat they can slip between rocks on the coral reef."),
    dict(key="squid", name="Squid", rarity=2, how=["rod"], where=["sea", "night"], size=(30, 60), price=8, food=2,
         art=("squid", dict(body="c98aa6", dark="8e5574", eye="1b1b28")),
         fact="Squid squirt a cloud of ink to hide, then zoom away backwards."),
    dict(key="eel", name="Eel", rarity=2, how=["rod", "trap"], where=["sea", "night"], size=(60, 150), price=9, food=3,
         art=("eel", dict(body="4c5a2c", belly="b8b46a", fin="333f1c")),
         fact="Eels can wriggle out of the water and slither across wet grass to a new pond."),
    dict(key="octopus", name="Octopus", rarity=3, how=["rod", "trap", "harpoon"], boost=4, where=["sea"], size=(60, 300), price=18, food=3,
         art=("octopus", dict(body="d2563c", dark="9c3626", eye="f5e9c8")),
         fact="An octopus has three hearts, blue blood, and can change colour in a blink."),
    dict(key="stingray", name="Stingray", rarity=3, how=["rod"], where=["sea", "warm"], size=(60, 150), price=20,
         art=("stingray", dict(body="8a7458", spots="5e4c38", belly="e8dcc4")),
         fact="Stingrays bury themselves in the sand with only their eyes peeking out."),
    dict(key="swordfish", name="Swordfish", rarity=3, how=["rod"], where=["sea", "deep"], size=(150, 300), price=25, food=4,
         art=("fish", dict(body="404a6e", belly="c9ccd8", fin="2a3050", length=10, height=5, tail="lunate", bill=3)),
         fact="A swordfish uses its long sword to slash at fish, not to poke them."),
    dict(key="reef_shark", name="Caribbean Reef Shark", rarity=3, how=["rod", "harpoon"], boost=5, where=["sea", "warm"], size=(150, 300),
         price=30,
         art=("shark", dict(body="8c8878", belly="ece6d6", fin="77736a", tip="34312c")),
         fact="Caribbean reef sharks can lie still on the sea floor in caves, as if they were taking a nap."),
    dict(key="mako_shark", name="Mako Shark", rarity=3, how=["rod", "harpoon"], boost=5, where=["sea", "deep"], size=(200, 400), price=35,
         art=("shark", dict(body="2e4f9e", belly="e8ecf4", fin="233d7c")),
         fact="The mako is the fastest shark in the sea, and it can leap higher out of the water than a giraffe is tall."),
    dict(key="anglerfish", name="Anglerfish", rarity=4, how=["rod", "harpoon"], boost=4, where=["sea", "deep", "night"], size=(20, 100), price=45,
         art=("anglerfish", dict(body="3a3348", dark="231e2e", light="b6f7ff", teeth="f2f2e8")),
         fact="Deep down where it is pitch black, an anglerfish waves a glowing light to trick fish into coming close."),
    dict(key="hammerhead", name="Hammerhead Shark", rarity=4, how=["rod"], where=["sea", "boat"], size=(250, 500), price=60,
         art=("hammerhead", dict(body="7f8a96", belly="dde2e6", dark="56606b")),
         fact="A hammerhead's wide head works like a metal detector that finds fish hiding in the sand."),
    dict(key="great_white", name="Great White Shark", rarity=4, how=["rod", "harpoon"], boost=4, where=["sea", "deep", "boat"],
         size=(350, 600), price=90,
         art=("shark", dict(body="6f7b86", belly="f2f2ee", fin="5a6570")),
         fact="A great white shark has about 300 teeth in rows. When one falls out, a new one moves up to take its place."),
    dict(key="whale_shark", name="Whale Shark", rarity=4, how=["rod", "harpoon"], boost=2, where=["sea", "warm", "deep", "boat"],
         size=(400, 1200), price=85,
         art=("whale_shark", dict(body="546e8c", belly="e4eaee", fin="435a74", spots="eef3f6")),
         fact="The whale shark is the biggest fish in the world - as long as a bus! It only eats tiny plankton and is gentle with divers."),
    dict(key="giant_squid", name="Giant Squid", rarity=4, how=["rod", "harpoon"], boost=4, where=["sea", "deep", "night", "boat"],
         size=(500, 1200), price=80,
         art=("squid", dict(body="a8322e", dark="6b1d1a", eye="f6e27a")),
         fact="A giant squid has the biggest eyes of any animal - as big as a dinner plate."),
    dict(key="golden_marlin", name="Golden Marlin", rarity=5, how=["rod"], where=["sea", "deep", "boat"], size=(200, 450),
         price=250,
         art=("fish", dict(body="e8b923", belly="fff1a8", fin="c4861c", length=10, height=4, tail="lunate", bill=3,
                           sail=True, shine=True)),
         fact="Real marlins are blue, not gold - this one is a fisher's legend. Marlins can leap right out of the sea."),
    # (added 2026-12-06: the son asked for "more fish" - these and the net / trap ones below)
    dict(key="herring", name="Herring", rarity=1, how=["rod", "net"], where=["sea", "cold"], size=(20, 40), price=3, food=1,
         art=("fish", dict(body="4a6f96", belly="e8eef4", fin="3a5a7c", length=10, height=3, stripe="9ab4cc")),
         fact="Herring swim in giant schools, and at night they 'talk' to each other by letting bubbles out of their bottoms!"),
    dict(key="barracuda", name="Barracuda", rarity=2, how=["rod"], where=["sea"], size=(50, 150), price=9, food=3,
         art=("fish", dict(body="5f707e", belly="e6eaee", fin="3c4854", length=12, height=4, bars="252e36", bill=1)),
         fact="A barracuda waits without moving, then shoots forward faster than 40 km an hour to grab a fish."),
    dict(key="flounder", name="Flounder", rarity=2, how=["rod", "net"], where=["sea"], size=(25, 60), price=7, food=2,
         art=("flounder", dict(body="b89a6c", dark="7a6040", edge="d8c4a0", eye="1b1b1b")),
         fact="A baby flounder swims like any other fish. As it grows, one eye moves over to the other side of its head, "
              "so it can lie flat on the sand with both eyes looking up!"),
    dict(key="red_snapper", name="Red Snapper", rarity=2, how=["rod"], where=["sea", "deep"], size=(30, 90), price=10, food=3,
         art=("fish", dict(body="d8463c", belly="f2a294", fin="c23028", length=11, height=5)),
         fact="Red snappers can live for more than 50 years."),
    dict(key="clownfish", name="Clownfish", rarity=2, how=["rod", "net", "harpoon"], where=["sea", "warm"], size=(6, 11), price=7,
         art=("clownfish", dict(body="f2761c", band="f8f6f0", edge="1c1c1c")),
         fact="A clownfish lives inside a stinging sea anemone. A coat of slime on its skin keeps it from getting stung."),
    dict(key="blue_tang", name="Blue Tang", rarity=2, how=["rod", "net"], where=["sea", "warm"], size=(12, 30), price=8,
         art=("tang", dict(body="2556cc", mark="141c3a", tail="f2d02a")),
         fact="A blue tang has a sharp little spine beside its tail, like a tiny knife, to keep hunters away."),
    dict(key="lionfish", name="Lionfish", rarity=3, how=["rod"], where=["sea", "warm"], size=(20, 40), price=18,
         art=("lionfish", dict(body="b8442e", stripe="f6e6d0", fin="d86a4a")),
         fact="A lionfish's long, stripy spines have venom in them, so most hunters leave it alone."),
    dict(key="moray_eel", name="Moray Eel", rarity=3, how=["rod", "trap"], where=["sea", "night"], size=(50, 200), price=18,
         art=("eel", dict(body="5a7a2a", belly="8aa848", fin="3f5a1c", spots="d8d070")),
         fact="A moray eel has a second set of jaws hidden in its throat. They shoot forward to grab its food!"),
    dict(key="cuttlefish", name="Cuttlefish", rarity=3, how=["rod", "harpoon"], boost=3, where=["sea"], size=(15, 50), price=20,
         food=2,
         art=("cuttlefish", dict(body="b8866a", dark="6e4632", fin="e8d0b0", eye="1b1b1b")),
         fact="A cuttlefish can change the colour and pattern of its skin in less than a second - and its pupils are "
              "shaped like a W!"),
    dict(key="whitetip_reef_shark", name="Whitetip Reef Shark", rarity=3, how=["rod", "harpoon"], boost=3, where=["sea", "warm"],
         size=(100, 170), price=28,
         art=("shark", dict(body="8a8a84", belly="ecebe4", fin="77776f", tip="f8f8f4")),
         fact="Whitetip reef sharks rest in caves in the daytime. At night they wriggle into cracks in the reef to find fish."),
    dict(key="goliath_grouper", name="Goliath Grouper", rarity=3, how=["rod"], where=["sea", "warm", "deep"], size=(100, 250),
         price=26, food=4,
         art=("fish", dict(body="7a6e48", belly="b8ad80", fin="564c30", length=12, height=6, spots="4a4228", tail="round")),
         fact="A goliath grouper can grow as heavy as a piano, and it makes a loud BOOM sound to warn others away."),
    dict(key="mahi_mahi", name="Mahi-Mahi", rarity=3, how=["rod"], where=["sea", "warm", "boat"], size=(60, 150), price=30, food=3,
         art=("fish", dict(body="34a86a", belly="f2d23a", fin="2a7ac8", length=12, height=5, sail=True)),
         fact="A mahi-mahi shines gold, green and blue in the sea, but its bright colours fade soon after it is caught."),
    dict(key="ocean_sunfish", name="Ocean Sunfish", rarity=4, how=["rod"], where=["sea", "boat"], size=(150, 330), price=65,
         art=("sunfish", dict(body="9aa4ac", belly="dde2e6", fin="7a848c")),
         fact="The ocean sunfish is the heaviest bony fish in the world - as heavy as a car! It likes to lie flat at the "
              "top of the sea and sunbathe."),
    dict(key="manta_ray", name="Manta Ray", rarity=4, how=["rod"], where=["sea", "warm", "deep"], size=(300, 700), price=70,
         art=("manta", dict(body="2c3240", patch="e8eaee", dark="1a1e28")),
         fact="A giant manta ray can be 7 metres wide from wingtip to wingtip - wider than a car is long - but it only "
              "eats tiny plankton."),
    dict(key="sailfish", name="Sailfish", rarity=4, how=["rod"], where=["sea", "warm", "boat"], size=(150, 330), price=60,
         art=("fish", dict(body="2a4a8a", belly="dfe6f0", fin="1f3a78", length=10, height=4, tail="lunate", bill=3, sail=4,
                           bars="7ab0e8")),
         fact="A sailfish puts up its huge sail-like back fin to round up little fish, and it is one of the fastest fish "
              "in the sea."),
    dict(key="coelacanth", name="Coelacanth", rarity=5, how=["rod"], where=["sea", "deep", "night"], size=(100, 200), price=260,
         art=("fish", dict(body="2f4f86", belly="466aa6", fin="26457a", length=11, height=5, spots="e6ecf4", tail="round",
                           shine=True)),
         fact="Scientists thought the coelacanth died out with the dinosaurs - until a fisher caught a living one in 1938!"),
    # ---------------------------------------------------------------- fishing net
    dict(key="shrimp", name="Shrimp", rarity=1, how=["net"], where=["sea"], size=(3, 10), price=2, food=1,
         art=("shrimp", dict(body="f08a6a", dark="c85c42")),
         fact="Some shrimp work as cleaners, picking food bits out of big fish's teeth."),
    dict(key="starfish", name="Starfish", rarity=1, how=["net"], where=["sea"], size=(10, 30), price=3,
         art=("starfish", dict(body="f07b3a", dark="c7531e", dots="ffd08a")),
         fact="If a starfish loses an arm, it can grow a brand new one."),
    dict(key="hermit_crab", name="Hermit Crab", rarity=2, how=["net", "trap"], where=["sea"], size=(3, 12), price=6,
         art=("hermit", dict(shell="d8b48a", swirl="a5784c", body="d2453a")),
         fact="A hermit crab moves into a bigger shell every time it outgrows its old one."),
    dict(key="jellyfish", name="Jellyfish", rarity=2, how=["net"], where=["sea"], size=(10, 50), price=7,
         art=("jellyfish", dict(body="b8a4f0", dark="8470c8", glow="ece6ff")),
         fact="Jellyfish have no brain, no heart and no bones - and they have been around longer than dinosaurs."),
    dict(key="sardine_school", name="School of Sardines", rarity=3, how=["net", "harpoon"], boost=5, where=["sea"], size=(100, 500), price=20,
         art=("school", dict(body="7b98b0", belly="dfe8ee", fin="5d7a90")),
         fact="Sardines swim in giant schools of millions of fish. Swimming together makes it hard for a hunter to pick one."),
    dict(key="seahorse", name="Seahorse", rarity=3, how=["net"], where=["sea"], size=(5, 25), price=16,
         art=("seahorse", dict(body="f0b03c", dark="c07c22")),
         fact="Seahorse dads are the ones who carry the eggs until the babies are born."),
    dict(key="sand_dollar", name="Sand Dollar", rarity=3, how=["net"], where=["sea"], size=(5, 10), price=25,
         art=("sand_dollar", dict(body="e6d8b8", dark="b8a47c")),
         fact="A sand dollar is a flat, furry relative of the sea urchin. Its pattern looks like a flower."),
    dict(key="glow_jellyfish", name="Glow Jellyfish", rarity=4, how=["net"], where=["sea", "night"], size=(20, 60), price=50,
         art=("jellyfish", dict(body="52e8d8", dark="1fa8a0", glow="d8fff8")),
         fact="Many deep-sea jellyfish make their own light. Scientists call it bioluminescence."),
    dict(key="sea_bunny", name="Sea Bunny", rarity=4, how=["net"], where=["sea", "warm"], size=(1, 3), price=40,
         art=("sea_bunny", dict(body="f8f4ea", dark="2a2a2a", ear="f2e2b8")),
         fact="The sea bunny is a real sea slug no bigger than a fingernail. Its 'ears' are for smelling."),
    dict(key="fish_eggs", name="Fish Eggs", rarity=1, how=["net"], where=["sea"], size=(0.1, 0.5), price=2, food=1,
         art=("eggs", dict(body="f6a64a", light="ffe0a8", eye="2a2230")),
         fact="A big cod can lay millions of tiny eggs at once! Only a few grow up, so fish lay lots."),
    dict(key="baby_fish", name="Baby Fish", rarity=1, how=["net"], where=["sea"], size=(0.5, 3), price=2,
         art=("fry", dict(body="cfe4ec", dark="8fb0bc", yolk="f2b04a")),
         fact="Baby fish are called fry. Lots of them hide in seaweed and mangrove roots until they are big enough to be safe."),
    dict(key="clam", name="Clam", rarity=1, how=["trap", "net"], where=["sea"], size=(3, 15), price=3, food=2,
         art=("clam", dict(body="cfb48a", dark="8a6a44")),
         fact="A clam digs into the sand with its strong 'foot', then breathes through tubes it pokes up out of the sand."),
    dict(key="oyster", name="Oyster", rarity=2, how=["trap", "net"], where=["sea"], size=(5, 20), price=7, food=2,
         art=("oyster", dict(body="8c8a7a", light="b8b4a2", dark="5a5a4c", pearly="ece6f2", meat="d8c8a4")),
         fact="One oyster can clean a whole bathtub of sea water every day by filtering out tiny bits of food."),
    dict(key="scallop", name="Scallop", rarity=2, how=["net"], where=["sea"], size=(5, 15), price=6, food=2,
         art=("scallop", dict(body="f2a06a", dark="c86a3a", light="fbd0a8")),
         fact="A scallop has lots of tiny blue eyes along the edge of its shell, and it swims by clapping its shell shut!"),
    dict(key="sea_urchin", name="Sea Urchin", rarity=2, how=["net", "trap"], where=["sea"], size=(3, 10), price=6,
         art=("urchin", dict(body="5a2a6a", spine="8a4aa0", tip="d0a8e0")),
         fact="A sea urchin's mouth is underneath it, and its five teeth sharpen themselves as it scrapes food off rocks."),
    dict(key="horseshoe_crab", name="Horseshoe Crab", rarity=3, how=["net", "trap"], where=["sea"], size=(20, 60), price=20,
         art=("horseshoe_crab", dict(body="8a6e44", dark="5a4428", eye="1b1b1b")),
         fact="Horseshoe crabs have blue blood and are older than the dinosaurs - and they aren't really crabs, they're "
              "cousins of spiders!"),
    dict(key="lions_mane", name="Lion's Mane Jellyfish", rarity=3, how=["net"], where=["sea", "cold"], size=(30, 200), price=22,
         art=("jellyfish", dict(body="e8823a", dark="b0501e", glow="fbd0a0")),
         fact="The lion's mane jellyfish lives in cold seas, and its tentacles can be longer than a blue whale!"),
    dict(key="pearl_clam", name="Clam with a Pearl", rarity=4, how=["trap", "net"], where=["sea"], size=(8, 30), price=55,
         art=("pearl_clam", dict(body="e6d4b4", dark="a88e68", inside="f4c8cc", pearl="f6f2fa")),
         fact="A pearl starts when something tiny gets stuck inside a shellfish. It covers it in smooth, shiny layers, "
              "year after year."),
    # ---------------------------------------------------------------- crab trap
    dict(key="crab", name="Crab", rarity=1, how=["trap"], where=["sea"], size=(10, 25), price=4, food=2,
         art=("crab", dict(body="d8452e", dark="9e2c1c", eye="1b1b1b")),
         fact="Crabs walk sideways because their legs bend best that way."),
    dict(key="lobster", name="Lobster", rarity=2, how=["trap", "harpoon"], boost=2, where=["sea"], size=(25, 60), price=10, food=3,
         art=("lobster", dict(body="cf3a22", dark="8e2214", eye="1b1b1b")),
         fact="Some lobsters, like the red rock lobster, are bright red all their lives - and a lobster can live to be over 100."),
    dict(key="pistol_shrimp", name="Pistol Shrimp", rarity=3, how=["net", "trap"], where=["sea", "warm"], size=(3, 5), price=18,
         art=("pistol_shrimp", dict(body="e9824e", dark="b4532a", claw="f2a35a")),
         fact="A pistol shrimp snaps its giant claw so fast it makes a bubble almost as hot as the Sun's surface - "
              "and one of the loudest sounds in the sea!"),
    dict(key="snow_crab", name="Snow Crab", rarity=2, how=["trap"], boost=3, where=["cold"], size=(20, 60), price=9, food=2,
         art=("crab", dict(body="e8a07a", dark="b46a48", eye="1b1b1b", long=True)),
         fact="Snow crabs live in icy seas and walk around on long spidery legs."),
    dict(key="king_crab", name="King Crab", rarity=3, how=["trap"], boost=3, where=["sea", "deep"], size=(60, 180), price=22, food=4,
         art=("crab", dict(body="b0283a", dark="761826", eye="1b1b1b", long=True, spikes=True)),
         fact="A king crab's legs can stretch wider than a grown-up's arms."),
    dict(key="golden_lobster", name="Golden Lobster", rarity=5, how=["trap"], boost=3, where=["sea"], size=(40, 80), price=300,
         art=("lobster", dict(body="f2c230", dark="b8861c", eye="1b1b1b", shine=True)),
         fact="Fishers have really caught yellow lobsters - about one in every 30 million!"),
    dict(key="blue_crab", name="Blue Crab", rarity=2, how=["trap"], where=["sea", "warm"], size=(10, 23), price=8, food=2,
         art=("crab", dict(body="3a78c8", dark="24508e", eye="1b1b1b")),
         fact="A blue crab's back legs are shaped like paddles, so it is a great swimmer."),
    dict(key="nautilus", name="Nautilus", rarity=4, how=["trap"], where=["sea", "warm", "deep"], size=(15, 25), price=50,
         art=("nautilus", dict(body="f4ece0", stripe="b8642e", dark="6a3a1a", skin="e0b090")),
         fact="A nautilus floats up and down by changing how much gas is in the rooms of its striped shell. Its family "
              "has lived in the sea for about 500 million years."),
    # ================================================================ the super-rare tiers (6-10), 2026-12-06
    # Made-up and legend creatures say so in their fact, and tie it to something true. Each lives in one special place.
    # ---------------------------------------------------------------- 6 Mythical: creatures from old sea stories
    dict(key="baby_kraken", name="Baby Kraken", rarity=6, how=["rod"], where=["sea", "deep", "night", "boat"], size=(80, 200),
         price=600, art=("kraken", dict(body="6a2a8a", dark="3e1458", eye="f6e27a", glow="d27aff")),
         fact="The kraken is a giant sea monster from old Norwegian stories - this baby one is a legend too. Sailors who "
              "saw real giant squid probably started the stories!"),
    dict(key="sea_serpent", name="Sea Serpent", rarity=6, how=["rod"], where=["sea", "cold", "deep"], size=(400, 900), price=650,
         art=("serpent", dict(body="2a8a6a", belly="c8e8a0", fin="d8402a", eye="f6e27a")),
         fact="Sailors told stories of sea serpents for hundreds of years. Some were probably real oarfish - long, silver "
              "fish with a red crest that can grow up to 8 metres long."),
    dict(key="glowing_mermaids_purse", name="Glowing Mermaid's Purse", rarity=6, how=["net", "trap"], where=["sea", "night"],
         size=(5, 12), price=550, art=("purse", dict(body="2a6a5a", glow="7affd8", light="e8fff4")),
         fact="A real mermaid's purse is the egg case of a shark, skate or ray - you can find empty ones on beaches. "
              "Real ones are brown or black; this glowing one is made up."),
    # (2026-12-07, the son: "add Japanese spider crab as cosmic and spider crab as mythic" - both are REAL animals)
    dict(key="spider_crab", name="Spider Crab", rarity=6, how=["trap"], where=["sea", "deep"], size=(30, 75), price=580,
         art=("crab", dict(body="c8703a", dark="7e3e1c", eye="1b1b1b", long=True, spikes=True, spider=True)),
         fact="Spider crabs are real! They stick bits of seaweed onto their spiky shells to hide, and every year "
              "thousands of them march into shallow water together to grow new shells."),
    # ---------------------------------------------------------------- 7 Cosmic: fish of the stars
    dict(key="japanese_spider_crab", name="Japanese Spider Crab", rarity=7, how=["trap"], where=["sea", "cold", "deep"],
         size=(100, 380), price=1150,
         art=("crab", dict(body="e8642a", dark="a43a14", eye="1b1b1b", long=True, spider=True, spots="fbe8d0")),
         fact="The Japanese spider crab is real, and it is the biggest crab in the world: its legs stretch almost "
              "4 metres from tip to tip. It lives deep down in the cold and may live to be 100 years old!"),
    dict(key="comet_fish", name="Comet Fish", rarity=7, how=["rod"], where=["sea", "warm", "night"], size=(15, 40), price=1100,
         art=("comet", dict(body="1a2458", spots="ffffff", tail="7ae8ff", glow="d0f6ff")),
         fact="This shooting-star fish is made up - but a real reef fish called the comet is covered in white star "
              "spots, and has a fake eye on its tail to fool hunters."),
    dict(key="nebula_ray", name="Nebula Ray", rarity=7, how=["rod"], where=["sea", "warm", "deep", "boat"], size=(200, 500),
         price=1200, art=("manta", dict(body="4a2a8a", patch="ff8ae0", dark="1a1448", stars="ffffff")),
         fact="The Nebula Ray is made up - but real manta rays have spotty bellies, and every manta's spots are "
              "different, like your fingerprints."),
    dict(key="starlight_jellyfish", name="Starlight Jellyfish", rarity=7, how=["net"], where=["sea", "cold", "night"],
         size=(10, 40), price=1000, art=("jellyfish", dict(body="2a3a8a", dark="6a8aff", glow="fff6a0", stars="ffffff")),
         fact="This starry jellyfish is made up - but lots of real jellyfish glow, and a glowing jellyfish helped "
              "scientists win a Nobel Prize."),
    # ---------------------------------------------------------------- 8 Secret: hidden in the Catch Book until caught
    dict(key="barreleye", name="Barreleye", rarity=8, how=["rod"], where=["sea", "cold", "deep", "night"], size=(10, 15),
         price=2000, art=("barreleye", dict(body="5a5a6a", head="bfe8f0", eye="4af04a", fin="8a8a9a")),
         fact="The barreleye is a REAL deep-sea fish with a see-through head! Its green eyes sit inside it and look up "
              "through the top to spot food."),
    dict(key="ghost_octopus", name="Ghost Octopus", rarity=8, how=["trap"], where=["sea", "deep", "night"], size=(5, 10),
         price=2100, art=("octopus", dict(body="eef0f6", dark="c8ccdc", eye="2a2a3a", ghost=True)),
         fact="A real tiny, see-through, ghost-white octopus was found deep in the sea near Hawaii in 2016. People "
              "nicknamed it Casper!"),
    dict(key="sea_pig", name="Sea Pig", rarity=8, how=["net"], where=["sea", "cold", "deep"], size=(4, 15), price=1900,
         art=("sea_pig", dict(body="f0a6b8", dark="c8708a", eye="2a1a22")),
         fact="Sea pigs are real! They are chubby pink sea cucumbers that walk on little legs along the cold, dark "
              "floor of the deep sea."),
    # ---------------------------------------------------------------- 9 Celestial: the sun, the moon and the stars
    dict(key="moonfish", name="Moonfish", rarity=9, how=["rod"], where=["sea", "deep", "night", "boat"], size=(80, 200),
         price=3500, art=("moonfish", dict(body="c8d4e8", spots="ffffff", fin="e8443a", glow="fff8d0")),
         fact="The real moonfish (the opah) is round and silver like a full moon, and it is the only fish known to "
              "keep its whole body warm. This glowing one is a fisher's legend."),
    dict(key="sunrise_flyingfish", name="Sunrise Flying Fish", rarity=9, how=["rod"], where=["sea", "warm", "boat"],
         size=(20, 45), price=3200, art=("flyingfish", dict(body="f2a02a", belly="fff0b0", fin="ff5a2a", glow="fff0a0")),
         fact="This sunrise-coloured one is made up - but real flying fish glide over the waves on wing-like fins for "
              "up to 200 metres!"),
    dict(key="constellation_starfish", name="Constellation Starfish", rarity=9, how=["trap"], where=["sea", "warm", "night"],
         size=(10, 30), price=3000, art=("starfish", dict(body="1a2a6a", dark="0e1640", dots="fff6a0", glow="fff6a0")),
         fact="A starfish covered in real star patterns is made up - but real starfish DO have an eye at the end of "
              "every arm!"),
    # ---------------------------------------------------------------- 10 Godly: the rulers of the sea
    dict(key="leviathan", name="Leviathan", rarity=10, how=["rod"], where=["sea", "deep", "night", "boat"], size=(2000, 5000),
         price=7500, art=("leviathan", dict(body="1a4a7a", belly="7ac8e8", fin="f2c230", eye="ff4a2a")),
         fact="The Leviathan is a giant sea monster from very old stories. The biggest real animal ever is the blue "
              "whale - bigger than any dinosaur!"),
    dict(key="neptunes_crab", name="Neptune's Crown Crab", rarity=10, how=["trap"], where=["sea", "cold", "deep"],
         size=(150, 400), price=7000, art=("crab", dict(body="6a3ac0", dark="3e1a78", eye="1b1b1b", long=True, crown="ffd84a", jewel="ff3a5a")),
         fact="Neptune was the Roman king of the sea. His crown crab is made up - but its cousin the Japanese spider "
              "crab is real, and it lives in the same cold, deep water. Can you catch both?"),
    dict(key="golden_sea_dragon", name="Golden Sea Dragon", rarity=10, how=["net"], where=["sea", "warm", "night"],
         size=(20, 45), price=6500, art=("sea_dragon", dict(body="f2c230", dark="b8861c", leaf="ffe890", eye="1b1b1b")),
         fact="A golden one is made up - but real leafy sea dragons are seahorse cousins covered in leafy flaps, so "
              "they look just like floating seaweed."),
]

# Every creature lives in the sea as a mob you can see, and the Harpoon catches the one it hits - so it catches
# them all (2026-12-07, the son: "can you make it so all sea creatures can be caught by a harpoon").
# dive_gen.SWIMMERS says how each one lives; cod, salmon, tropical fish, pufferfish and squid are the game's own
# mobs (dive_gen.VANILLA_CATCH). ("harpoon" in a row's `how` only says what harpoon WORKERS bring up by chance.)

# The tools and how often each tries for a catch (the rod uses the game's own fishing).
NET = {"cooldown": 4.0, "reach": 6, "chance": 0.55}        # seconds between throws, blocks, chance something is in it
TRAP = {"check": 20, "chance": 0.3, "holds": 3, "deep_chance": 0.4}  # seconds between checks, chance per check, how many fit

# First time you catch each kind: a bonus (Sand Dollars) by rarity.
NEW_BONUS = {1: 5, 2: 10, 3: 25, 4: 60, 5: 150, 6: 300, 7: 500, 8: 800, 9: 1200, 10: 2000}

# Big moments: total catches -> Sand Dollar prize.
MILESTONES = [(10, 20), (25, 40), (50, 75), (100, 150), (250, 300), (500, 600), (1000, 1500)]


def item_id(row):
    return row.get("item", f"ocean:{row['key']}")


LUCK_STEP = 0.35   # scripts/catch.js C.LUCK_STEP: each level of luck makes rarer catches more likely
LUCK_TOP = 5       # ...but luck helps the super-rare tiers (6-10) only as much as Legendary (Luck III: 5.2x at most;
                   #    without this a Godly would get 10.45x and Luck would squash the tiers together)


# The Lucky Charm (a Shack Desk upgrade, tools/ocean/upgrades.py "luck"; 2026-12-12, the son: "a way to upgrade luck
# that makes higher tiers of fish more likely to spawn"). Every level of it:
#   step   the weight of EVERY catch (rods, nets, crab traps, the workers) of a tier above Common is multiplied by
#          (1 + step x level) for every tier it is above Common: at level 5 with step 0.08 an Uncommon x1.4, a Rare
#          x2, an Epic x2.7, a Legendary x3.8, a Mythical x5.4 ... a Godly x20.7. The rarer the tier, the bigger the
#          help - and the tiers still come in order (a Godly stays rarer than a Mythical). This is on top of the
#          rod's own luck. (How often a tier really bites grows a bit less than its weight, because the other tiers
#          grow too: with all five levels and a Luck III rod, a Legendary about 2.2 times as often, a super-rare
#          creature about 4.6 times - see design/fishing_shack.md "Lucky Charm".)
#          (A first try just added luck to the rod's: with Luck of the Sea III that hardly showed - the luck formula
#          flattens out - so the charm multiplies instead.)
#   spawn  rare creatures (Rare and up) swimming in the sea stay that much more often (1 + spawn x level times as
#          often as dive_gen.KEEP says; scripts/dive.js) - more to see and to harpoon. (0.4 at first; 0.8 since
#          2026-12-13, asked for by the family: the young designer hunts with the harpoon a lot.)
CHARM = {"step": 0.08, "spawn": 0.8, "levels": 5}


def weight(row, luck=0, charm=0):
    """How likely a row is, compared with the others that can be caught in the same place (scripts/catch.js rollCatch).
    luck: the rod's (and the place's) luck; charm: the Lucky Charm's level."""
    return (RARITY[row["rarity"]]["weight"] * row.get("boost", 1) * (1 + luck * LUCK_STEP * (min(row["rarity"], LUCK_TOP) - 1))
            * (1 + CHARM["step"] * charm) ** (row["rarity"] - 1))


def chances(tool, where, luck=0, charm=0):
    """{key: chance 0..1} of each catch for a tool ("rod", "net", "trap") in a place, e.g. where={"sea", "warm"}."""
    rows = [r for r in CATCHES if tool in r["how"] and set(r["where"]) <= set(where)]
    total = sum(weight(r, luck, charm) for r in rows)
    return {r["key"]: weight(r, luck, charm) / total for r in rows} if total else {}
