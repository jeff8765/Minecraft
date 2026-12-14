"""Picnic food: THE table of meals (hamburger, hot dog, chicken nuggets, pizza, salad, French fries),
below it the BREAKFAST table (toast, fried egg, bacon, sausage, waffle, breakfast croissant)
and the DINNER table (spaghetti, roast chicken, vegetable soup, mashed potatoes, apple pie).

Change a number here, run `python tools/make_ants.py`, deploy. The generator (meals_gen.py) turns this
into the items, the crafting recipes and scripts/meals_table.js; scripts/meals.js runs the picnic
(how often a picnic turns up and how many meals are in it is in the M block at the top of that file).

    key       the item is ants:<key>, its picture is drawn in meals_gen.py (ICONS)
    name      what the game calls it
    food      what ONE is worth to the colony's food store (bread is 5, cooked meat 6, cake 14)
    hunger    what it gives a player who eats it, in half drumsticks (bread 5, steak 8)
    filling   how long it keeps you full: 0.3 = a snack, 0.6 = normal, 1.0 = a proper dinner
    seconds   how long it takes to eat (normal food: 1.6)
    picnic    how often a picnic has it: 3 turns up three times as often as 1 (0 = never)
    made_from the crafting recipe: any shape, these things anywhere in the grid
    makes     how many you get from crafting once

A recipe should never lose food: `makes` x `food` is a little MORE than the things it is made from are
worth (bread 5, cooked meat 6, baked potato 5, wheat / carrot / beetroot 3, mushroom 2, dandelion 0).
"""

MEALS = [
    dict(key="hamburger", name="Hamburger", food=12, hunger=8, filling=0.8, seconds=1.6, picnic=2,
         made_from=["bread", "cooked_beef"], makes=1),
    dict(key="hot_dog", name="Hot Dog", food=6, hunger=5, filling=0.6, seconds=1.6, picnic=3,
         made_from=["bread", "cooked_porkchop"], makes=2),
    dict(key="chicken_nuggets", name="Chicken Nuggets", food=5, hunger=4, filling=0.6, seconds=1.2, picnic=3,
         made_from=["cooked_chicken", "wheat"], makes=2),
    dict(key="pizza_slice", name="Pizza Slice", food=6, hunger=5, filling=0.6, seconds=1.6, picnic=3,
         made_from=["bread", "beetroot", "brown_mushroom"], makes=2),
    dict(key="salad", name="Salad", food=4, hunger=4, filling=1.0, seconds=1.6, picnic=2,
         made_from=["carrot", "beetroot", "dandelion"], makes=2),
    dict(key="french_fries", name="French Fries", food=6, hunger=4, filling=0.5, seconds=1.2, picnic=3,
         made_from=["baked_potato"], makes=1),
]

# Breakfast: the same columns as MEALS, except
#     picnic    how often a MORNING picnic has it (a picnic laid out in the morning is a breakfast picnic:
#               only these; the hours that count as morning are in the M block at the top of scripts/meals.js)
#     villager  how often villagers drop it, next to the apples and cookies in scripts/village.js (0 = never)
#     cook      instead of made_from: put ONE of these in a furnace, a smoker or on a campfire and it comes
#               out as this (so toast is cooked bread). A breakfast food has either cook or made_from + makes.
# (worth: bread 5, egg 4, cooked porkchop 6, wheat 3; a cooked thing is worth a little more than the raw one)
BREAKFAST = [
    dict(key="toast", name="Toast", food=6, hunger=6, filling=0.6, seconds=1.6, picnic=3, villager=3,
         cook=["bread"]),
    dict(key="fried_egg", name="Fried Egg", food=5, hunger=5, filling=0.6, seconds=1.2, picnic=3, villager=3,
         cook=["egg", "brown_egg", "blue_egg"]),
    dict(key="bacon", name="Bacon", food=3, hunger=3, filling=0.6, seconds=0.8, picnic=3, villager=2,
         made_from=["cooked_porkchop"], makes=3),
    dict(key="sausage", name="Sausage", food=5, hunger=4, filling=0.8, seconds=1.2, picnic=2, villager=2,
         made_from=["cooked_porkchop", "wheat"], makes=2),
    dict(key="waffle", name="Waffle", food=4, hunger=4, filling=0.6, seconds=1.2, picnic=3, villager=2,
         made_from=["wheat", "egg"], makes=2),
    # a flaky croissant with egg and bacon inside
    dict(key="breakfast_croissant", name="Breakfast Croissant", food=8, hunger=7, filling=0.8, seconds=1.6, picnic=2, villager=2,
         made_from=["wheat", "egg", "cooked_porkchop"], makes=2),
]

# Dinner: the same columns as MEALS.
#     picnic    how often an EVENING picnic has it (a picnic laid out in the evening is a dinner picnic: only
#               these; the evening starts at DINNER_FROM in the M block at the top of scripts/meals.js), and
#               how often a plate of the Big Picnic (tools/ants/bigpicnic.py) has it at dinner time
# (worth: wheat / carrot / potato / beetroot 3, apple 4, sugar 2, baked potato 5, cooked chicken 6)
DINNER = [
    # noodles with red sauce
    dict(key="spaghetti", name="Spaghetti", food=10, hunger=8, filling=0.8, seconds=1.6, picnic=3,
         made_from=["wheat", "wheat", "beetroot"], makes=1),
    # a whole golden chicken with carrots and potatoes round it: the biggest meal there is
    dict(key="roast_chicken", name="Roast Chicken", food=15, hunger=10, filling=1.0, seconds=2.0, picnic=2,
         made_from=["cooked_chicken", "carrot", "baked_potato"], makes=1),
    dict(key="vegetable_soup", name="Vegetable Soup", food=5, hunger=5, filling=0.8, seconds=1.6, picnic=3,
         made_from=["carrot", "potato", "beetroot"], makes=2),
    dict(key="mashed_potatoes", name="Mashed Potatoes", food=6, hunger=5, filling=0.8, seconds=1.2, picnic=3,
         made_from=["baked_potato", "baked_potato"], makes=2),
    # pudding!
    dict(key="apple_pie", name="Apple Pie", food=10, hunger=7, filling=0.6, seconds=1.6, picnic=2,
         made_from=["apple", "wheat", "sugar"], makes=1),
]

# True: the recipes are in the recipe book from the start. False: each one is learned the first time
# you pick up one of the things it is made from (the way the game's own recipes work).
RECIPES_ALWAYS_KNOWN = True
