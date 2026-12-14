// MADE BY tools/make_ants.py from tools/ants/restaurants.py - change it there, not here.
export const NAME = "Burger Bar";
export const SEED = "ants:restaurant_seed";
export const GRILL = "ants:kitchen_grill";
export const SODA = "ants:soda_machine";
export const COOK = "ants:cook";
export const TRAYS = [
  {
    "block": "ants:tray_hamburger",
    "meal": "ants:hamburger",
    "name": "Hamburger",
    "take": [
      1,
      1
    ]
  },
  {
    "block": "ants:tray_french_fries",
    "meal": "ants:french_fries",
    "name": "French Fries",
    "take": [
      1,
      2
    ]
  },
  {
    "block": "ants:tray_hot_dog",
    "meal": "ants:hot_dog",
    "name": "Hot Dog",
    "take": [
      1,
      1
    ]
  },
  {
    "block": "ants:tray_pizza_slice",
    "meal": "ants:pizza_slice",
    "name": "Pizza Slice",
    "take": [
      1,
      1
    ]
  },
  {
    "block": "ants:tray_salad",
    "meal": "ants:salad",
    "name": "Salad",
    "take": [
      1,
      1
    ]
  },
  {
    "block": "ants:tray_chicken_nuggets",
    "meal": "ants:chicken_nuggets",
    "name": "Chicken Nuggets",
    "take": [
      1,
      2
    ]
  }
];
export const SPOTS = {"cell": 12, "edge": 2}; // chunks: see CELL and EDGE in restaurants.py
export const CHECK = 3.0; // seconds between a tray's checks (restaurants_gen.py)
export const PLAN = {"size": [9, 17, 8], "layers": [["BBBBBBBBB", "BkkkkkkkB", "BkkkkkkkB", "BkkkkkkkB", "BwbwbwbwB", "BbwbwbwbB", "BwbwbwbwB", "BBBBkBBBB"], ["T.TTTTTTT", "T.CC|uXcT", "T....@..T", "T.CCCCCCT", "T.......T", "TS.t..t.T", "T...m...T", "TTTT.TTTT"], ["#########", "#.h.|...#", "#.......#", "#.sfd.pn#", "G.......G", "G.....f.G", "#.......#", "#GG#.#GG#"], ["#########", "#...|...#", "#.......#", "#.......#", "#.......#", "#.......#", "#.......#", "#########"], ["TTTTTTTTT", "TPPP|PPPT", "TPLPPPLPT", "TPPPPPPPT", "TPPPPPPPT", "TPLPPPLPT", "TPPPPPPPT", "TTTTTTTTT"], ["#########", "#.H...H.#", "#.F...F.#", "#..rrr..#", "#..rrr..#", "#c.....c#", "#.......#", "#########"], ["#########", "#.......#", "#.......#", "G.......G", "G.......G", "#.......#", "#.......#", "#GG###GG#"], ["#########", "#.......#", "#.......#", "#.......#", "#.......#", "#.......#", "#.......#", "#########"], ["TTTTTTTTT", "TTTTTTTTT", "TTTTTTTTT", "TTTTTTTTT", "TTTTTTTTT", "TTTTTTTTT", "TTTTTTTTT", "TTTTTTTTT"], ["         ", "         ", "         ", "         ", "    #    ", "         ", "         ", "         "], ["         ", "         ", "         ", "         ", "    #    ", "         ", "         ", "         "], ["         ", "         ", "         ", "   111   ", "   111   ", "   111   ", "         ", "         "], ["         ", "         ", "         ", "   222   ", "   222   ", "   222   ", "         ", "         "], ["         ", "         ", "         ", "   333   ", "   333   ", "   333   ", "         ", "         "], ["         ", "         ", "         ", "   444   ", "   444   ", "   444   ", "         ", "         "], ["         ", "         ", "         ", "   111   ", "   111   ", "   111   ", "         ", "         "], ["         ", "         ", "         ", "         ", "    1    ", "         ", "         ", "         "]], "legend": {"#": ["minecraft:white_concrete"], "T": ["minecraft:cyan_concrete"], "G": ["minecraft:glass"], "B": ["minecraft:stone_bricks"], "k": ["minecraft:smooth_stone"], "w": ["minecraft:white_concrete"], "b": ["minecraft:black_concrete"], "C": ["minecraft:smooth_stone"], "t": ["minecraft:smooth_stone_slab", {"minecraft:vertical_half": "top"}], "L": ["minecraft:sea_lantern"], "m": ["minecraft:orange_carpet"], "u": ["minecraft:cauldron"], "c": ["minecraft:barrel"], "X": ["ants:kitchen_grill"], "S": ["ants:soda_machine", {"ants:full": 1}], "@": ["minecraft:air"], "|": ["minecraft:ladder", {}, ["facing_direction", [3, 4, 2, 5], 0]], "P": ["minecraft:spruce_planks"], "H": ["minecraft:bed", {"head_piece_bit": true}, ["direction", [0, 1, 2, 3], 2]], "F": ["minecraft:bed", {"head_piece_bit": false}, ["direction", [0, 1, 2, 3], 2]], "r": ["minecraft:light_blue_carpet"], "1": ["minecraft:yellow_terracotta"], "2": ["minecraft:brown_concrete"], "3": ["minecraft:yellow_concrete"], "4": ["minecraft:lime_concrete"], ".": ["minecraft:air"], "h": ["ants:tray_hamburger", {"ants:food": 1, "ants:lid": 0}], "f": ["ants:tray_french_fries", {"ants:food": 1, "ants:lid": 0}], "d": ["ants:tray_hot_dog", {"ants:food": 1, "ants:lid": 0}], "p": ["ants:tray_pizza_slice", {"ants:food": 1, "ants:lid": 0}], "s": ["ants:tray_salad", {"ants:food": 1, "ants:lid": 0}], "n": ["ants:tray_chicken_nuggets", {"ants:food": 1, "ants:lid": 0}]}, "cook": [5, 1, 2], "grill": [6, 1, 1], "soda": [1, 1, 5], "door": [4, 1, 7], "hole": [1, 1, 0], "trays": [[2, 2, 1], [3, 2, 3], [6, 2, 5], [4, 2, 3], [6, 2, 3], [2, 2, 3], [7, 2, 3]], "beds": [[2, 5, 1], [6, 5, 1]], "bed": [2, 5, 1], "sleep": {"at": [2.5, 5.5625, 2.98], "face": [2.5, 5.5625, 7.0]}};
// Every kind of restaurant (restaurants.py KINDS). The first is the Burger Bar: NAME, TRAYS and PLAN above.
export const KINDS = [
  {"key": "burger", "name": "Burger Bar", "short": "Burger Bar", "cookName": "", "look": 0, "seed": "ants:restaurant_seed", "grill": "ants:kitchen_grill", "first": "", "spots": {"cell": 12, "edge": 2, "salt": [0, 0]}, "meals": [], "trays": TRAYS, "plan": PLAN},
  {"key": "shrimp", "name": "Billy Bob's Normal-Sized Shrimp", "short": "Billy Bob's", "cookName": "Billy Bob", "look": 1, "seed": "ants:shrimp_seed", "grill": "ants:shrimp_fryer", "first": "shrimp", "spots": {"cell": 12, "edge": 2, "salt": [37, 101]}, "meals": [{"id": "ants:shrimp", "name": "Normal-Sized Shrimp", "food": 4, "villager": 2, "say": "A completely normal shrimp. It was as long as you are!", "madeFrom": [], "makes": 1}, {"id": "ants:fried_shrimp", "name": "Fried Shrimp", "food": 4, "villager": 2, "say": "Crunch! Crispy, golden and... normal sized.", "madeFrom": ["shrimp", "wheat"], "makes": 2}, {"id": "ants:shrimp_skewer", "name": "Shrimp on a Stick", "food": 9, "villager": 1, "say": "Shrimp on a stick! To you the stick is a tree trunk.", "madeFrom": ["shrimp", "shrimp", "stick"], "makes": 1}, {"id": "ants:popcorn_shrimp", "name": "Popcorn Shrimp", "food": 3, "villager": 2, "say": "Pop! Even the tiny ones are as big as your head.", "madeFrom": ["shrimp", "shrimp", "wheat"], "makes": 4}, {"id": "ants:shrimp_burger", "name": "Shrimp Burger", "food": 10, "villager": 0, "say": "A shrimp burger! You needed all six legs to hold it.", "madeFrom": ["bread", "shrimp"], "makes": 1}, {"id": "ants:shrimp_soup", "name": "Shrimp Soup", "food": 6, "villager": 0, "say": "Slurp! An ant could go swimming in that bowl.", "madeFrom": ["shrimp", "carrot", "potato"], "makes": 2}, {"id": "ants:shrimp_fried_rice", "name": "Shrimp Fried Rice", "food": 8, "villager": 0, "say": "Every grain of rice was a whole mouthful!", "madeFrom": ["shrimp", "wheat", "egg", "carrot"], "makes": 2}, {"id": "ants:shrimp_platter", "name": "Normal-Sized Shrimp Platter", "food": 14, "villager": 0, "say": "One shrimp. ONE. Normal sized. And you are SO full!", "madeFrom": ["shrimp", "shrimp", "shrimp"], "makes": 1}], "trays": [{"block": "ants:tray_shrimp", "meal": "ants:shrimp", "name": "Normal-Sized Shrimp", "take": [1, 2]}, {"block": "ants:tray_fried_shrimp", "meal": "ants:fried_shrimp", "name": "Fried Shrimp", "take": [1, 2]}, {"block": "ants:tray_shrimp_skewer", "meal": "ants:shrimp_skewer", "name": "Shrimp on a Stick", "take": [1, 1]}, {"block": "ants:tray_popcorn_shrimp", "meal": "ants:popcorn_shrimp", "name": "Popcorn Shrimp", "take": [2, 3]}, {"block": "ants:tray_shrimp_burger", "meal": "ants:shrimp_burger", "name": "Shrimp Burger", "take": [1, 1]}, {"block": "ants:tray_shrimp_soup", "meal": "ants:shrimp_soup", "name": "Shrimp Soup", "take": [1, 1]}, {"block": "ants:tray_shrimp_fried_rice", "meal": "ants:shrimp_fried_rice", "name": "Shrimp Fried Rice", "take": [1, 1]}, {"block": "ants:tray_shrimp_platter", "meal": "ants:shrimp_platter", "name": "Normal-Sized Shrimp Platter", "take": [1, 1]}], "plan": {"size": [9, 17, 9], "layers": [["BBBBBBBBB", "BkkkkkkkB", "BkkkkkkkB", "BkkkkkkkB", "BPPPPPPPB", "BPPPPPPPB", "BPPPPPPPB", "BBBBPBBBB", "PPPPPPPPP"], ["DDDDDDD.D", "DcXu|CC.D", "D..@....D", "DCCCCCC.D", "D..q....D", "D.t..t.SD", "Dc..m..cD", "DDDD.DDDD", "p.......p"], ["O#######O", "#...|ay.#", "#.......#", "#fj.gsi.#", "G.......G", "G.o.....G", "#.......#", "OG##.##GO", "p.q...q.p"], ["O#######O", "#N..|.q.#", "#.......#", "#.......#", "#.......#", "#.......#", "#N.....N#", "O#######O", "pN.....Np"], ["DDDDDDDDD", "DPPP|PPPD", "DPLPPPLPD", "DPPPPPPPD", "DPPPPPPPD", "DPLPPPLPD", "DPPPPPPPD", "DDDDDDDDD", "UVUVUVUVU"], ["O#######O", "#.H...H.#", "#.F...F.#", "#..rrr..#", "#..rrr..#", "#c.....c#", "#.......#", "O#######O", "         "], ["O#######O", "#...q...#", "#.......#", "G.......G", "G.......G", "#.......#", "#.......#", "O#GG#GG#O", "         "], ["O#######O", "#.......#", "#.......#", "#.......#", "#.......#", "#.......#", "#.......#", "O#######O", "         "], ["UVUVUVUVU", "UVUVUVUVU", "UVUVUVUVU", "UVUVUVUVU", "UVUVUVUVU", "UVUVUVUVU", "UVUVUVUVU", "UVUVUVUVU", "         "], ["         ", "         ", "         ", "  155    ", "  155    ", "         ", "         ", "         ", "         "], ["         ", "         ", "         ", " 1215    ", " 1215    ", "         ", "         ", "         ", "         "], ["         ", "         ", "         ", "112      ", "112      ", "         ", "         ", "         ", "         "], ["         ", "         ", "         ", "21 4     ", "21 4     ", "         ", "         ", "         ", "         "], ["         ", "         ", "         ", "11 44 11 ", "11 44 11 ", "         ", "         ", "         ", "         "], ["         ", "         ", "         ", "121  1314", "121  1314", "         ", "         ", "         ", "         "], ["         ", "         ", "         ", " 1212114 ", " 1212114 ", "         ", "         ", "         ", "         "], ["         ", "         ", "         ", "  1111 4 ", "  1111 4 ", "         ", "         ", "         ", "         "]], "legend": {"#": ["minecraft:birch_planks"], "D": ["minecraft:spruce_planks"], "O": ["minecraft:stripped_spruce_log"], "U": ["minecraft:light_blue_concrete"], "V": ["minecraft:white_concrete"], "G": ["minecraft:glass"], "B": ["minecraft:sandstone"], "k": ["minecraft:smooth_stone"], "P": ["minecraft:spruce_planks"], "C": ["minecraft:barrel", {"facing_direction": 1}], "t": ["minecraft:spruce_slab", {"minecraft:vertical_half": "top"}], "L": ["minecraft:sea_lantern"], "m": ["minecraft:pink_carpet"], "u": ["minecraft:cauldron", {"fill_level": 6, "cauldron_liquid": "water"}], "c": ["minecraft:barrel"], "p": ["minecraft:spruce_fence"], "N": ["minecraft:web"], "q": ["minecraft:spruce_wall_sign", {}, ["facing_direction", [3, 4, 2, 5], 0]], "X": ["ants:shrimp_fryer"], "S": ["ants:soda_machine", {"ants:full": 1}], "@": ["minecraft:air"], "|": ["minecraft:ladder", {}, ["facing_direction", [3, 4, 2, 5], 0]], "H": ["minecraft:bed", {"head_piece_bit": true}, ["direction", [0, 1, 2, 3], 2]], "F": ["minecraft:bed", {"head_piece_bit": false}, ["direction", [0, 1, 2, 3], 2]], "r": ["minecraft:cyan_carpet"], "1": ["minecraft:pink_concrete"], "2": ["minecraft:white_concrete"], "3": ["minecraft:black_concrete"], "4": ["minecraft:orange_concrete"], "5": ["minecraft:red_concrete"], ".": ["minecraft:air"], "a": ["ants:tray_shrimp", {"ants:food": 1, "ants:lid": 0}], "f": ["ants:tray_fried_shrimp", {"ants:food": 1, "ants:lid": 0}], "j": ["ants:tray_shrimp_skewer", {"ants:food": 1, "ants:lid": 0}], "o": ["ants:tray_popcorn_shrimp", {"ants:food": 1, "ants:lid": 0}], "g": ["ants:tray_shrimp_burger", {"ants:food": 1, "ants:lid": 0}], "s": ["ants:tray_shrimp_soup", {"ants:food": 1, "ants:lid": 0}], "i": ["ants:tray_shrimp_fried_rice", {"ants:food": 1, "ants:lid": 0}], "y": ["ants:tray_shrimp_platter", {"ants:food": 1, "ants:lid": 0}]}, "cook": [3, 1, 2], "grill": [2, 1, 1], "soda": [7, 1, 5], "door": [4, 1, 8], "hole": [7, 1, 0], "trays": [[5, 2, 1], [1, 2, 3], [2, 2, 3], [2, 2, 5], [4, 2, 3], [5, 2, 3], [6, 2, 3], [6, 2, 1]], "beds": [[2, 5, 1], [6, 5, 1]], "bed": [2, 5, 1], "sleep": {"at": [2.5, 5.5625, 2.98], "face": [2.5, 5.5625, 7.0]}, "porch": 1, "prop": "minecraft:sandstone", "signs": [[3, 1, 4, "NOTICE TO ANTS\nThe shrimp are\nNOT for you.\n- Billy Bob"], [2, 2, 8, "BILLY BOB'S\nNormal-Sized\nShrimp"], [6, 2, 8, "No jumbo shrimp\nhere.\nJust normal."], [6, 3, 1, "Our shrimp are\ncompletely\nNORMAL sized!"], [4, 6, 1, "Billy Bob's bed\n(also\nnormal sized)"]]}},
];
// (for files that care about every restaurant: scripts/roaches.js)
export const GRILLS = ["ants:kitchen_grill", "ants:shrimp_fryer"];
export const ALL_TRAYS = [{"block": "ants:tray_hamburger", "meal": "ants:hamburger", "name": "Hamburger", "take": [1, 1]}, {"block": "ants:tray_french_fries", "meal": "ants:french_fries", "name": "French Fries", "take": [1, 2]}, {"block": "ants:tray_hot_dog", "meal": "ants:hot_dog", "name": "Hot Dog", "take": [1, 1]}, {"block": "ants:tray_pizza_slice", "meal": "ants:pizza_slice", "name": "Pizza Slice", "take": [1, 1]}, {"block": "ants:tray_salad", "meal": "ants:salad", "name": "Salad", "take": [1, 1]}, {"block": "ants:tray_chicken_nuggets", "meal": "ants:chicken_nuggets", "name": "Chicken Nuggets", "take": [1, 2]}, {"block": "ants:tray_shrimp", "meal": "ants:shrimp", "name": "Normal-Sized Shrimp", "take": [1, 2]}, {"block": "ants:tray_fried_shrimp", "meal": "ants:fried_shrimp", "name": "Fried Shrimp", "take": [1, 2]}, {"block": "ants:tray_shrimp_skewer", "meal": "ants:shrimp_skewer", "name": "Shrimp on a Stick", "take": [1, 1]}, {"block": "ants:tray_popcorn_shrimp", "meal": "ants:popcorn_shrimp", "name": "Popcorn Shrimp", "take": [2, 3]}, {"block": "ants:tray_shrimp_burger", "meal": "ants:shrimp_burger", "name": "Shrimp Burger", "take": [1, 1]}, {"block": "ants:tray_shrimp_soup", "meal": "ants:shrimp_soup", "name": "Shrimp Soup", "take": [1, 1]}, {"block": "ants:tray_shrimp_fried_rice", "meal": "ants:shrimp_fried_rice", "name": "Shrimp Fried Rice", "take": [1, 1]}, {"block": "ants:tray_shrimp_platter", "meal": "ants:shrimp_platter", "name": "Normal-Sized Shrimp Platter", "take": [1, 1]}];
